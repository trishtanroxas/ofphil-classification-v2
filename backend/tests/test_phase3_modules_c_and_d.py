"""Automated Tests for Phase 3 Controlled Prototypes: Module C & Module D."""
import importlib.util
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from security import AccessDeniedError


def _load(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel_path))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


mod_c = _load(
    "experiments/scripts/pipeline_1_document_processing/structural_consistency/structural_analyzer.py",
    "structural_analyzer",
)
mod_d = _load(
    "experiments/scripts/pipeline_1_document_processing/external_verification/external_verifier.py",
    "external_verifier",
)


def test_module_c_multiple_templates_and_legitimate_variations():
    # Variation 1: Hospital Portrait Medical Certificate
    r_hosp = mod_c.analyze_structural_consistency(
        "medical_certificate", 1000, 1400,
        [
            {"label": "patient_name", "x": 100, "y": 350, "w": 400, "h": 40},
            {"label": "diagnosis", "x": 100, "y": 600, "w": 500, "h": 80},
            {"label": "doctor_signature", "x": 600, "y": 1100, "w": 250, "h": 80},
        ],
    )
    assert r_hosp["structural_status"] == "STRUCTURALLY_CONSISTENT"
    assert r_hosp["matched_template_id"] == "med_cert_hospital_letterhead_v1"

    # Variation 2: Clinic Half-Sheet Landscape Medical Certificate
    r_clinic = mod_c.analyze_structural_consistency(
        "medical_certificate", 1400, 1000,
        [
            {"label": "patient_name", "x": 100, "y": 250, "w": 400, "h": 40},
            {"label": "diagnosis", "x": 100, "y": 450, "w": 500, "h": 60},
            {"label": "doctor_signature", "x": 800, "y": 750, "w": 250, "h": 80},
        ],
    )
    assert r_clinic["structural_status"] == "STRUCTURALLY_CONSISTENT"
    assert r_clinic["matched_template_id"] == "med_cert_clinic_halfsheet_v1"

    # Electricity bill thermal receipt variation
    r_bill = mod_c.analyze_structural_consistency(
        "electricity_bill", 400, 900,
        [{"label": "total_amount_billed", "x": 50, "y": 600, "w": 200, "h": 40}],
    )
    assert r_bill["structural_status"] == "STRUCTURALLY_CONSISTENT"


def test_module_c_missing_ocr_fields_returns_inconclusive_or_review():
    # Zero OCR fields -> INCONCLUSIVE (never negative/forgery)
    r_empty = mod_c.analyze_structural_consistency("certificate_of_indigency", 1000, 1400, [])
    assert r_empty["structural_status"] == "INCONCLUSIVE"

    # Missing signature on indigency cert -> NEEDS_STRUCTURAL_REVIEW
    r_partial = mod_c.analyze_structural_consistency(
        "certificate_of_indigency", 1000, 1400,
        [{"label": "patient_name", "x": 100, "y": 400, "w": 400, "h": 40}],
    )
    assert r_partial["structural_status"] == "NEEDS_STRUCTURAL_REVIEW"
    assert "barangay_signature" in r_partial["missing_required_fields"] or "signatory_sign" in r_partial["missing_required_fields"]


def test_module_d_medical_and_indigency_workflows_rbac_and_audit(tmp_path: Path):
    audit_log = tmp_path / "phase3_audit.log"

    # Valid PRC check by MSW
    rec_med = mod_d.record_medical_certificate_verification(
        actor_role="MSW",
        investigator_id="MSW_001",
        doctor_name="Dr. Sample",
        prc_license_number="0123456",
        verification_source_url="https://online.prc.gov.ph/verification",
        outcome="MATCHING_PROFESSIONAL_RECORD",
        evidence_reference="MED_001",
        audit_log_path=audit_log,
    )
    assert rec_med["verification_outcome"] == "MATCHING_PROFESSIONAL_RECORD"
    assert "does NOT prove" in rec_med["boundary_disclaimer"]
    assert audit_log.exists()

    # Invalid/incomplete PRC license number downgrades MATCHING -> INCOMPLETE_INFORMATION
    rec_bad_prc = mod_d.record_medical_certificate_verification(
        actor_role="MSW",
        investigator_id="MSW_001",
        doctor_name="Dr. Sample",
        prc_license_number="ABC",
        verification_source_url="https://online.prc.gov.ph/verification",
        outcome="MATCHING_PROFESSIONAL_RECORD",
        audit_log_path=audit_log,
    )
    assert rec_bad_prc["verification_outcome"] == "INCOMPLETE_INFORMATION"

    # Unavailable indigency verification source
    rec_ind = mod_d.record_indigency_verification(
        actor_role="Admin",
        investigator_id="ADM_001",
        barangay_or_municipality="Barangay Sample",
        issuing_official="Punong Barangay",
        document_details="Cert #001",
        verification_source="Barangay Hall Phone",
        issuance_status="SOURCE_UNAVAILABLE",
        audit_log_path=audit_log,
    )
    assert rec_ind["issuance_confirmation_status"] == "SOURCE_UNAVAILABLE"

    # Unauthorized role (Patient) must be rejected
    with pytest.raises(AccessDeniedError):
        mod_d.record_indigency_verification(
            actor_role="Patient",
            investigator_id="PAT_001",
            barangay_or_municipality="Brgy X",
            issuing_official="Official",
            document_details="Cert",
            verification_source="Manual",
            issuance_status="ISSUANCE_CONFIRMED",
            audit_log_path=audit_log,
        )


def test_stage7_evidence_bundle_separation_and_conflict_detection():
    # Conflicting AI AUTHENTIC vs External RECORD_MISMATCH -> NEEDS_VERIFICATION
    bundle = mod_d.build_phase3_evidence_bundle(
        ai_generated_findings={"automated_result": "AUTHENTIC", "normalized_risk_score_R": 10.0},
        structural_consistency_result={"structural_status": "STRUCTURALLY_CONSISTENT"},
        external_verification_result={"verification_outcome": "RECORD_MISMATCH"},
        human_investigator_decision="PENDING_HUMAN_REVIEW",
    )
    assert len(bundle["detected_conflicts"]) == 1
    assert bundle["combined_advisory_status"] == "NEEDS_VERIFICATION"
    assert bundle["human_investigator_decision"] == "PENDING_HUMAN_REVIEW"

    # Missing external verification + INCONCLUSIVE AI -> INCONCLUSIVE (never negative)
    bundle_inc = mod_d.build_phase3_evidence_bundle(
        ai_generated_findings={"automated_result": "INCONCLUSIVE"},
        structural_consistency_result=None,
        external_verification_result=None,
    )
    assert bundle_inc["combined_advisory_status"] == "INCONCLUSIVE"
