"""
Pipeline 1 — Phase 4 Integrated Document Authenticity Assessor.

Combines Stages 1-5 (AI/Forensic), Module C (Structural Consistency), and Module D
(External Verification) into one explainable assessment separating:
  - AI predictions
  - External issuer confirmations
  - Human investigator decisions

Supported Outcomes (Assessment support only — NOT legal fraud determinations):
  - CONSISTENT
  - FLAGGED_FOR_REVIEW
  - INCONCLUSIVE
  - EXTERNAL_VERIFICATION_UNAVAILABLE
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Dict, List, Optional


@dataclass
class EvidenceRecord:
    source_component: str
    finding: str
    confidence_or_status: str
    availability: str  # OK, NOT_APPLICABLE, UNAVAILABLE
    timestamp: str
    explanation: str
    limitations: str
    risk_score: Optional[float] = None


def assess_document_authenticity(
    document_type: str,
    evidence_items: List[EvidenceRecord],
    human_investigator_decision: Optional[str] = None,
) -> Dict[str, object]:
    """
    Aggregate multimodal evidence into an explainable assessment outcome.
    Never treats UNAVAILABLE or NOT_APPLICABLE evidence as zero risk.
    """
    ai_items = [e for e in evidence_items if not e.source_component.startswith("MODULE_D")]
    ext_items = [e for e in evidence_items if e.source_component.startswith("MODULE_D")]

    ok_scores = [e.risk_score for e in evidence_items if e.availability == "OK" and e.risk_score is not None]
    ext_unavail = any(e.availability == "UNAVAILABLE" for e in ext_items)
    ext_flagged = any(e.confidence_or_status in ("RECORD_MISMATCH", "RECORD_NOT_FOUND", "ISSUANCE_NOT_CONFIRMED", "INCOMPLETE_INFORMATION") for e in ext_items)
    struct_flagged = any(e.source_component == "MODULE_C_STRUCTURAL_CONSISTENCY" and e.confidence_or_status == "STRUCTURAL_MISMATCH" for e in evidence_items)

    # Detect conflicting evidence (e.g., high-risk forensic signal alongside low-risk external/structural signal)
    has_high = any(s >= 0.65 for s in ok_scores)
    has_low = any(s <= 0.25 for s in ok_scores)
    conflicting = has_high and has_low

    reasons: List[str] = []
    if not ok_scores:
        outcome = "INCONCLUSIVE"
        reasons.append("Insufficient applicable evidence to produce an assessment.")
    elif struct_flagged or ext_flagged or has_high or conflicting:
        outcome = "FLAGGED_FOR_REVIEW"
        if struct_flagged:
            reasons.append("Structural consistency mismatch detected.")
        if ext_flagged:
            reasons.append("External source verification reported mismatch, missing record, or incomplete identifier.")
        if conflicting:
            reasons.append("Conflicting evidence across AI/forensic and verification sources requires human review.")
        elif has_high:
            reasons.append("Elevated forensic or manipulation risk signal detected.")
    elif ext_unavail:
        outcome = "EXTERNAL_VERIFICATION_UNAVAILABLE"
        reasons.append("Visual/structural checks appear consistent, but external issuer verification was unavailable.")
    else:
        mean_risk = sum(ok_scores) / len(ok_scores)
        if mean_risk <= 0.35:
            outcome = "CONSISTENT"
            reasons.append("All applicable visual, structural, and verification signals are consistent.")
        else:
            outcome = "FLAGGED_FOR_REVIEW"
            reasons.append("Moderate aggregate risk requires investigator review.")

    return {
        "document_type": document_type,
        "assessment_outcome": outcome,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "aggregate_mean_risk": round(sum(ok_scores) / len(ok_scores), 4) if ok_scores else None,
        "reasons": reasons,
        "ai_predictions": [asdict(e) for e in ai_items],
        "external_confirmations": [asdict(e) for e in ext_items],
        "human_investigator_decision": human_investigator_decision or "PENDING_HUMAN_REVIEW",
        "disclaimer": "Preliminary decision-support assessment only; not a legal determination of fraud.",
    }
