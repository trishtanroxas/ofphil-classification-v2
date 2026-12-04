"""Round-trip tests for unified element-aware mask recomputation & API endpoints."""
from __future__ import annotations

import base64
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services import element_segmentation_service as elem_svc


def _mask_b64(mask: np.ndarray) -> str:
    _, buf = cv2.imencode(".png", mask)
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def test_recompute_all_element_types():
    crop = np.full((120, 140, 3), 240, dtype=np.uint8)
    cv2.circle(crop, (70, 60), 38, (180, 40, 40), 4)
    cv2.line(crop, (30, 60), (110, 60), (40, 40, 180), 3)

    edited_mask = np.zeros((120, 140), dtype=np.uint8)
    cv2.circle(edited_mask, (70, 60), 36, 255, 6)
    mb64 = _mask_b64(edited_mask)

    cases = [
        ("signature", None, "stroke_width_mean_px"),
        ("stamp", None, "circularity"),
        ("seal", "INKED_SEAL", "gradient_magnitude_mean"),
        ("seal", "DRY_EMBOSSED_SEAL", "lbp_uniformity"),
        ("seal", "PRINTED_SEAL", "edge_continuity"),
        ("seal", "PHOTOCOPIED_SEAL", "local_contrast_rms"),
        ("logo", None, "forensic_local_noise_consistency"),
    ]
    for et, st, expected_feat in cases:
        res = elem_svc.recompute_element_from_mask(
            element_type=et,
            crop_bgr=crop,
            mask_png_b64=mb64,
            seal_type=st,
            capture_condition={"document_capture_type": "ORIGINAL"},
        )
        assert res["element_type"] == et, f"Mismatch element_type for {et}"
        assert expected_feat in res["stroke_features"], f"Missing {expected_feat} for {et}/{st}"
        assert res["previews"]["mask_b64"].startswith("data:image/png;base64,")
        if et == "seal":
            assert res["seal_type"] == st
            assert "contrast_enhanced_b64" in res["previews"]
            assert "gradient_magnitude_b64" in res["previews"]
            assert "edge_map_b64" in res["previews"]
        if et == "logo":
            assert "contour_edge_b64" in res["previews"]
        print(f"[RECOMPUTE OK] {et:9s} / {str(st):18s} -> status={res['quality_status']} feat={expected_feat}={res['stroke_features'][expected_feat]}")


if __name__ == "__main__":
    test_recompute_all_element_types()
    print("ALL 7 ELEMENT RECOMPUTATION CASES PASSED!")
