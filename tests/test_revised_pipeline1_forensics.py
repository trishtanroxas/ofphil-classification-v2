"""Focused validation tests for Revised Pipeline 1 (Stage 4A/4B/4C + Grad-CAM + Dataset)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.element_forensic_analysis_service import (
    analyze_document_elements_forensics,
    analyze_element_crop,
)
from app.services.gradcam_service import generate_efficientnet_gradcam
from app.services.structural_consistency_service import analyze_structural_consistency


def test_stage4b_known_synthetic_stroke_length_and_thickness():
    """Validate Stage 4B skeleton length, thickness, endpoints, and visible ink on a known synthetic stroke."""
    canvas = np.full((80, 160, 3), 255, dtype=np.uint8)
    # Draw a dark-blue horizontal stroke of length ~100 px and thickness 6 px
    cv2.line(canvas, (30, 40), (130, 40), color=(180, 40, 20), thickness=6)

    res = analyze_element_crop(canvas, element_type="SIGNATURE", element_id="signature_1")
    assert res["status"] == "EVALUATED"
    sc = res["stroke_characteristics"]
    assert 90.0 <= sc["skeleton_length_px"] <= 110.0
    assert 4.0 <= sc["stroke_width_mean_px"] <= 8.5
    assert sc["endpoints_count"] == 2
    assert sc["junctions_count"] == 0
    assert sc["connected_components"] == 1
    # Visible ink RGB should reflect dark blue (R~20, G~40, B~180)
    r, g, b = res["visible_ink_characteristics"]["mean_rgb"]
    assert b > r and b > g


def test_stage4b_handles_ambiguous_seal_and_empty_crop():
    """Preserve SEAL_OR_STAMP ambiguity and handle low-quality/empty crops honestly."""
    canvas = np.full((60, 60, 3), 255, dtype=np.uint8)
    cv2.circle(canvas, (30, 30), 20, color=(40, 40, 160), thickness=3)
    res = analyze_element_crop(canvas, element_type="SEAL_OR_STAMP", element_id="seal_1")
    assert res["status"] == "EVALUATED"
    assert "SEAL_OR_STAMP" in (res.get("notes") or "")

    small = np.full((5, 5, 3), 255, dtype=np.uint8)
    res_small = analyze_element_crop(small, element_type="SIGNATURE", element_id="sig_small")
    assert res_small["status"] == "INSUFFICIENT_IMAGE_QUALITY"


def test_stage4c_structural_consistency_without_reference():
    """Descriptive structural measurements returned with explicit reference_available=False."""
    ocr_boxes = [[50, 40, 450, 70], [52, 90, 420, 120], [50, 140, 480, 170]]
    elems = [
        {"label": "LOGO", "bbox_xyxy": [40, 20, 120, 100]},
        {"label": "SIGNATURE", "bbox_xyxy": [300, 600, 500, 680]},
    ]
    res = analyze_structural_consistency((800, 600), "certificate_of_indigency", ocr_boxes, elems)
    assert res["status"] == "DESCRIPTIVE_ONLY"
    assert res["reference_available"] is False
    assert res["document_geometry"]["orientation"] == "PORTRAIT"
    assert res["text_structure"]["region_count"] == 3
    assert res["element_placement"]["count"] == 2
    assert len(res["element_placement"]["inter_element_distances"]) == 1


def test_stage4a_gradcam_preserves_image_coordinates():
    """Grad-CAM produces heatmap & overlay matching original image dimensions."""
    from PIL import Image
    from app.services.efficientnet_stage4_loader import EVAL_TRANSFORM, STAGE4B_CKPT, load_stage4_efficientnet

    img_path = ROOT / "data/raw/supporting document/physical/authentic/certificate_of_indigency/ind_a_001.jpeg"
    pil_img = Image.open(img_path).convert("RGB")
    orig_rgb = np.array(pil_img)
    model = load_stage4_efficientnet(STAGE4B_CKPT, device="cpu")
    x = EVAL_TRANSFORM(pil_img).unsqueeze(0)

    heatmap, overlay = generate_efficientnet_gradcam(model, x, orig_rgb)
    assert heatmap.shape == orig_rgb.shape
    assert overlay.shape == orig_rgb.shape


def test_consolidated_stage4a_dataset_manifest_zero_leakage():
    """Verify consolidated 1,143-sample manifest has zero missing files and zero cross-split SHA-256 overlap."""
    audit_path = ROOT / "data/processed/authenticity/efficientnetv2s_doc_manipulation_v1/dataset_audit_summary.json"
    assert audit_path.is_file()
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert audit["total_rows"] == 1143
    assert audit["missing_files"] == 0
    assert audit["cross_split_sha256_tr_va"] == 0
    assert audit["cross_split_sha256_tr_te"] == 0
    assert audit["cross_split_sha256_va_te"] == 0
    assert audit["cross_family_sha256_overlap"] == 0
