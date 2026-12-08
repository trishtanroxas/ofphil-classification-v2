"""End-to-end Government-Issued ID Regression Tests for Pipeline 1.

Covers:
- Stage 4A & 4B strict 1-logit EfficientNetV2-S architecture compatibility
- Standalone vs backend Stage 4A parity on lic_a_001.jpg and lic_f_002.png
- Category routing for PhilID/ePhilID, Driver's License, Passport, UMID (Stage 4A)
  vs Supporting Documents (Stage 4B) and PhilHealth ID exclusion
- Non-substitution guarantee when Stage 4A checkpoint is unavailable
- Genuine Stage 4C RF element evaluation (elements_localized vs elements_evaluated)
- Repeat-inference determinism under identical configuration
- No absolute local checkpoint path exposure
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.document_screening.classification.resnet_classifier import ResNet50DocumentClassifier
from app.services.document_screening.forgery_detection.stage4_forgery_service import (
    Stage4ForgeryService,
    stage4_forgery_service,
)
from app.services.efficientnet_stage4_loader import (
    STAGE4A_CKPT,
    STAGE4B_CKPT,
    load_stage4_efficientnet,
    predict_authenticity,
)
from app.services.stage4c_auto_inference_service import evaluate_document_elements

GOV_ID_SAMPLES = [
    ("lic_a_001.jpg", "Driver's License", "AUTHENTIC", ROOT / "data/raw/supporting document/physical/authentic/government_id/license/lic_a_001.jpg"),
    ("lic_f_002.png", "Driver's License", "SYNTHETIC_MANIPULATED", ROOT / "data/raw/supporting document/physical/fake/government_id/license/lic_f_002.png"),
    ("philid_a_001.jpg", "PhilID / ePhilID", "AUTHENTIC", ROOT / "data/raw/supporting document/physical/authentic/government_id/philid/philid_a_001.jpg"),
    ("philid_f_001.png", "PhilID / ePhilID", "SYNTHETIC_MANIPULATED", ROOT / "data/raw/supporting document/physical/fake/government_id/philid/philid_f_001.png"),
    ("pass_a_001.jpg", "Passport", "AUTHENTIC", ROOT / "data/raw/supporting document/physical/authentic/government_id/passport/pass_a_001.jpg"),
    ("pass_f_001.png", "Passport", "SYNTHETIC_MANIPULATED", ROOT / "data/raw/supporting document/physical/fake/government_id/passport/pass_f_001.png"),
    ("umid_a_001.jpg", "UMID", "AUTHENTIC", ROOT / "data/raw/supporting document/physical/authentic/government_id/umid/umid_a_001.jpg"),
    ("umid_f_001.png", "UMID", "SYNTHETIC_MANIPULATED", ROOT / "data/raw/supporting document/physical/fake/government_id/umid/umid_f_001.png"),
]


def test_stage4a_and_stage4b_strict_1logit_loading():
    """Verify both Stage 4A v3 and Stage 4B v4 load with strict=True and 1-logit head."""
    assert STAGE4A_CKPT.is_file()
    assert STAGE4B_CKPT.is_file()
    m4a = load_stage4_efficientnet(STAGE4A_CKPT)
    m4b = load_stage4_efficientnet(STAGE4B_CKPT)
    assert m4a.classifier[1].out_features == 1
    assert m4b.classifier[1].out_features == 1


def test_standalone_vs_backend_parity_drivers_license():
    """Verify standalone and backend Stage 4A produce identical labels and near-identical probabilities."""
    m4a = load_stage4_efficientnet(STAGE4A_CKPT)
    for name, doc_type, expected_gt, path in GOV_ID_SAMPLES[:2]:
        assert path.is_file(), f"Missing sample: {path}"
        standalone = predict_authenticity(m4a, path, threshold=0.55)
        backend = stage4_forgery_service.analyze_document(
            raw_bytes=path.read_bytes(),
            claimed_document_type=doc_type,
            predicted_category="government_id",
        )
        assert backend["model_stage"] == "STAGE_4A_ID_FORGERY"
        assert backend["model_loading_status"] == "LOADED"
        assert backend["threshold"] == pytest.approx(0.55, abs=1e-4)
        assert backend["predicted_label"] == standalone["predicted_label"] == expected_gt
        assert abs(backend["manipulation_probability"] - standalone["p_manipulated"]) < 0.01
        assert "C:" not in str(backend.get("weights_path", ""))


def test_stage4a_never_falls_back_to_stage4b_when_unavailable():
    """If Stage 4A checkpoint is missing, do NOT substitute Stage 4B."""
    broken_svc = Stage4ForgeryService(stage4a_path=ROOT / "models/nonexistent_stage4a.pt")
    sample_path = GOV_ID_SAMPLES[1][3]
    res = broken_svc.analyze_document(
        raw_bytes=sample_path.read_bytes(),
        claimed_document_type="Driver's License",
        predicted_category="government_id",
    )
    assert res["model_stage"] == "STAGE_4A_ID_FORGERY"
    assert res["status"] in ("MODEL_NOT_CONFIGURED", "MODEL_LOADING_FAILED")
    assert res["manipulation_probability"] is None
    assert res["predicted_label"] is None


def test_philhealth_id_excluded_and_supporting_doc_routes_to_stage4b():
    """PhilHealth ID must be skipped; supporting documents must route to Stage 4B."""
    sample_path = GOV_ID_SAMPLES[0][3]
    ph_res = stage4_forgery_service.analyze_document(
        raw_bytes=sample_path.read_bytes(),
        claimed_document_type="PhilHealth ID",
        predicted_category="government_id",
    )
    assert ph_res["status"] == "SKIPPED"
    assert ph_res["is_applicable"] is False

    sup_res = stage4_forgery_service.analyze_document(
        raw_bytes=sample_path.read_bytes(),
        claimed_document_type="certificate_of_indigency",
        predicted_category="certificate_of_indigency",
    )
    assert sup_res["model_stage"] == "STAGE_4B_DOCUMENT_MANIPULATION"
    assert sup_res["model_loading_status"] == "LOADED"
    assert sup_res["threshold"] == pytest.approx(0.15, abs=1e-4)


@pytest.mark.parametrize("name,doc_type,expected_gt,path", GOV_ID_SAMPLES)
def test_gov_id_classification_and_stage4a_routing(name, doc_type, expected_gt, path):
    """Verify ResNet-50 classification, Stage 4A routing, and probability bounds for all 4 ID categories."""
    assert path.is_file()
    raw = path.read_bytes()
    clf = ResNet50DocumentClassifier()
    cls_res = clf.classify_image(raw, claimed_document_type=doc_type)
    assert cls_res["model_loading_status"] == "LOADED"
    assert cls_res["predicted_category"] == "government_id"

    s4_res = stage4_forgery_service.analyze_document(
        raw_bytes=raw,
        claimed_document_type=doc_type,
        predicted_category=cls_res["predicted_category"],
    )
    assert s4_res["model_stage"] == "STAGE_4A_ID_FORGERY"
    assert s4_res["model_loading_status"] == "LOADED"
    assert 0.0 <= s4_res["manipulation_probability"] <= 1.0
    assert s4_res["predicted_label"] in ("AUTHENTIC", "SYNTHETIC_MANIPULATED")


def test_repeat_inference_determinism():
    """Repeated inference on identical documents must return identical probabilities and labels."""
    for _, doc_type, _, path in GOV_ID_SAMPLES[:2]:
        raw = path.read_bytes()
        r1 = stage4_forgery_service.analyze_document(raw, doc_type, "government_id")
        r2 = stage4_forgery_service.analyze_document(raw, doc_type, "government_id")
        assert r1["manipulation_probability"] == r2["manipulation_probability"]
        assert r1["predicted_label"] == r2["predicted_label"]
        assert r1["model_stage"] == r2["model_stage"]


def test_stage4c_distinguishes_localized_vs_evaluated():
    """Stage 4C must distinguish elements_localized from elements_evaluated and run real RF inference."""
    import cv2
    import numpy as np

    img = cv2.imread(str(GOV_ID_SAMPLES[0][3]))
    assert img is not None
    h, w = img.shape[:2]
    sig_reg = [{"label": "signature", "confidence": 0.85, "box": [int(w * 0.1), int(h * 0.6), int(w * 0.4), int(h * 0.85)]}]
    seal_reg = [{"label": "stamp_or_seal", "confidence": 0.70, "box": [int(w * 0.5), int(h * 0.5), int(w * 0.7), int(h * 0.7)]}]

    res = evaluate_document_elements(img, sig_regions=sig_reg, logo_regions=[], stamp_regions=seal_reg)
    assert res["model_loading_status"] == "LOADED"
    assert res["elements_localized"] == 2
    assert res["elements_evaluated"] == 1
    assert res["elements_unsupported"] == 1
    assert res["status"] == "EVALUATED"
    assert len(res["element_assessments"]) == 2


def test_stage4b_calibrated_temperature_scaling_on_ind_a_001():
    """Stage 4B v4 applies T=0.1 once to raw logit; Stage 4A v3 keeps T=1.0."""
    ind_path = ROOT / "data/raw/supporting document/physical/authentic/certificate_of_indigency/ind_a_001.jpeg"
    assert ind_path.is_file()
    res = stage4_forgery_service.analyze_document(
        raw_bytes=ind_path.read_bytes(),
        claimed_document_type="certificate_of_indigency",
        predicted_category="certificate_of_indigency",
    )
    assert res["model_stage"] == "STAGE_4B_DOCUMENT_MANIPULATION"
    assert res["temperature"] == pytest.approx(0.1, abs=1e-4)
    assert res["threshold"] == pytest.approx(0.15, abs=1e-4)
    assert res["raw_logit"] < 0.0
    assert res["uncalibrated_probability"] == pytest.approx(0.3067, abs=0.01)
    assert res["manipulation_probability"] < 0.01
    assert res["predicted_label"] == "AUTHENTIC"
    assert res["status"] == "PASSED"

    # Verify Stage 4A did NOT inherit Stage 4B's temperature
    lic_path = GOV_ID_SAMPLES[0][3]
    res4a = stage4_forgery_service.analyze_document(
        raw_bytes=lic_path.read_bytes(),
        claimed_document_type="Driver's License",
        predicted_category="government_id",
    )
    assert res4a["model_stage"] == "STAGE_4A_ID_FORGERY"
    assert res4a["temperature"] == pytest.approx(1.0, abs=1e-4)
    assert res4a["threshold"] == pytest.approx(0.55, abs=1e-4)
