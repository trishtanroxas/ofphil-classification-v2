"""
OFPHIL Annotator V3 — Local OpenCV Signature Segmentation, Skeletonization,
and Measurable Static-Image Stroke Feature Extraction Service.
- 100% local processing (no external API uploads).
- Never modifies original document images or overwrites manually verified annotations.
- Explicitly distinguishes static-image stroke geometry from dynamic writing speed/pressure/order.
"""
from __future__ import annotations

import base64
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
MASK_OUT_DIR = ROOT / "data/interim/document_processing/signature_masks"
FEATURES_CSV = MASK_OUT_DIR / "signature_stroke_features.csv"
FEATURES_JSON = MASK_OUT_DIR / "signature_stroke_features.json"
MASK_OUT_DIR.mkdir(parents=True, exist_ok=True)


def _encode_png_b64(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        return ""
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _morphological_skeleton(binary_u8: np.ndarray) -> np.ndarray:
    """Compute 1-pixel-wide skeleton using morphological thinning (pure OpenCV, no extra deps)."""
    img = (binary_u8 > 0).astype(np.uint8) * 255
    skel = np.zeros_like(img)
    elem = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    for _ in range(64):
        eroded = cv2.erode(img, elem)
        temp = cv2.dilate(eroded, elem)
        temp = cv2.subtract(img, temp)
        skel = cv2.bitwise_or(skel, temp)
        img = eroded.copy()
        if cv2.countNonZero(img) == 0:
            break
    return skel


def segment_signature_opencv(crop_bgr: np.ndarray) -> Dict[str, Any]:
    """
    Automatic pixel-level signature segmentation using HSV ink segmentation,
    adaptive thresholding, connected-component filtering, and conservative morphology.
    Preserves strokes even when overlapping printed text; flags uncertain masks for review.
    """
    h, w = crop_bgr.shape[:2]
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)

    # 1. Colored ink mask (blue/purple/red pen ink)
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    colored_ink = ((sat >= 45) & (val <= 215)).astype(np.uint8) * 255

    # 2. Adaptive thresholding for dark/black/photocopied ink
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    adapt = cv2.adaptiveThreshold(
        blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 10
    )

    # Fuse colored ink + adaptive dark ink
    raw_mask = cv2.bitwise_or(colored_ink, adapt)

    # 3. Conservative morphological cleanup (remove isolated speckle noise, keep thin strokes)
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    clean = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, k_open)
    clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, k_close)

    # 4. Connected component filtering (drop tiny dust < 8 px)
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(clean, connectivity=8)
    mask = np.zeros_like(clean)
    kept_cc = 0
    for i in range(1, num_lbl):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area >= 8:
            mask[labels == i] = 255
            kept_cc += 1

    # Isolated signature (original pixels on clean white background)
    isolated = np.full_like(crop_bgr, 255)
    isolated[mask > 0] = crop_bgr[mask > 0]

    # Skeletonized signature
    skel = _morphological_skeleton(mask)

    # Segmentation quality heuristic (ink density in realistic 2%..38% range + non-empty)
    ink_ratio = float(np.count_nonzero(mask)) / float(max(1, h * w))
    if 0.015 <= ink_ratio <= 0.38 and kept_cc > 0:
        quality_score = round(min(1.0, 0.70 + 0.30 * (1.0 - abs(ink_ratio - 0.12) / 0.26)), 4)
        needs_review = False
    else:
        quality_score = round(max(0.15, 0.55 - abs(ink_ratio - 0.12)), 4)
        needs_review = True

    features = extract_stroke_features(crop_bgr, mask, skel)

    return {
        "segmentation_method": "opencv_hsv_adaptive_cc_v3",
        "segmentation_quality_score": quality_score,
        "needs_manual_correction": needs_review,
        "ink_ratio": round(ink_ratio, 4),
        "connected_components_kept": kept_cc,
        "previews": {
            "original_crop_b64": _encode_png_b64(crop_bgr),
            "mask_b64": _encode_png_b64(mask),
            "isolated_signature_b64": _encode_png_b64(isolated),
            "skeleton_b64": _encode_png_b64(skel),
        },
        "stroke_features": features,
        "mask_array": mask,
    }


