"""
Pipeline 1 — Phase 4: Unified Evidence-Based Document Authenticity Assessment.

Integrates existing outputs from:
  - Stage 1: Document Classification
  - Stage 2: OCR and Information Extraction
  - Stage 3: Signature and Stamp Localization
  - Stage 4: Visual Manipulation Classification
  - Stage 5: Digital Forensic Analysis
  - Module C: Document Structural Consistency
  - Module D: External Source Verification

Strict Rules:
  - Reuses Stage 6 weighted_aggregator, Module C, Module D, and backend/security/.
  - Keeps AI findings, external verification, and human decisions strictly separate.
  - Missing evidence never increases or decreases the authenticity score.
  - Explicitly supports INCONCLUSIVE and EXTERNAL_VERIFICATION_UNAVAILABLE.
  - Never produces unsupported automatic counterfeit conclusions.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "backend"))
from security import authorize, log_security_event  # noqa: E402


def _load(rel_path: str, name: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel_path))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_stage6 = _load(
    "experiments/scripts/pipeline_1_document_processing/evidence_aggregation/weighted_aggregator.py",
    "weighted_aggregator",
)
_mod_c = _load(
    "experiments/scripts/pipeline_1_document_processing/structural_consistency/structural_analyzer.py",
    "structural_analyzer",
)


def run_integrated_assessment(
    actor_role: str,
    document_id: str,
    stage1_classification: Dict[str, Any],
    stage2_ocr: Dict[str, Any],
    stage3_localization: Dict[str, Any],
    stage4_visual: Dict[str, Any],
    stage5_forensics: Dict[str, Any],
    image_dimensions: Dict[str, int],
    module_d_external: Optional[Dict[str, Any]] = None,
    signature_comparison_status: str = "NO_REFERENCE_AVAILABLE",
    human_decision: str = "PENDING_HUMAN_REVIEW",
    audit_log_path: Optional[Path] = None,
) -> Dict[str, Any]:
    authorize(actor_role, "pipeline:execute")

    doc_type = str(stage1_classification.get("predicted_class", "unknown")).lower().strip()
    img_w = int(image_dimensions.get("width", 0))
    img_h = int(image_dimensions.get("height", 0))
    ocr_fields = list(stage2_ocr.get("fields", []))
    localized_els = list(stage3_localization.get("detections", []))

    # 1. Module C: Structural Consistency (reused directly)
    mod_c_res = _mod_c.analyze_structural_consistency(
        document_category=doc_type,
        image_width=img_w,
        image_height=img_h,
        ocr_fields=ocr_fields,
        localized_elements=localized_els,
    )

    # 2. Stage 6: Weighted Forensic Aggregation (reused directly; missing evidence excluded, never zero risk)
    evidence_items: List[Any] = []
    for src_key in ("edgenext_xxs", "trufor"):
        entry = stage4_visual.get(src_key, {"status": "UNAVAILABLE"})
        evidence_items.append(
            _stage6.EvidenceItem(
                source=src_key,
                status=entry.get("status", "UNAVAILABLE"),
                risk_score=entry.get("risk_score"),
                critical=bool(entry.get("critical", False)),
            )
        )
    for src_key in ("orb_copy_move", "ela", "metadata_analysis"):
        entry = stage5_forensics.get(src_key, {"status": "UNAVAILABLE"})
        evidence_items.append(
            _stage6.EvidenceItem(
                source=src_key,
                status=entry.get("status", "UNAVAILABLE"),
                risk_score=entry.get("risk_score"),
                critical=False,
            )
        )

    stage6_res = _stage6.aggregate_stage6(
        document_type=doc_type,
        evidence_items=evidence_items,
        image_quality_ok=bool(stage5_forensics.get("image_quality_ok", True)),
        has_signature=stage3_localization.get("has_signature"),
        has_stamp=stage3_localization.get("has_stamp"),
        ocr_consistent=stage2_ocr.get("ocr_consistent", True),
        human_decision=human_decision,
    )

    # 3. Conflict & External Verification Synthesis (kept strictly separate from AI risk score)
    conflicts: List[str] = []
    ext_status = "EXTERNAL_VERIFICATION_UNAVAILABLE"
    if module_d_external:
        ext_status = (
            module_d_external.get("verification_outcome")
            or module_d_external.get("issuance_confirmation_status")
            or "EXTERNAL_VERIFICATION_UNAVAILABLE"
        )
        if ext_status in ("VERIFICATION_UNAVAILABLE", "SOURCE_UNAVAILABLE"):
            ext_status = "EXTERNAL_VERIFICATION_UNAVAILABLE"

    # Detect forensic internal conflict (e.g. one forensic score >= 70 and another <= 15)
    active_scores = [it.risk_score for it in evidence_items if it.status == "APPLICABLE_OK" and it.risk_score is not None]
    if len(active_scores) >= 2 and (max(active_scores) - min(active_scores) >= 55.0):
        conflicts.append(f"Conflicting forensic evidence spread: min={min(active_scores)}, max={max(active_scores)}.")

    ai_status = stage6_res["automated_result"]
    if ai_status == "AUTHENTIC" and ext_status in ("RECORD_MISMATCH", "RECORD_NOT_FOUND", "ISSUANCE_NOT_CONFIRMED"):
        conflicts.append(f"AI screening '{ai_status}' conflicts with external verification '{ext_status}'.")
    if ext_status == "MATCHING_PROFESSIONAL_RECORD":
        # PRC license match does NOT prove specific certificate issuance
        conflicts.append("PRC professional record matched, but specific certificate issuance remains unconfirmed.")

    # Determine integrated advisory status (never auto-concludes verified counterfeit)
    if ai_status == "INCONCLUSIVE" or (not ocr_fields and mod_c_res["structural_status"] == "INCONCLUSIVE"):
        integrated_status = "INCONCLUSIVE"
    elif ext_status == "EXTERNAL_VERIFICATION_UNAVAILABLE" and ai_status == "AUTHENTIC" and not conflicts:
        integrated_status = "EXTERNAL_VERIFICATION_UNAVAILABLE"
    elif conflicts or mod_c_res["structural_status"] == "NEEDS_STRUCTURAL_REVIEW" or ext_status in ("INCOMPLETE_INFORMATION", "MANUAL_REVIEW_REQUIRED"):
        integrated_status = "NEEDS_VERIFICATION"
    elif ai_status == "COUNTERFEIT CANDIDATE":
        integrated_status = "COUNTERFEIT_CANDIDATE_HUMAN_REVIEW_REQUIRED"
    elif ai_status == "AUTHENTIC" and ext_status == "ISSUANCE_CONFIRMED":
        integrated_status = "AUTHENTIC_SUPPORTED_BY_ISSUER"
    else:
        integrated_status = "NEEDS_VERIFICATION"

    log_path = audit_log_path or (ROOT / "security/audit_logs/security_audit.log")
    log_security_event(
        log_path, "PHASE4_INTEGRATED_ASSESSMENT", actor_role, integrated_status,
        resource=document_id,
        details={"doc_type": doc_type, "conflicts_count": len(conflicts), "ext_status": ext_status},
    )

    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "document_id": document_id,
        "integrated_advisory_status": integrated_status,
        "external_verification_status": ext_status,
        "detected_conflicts": conflicts,
        "evidence_sources": {
            "stage_1_classification": stage1_classification,
            "stage_2_ocr": {"field_count": len(ocr_fields), "ocr_consistent": stage2_ocr.get("ocr_consistent", True)},
            "stage_3_localization": {"detection_count": len(localized_els), "has_signature": stage3_localization.get("has_signature"), "has_stamp": stage3_localization.get("has_stamp")},
            "stage_4_visual_manipulation": stage4_visual,
            "stage_5_digital_forensics": stage5_forensics,
            "stage_6_weighted_ai_findings": stage6_res,
            "module_c_structural_consistency": mod_c_res,
            "module_d_external_verification": module_d_external or {"status": "EXTERNAL_VERIFICATION_UNAVAILABLE"},
            "signature_comparison": {"status": signature_comparison_status, "note": "Siamese verification not trained/active."},
        },
        "human_investigator_decision": {
            "decision": human_decision,
            "authority_note": "Human review remains the final institutional verification authority.",
        },
    }
