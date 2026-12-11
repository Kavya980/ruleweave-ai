import unittest
from app.services.extraction import parse_policy_document, compute_content_hash
from app.services.comparison import compare_policy_clauses
from app.services.impact import analyze_change_impact
from app.ml.pipeline import PolicyMLPipeline, compute_semantic_relevance
from app.agents.workflow import run_policy_pipeline

SCHOLARSHIP_V1 = '''
National Merit Scholarship Guidelines 2025
Policy ID: NMS-2025-01
Published: 10 January 2025

1. Eligibility Criteria
Applicants must be enrolled in an accredited undergraduate degree programme.

2. Financial Threshold
The maximum annual family income limit for eligibility is ₹3 lakh.

3. Application Deadline
All applications must be submitted on or before 30 June 2025.
'''

SCHOLARSHIP_V2 = '''
National Merit Scholarship Guidelines 2026
Policy ID: NMS-2025-01
Published: 15 January 2026

1. Eligibility Criteria
Applicants must be enrolled in an accredited undergraduate degree programme.

2. Financial Threshold
The maximum annual family income limit for eligibility is ₹2 lakh.

3. Application Deadline
All applications must be submitted on or before 15 May 2026.
'''


class TestRuleWeaveCorePipeline(unittest.TestCase):
    def test_extraction_and_hashing(self):
        doc1 = parse_policy_document(SCHOLARSHIP_V1, fallback_department="Ministry of Education")
        doc2 = parse_policy_document(SCHOLARSHIP_V2, fallback_department="Ministry of Education")
        self.assertEqual(doc1.policy_identifier, "NMS-2025-01")
        self.assertNotEqual(doc1.content_hash, doc2.content_hash)
        self.assertEqual(compute_content_hash("a  b"), compute_content_hash("a b"))
        self.assertGreaterEqual(len(doc1.clauses), 3)

    def test_comparison_and_impact_analysis(self):
        doc1 = parse_policy_document(SCHOLARSHIP_V1)
        doc2 = parse_policy_document(SCHOLARSHIP_V2)
        changes = compare_policy_clauses(doc1.clauses, doc2.clauses)
        self.assertGreaterEqual(len(changes), 2)

        income_changes = [c for c in changes if c.change_category == "financial_threshold"]
        self.assertEqual(len(income_changes), 1)
        ic = income_changes[0]
        self.assertEqual(ic.significance, "critical")
        self.assertEqual(ic.numerical_delta["previous_number"], 3.0)
        self.assertEqual(ic.numerical_delta["updated_number"], 2.0)

        impact = analyze_change_impact(
            ic,
            sample_profiles=[{"label": "Sample Student A", "annual_income_lakhs": 2.5}],
        )
        self.assertEqual(len(impact.sample_profile_flags), 1)
        self.assertEqual(impact.sample_profile_flags[0]["status"], "reassessment_recommended")

    def test_ml_classifier_and_semantic_relevance(self):
        ml = PolicyMLPipeline(artifact_dir="/tmp/rw_test_artifacts")
        report = ml.train_and_evaluate()
        self.assertEqual(report.sample_count, 24)
        self.assertGreaterEqual(report.accuracy, 0.0)

        cat, conf = ml.predict_category("Undergraduate merit scholarship annual family income limit")
        self.assertIsInstance(cat, str)
        self.assertGreater(conf, 0.0)

        score_match = compute_semantic_relevance(
            SCHOLARSHIP_V2, "Scholarships", ["Scholarships", "Education"], ["income", "scholarship"], []
        )
        score_muted = compute_semantic_relevance(
            SCHOLARSHIP_V2, "Scholarships", ["Scholarships"], ["income"], ["Scholarships"]
        )
        self.assertGreater(score_match, 0.4)
        self.assertEqual(score_muted, 0.0)

    def test_end_to_end_7_agent_workflow(self):
        res = run_policy_pipeline(
            source_url="https://example.gov/nms-2026.pdf",
            policy_title="National Merit Scholarship Guidelines",
            policy_category="Scholarships",
            department="Ministry of Education",
            raw_text=SCHOLARSHIP_V2,
            previous_raw_text=SCHOLARSHIP_V1,
            users=[
                {"user_id": "u1", "interests": ["Scholarships"], "keywords": ["income"], "muted_topics": [], "relevance_threshold": 0.4},
                {"user_id": "u2", "interests": ["Agriculture"], "keywords": ["crop"], "muted_topics": [], "relevance_threshold": 0.55},
            ],
        )
        self.assertFalse(res["is_duplicate"])
        self.assertTrue(res["extraction_ok"])
        self.assertGreaterEqual(len(res["detected_changes"]), 2)
        self.assertEqual(res["verification_status"], "verified")
        self.assertEqual(res["notifications_created"], 1)
        self.assertEqual(len(res["execution_logs"]), 7)

        # Duplicate detection test
        dup = run_policy_pipeline(
            source_url="https://example.gov/nms-2026.pdf",
            policy_title="National Merit Scholarship Guidelines",
            policy_category="Scholarships",
            department="Ministry of Education",
            raw_text=SCHOLARSHIP_V2,
            previous_raw_text=SCHOLARSHIP_V2,
            users=[],
        )
        self.assertTrue(dup["is_duplicate"])


if __name__ == "__main__":
    unittest.main()
