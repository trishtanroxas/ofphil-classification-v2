"""
Unit & Integration Tests for Finalized Pipeline 1 — Automated Document Authenticity Assessment.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.services.document_screening.automated_pipeline import (
    AutomatedDocumentAuthenticityPipeline,
    analyze_signature_strokes_reference_free,
    analyze_stamps_and_seals_reference_free,
    assess_image_quality,
    consolidate_evidence_and_decide,
    validate_ocr_and_consistency,
)


def test_label_audit_disables_counterfeit_class():
    decision = consolidate_evidence_and_decide(
        quality={"quality_tier": "ADEQUATE", "quality_issues": []},
        stage4_result={"status": "OK", "model_stage": "STAGE_4B_DOCUMENT_MANIPULATION", "manipulation_probability": 0.92},
        forensics={
            "ela_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
            "noise_forensics": {"status": "OK", "score": 0.2, "flagged": False},
            "copy_move_forensics": {"status": "OK", "score": 0.1, "flagged": False},
            "metadata_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
        },
        signature_analysis={"status": "NOT_DETECTED", "anomaly_indicators": []},
        stamp_analysis={"status": "NOT_DETECTED", "anomaly_indicators": []},
        validation_result={"discrepancies": []},
    )
    assert decision["classification"] == "SUSPECTED_MANIPULATED"
    assert "SUSPECTED_COUNTERFEIT" in decision["label_audit_capability"]["disabled_classes"]
    assert decision["manual_review_required"] is False
    assert decision["automated_pipeline_complete"] is True


def test_undetected_signature_and_stamp_never_trigger_forgery():
    rgb = np.full((300, 400, 3), 240, dtype=np.uint8)
    sig = analyze_signature_strokes_reference_free(rgb, [])
    stamp = analyze_stamps_and_seals_reference_free(rgb, [])
    assert sig["status"] == "NOT_DETECTED"
    assert stamp["status"] == "NOT_DETECTED"

    decision = consolidate_evidence_and_decide(
        quality={"quality_tier": "ADEQUATE", "quality_issues": []},
        stage4_result={"status": "OK", "model_stage": "STAGE_4B_DOCUMENT_MANIPULATION", "manipulation_probability": 0.05},
        forensics={
            "ela_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
            "noise_forensics": {"status": "OK", "score": 0.1, "flagged": False},
            "copy_move_forensics": {"status": "OK", "score": 0.0, "flagged": False},
            "metadata_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
        },
        signature_analysis=sig,
        stamp_analysis=stamp,
        validation_result={"discrepancies": []},
    )
    assert decision["classification"] == "LIKELY_AUTHENTIC"


def test_low_quality_image_returns_inconclusive():
    tiny = np.zeros((40, 40, 3), dtype=np.uint8)
    q = assess_image_quality(tiny)
    assert q["quality_tier"] == "CRITICAL_LOW"
    decision = consolidate_evidence_and_decide(
        quality=q,
        stage4_result={"status": "OK", "model_stage": "STAGE_4B_DOCUMENT_MANIPULATION", "manipulation_probability": 0.05},
        forensics={},
        signature_analysis={"status": "NOT_DETECTED"},
        stamp_analysis={"status": "NOT_DETECTED"},
        validation_result={"discrepancies": []},
    )
    assert decision["classification"] == "INCONCLUSIVE"


def test_missing_evidence_never_treated_as_zero_risk():
    decision = consolidate_evidence_and_decide(
        quality={"quality_tier": "ADEQUATE", "quality_issues": []},
        stage4_result={"status": "UNAVAILABLE", "manipulation_probability": None},
        forensics={
            "ela_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
            "noise_forensics": {"status": "UNAVAILABLE", "score": None, "flagged": False},
            "copy_move_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
            "metadata_forensics": {"status": "NOT_APPLICABLE", "score": None, "flagged": False},
        },
        signature_analysis={"status": "NOT_DETECTED"},
        stamp_analysis={"status": "NOT_DETECTED"},
        validation_result={"discrepancies": []},
    )
    assert decision["classification"] == "INCONCLUSIVE"
    assert decision["aggregate_risk_score"] is None


def test_centralized_consolidation_forwarding(tmp_path: Path):
    arr = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
    img_path = tmp_path / "synthetic_test.jpg"
    Image.fromarray(arr).save(img_path, format="JPEG", quality=92)

    received = []
    pipe = AutomatedDocumentAuthenticityPipeline(
        enable_ocr=False,
        consolidation_callback=lambda payload: received.append(payload),
    )
    report = pipe.assess_document(img_path, document_id="doc-test-001")
    assert len(received) == 1
    assert received[0]["source_pipeline"] == "PIPELINE_1_DOCUMENT_AUTHENTICITY"
    assert received[0]["document_id"] == "doc-test-001"
    assert received[0]["manual_review_required"] is False
    assert report["decision"]["classification"] in ("LIKELY_AUTHENTIC", "SUSPECTED_MANIPULATED", "INCONCLUSIVE")
