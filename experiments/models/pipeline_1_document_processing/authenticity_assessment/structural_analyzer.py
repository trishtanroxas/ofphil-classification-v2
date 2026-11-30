"""
Pipeline 1 — Module C: Document Structural Consistency Analyzer.

Deterministic layout, element-presence, and cross-field consistency checks
over Stage 2 OCR and Stage 3 Mask R-CNN outputs. Supports legitimate multi-template
variations and never declares a document counterfeit solely from layout differences.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

EXPECTED_ELEMENTS: Dict[str, List[str]] = {
    "medical_certificate": ["SIGNATURE"],
    "certificate_of_indigency": ["SIGNATURE", "STAMP_OR_SEAL"],
    "government_id": ["SIGNATURE"],
    "electricity_bill": [],
    "water_bill": [],
}

PRC_LICENSE_RE = re.compile(r"^\d{6,7}$")


def analyze_structural_consistency(
    document_type: str,
    stage3_detections: Optional[List[Dict[str, object]]] = None,
    ocr_fields: Optional[Dict[str, str]] = None,
    template_variant_known: bool = True,
) -> Dict[str, object]:
    """Evaluate structural, element, and cross-field consistency deterministically."""
    doc_type = (document_type or "unknown").lower().strip()
    dets = stage3_detections or []
    fields = ocr_fields or {}
    present_labels = {str(d.get("label", "")).upper() for d in dets}
    required = EXPECTED_ELEMENTS.get(doc_type, [])

    issues: List[str] = []
    notes: List[str] = []

    if doc_type not in EXPECTED_ELEMENTS:
        return {
            "source_component": "MODULE_C_STRUCTURAL_CONSISTENCY",
            "availability": "NOT_APPLICABLE",
            "status": "INCONCLUSIVE",
            "score": None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "explanation": f"No verified structural reference profile for document_type='{doc_type}'.",
            "limitations": "Multi-template reference unavailable for unknown document category.",
            "issues": [],
        }

    for req in required:
        if req not in present_labels:
            issues.append(f"Expected element missing: {req}")

    if not template_variant_known:
        notes.append("Unseen institutional template variation; layout difference alone is not fraud.")

    # Cross-field identifier format check (e.g., PRC license number on medical certificates)
    if doc_type == "medical_certificate" and "prc_license_no" in fields:
        lic = str(fields["prc_license_no"]).strip()
        if lic and not PRC_LICENSE_RE.match(lic):
            issues.append(f"Invalid PRC license identifier format: '{lic}' (expected 6-7 digits)")

    if issues:
        status = "STRUCTURAL_MISMATCH"
        score = min(1.0, 0.45 + 0.25 * len(issues))
        explanation = "; ".join(issues)
    else:
        status = "STRUCTURALLY_CONSISTENT"
        score = 0.10 if template_variant_known else 0.20
        explanation = "Document elements and cross-field formats are consistent with reference rules."
        if notes:
            explanation += " " + " ".join(notes)

    return {
        "source_component": "MODULE_C_STRUCTURAL_CONSISTENCY",
        "availability": "OK",
        "status": status,
        "score": round(score, 4),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "explanation": explanation,
        "limitations": "Deterministic rule-based check; legitimate institutional template variations may exist.",
        "issues": issues,
        "notes": notes,
    }
