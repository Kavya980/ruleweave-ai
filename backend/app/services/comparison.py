from dataclasses import dataclass
import difflib
from typing import Any, Dict, List, Optional

from app.services.extraction import ExtractedClause, classify_clause_type, extract_numerical_values


@dataclass
class DetectedChange:
    change_type: str  # added | removed | modified
    change_category: str
    significance: str  # low | medium | high | critical
    section_reference: str
    old_text: Optional[str]
    new_text: Optional[str]
    summary: str
    numerical_delta: Optional[Dict[str, Any]]
    page_number: int


def _assess_significance(category: str, numerical_delta: Optional[Dict[str, Any]], change_type: str) -> str:
    if category in ("financial_threshold", "eligibility") and numerical_delta:
        return "critical"
    if category in ("eligibility", "deadline", "restriction"):
        return "high"
    if change_type in ("added", "removed"):
        return "medium"
    return "low"


def _compute_numerical_delta(old_vals: Dict[str, Any], new_vals: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    old_amounts = old_vals.get("amounts", [])
    new_amounts = new_vals.get("amounts", [])
    if old_amounts and new_amounts:
        o = old_amounts[0]
        n = new_amounts[0]
        if o["number"] != n["number"] or o["unit"] != n["unit"]:
            return {
                "field": "amount",
                "previous": o["raw"],
                "updated": n["raw"],
                "previous_number": o["number"],
                "updated_number": n["number"],
                "unit": n["unit"] or o["unit"],
                "delta": round(n["number"] - o["number"], 4),
            }
    old_dates = old_vals.get("dates", [])
    new_dates = new_vals.get("dates", [])
    if old_dates and new_dates and old_dates[0] != new_dates[0]:
        return {"field": "date", "previous": old_dates[0], "updated": new_dates[0]}
    return None


def compare_policy_clauses(
    old_clauses: List[ExtractedClause],
    new_clauses: List[ExtractedClause],
) -> List[DetectedChange]:
    """Deterministic clause-level diff with numerical and deadline delta detection."""
    old_texts = [c.clause_text for c in old_clauses]
    new_texts = [c.clause_text for c in new_clauses]
    matcher = difflib.SequenceMatcher(None, old_texts, new_texts)
    changes: List[DetectedChange] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        elif tag == "replace":
            pair_count = min(i2 - i1, j2 - j1)
            for k in range(pair_count):
                oc = old_clauses[i1 + k]
                nc = new_clauses[j1 + k]
                delta = _compute_numerical_delta(
                    extract_numerical_values(oc.clause_text),
                    extract_numerical_values(nc.clause_text),
                )
                category = classify_clause_type(nc.clause_text)
                significance = _assess_significance(category, delta, "modified")
                summary = (
                    f"Modified {category.replace('_', ' ')} in {nc.section_reference if hasattr(nc, 'section_reference') else nc.section_heading}"
                )
                if delta:
                    summary += f": changed from {delta['previous']} to {delta['updated']}."
                changes.append(
                    DetectedChange(
                        change_type="modified",
                        change_category=category,
                        significance=significance,
                        section_reference=nc.section_heading,
                        old_text=oc.clause_text,
                        new_text=nc.clause_text,
                        summary=summary,
                        numerical_delta=delta,
                        page_number=nc.page_number,
                    )
                )
        elif tag == "insert":
            for nc in new_clauses[j1:j2]:
                category = classify_clause_type(nc.clause_text)
                changes.append(
                    DetectedChange(
                        change_type="added",
                        change_category=category,
                        significance=_assess_significance(category, None, "added"),
                        section_reference=nc.section_heading,
                        old_text=None,
                        new_text=nc.clause_text,
                        summary=f"Added new {category.replace('_', ' ')} clause under {nc.section_heading}.",
                        numerical_delta=None,
                        page_number=nc.page_number,
                    )
                )
        elif tag == "delete":
            for oc in old_clauses[i1:i2]:
                category = classify_clause_type(oc.clause_text)
                changes.append(
                    DetectedChange(
                        change_type="removed",
                        change_category=category,
                        significance=_assess_significance(category, None, "removed"),
                        section_reference=oc.section_heading,
                        old_text=oc.clause_text,
                        new_text=None,
                        summary=f"Removed {category.replace('_', ' ')} clause from {oc.section_heading}.",
                        numerical_delta=None,
                        page_number=oc.page_number,
                    )
                )

    return changes
