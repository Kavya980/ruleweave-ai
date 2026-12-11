from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


# Curated, clearly labelled development training corpus for reproducible baseline evaluation.
# Do NOT claim real-world production accuracy on unseen regulatory corpora from this baseline.
BASELINE_POLICY_CORPUS: List[Tuple[str, str]] = [
    ("Merit scholarship annual family income ceiling reduced from 3 lakh to 2 lakh for undergraduate students", "Scholarships"),
    ("Post-matric scholarship portal application deadline extended for university students", "Scholarships"),
    ("National fellowship stipend revised for doctoral research scholars in science and engineering", "Scholarships"),
    ("Higher education accreditation framework and university curriculum credit transfer guidelines", "Education"),
    ("School board examination reform and vocational education integration policy", "Education"),
    ("Minimum wage revision and social security registration for gig and platform workers", "Employment"),
    ("Public sector recruitment age relaxation and civil services examination eligibility rules", "Employment"),
    ("Startup recognition criteria, angel tax exemption, and DPIIT seed fund disbursement rules", "Startups"),
    ("MSME credit guarantee scheme and corporate compliance filing simplification", "Business"),
    ("Artificial intelligence governance framework, model watermarking, and high-risk AI audit obligations", "AI Regulations"),
    ("Data protection rules for automated decision systems and algorithmic transparency", "AI Regulations"),
    ("Digital public infrastructure interoperability standards and cybersecurity incident reporting", "Technology"),
    ("Renewable energy solar rooftop subsidy scheme and carbon credit trading mechanism", "Environment"),
    ("Industrial emissions standards and plastic waste extended producer responsibility", "Environment"),
    ("Direct benefit transfer housing scheme and rural welfare pension eligibility", "Government Schemes"),
    ("Universal health insurance coverage cap and hospital empanelment guidelines", "Healthcare Policy"),
    ("Crop insurance premium subsidy and minimum support price procurement guidelines", "Agriculture"),
    ("Income tax slab revision, GST filing threshold, and capital gains reporting rules", "Finance and Taxation"),
    ("Corporate tax deduction for R&D expenditure and customs duty notification", "Finance and Taxation"),
    ("Student loan interest subvention scheme for economically weaker sections", "Scholarships"),
    ("Apprenticeship stipend reimbursement and workplace safety compliance rules", "Employment"),
    ("Venture capital fund registration and startup ESOP taxation deferral guidelines", "Startups"),
    ("Telecom spectrum allocation and cloud data localization compliance guidelines", "Technology"),
    ("Clinical trial approval timeline and medical device quality standards", "Healthcare Policy"),
]


@dataclass
class EvaluationReport:
    model_version: str
    sample_count: int
    train_count: int
    test_count: int
    accuracy: float
    macro_f1: float
    note: str = "Evaluated on labelled development baseline corpus; retrain on domain-verified production labels before production SLA claims."


class PolicyMLPipeline:
    MODEL_VERSION = "v1.0.0-tfidf-logreg"

    def __init__(self, artifact_dir: str = "./app/ml/artifacts"):
        self.artifact_dir = Path(artifact_dir)
        self.classifier: Pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english", min_df=1)),
            ("clf", LogisticRegression(max_iter=1000, C=2.0)),
        ])
        self._is_trained = False

    def train_and_evaluate(self, dataset: List[Tuple[str, str]] = BASELINE_POLICY_CORPUS) -> EvaluationReport:
        texts = [t for t, _ in dataset]
        labels = [y for _, y in dataset]

        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.25, random_state=42
        )
        self.classifier.fit(X_train, y_train)
        preds = self.classifier.predict(X_test)
        acc = float(accuracy_score(y_test, preds))
        f1 = float(f1_score(y_test, preds, average="macro", zero_division=0))

        # Refit on full baseline corpus for inference artifact
        self.classifier.fit(texts, labels)
        self._is_trained = True

        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.classifier, self.artifact_dir / f"policy_classifier_{self.MODEL_VERSION}.joblib")

        return EvaluationReport(
            model_version=self.MODEL_VERSION,
            sample_count=len(dataset),
            train_count=len(X_train),
            test_count=len(X_test),
            accuracy=round(acc, 4),
            macro_f1=round(f1, 4),
        )

    def predict_category(self, text: str) -> Tuple[str, float]:
        if not self._is_trained:
            model_path = self.artifact_dir / f"policy_classifier_{self.MODEL_VERSION}.joblib"
            if model_path.exists():
                self.classifier = joblib.load(model_path)
                self._is_trained = True
            else:
                self.train_and_evaluate()
        probs = self.classifier.predict_proba([text])[0]
        idx = int(np.argmax(probs))
        return str(self.classifier.classes_[idx]), round(float(probs[idx]), 4)


def compute_semantic_relevance(
    policy_text: str,
    policy_category: str,
    user_interests: List[str],
    user_keywords: List[str],
    muted_topics: List[str],
    feedback_boost: float = 0.0,
) -> float:
    """Transparent TF-IDF cosine similarity + category match + feedback adjustment."""
    lower_muted = {m.lower() for m in muted_topics}
    if policy_category.lower() in lower_muted:
        return 0.0

    profile_text = " ".join(user_interests + user_keywords).strip()
    if not profile_text:
        return 0.0

    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform([policy_text, profile_text])
    sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])

    category_bonus = 0.45 if policy_category.lower() in {i.lower() for i in user_interests} else 0.0
    score = min(1.0, max(0.0, sim * 0.65 + category_bonus + feedback_boost))
    return round(score, 4)
