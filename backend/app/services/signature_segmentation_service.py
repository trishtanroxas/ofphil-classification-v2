"""
OFPHIL Annotator V3 — Upgraded Local OpenCV Signature Segmentation,
Printed-Text Contamination Separation, Recalibrated Quality Scoring,
Auto-Clean, Skeletonization, and Measurable Static-Image Stroke Features.
- 100% local processing (no external cloud APIs).
- Separates handwritten signature pixels, printed-text pixels, and ambiguous overlap pixels.
- Does NOT blindly erase printed-text bounding boxes or fabricate missing strokes.
- Recalibrated quality score returns RELIABLE, NEEDS_REVIEW, or INCONCLUSIVE.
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


def _detect_printed_text_components(fg_u8: np.ndarray, colored_ink_u8: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Separate foreground into:
      - sig_mask: confident handwritten signature pixels
      - printed_mask: confident printed-text pixels (uniform small glyph height, low saturation, aligned band)
      - ambiguous_mask: pixels near printed-text regions where cursive strokes overlap
    Does NOT blindly erase entire printed-text boxes.
    """
    h, w = fg_u8.shape[:2]
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(fg_u8, connectivity=8)

    printed_mask = np.zeros_like(fg_u8)
    sig_mask = np.zeros_like(fg_u8)
    ambiguous_mask = np.zeros_like(fg_u8)

    # Identify candidate printed glyphs: compact height (8..max(36, 0.35*h)), compact width, non-colored ink
    printed_candidates = []
    for i in range(1, num_lbl):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < 8:
            continue
        cw = int(stats[i, cv2.CC_STAT_WIDTH])
        ch = int(stats[i, cv2.CC_STAT_HEIGHT])
        cy = float(stats[i, cv2.CC_STAT_TOP]) + ch / 2.0
        comp_mask = (labels == i)
        colored_frac = float(np.count_nonzero(colored_ink_u8[comp_mask])) / float(max(1, area))

        # Printed characters are typically achromatic (colored_frac < 0.15), compact, and not huge sweeping curves
        if colored_frac < 0.15 and 8 <= ch <= max(36, int(0.38 * h)) and cw <= max(40, int(0.25 * w)) and area < 0.04 * h * w:
            printed_candidates.append((i, cy, ch))
        else:
            sig_mask[comp_mask] = 255

    # Group printed candidates that share a consistent horizontal baseline (at least 4 aligned glyphs = printed line)
    used_as_printed = set()
    for idx_a, (i, cy_i, ch_i) in enumerate(printed_candidates):
        aligned = [j for (j, cy_j, ch_j) in printed_candidates if abs(cy_j - cy_i) <= max(6.0, 0.35 * ch_i) and abs(ch_j - ch_i) <= max(6.0, 0.4 * ch_i)]
        if len(aligned) >= 4:
            for j in aligned:
                used_as_printed.add(j)

    for i, _, _ in printed_candidates:
        comp_mask = (labels == i)
        if i in used_as_printed:
            printed_mask[comp_mask] = 255
        else:
            sig_mask[comp_mask] = 255

    # Detect ambiguous overlap: signature pixels within 3px of printed_mask
    if np.count_nonzero(printed_mask) > 0 and np.count_nonzero(sig_mask) > 0:
        dil_printed = cv2.dilate(printed_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        overlap = cv2.bitwise_and(sig_mask, dil_printed)
        ambiguous_mask[overlap > 0] = 255

    return sig_mask, printed_mask, ambiguous_mask


def segment_signature_opencv(crop_bgr: np.ndarray, auto_clean: bool = True) -> Dict[str, Any]:
    """
    Upgraded signature segmentation with printed-text contamination separation,
    ambiguous overlap detection, and recalibrated quality scoring (RELIABLE / NEEDS_REVIEW / INCONCLUSIVE).
    """
    h, w = crop_bgr.shape[:2]
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)

    sat, val = hsv[:, :, 1], hsv[:, :, 2]
    colored_ink = ((sat >= 42) & (val <= 220)).astype(np.uint8) * 255

    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    adapt = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 10)
    raw_fg = cv2.bitwise_or(colored_ink, adapt)

    k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    raw_fg = cv2.morphologyEx(raw_fg, cv2.MORPH_OPEN, k2)
    raw_fg = cv2.morphologyEx(raw_fg, cv2.MORPH_CLOSE, k2)

    sig_mask, printed_mask, ambiguous_mask = _detect_printed_text_components(raw_fg, colored_ink)
    final_mask = sig_mask if auto_clean else raw_fg

    total_fg = max(1, int(np.count_nonzero(raw_fg)))
    sig_px = int(np.count_nonzero(sig_mask))
    printed_px = int(np.count_nonzero(printed_mask))
    ambig_px = int(np.count_nonzero(ambiguous_mask))

    printed_contam_ratio = printed_px / float(total_fg)
    ambig_ratio = ambig_px / float(max(1, sig_px))
    ink_ratio = float(np.count_nonzero(final_mask)) / float(max(1, h * w))

    # Recalibrated heuristic quality score (penalizes printed text contamination & ambiguous overlap!)
    bg_penalty = 0.35 if (ink_ratio < 0.01 or ink_ratio > 0.35) else 0.0
    contam_penalty = 0.0 if auto_clean else min(0.55, printed_contam_ratio * 0.9)
    overlap_penalty = min(0.35, ambig_ratio * 0.8)
    heuristic_score = round(max(0.05, min(0.95, 0.92 - bg_penalty - contam_penalty - overlap_penalty)), 4)

    if sig_px < 20 or (not auto_clean and printed_contam_ratio > 0.25) or ambig_ratio > 0.25 or bg_penalty > 0:
        quality_status = "INCONCLUSIVE"
        needs_review = True
    elif printed_contam_ratio > 0.15 or ambig_ratio > 0.10 or heuristic_score < 0.75:
        quality_status = "NEEDS_REVIEW"
        needs_review = True
    else:
        quality_status = "RELIABLE"
        needs_review = False

    # Build color overlay: Green = signature, Red = removed printed text, Yellow = ambiguous overlap
    overlay = crop_bgr.copy()
    overlay[final_mask > 0] = (0.4 * overlay[final_mask > 0] + 0.6 * np.array([40, 210, 60])).astype(np.uint8)
    overlay[printed_mask > 0] = (0.4 * overlay[printed_mask > 0] + 0.6 * np.array([40, 50, 230])).astype(np.uint8)
    overlay[ambiguous_mask > 0] = (0.3 * overlay[ambiguous_mask > 0] + 0.7 * np.array([0, 220, 255])).astype(np.uint8)

    isolated = np.full_like(crop_bgr, 255)
    isolated[final_mask > 0] = crop_bgr[final_mask > 0]
    skel = _morphological_skeleton(final_mask)

    num_cc, _, _, _ = cv2.connectedComponentsWithStats(final_mask, connectivity=8)
    features = extract_stroke_features(crop_bgr, final_mask, skel) if quality_status != "INCONCLUSIVE" else {}

    return {
        "segmentation_method": "opencv_hsv_adaptive_printed_separation_v3.1",
        "quality_status": quality_status,
        "segmentation_quality_score": heuristic_score,
        "heuristic_quality_note": "Heuristic indicator only; distinct from measured Dice/IoU accuracy against manual ground truth.",
        "needs_manual_correction": needs_review,
        "printed_text_contamination_ratio": round(printed_contam_ratio, 4),
        "ambiguous_overlap_ratio": round(ambig_ratio, 4),
        "ink_ratio": round(ink_ratio, 4),
        "connected_components_kept": max(0, int(num_cc) - 1),
        "previews": {
            "original_crop_b64": _encode_png_b64(crop_bgr),
            "mask_b64": _encode_png_b64(final_mask),
            "overlay_b64": _encode_png_b64(overlay),
            "isolated_signature_b64": _encode_png_b64(isolated),
            "skeleton_b64": _encode_png_b64(skel),
        },
        "stroke_features": features,
        "mask_array": final_mask,
    }


