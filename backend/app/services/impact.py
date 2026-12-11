from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.services.comparison import DetectedChange


@dataclass
class StructuredImpact:
    previous_condition: str
    updated_condition: str
    difference_explanation: str
    why_it_matters: str
    affected_groups: List[str]
    sample_profile_flags: List[Dict[str, Any]]
    uncertainties: List[str]
    recommended_steps: List[str]
    disclaimer: str = (
        "This impact analysis is an informational assessment based on detected policy text. "
        "It is not a legal ruling or official eligibility determination."
    )


def analyze_change_impact(
    change: DetectedChange,
    sample_profiles: Optional[List[Dict[str, Any]]] = None,
) -> StructuredImpact:
    """Generate a structured, evidence-grounded impact assessment with optional sample profile flags."""
    prev = change.old_text or "No prior clause existed."
    curr = change.new_text or "Clause removed in updated version."
    flags: List[Dict[str, Any]] = []
    affected_groups: List[str] = []

    if change.numerical_delta and change.numerical_delta.get("field") == "amount":
        prev_num = change.numerical_delta["previous_number"]
        new_num = change.numerical_delta["updated_number"]
        unit = change.numerical_delta.get("unit", "")
        diff_text = (
            f"Threshold changed from {change.numerical_delta['previous']} to "
            f"{change.numerical_delta['updated']} (delta: {change.numerical_delta['delta']} {unit})."
        )
        if new_num < prev_num:
            why = "A lower ceiling narrows the pool of applicants who meet this financial threshold."
            affected_groups = [
                f"Applicants with values between {new_num} and {prev_num} {unit}",
                "Current beneficiaries up for renewal",
            ]
        else:
            why = "A higher ceiling expands potential eligibility for applicants previously above the limit."
            affected_groups = [f"Applicants with values between {prev_num} and {new_num} {unit}"]

        for profile in sample_profiles or []:
            val = profile.get("annual_income_lakhs")
            if val is not None and min(prev_num, new_num) < val <= max(prev_num, new_num):
                flags.append(
                    {
                        "profile_label": profile.get("label", "Sample Profile"),
                        "value": f"{val} {unit}".strip(),
                        "status": "reassessment_recommended",
                        "reason": f"Falls between previous threshold ({prev_num}) and updated threshold ({new_num}).",
                    }
                )
    else:
        diff_text = change.summary
        why = f"Updates to {change.change_category.replace('_', ' ')} provisions may alter compliance or application requirements."
        affected_groups = [f"Stakeholders subject to {change.section_reference}"]

    return StructuredImpact(
        previous_condition=prev,
        updated_condition=curr,
        difference_explanation=diff_text,
        why_it_matters=why,
        affected_groups=affected_groups,
        sample_profile_flags=flags,
        uncertainties=[
            "Grandfathering or transitional exemptions for existing beneficiaries may be specified in separate circulars.",
            "Other eligibility criteria outside this clause remain applicable.",
        ],
        recommended_steps=[
            "Review the full official source document and effective date.",
            "Verify whether transitional provisions apply to active applications.",
            "Prepare updated supporting documentation before the next filing window.",
        ],
    )
