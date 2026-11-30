"""
Controlled Software-Behavior Validation Suite for Phase 4 Integrated Authenticity Assessment.
NOTE: Uses clearly labeled synthetic software-behavior scenarios ONLY — NOT real-world detection metrics.
"""
import importlib.util
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from security import AccessDeniedError

spec = importlib.util.spec_from_file_location(
    "integrated_assessment",
    str(ROOT / "experiments/scripts/pipeline_1_document_processing/evidence_aggregation/integrated_assessment.py"),
)
ia = importlib.util.module_from_spec(spec)
sys.modules["integrated_assessment"] = ia
spec.loader.exec_module(ia)


def _base_forensics(ok: bool = True, orb: float = 10.0, ela: float = 10.0, meta: float = 10.0):
    return {
        "image_quality_ok": ok,
        "orb_copy_move": {"status": "APPLICABLE_OK", "risk_score": orb},
        "ela": {"status": "APPLICABLE_OK", "risk_score": ela},
        "metadata_analysis": {"status": "APPLICABLE_OK", "risk_score": meta},
    }


def _base_visual(trufor_score: float = 10.0):
    return {
        "edgenext_xxs": {"status": "NOT_APPLICABLE"},
        "trufor": {"status": "APPLICABLE_OK", "risk_score": trufor_score},
    }


def test_scenario_1_matching_structure_and_verified_issuance(tmp_path: Path):
    res = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_01",
        stage1_classification={"predicted_class": "certificate_of_indigency", "confidence": 0.96},
        stage2_ocr={"fields": [
            {"label": "patient_name", "x": 100, "y": 400, "w": 400, "h": 40},
            {"label": "barangay_signature", "x": 600, "y": 1050, "w": 250, "h": 80},
        ]},
        stage3_localization={"detections": [], "has_signature": True, "has_stamp": True},
        stage4_visual=_base_visual(10.0), stage5_forensics=_base_forensics(),
        image_dimensions={"width": 1000, "height": 1400},
        module_d_external={"issuance_confirmation_status": "ISSUANCE_CONFIRMED"},
        audit_log_path=tmp_path / "audit.log",
    )
    assert res["integrated_advisory_status"] == "AUTHENTIC_SUPPORTED_BY_ISSUER"


def test_scenario_2_structural_mismatch_legitimate_variation(tmp_path: Path):
    # Clinic half-sheet landscape medical cert matches Variation 2 without false forgery flag
    res = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_02",
        stage1_classification={"predicted_class": "medical_certificate", "confidence": 0.91},
        stage2_ocr={"fields": [
            {"label": "patient_name", "x": 100, "y": 250, "w": 400, "h": 40},
            {"label": "diagnosis", "x": 100, "y": 450, "w": 400, "h": 60},
            {"label": "doctor_signature", "x": 800, "y": 750, "w": 200, "h": 80},
        ]},
        stage3_localization={"detections": [], "has_signature": True, "has_stamp": False},
        stage4_visual=_base_visual(12.0), stage5_forensics=_base_forensics(),
        image_dimensions={"width": 1400, "height": 1000},
        module_d_external=None,
        audit_log_path=tmp_path / "audit.log",
    )
    assert res["evidence_sources"]["module_c_structural_consistency"]["structural_status"] == "STRUCTURALLY_CONSISTENT"
    assert res["integrated_advisory_status"] == "EXTERNAL_VERIFICATION_UNAVAILABLE"


def test_scenario_3_prc_match_unconfirmed_issuance(tmp_path: Path):
    res = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_03",
        stage1_classification={"predicted_class": "medical_certificate", "confidence": 0.94},
        stage2_ocr={"fields": [
            {"label": "patient_name", "x": 100, "y": 350, "w": 400, "h": 40},
            {"label": "diagnosis", "x": 100, "y": 600, "w": 400, "h": 60},
            {"label": "doctor_signature", "x": 600, "y": 1100, "w": 200, "h": 80},
        ]},
        stage3_localization={"detections": [], "has_signature": True, "has_stamp": False},
        stage4_visual=_base_visual(10.0), stage5_forensics=_base_forensics(),
        image_dimensions={"width": 1000, "height": 1400},
        module_d_external={"verification_outcome": "MATCHING_PROFESSIONAL_RECORD"},
        audit_log_path=tmp_path / "audit.log",
    )
    assert res["integrated_advisory_status"] == "NEEDS_VERIFICATION"
    assert any("unconfirmed" in c.lower() for c in res["detected_conflicts"])