def extract_stroke_features(crop_bgr: np.ndarray, mask_u8: np.ndarray, skel_u8: Optional[np.ndarray] = None) -> Dict[str, Any]:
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

    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
    nbrs = cv2.filter2D(skel_bin, cv2.CV_8U, kernel)
    endpoints = int(np.sum((skel_bin == 1) & (nbrs == 1)))
    junctions = int(np.sum((skel_bin == 1) & (nbrs >= 3)))

    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    solidities, curvatures = [], []
    for c in contours:
        area = cv2.contourArea(c)
        if area < 5:
            continue
        hull = cv2.convexHull(c)
        ha = cv2.contourArea(hull)
        if ha > 0:
            solidities.append(area / ha)
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        curvatures.append(len(approx) / max(1.0, peri))

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    return {
        "ink_density": round(ink_density, 4),
        "stroke_width_mean_px": round(sw_mean, 3),
        "stroke_width_std_px": round(sw_std, 3),
        "stroke_continuity": round(skel_len / max(1.0, float(cc_count)), 2),
        "connected_component_count": cc_count,
        "skeleton_length_px": skel_len,
        "endpoint_count": endpoints,
        "junction_count": junctions,
        "mean_curvature_proxy": round(float(np.mean(curvatures)) if curvatures else 0.0, 5),
        "contour_count": len(contours),
        "contour_solidity_mean": round(float(np.mean(solidities)) if solidities else 0.0, 4),
        "aspect_ratio": round(float(w) / float(max(1, h)), 4),
        "orig_image_laplacian_var": round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2),
        "orig_image_gray_std": round(float(np.std(gray)), 2),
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
