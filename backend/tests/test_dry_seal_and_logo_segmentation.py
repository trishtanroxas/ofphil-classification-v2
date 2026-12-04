"""Functional & performance tests for Dry/Embossed Seal and Logo Segmentation modules."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services import dry_seal_segmentation_service as dry_svc
from app.services import element_segmentation_service as elem_svc
from app.services import logo_segmentation_service as logo_svc


def _make_dry_embossed_sample(size: int = 180) -> np.ndarray:
    """Create a realistic low-contrast embossed relief sample (no ink, subtle directional shading)."""
    img = np.full((size, size, 3), 236, dtype=np.uint8)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1.5, (size, size, 1))
    img = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    c = size // 2
    # Subtle bright top-left highlight & dark bottom-right shadow of embossed ring
    cv2.circle(img, (c - 1, c - 1), 62, (246, 246, 246), 3, cv2.LINE_AA)
    cv2.circle(img, (c + 1, c + 1), 62, (218, 218, 218), 3, cv2.LINE_AA)
    cv2.circle(img, (c - 1, c - 1), 44, (244, 244, 244), 2, cv2.LINE_AA)
    cv2.circle(img, (c + 1, c + 1), 44, (220, 220, 220), 2, cv2.LINE_AA)
    cv2.putText(img, "SEAL", (c - 32, c + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (222, 222, 222), 2, cv2.LINE_AA)
    return img


def test_dry_seal_and_typed_seals():
    # 1. Authorized inked seal sample
    seal_sample_path = ROOT / "tools/PaddleOCR/tests/test_files/seal.png"
    assert seal_sample_path.exists(), f"Missing sample: {seal_sample_path}"
    inked_bgr = cv2.imread(str(seal_sample_path))
    t0 = time.perf_counter()
    res_inked = elem_svc.segment_element("seal", inked_bgr)
    dt_inked = (time.perf_counter() - t0) * 1000.0
    assert res_inked["seal_type"] in dry_svc.VALID_SEAL_TYPES
    for k in ("original_crop_b64", "contrast_enhanced_b64", "gradient_magnitude_b64", "edge_map_b64", "mask_b64", "isolated_signature_b64"):
        assert res_inked["previews"][k].startswith("data:image/png;base64,"), f"Missing preview {k}"
    print(f"[INKED SEAL] type={res_inked['seal_type']} status={res_inked['quality_status']} cov={res_inked['ink_ratio']} time={dt_inked:.1f}ms")

    # 2. Dry embossed seal sample (inkless, low contrast)
    dry_bgr = _make_dry_embossed_sample()
    t0 = time.perf_counter()
    res_dry = elem_svc.segment_element("seal", dry_bgr)
    dt_dry = (time.perf_counter() - t0) * 1000.0
    assert res_dry["seal_type"] == "DRY_EMBOSSED_SEAL", f"Expected DRY_EMBOSSED_SEAL, got {res_dry['seal_type']}"
    assert res_dry["is_dry_pipeline"] is True
    feats = res_dry["stroke_features"]
    for fk in ("circularity", "edge_density", "edge_continuity", "gradient_magnitude_mean", "local_contrast_rms", "lbp_uniformity", "gabor_mean_energy", "directional_texture_coherence", "segmentation_completeness"):
        assert fk in feats, f"Missing dry seal feature: {fk}"
    print(f"[DRY SEAL]   type={res_dry['seal_type']} status={res_dry['quality_status']} cov={res_dry['ink_ratio']} circ={feats['circularity']} lbp_u={feats['lbp_uniformity']} time={dt_dry:.1f}ms")

    # 3. Blank/near-empty photocopy -> INCONCLUSIVE
    blank_bgr = np.full((120, 120, 3), 245, dtype=np.uint8)
    res_blank = elem_svc.segment_element("seal", blank_bgr, seal_type="PHOTOCOPIED_SEAL")
    assert res_blank["quality_status"] == "INCONCLUSIVE"
    assert any("NOT automatic manipulation" in w for w in res_blank["quality_warnings"])
    print(f"[PHOTOCOPY]  type={res_blank['seal_type']} status={res_blank['quality_status']} warnings={len(res_blank['quality_warnings'])}")

    # 4. Save dry seal mask & verify separate CSV/JSON export
    rec = elem_svc.save_element_mask(
        element_type="seal",
        file_name="test_dry_seal_sample.png",
        box_index=0,
        mask_png_b64=res_dry["previews"]["mask_b64"],
        crop_bgr=dry_bgr,
        seal_type="DRY_EMBOSSED_SEAL",
        capture_condition={"document_capture_type": "ORIGINAL"},
    )
    assert (dry_svc.DRY_SEAL_DIR / "dry_seal_features.csv").exists()
    assert (dry_svc.DRY_SEAL_DIR / "dry_seal_features.json").exists()
    print(f"[DRY SAVE]   saved={rec['mask_path']}")


def test_logo_segmentation_and_features():
    # 1. Authorized colored logo sample
    logo_path = ROOT / "frontend/public/icons/ophil_logo_official.png"
    assert logo_path.exists(), f"Missing logo sample: {logo_path}"
    logo_bgr = cv2.imread(str(logo_path))
    # Resize to realistic crop size (~220px)
    logo_bgr = cv2.resize(logo_bgr, (220, 220), interpolation=cv2.INTER_AREA)

    t0 = time.perf_counter()
    res1 = elem_svc.segment_element("logo", logo_bgr, capture_condition={"document_capture_type": "ORIGINAL"})
    dt1 = (time.perf_counter() - t0) * 1000.0

    # Second call should hit cache
    t0 = time.perf_counter()
    res2 = elem_svc.segment_element("logo", logo_bgr, capture_condition={"document_capture_type": "ORIGINAL"})
    dt2 = (time.perf_counter() - t0) * 1000.0

    for k in ("original_crop_b64", "overlay_b64", "mask_b64", "isolated_signature_b64", "contour_edge_b64"):
        assert res1["previews"][k].startswith("data:image/png;base64,"), f"Missing logo preview {k}"
    feats = res1["stroke_features"]
    for fk in ("circularity", "solidity", "convexity", "extent", "hu_m1", "hsv_mean_s", "lab_mean_l", "dominant_color_top1_ratio", "lbp_uniformity", "hog_energy", "gabor_mean_energy", "forensic_local_noise_consistency", "forensic_jpeg_blockiness_ratio"):
        assert fk in feats, f"Missing logo feature: {fk}"
    print(f"[COLOR LOGO] status={res1['quality_status']} mode={feats['logo_color_mode']} cov={res1['ink_ratio']} cc={feats['connected_components']} time={dt1:.1f}ms (cached={dt2:.2f}ms)")

    # 2. Grayscale / photocopied logo variant
    gray_logo = cv2.cvtColor(cv2.cvtColor(logo_bgr, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    t0 = time.perf_counter()
    res_gray = elem_svc.segment_element("logo", gray_logo, capture_condition={"document_capture_type": "PHOTOCOPIED"})
    dt_gray = (time.perf_counter() - t0) * 1000.0
    assert res_gray["stroke_features"]["logo_color_mode"] == "GRAYSCALE"
    print(f"[GRAY LOGO]  status={res_gray['quality_status']} mode={res_gray['stroke_features']['logo_color_mode']} cov={res_gray['ink_ratio']} time={dt_gray:.1f}ms")

    # 3. Tiny / unresolvable crop -> INCONCLUSIVE
    tiny = np.full((16, 16, 3), 240, dtype=np.uint8)
    res_tiny = elem_svc.segment_element("logo", tiny)
    assert res_tiny["quality_status"] == "INCONCLUSIVE"
    print(f"[TINY LOGO]  status={res_tiny['quality_status']} warnings={len(res_tiny['quality_warnings'])}")

    # 4. Save logo mask & verify CSV/JSON export + revision + empty manipulation label
    rec = elem_svc.save_element_mask(
        element_type="logo",
        file_name="test_ophil_logo_sample.png",
        box_index=0,
        mask_png_b64=res1["previews"]["mask_b64"],
        crop_bgr=logo_bgr,
        document_category="institutional_logo",
        capture_condition={"document_capture_type": "ORIGINAL"},
    )
    assert rec["verified_manipulation_label"] == ""
    assert rec["mask_revision"] >= 1
    assert (logo_svc.LOGO_DIR / "logo_features.csv").exists()
    assert (logo_svc.LOGO_DIR / "logo_features.json").exists()
    print(f"[LOGO SAVE]  saved={rec['mask_path']} rev={rec['mask_revision']}")


if __name__ == "__main__":
    test_dry_seal_and_typed_seals()
    test_logo_segmentation_and_features()
    print("ALL DRY SEAL & LOGO TESTS PASSED!")