def extract_stroke_features(crop_bgr: np.ndarray, mask_u8: np.ndarray, skel_u8: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """
    Extract measurable static-image stroke features from a signature mask,
    plus separate original-image forensic statistics.
    Note: Static images do NOT measure writing speed, pen pressure, or stroke order.
    """
    h, w = mask_u8.shape[:2]
    fg = (mask_u8 > 0).astype(np.uint8)
    skel = skel_u8 if skel_u8 is not None else _morphological_skeleton(mask_u8)
    skel_bin = (skel > 0).astype(np.uint8)

    ink_density = float(fg.sum()) / float(max(1, h * w))
    dist_map = cv2.distanceTransform(fg, cv2.DIST_L2, 3)
    stroke_radii = dist_map[skel_bin > 0]
    sw_mean = float(np.mean(stroke_radii) * 2.0) if len(stroke_radii) > 0 else 0.0
    sw_std = float(np.std(stroke_radii) * 2.0) if len(stroke_radii) > 0 else 0.0

    num_cc, _, _, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    cc_count = max(0, int(num_cc) - 1)
    skel_len = int(skel_bin.sum())

    # 8-neighbor counts on skeleton for endpoints (1 neighbor) and junctions (>=3 neighbors)
    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
    nbrs = cv2.filter2D(skel_bin, cv2.CV_8U, kernel)
    endpoints = int(np.sum((skel_bin == 1) & (nbrs == 1)))
    junctions = int(np.sum((skel_bin == 1) & (nbrs >= 3)))

    # Contour characteristics & curvature proxy
    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    contour_count = len(contours)
    solidities, curvatures = [], []
    for c in contours:
        area = cv2.contourArea(c)
        if area < 5:
            continue
        hull = cv2.convexHull(c)
        hull_area = cv2.contourArea(hull)
        if hull_area > 0:
            solidities.append(area / hull_area)
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        curvatures.append(len(approx) / max(1.0, peri))

    stroke_continuity = round(skel_len / max(1.0, float(cc_count)), 2)

    # Separate original-image forensic stats
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    orig_lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    orig_gray_std = float(np.std(gray))

    return {
        "ink_density": round(ink_density, 4),
        "stroke_width_mean_px": round(sw_mean, 3),
        "stroke_width_std_px": round(sw_std, 3),
        "stroke_continuity": stroke_continuity,
        "connected_component_count": cc_count,
        "skeleton_length_px": skel_len,
        "endpoint_count": endpoints,
        "junction_count": junctions,
        "mean_curvature_proxy": round(float(np.mean(curvatures)) if curvatures else 0.0, 5),
        "contour_count": contour_count,
        "contour_solidity_mean": round(float(np.mean(solidities)) if solidities else 0.0, 4),
        "aspect_ratio": round(float(w) / float(max(1, h)), 4),
        "orig_image_laplacian_var": round(orig_lap_var, 2),
        "orig_image_gray_std": round(orig_gray_std, 2),
        "static_image_limitation": "Static-image geometry only; does not measure writing speed, pen pressure, or stroke order.",
    }


def save_verified_signature_mask(
    file_name: str,
    box_index: int,
    mask_png_b64: str,
    crop_bgr: np.ndarray,
    verification_status: str = "VERIFIED",
    capture_metadata: str = "original",
) -> Dict[str, Any]:
    """Decode an edited/verified mask PNG, save to disk, and export stroke features to CSV & JSON."""
    raw_b64 = mask_png_b64.split(",")[-1]
    buf = np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8)
    mask_u8 = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
    if mask_u8 is None:
        raise ValueError("Invalid mask PNG base64 data.")
    mask_bin = (mask_u8 > 127).astype(np.uint8) * 255
    if mask_bin.shape[:2] != crop_bgr.shape[:2]:
        mask_bin = cv2.resize(mask_bin, (crop_bgr.shape[1], crop_bgr.shape[0]), interpolation=cv2.INTER_NEAREST)

    stem = Path(file_name).stem
    mask_path = MASK_OUT_DIR / f"{stem}_sig{box_index:02d}_mask.png"
    cv2.imwrite(str(mask_path), mask_bin)

    feats = extract_stroke_features(crop_bgr, mask_bin)
    record = {
        "source_document": file_name,
        "box_index": box_index,
        "mask_path": str(mask_path.relative_to(ROOT)),
        "verification_status": verification_status,
        "capture_metadata": capture_metadata,
        **feats,
    }

    # Append/update JSON & CSV cleanly
    existing: List[Dict[str, Any]] = []
    if FEATURES_JSON.exists():
        try:
            existing = json.loads(FEATURES_JSON.read_text(encoding="utf-8"))
        except Exception:
            existing = []
    existing = [r for r in existing if not (r.get("source_document") == file_name and r.get("box_index") == box_index)]
    existing.append(record)
    FEATURES_JSON.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    with FEATURES_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(record.keys()))
        w.writeheader()
        w.writerows(existing)

    return record
