import hashlib
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ExtractedClause:
    section_heading: str
    clause_number: Optional[str]
    clause_type: str
    clause_text: str
    page_number: int
    extracted_values: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractedDocument:
    title: str
    department: str
    policy_identifier: Optional[str]
    publication_date: Optional[str]
    effective_date: Optional[str]
    full_text: str
    page_count: int
    content_hash: str
    clauses: List[ExtractedClause]


def compute_content_hash(text: str) -> str:
    normalized = re.sub(r"\s+", " ", text.strip())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> tuple[str, int]:
    """Extract text using PyMuPDF (fitz) with pypdf fallback."""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages = [page.get_text("text") for page in doc]
        return "\n\f\n".join(pages), len(pages)
    except ImportError:
        import io
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = [(p.extract_text() or "") for p in reader.pages]
        return "\n\f\n".join(pages), len(pages)


def classify_clause_type(text: str) -> str:
    lower = text.lower()
    if any(k in lower for k in ("income", "₹", "rs.", "inr", "usd", "$", "fee", "grant", "subsidy", "lakh", "crore", "threshold")):
        return "financial_threshold"
    if any(k in lower for k in ("deadline", "last date", "before ", "on or before", "expires", "submission date")):
        return "deadline"
    if any(k in lower for k in ("eligible", "eligibility", "must be", "applicant", "criteria", "qualification")):
        return "eligibility"
    if any(k in lower for k in ("prohibited", "restricted", "shall not", "banned", "bar")):
        return "restriction"
    if any(k in lower for k in ("must submit", "required to", "obligation", "compliance", "mandatory")):
        return "obligation"
    return "administrative"


def extract_numerical_values(text: str) -> Dict[str, Any]:
    values: Dict[str, Any] = {}
    currency_matches = re.findall(
        r"(?:₹|Rs\.?|INR|USD|\$)\s*([0-9]+(?:,[0-9]+)*(?:\.[0-9]+)?)\s*(lakh|lakhs|crore|crores|million|billion|%)?",
        text,
        flags=re.IGNORECASE,
    )
    if currency_matches:
        values["amounts"] = [
            {"raw": f"{num} {unit}".strip(), "number": float(num.replace(",", "")), "unit": unit.lower()}
            for num, unit in currency_matches
        ]
    percent_matches = re.findall(r"([0-9]+(?:\.[0-9]+)?)\s*%", text)
    if percent_matches:
        values["percentages"] = [float(p) for p in percent_matches]
    date_matches = re.findall(
        r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}|\d{4}-\d{2}-\d{2})\b",
        text,
        flags=re.IGNORECASE,
    )
    if date_matches:
        values["dates"] = date_matches
    return values


def parse_policy_document(
    raw_text: str,
    fallback_title: str = "Unknown Policy",
    fallback_department: str = "Unknown",
    page_count: int = 1,
) -> ExtractedDocument:
    """Deterministic structural parser. Never invents missing metadata; marks unknown if absent."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    title = lines[0][:400] if lines else fallback_title

    id_match = re.search(r"(?:Policy\s*ID|Ref\.?\s*No\.?|Notification\s*No\.?)\s*[:#-]?\s*([A-Z0-9/_-]+)", raw_text, re.IGNORECASE)
    pub_match = re.search(r"(?:Published|Publication\s*Date|Date)\s*[:\-]\s*([0-9A-Za-z,\s-]{6,30})", raw_text, re.IGNORECASE)
    eff_match = re.search(r"(?:Effective\s*Date|With\s*effect\s*from)\s*[:\-]\s*([0-9A-Za-z,\s-]{6,30})", raw_text, re.IGNORECASE)

    pages = raw_text.split("\f") if "\f" in raw_text else [raw_text]
    clauses: List[ExtractedClause] = []
    current_section = "General Provisions"

    for page_idx, page_text in enumerate(pages, start=1):
        for para in [p.strip() for p in re.split(r"\n\s*\n", page_text) if p.strip()]:
            heading_match = re.match(r"^(?:Section\s+)?(\d+(?:\.\d+)*)[\).:\s-]+([A-Z][^\n]{3,80})$", para)
            if heading_match and len(para) < 100:
                current_section = heading_match.group(2).strip()
                continue
            clause_num_match = re.match(r"^(\d+(?:\.\d+)*)[\).:\s]+", para)
            clause_num = clause_num_match.group(1) if clause_num_match else None
            clauses.append(
                ExtractedClause(
                    section_heading=current_section,
                    clause_number=clause_num,
                    clause_type=classify_clause_type(para),
                    clause_text=para,
                    page_number=page_idx,
                    extracted_values=extract_numerical_values(para),
                )
            )

    return ExtractedDocument(
        title=title,
        department=fallback_department,
        policy_identifier=id_match.group(1) if id_match else None,
        publication_date=pub_match.group(1).strip() if pub_match else None,
        effective_date=eff_match.group(1).strip() if eff_match else None,
        full_text=raw_text,
        page_count=max(page_count, len(pages)),
        content_hash=compute_content_hash(raw_text),
        clauses=clauses,
    )