def test_scenarios_4_to_10_unavailable_conflicts_missing_and_rbac(tmp_path: Path):
    log = tmp_path / "audit.log"

    # 4 & 5 & 6: Unavailable issuer + missing signature reference + inconclusive signature comparison
    r4 = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_04",
        stage1_classification={"predicted_class": "certificate_of_indigency"},
        stage2_ocr={"fields": [
            {"label": "patient_name", "x": 100, "y": 400, "w": 400, "h": 40},
            {"label": "barangay_signature", "x": 600, "y": 1050, "w": 250, "h": 80},
        ]},
        stage3_localization={"detections": [], "has_signature": True, "has_stamp": True},
        stage4_visual=_base_visual(10.0), stage5_forensics=_base_forensics(),
        image_dimensions={"width": 1000, "height": 1400},
        module_d_external={"issuance_confirmation_status": "SOURCE_UNAVAILABLE"},
        signature_comparison_status="INCONCLUSIVE_NO_REFERENCE",
        audit_log_path=log,
    )
    assert r4["external_verification_status"] == "EXTERNAL_VERIFICATION_UNAVAILABLE"
    assert r4["evidence_sources"]["signature_comparison"]["status"] == "INCONCLUSIVE_NO_REFERENCE"

    # 7: Conflicting image forensic evidence (orb=85 vs metadata=10)
    r7 = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_07",
        stage1_classification={"predicted_class": "water_bill"},
        stage2_ocr={"fields": [{"label": "total_amount_billed", "x": 100, "y": 500, "w": 200, "h": 40}]},
        stage3_localization={"detections": [], "has_signature": False, "has_stamp": False},
        stage4_visual=_base_visual(15.0), stage5_forensics=_base_forensics(orb=85.0, ela=10.0, meta=10.0),
        image_dimensions={"width": 1000, "height": 1400},
        audit_log_path=log,
    )
    assert any("Conflicting forensic" in c for c in r7["detected_conflicts"])
    assert r7["integrated_advisory_status"] == "NEEDS_VERIFICATION"

    # 8: Missing OCR fields -> INCONCLUSIVE
    r8 = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_08",
        stage1_classification={"predicted_class": "certificate_of_indigency"},
        stage2_ocr={"fields": []},
        stage3_localization={"detections": [], "has_signature": True, "has_stamp": True},
        stage4_visual=_base_visual(10.0), stage5_forensics=_base_forensics(),
        image_dimensions={"width": 1000, "height": 1400},
        audit_log_path=log,
    )
    assert r8["integrated_advisory_status"] == "INCONCLUSIVE"

    # 9: Invalid/incomplete extracted identifier -> NEEDS_VERIFICATION
    r9 = ia.run_integrated_assessment(
        actor_role="MSW", document_id="SYNTH_CASE_09",
        stage1_classification={"predicted_class": "medical_certificate"},
        stage2_ocr={"fields": [
            {"label": "patient_name", "x": 100, "y": 350, "w": 400, "h": 40},
            {"label": "diagnosis", "x": 100, "y": 600, "w": 400, "h": 60},
            {"label": "doctor_signature", "x": 600, "y": 1100, "w": 200, "h": 80},
        ]},
        stage3_localization={"detections": [], "has_signature": True, "has_stamp": False},
        stage4_visual=_base_visual(10.0), stage5_forensics=_base_forensics(),
        image_dimensions={"width": 1000, "height": 1400},
        module_d_external={"verification_outcome": "INCOMPLETE_INFORMATION"},
        audit_log_path=log,
    )
    assert r9["integrated_advisory_status"] == "NEEDS_VERIFICATION"

    # 10: Unauthorized investigator access -> AccessDeniedError
    with pytest.raises(AccessDeniedError):
        ia.run_integrated_assessment(
            actor_role="Patient", document_id="SYNTH_CASE_10",
            stage1_classification={"predicted_class": "water_bill"},
            stage2_ocr={"fields": []}, stage3_localization={"detections": []},
            stage4_visual=_base_visual(10.0), stage5_forensics=_base_forensics(),
            image_dimensions={"width": 1000, "height": 1400},
            audit_log_path=log,
        )
