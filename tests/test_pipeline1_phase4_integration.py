"""
Controlled Software-Logic Integration Tests for Pipeline 1 Phase 4.
Tests all 9 required scenarios using synthetic software inputs only (not claiming real-world detection).
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.models.pipeline_1_document_processing.authenticity_assessment.structural_analyzer import (
    analyze_structural_consistency,
)
from experiments.models.pipeline_1_document_processing.authenticity_assessment.external_verifier import (
    UnauthorizedVerificationError,
    record_external_verification,
)
from experiments.models.pipeline_1_document_processing.authenticity_assessment.integrated_assessor import (
    EvidenceRecord,
    assess_document_authenticity,
)

NOW = datetime.now(timezone.utc).isoformat()


def _to_record(d: dict) -> EvidenceRecord:
    return EvidenceRecord(
        source_component=d["source_component"],
        finding=d["status"],
        confidence_or_status=d["status"],
        availability=d["availability"],
        timestamp=d["timestamp"],
        explanation=d["explanation"],
        limitations=d["limitations"],
        risk_score=d["score"],
    )


# 1. Visually consistent but unconfirmed document
def test_p4_01_visually_consistent_but_unconfirmed():
    st = _to_record(analyze_structural_consistency("medical_certificate", [{"label": "SIGNATURE"}], {"prc_license_no": "0123456"}))
    ext = _to_record(record_external_verification("medical_certificate", "investigator", "VERIFICATION_UNAVAILABLE"))
    ai = EvidenceRecord("STAGE_4B_EFFICIENTNETV2S", "AUTHENTIC", "0.95", "OK", NOW, "Low manipulation risk", "Modality caveat", 0.05)
    res = assess_document_authenticity("medical_certificate", [ai, st, ext])
    assert res["assessment_outcome"] == "EXTERNAL_VERIFICATION_UNAVAILABLE"


# 2. Verified issuer record
def test_p4_02_verified_issuer_record():
    st = _to_record(analyze_structural_consistency("certificate_of_indigency", [{"label": "SIGNATURE"}, {"label": "STAMP_OR_SEAL"}]))
    ext = _to_record(record_external_verification("certificate_of_indigency", "social_worker", "ISSUANCE_CONFIRMED", "https://lgu.gov.ph", investigator_id="SW-01"))
    ai = EvidenceRecord("STAGE_4B_EFFICIENTNETV2S", "AUTHENTIC", "0.92", "OK", NOW, "Low manipulation risk", "Modality caveat", 0.08)
    res = assess_document_authenticity("certificate_of_indigency", [ai, st, ext])
    assert res["assessment_outcome"] == "CONSISTENT"
    assert len(res["external_confirmations"]) == 1
    assert res["human_investigator_decision"] == "PENDING_HUMAN_REVIEW"


# 3. Structural mismatch
def test_p4_03_structural_mismatch():
    st = _to_record(analyze_structural_consistency("certificate_of_indigency", []))
    res = assess_document_authenticity("certificate_of_indigency", [st])
    assert res["assessment_outcome"] == "FLAGGED_FOR_REVIEW"
    assert "Structural consistency mismatch" in " ".join(res["reasons"])


# 4. Legitimate template variation (not flagged as counterfeit)
def test_p4_04_legitimate_template_variation():
    st = _to_record(analyze_structural_consistency("medical_certificate", [{"label": "SIGNATURE"}], template_variant_known=False))
    res = assess_document_authenticity("medical_certificate", [st])
    assert st.confidence_or_status == "STRUCTURALLY_CONSISTENT"
    assert res["assessment_outcome"] == "CONSISTENT"


# 5. Missing signature
def test_p4_05_missing_signature():
    st = _to_record(analyze_structural_consistency("medical_certificate", []))
    assert st.confidence_or_status == "STRUCTURAL_MISMATCH"
    assert "SIGNATURE" in st.explanation


# 6. Unavailable reference data
def test_p4_06_unavailable_reference_data():
    st = _to_record(analyze_structural_consistency("unknown_custom_form", []))
    res = assess_document_authenticity("unknown_custom_form", [st])
    assert st.availability == "NOT_APPLICABLE"
    assert res["assessment_outcome"] == "INCONCLUSIVE"
    assert res["aggregate_mean_risk"] is None


# 7. Conflicting forensic evidence
def test_p4_07_conflicting_forensic_evidence():
    ext = _to_record(record_external_verification("medical_certificate", "investigator", "MATCHING_PROFESSIONAL_RECORD"))
    forensic = EvidenceRecord("STAGE_5_FORENSICS", "SUSPICIOUS_REGION", "0.82", "OK", NOW, "Suspicious noise residual", "Supporting evidence only", 0.82)
    res = assess_document_authenticity("medical_certificate", [ext, forensic])
    assert res["assessment_outcome"] == "FLAGGED_FOR_REVIEW"
    assert any("Conflicting evidence" in r for r in res["reasons"])


# 8. Invalid identifiers (malformed PRC license number)
def test_p4_08_invalid_identifiers():
    st = _to_record(analyze_structural_consistency("medical_certificate", [{"label": "SIGNATURE"}], {"prc_license_no": "ABC-99"}))
    ext = _to_record(record_external_verification("medical_certificate", "investigator", "MATCHING_PROFESSIONAL_RECORD", extracted_identifier="ABC-99"))
    assert st.confidence_or_status == "STRUCTURAL_MISMATCH"
    assert ext.confidence_or_status == "INCOMPLETE_INFORMATION"


# 9. Unauthorized access
def test_p4_09_unauthorized_access():
    with pytest.raises(UnauthorizedVerificationError):
        record_external_verification("medical_certificate", "public_guest", "MATCHING_PROFESSIONAL_RECORD")
