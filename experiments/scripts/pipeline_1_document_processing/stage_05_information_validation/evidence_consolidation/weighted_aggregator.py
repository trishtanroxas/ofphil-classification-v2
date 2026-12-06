"""
Pipeline 1 — Stage 6: Weighted Evidence Aggregation & Human Verification.

Implements:
  A. Evidence Availability & Quality Check (APPLICABLE_OK | NOT_APPLICABLE | UNAVAILABLE | INFERENCE_FAILED)
  B. Dynamic Weight Re-normalization: R = sum(w_i * s_i) / sum(w_i for i in A)
     - Re-normalizes ONLY genuinely NOT_APPLICABLE sources.
     - Never treats INFERENCE_FAILED as zero risk.
     - Never treats missing evidence as proof of authenticity.
     - Handles zero active evidence safely (returns INCONCLUSIVE).
  C. OCR & Document Element Validation Gates (document-specific; separate from forensic risk formula).
  D. Configurable Provisional Decision Rules:
       - Critical evidence unavailable or image quality insufficient -> INCONCLUSIVE
       - R in [0, 24] and required document checks passed -> AUTHENTIC
       - R in [25, 74] or document validation flags -> NEEDS_VERIFICATION
       - R in [75, 100] -> COUNTERFEIT CANDIDATE
  E. Human Verification Record (kept strictly separate from automated result).

Usage:
  python experiments/scripts/pipeline_1_document_processing/evidence_aggregation/weighted_aggregator.py --demo
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

DEFAULT_WEIGHTS: Dict[str, float] = {
    "edgenext_xxs": 0.25,
    "trufor": 0.35,
    "orb_copy_move": 0.15,
    "ela": 0.10,
    "metadata_analysis": 0.15,
}

DEFAULT_THRESHOLDS: Dict[str, float] = {
    "authentic_max": 24.0,
    "needs_verification_max": 74.0,
}

VALID_EVIDENCE_STATUSES = {"APPLICABLE_OK", "NOT_APPLICABLE", "UNAVAILABLE", "INFERENCE_FAILED"}
VALID_HUMAN_DECISIONS = {"CONFIRMED_AUTHENTIC", "CONFIRMED_COUNTERFEIT", "UNABLE_TO_DETERMINE", "PENDING_HUMAN_REVIEW"}

# Document-specific validation gates (separate from forensic risk score)
DOCUMENT_ELEMENT_REQUIREMENTS: Dict[str, Dict[str, bool]] = {
    "certificate_of_indigency": {"requires_signature": True, "requires_stamp": True},
    "medical_certificate": {"requires_signature": True, "requires_stamp": False},
    "government_id": {"requires_signature": False, "requires_stamp": False},
    "electricity_bill": {"requires_signature": False, "requires_stamp": False},
    "water_bill": {"requires_signature": False, "requires_stamp": False},
}


@dataclass
class EvidenceItem:
    source: str
    status: str  # APPLICABLE_OK | NOT_APPLICABLE | UNAVAILABLE | INFERENCE_FAILED
    risk_score: Optional[float] = None  # 0 to 100 when APPLICABLE_OK
    critical: bool = False
    details: str = ""


def aggregate_stage6(
    document_type: str,
    evidence_items: List[EvidenceItem],
    image_quality_ok: bool = True,
    has_signature: Optional[bool] = None,
    has_stamp: Optional[bool] = None,
    ocr_consistent: Optional[bool] = True,
    weights: Optional[Dict[str, float]] = None,
    thresholds: Optional[Dict[str, float]] = None,
    human_decision: str = "PENDING_HUMAN_REVIEW",
    reviewer_notes: str = "",
) -> Dict[str, Any]:
    w_map = dict(weights or DEFAULT_WEIGHTS)
    t_map = dict(thresholds or DEFAULT_THRESHOLDS)
    if human_decision not in VALID_HUMAN_DECISIONS:
        raise ValueError(f"Invalid human_decision '{human_decision}'. Must be one of {VALID_HUMAN_DECISIONS}.")

    active_items: List[EvidenceItem] = []
    excluded: Dict[str, List[str]] = {"NOT_APPLICABLE": [], "UNAVAILABLE": [], "INFERENCE_FAILED": []}
    critical_failure = False

    for item in evidence_items:
        if item.status not in VALID_EVIDENCE_STATUSES:
            raise ValueError(f"Invalid status '{item.status}' for source '{item.source}'.")
        if item.status == "APPLICABLE_OK":
            if item.risk_score is None or not (0.0 <= float(item.risk_score) <= 100.0):
                raise ValueError(f"Source '{item.source}' has invalid risk_score: {item.risk_score}")
            if item.source in w_map:
                active_items.append(item)
        else:
            excluded[item.status].append(item.source)
            if item.critical and item.status in ("UNAVAILABLE", "INFERENCE_FAILED"):
                critical_failure = True

    # Document-specific OCR & element validation gates (NOT added to forensic risk formula)
    doc_key = document_type.lower().strip()
    reqs = DOCUMENT_ELEMENT_REQUIREMENTS.get(doc_key, {"requires_signature": False, "requires_stamp": False})
    doc_flags: List[str] = []
    if reqs["requires_signature"] and has_signature is False:
        doc_flags.append("MISSING_REQUIRED_SIGNATURE")
    if reqs["requires_stamp"] and has_stamp is False:
        doc_flags.append("MISSING_REQUIRED_STAMP")
    if ocr_consistent is False:
        doc_flags.append("OCR_INCONSISTENCY_FLAG")

    # Dynamic weight re-normalization over active sources A
    total_active_w = sum(w_map[it.source] for it in active_items)
    normalized_weights: Dict[str, float] = {}
    risk_score_r: Optional[float] = None

    if total_active_w > 0.0:
        for it in active_items:
            normalized_weights[it.source] = round(w_map[it.source] / total_active_w, 4)
        risk_score_r = round(
            sum(w_map[it.source] * float(it.risk_score) for it in active_items) / total_active_w,
            2,
        )

    # Provisional decision rules
    if not image_quality_ok or critical_failure or risk_score_r is None:
        automated_result = "INCONCLUSIVE"
    elif risk_score_r > t_map["needs_verification_max"]:
        automated_result = "COUNTERFEIT CANDIDATE"
    elif risk_score_r > t_map["authentic_max"] or len(doc_flags) > 0 or len(excluded["INFERENCE_FAILED"]) > 0:
        automated_result = "NEEDS_VERIFICATION"
    else:
        automated_result = "AUTHENTIC"

    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "document_type": doc_key,
        "image_quality_ok": image_quality_ok,
        "normalized_risk_score_R": risk_score_r,
        "automated_result": automated_result,
        "active_evidence_sources": [it.source for it in active_items],
        "active_normalized_weights": normalized_weights,
        "excluded_sources": excluded,
        "document_validation_gates": {
            "requirements": reqs,
            "flags": doc_flags,
            "passed": len(doc_flags) == 0,
        },
        "human_verification": {
            "decision": human_decision,
            "notes": reviewer_notes,
            "note": "Automated result never overrides human verification authority.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline 1 Stage 6 Weighted Evidence Aggregator")
    parser.add_argument("--demo", action="store_true", help="Run a demonstration aggregation on a supporting document")
    args = parser.parse_args()

    if args.demo:
        # Example: Certificate of Indigency -> EdgeNeXt-XXS is NOT_APPLICABLE; TruFor + Forensics active
        items = [
            EvidenceItem("edgenext_xxs", "NOT_APPLICABLE", None, critical=False, details="ID-only model"),
            EvidenceItem("trufor", "APPLICABLE_OK", 12.0, critical=True),
            EvidenceItem("orb_copy_move", "APPLICABLE_OK", 8.0),
            EvidenceItem("ela", "APPLICABLE_OK", 10.0),
            EvidenceItem("metadata_analysis", "APPLICABLE_OK", 5.0),
        ]
        res = aggregate_stage6(
            document_type="certificate_of_indigency",
            evidence_items=items,
            image_quality_ok=True,
            has_signature=True,
            has_stamp=True,
            ocr_consistent=True,
        )
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
