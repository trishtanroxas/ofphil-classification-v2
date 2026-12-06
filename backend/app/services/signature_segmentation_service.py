"""
OFPHIL Annotator V3.2 — Authoritative Signature Segmentation, Auto-Clean,
Recompute-From-Edited-Mask, Calibrated Quality Indicators, and Bounded LRU Image Cache.
"""
from __future__ import annotations

import base64
import csv
import json
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "backend").is_dir()),
    Path(__file__).resolve().parents[3],
)
MASK_OUT_DIR = ROOT / "data/interim/document_processing/element_masks/signature"
FEATURES_CSV = MASK_OUT_DIR / "signature_stroke_features.csv"
FEATURES_JSON = MASK_OUT_DIR / "signature_stroke_features.json"
MASK_OUT_DIR.mkdir(parents=True, exist_ok=True)

# Bounded LRU cache for decoded full-resolution document images (avoids repeated 3000x4000 JPEG decode)
_IMG_CACHE: "OrderedDict[Tuple[str, float], np.ndarray]" = OrderedDict()
_IMG_CACHE_MAX = 8


def load_image_cached(img_path: Path) -> Optional[np.ndarray]:
    key = (str(img_path), img_path.stat().st_mtime)
    if key in _IMG_CACHE:
        _IMG_CACHE.move_to_end(key)
        return _IMG_CACHE[key]
    img = cv2.imread(str(img_path))
    if img is None:
        return None
    _IMG_CACHE[key] = img
    if len(_IMG_CACHE) > _IMG_CACHE_MAX:
        _IMG_CACHE.popitem(last=False)
    return img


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


def _detect_printed_and_overlap(
    fg_u8: np.ndarray,
    colored_ink_u8: np.ndarray,
    printed_boxes_rel: Optional[List[Tuple[int, int, int, int]]] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Separate foreground into (sig_mask, printed_mask, ambiguous_mask).
    Uses BOTH:
      1) Known overlapping printed-text boxes (e.g., signatory_name / signatory_title) if provided
      2) Connected-component glyph baseline alignment + horizontal printed-band detection
    Never blindly erases colored/thick cursive strokes that cross printed text.
    """
    h, w = fg_u8.shape[:2]
    printed_mask = np.zeros_like(fg_u8)
    sig_mask = np.zeros_like(fg_u8)
    ambiguous_mask = np.zeros_like(fg_u8)

    # Known printed-text spatial prior mask (from existing document annotations)
    known_printed_region = np.zeros_like(fg_u8)
    if printed_boxes_rel:
        for (px1, py1, px2, py2) in printed_boxes_rel:
            x1, y1 = max(0, px1), max(0, py1)
            x2, y2 = min(w, px2), min(h, py2)
            if x2 > x1 and y2 > y1:
                known_printed_region[y1:y2, x1:x2] = 255

    # Horizontal projection band check: dense uniform-height text band in bottom 40%
    row_density = (fg_u8 > 0).mean(axis=1)
    bottom_band = np.zeros_like(fg_u8)
    y_start = int(0.58 * h)
    for y in range(y_start, h):
        if row_density[y] >= 0.14:
            bottom_band[y, :] = 255
    # Dilate slightly vertically to capture full printed glyph height
    if np.count_nonzero(bottom_band) > 0:
        bottom_band = cv2.dilate(bottom_band, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 5)))

    printed_prior = cv2.bitwise_or(known_printed_region, bottom_band)

    # Pixel-level overlap-aware subtraction inside known printed_boxes / dense bottom printed band:
    # Achromatic pixels inside known_printed_region are printed text, UNLESS they are colored pen ink.
    achromatic_fg = cv2.bitwise_and(fg_u8, cv2.bitwise_not(colored_ink_u8))
    if np.count_nonzero(known_printed_region) > 0:
        printed_in_known = cv2.bitwise_and(achromatic_fg, known_printed_region)
        printed_mask = cv2.bitwise_or(printed_mask, printed_in_known)

    # Also detect aligned printed-text glyph components outside known_printed_region
    remaining_fg = cv2.bitwise_and(fg_u8, cv2.bitwise_not(printed_mask))
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(remaining_fg, connectivity=8)
    printed_candidates = []
    for i in range(1, num_lbl):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < 8:
            continue
        cw = int(stats[i, cv2.CC_STAT_WIDTH])
        ch = int(stats[i, cv2.CC_STAT_HEIGHT])
        cy = float(stats[i, cv2.CC_STAT_TOP]) + ch / 2.0
        comp = (labels == i)
        colored_frac = float(np.count_nonzero(colored_ink_u8[comp])) / float(max(1, area))
        prior_frac = float(np.count_nonzero(printed_prior[comp])) / float(max(1, area))

        if colored_frac < 0.20 and prior_frac >= 0.55 and ch <= int(0.45 * h):
            printed_mask[comp] = 255
        elif colored_frac < 0.15 and 8 <= ch <= max(36, int(0.38 * h)) and cw <= max(44, int(0.28 * w)):
            printed_candidates.append((i, cy, ch))

    used_printed = set()
    for (i, cy_i, ch_i) in printed_candidates:
        aligned = [
            j for (j, cy_j, ch_j) in printed_candidates
            if abs(cy_j - cy_i) <= max(6.0, 0.35 * ch_i) and abs(ch_j - ch_i) <= max(6.0, 0.40 * ch_i)
        ]
        if len(aligned) >= 4:
            used_printed.update(aligned)

    for (i, _, _) in printed_candidates:
        if i in used_printed:
            printed_mask[labels == i] = 255

    # Final cleaned signature mask = fg_u8 AND NOT printed_mask (preserves all colored/non-printed strokes!)
    sig_mask = cv2.bitwise_and(fg_u8, cv2.bitwise_not(printed_mask))

    # Ambiguous overlap: signature pixels within 3px of printed_mask OR inside known_printed_region
    if np.count_nonzero(sig_mask) > 0:
        if np.count_nonzero(printed_mask) > 0:
            dil_p = cv2.dilate(printed_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            ambiguous_mask[cv2.bitwise_and(sig_mask, dil_p) > 0] = 255
        if np.count_nonzero(known_printed_region) > 0:
            ambiguous_mask[cv2.bitwise_and(sig_mask, known_printed_region) > 0] = 255

    return sig_mask, printed_mask, ambiguous_mask


def build_mask_report(
    crop_bgr: np.ndarray,
    final_mask: np.ndarray,
    printed_mask: np.ndarray,
    ambiguous_mask: np.ndarray,
    method: str,
    is_manually_edited: bool = False,
) -> Dict[str, Any]:
    """Single authoritative report builder for both Auto-Segment/Clean and Manual Edited Masks."""
    h, w = crop_bgr.shape[:2]
    final_bin = (final_mask > 127).astype(np.uint8) * 255
    sig_px = int(np.count_nonzero(final_bin))
    printed_px = int(np.count_nonzero(printed_mask))
    # Remaining printed contamination = printed pixels STILL present inside final_bin!
    remaining_printed_px = int(np.count_nonzero(cv2.bitwise_and(final_bin, printed_mask)))
    ambig_px = int(np.count_nonzero(cv2.bitwise_and(final_bin, ambiguous_mask)))

    remaining_printed_ratio = remaining_printed_px / float(max(1, sig_px))
    removed_printed_ratio = printed_px / float(max(1, sig_px + printed_px))
    ambig_ratio = ambig_px / float(max(1, sig_px))
    ink_ratio = float(sig_px) / float(max(1, h * w))

    # Calibrated heuristic status (never falsely RELIABLE when printed text remains!)
    bg_issue = (ink_ratio < 0.008 or ink_ratio > 0.35)
    if sig_px < 20 or bg_issue or remaining_printed_ratio > 0.18 or ambig_ratio > 0.25:
        quality_status = "INCONCLUSIVE"
        needs_review = True
    elif remaining_printed_ratio > 0.05 or ambig_ratio > 0.08 or (not is_manually_edited and removed_printed_ratio > 0.15):
        quality_status = "NEEDS_REVIEW"
        needs_review = True
    else:
        quality_status = "UNVERIFIED_CLEAN" if not is_manually_edited else "MANUALLY_EDITED"
        needs_review = not is_manually_edited

    heuristic_score = round(
        max(0.05, min(0.95, 0.90 - (0.35 if bg_issue else 0.0) - min(0.55, remaining_printed_ratio * 1.2) - min(0.30, ambig_ratio * 0.8))),
        4,
    )

    overlay = crop_bgr.copy()
    overlay[final_bin > 0] = (0.4 * overlay[final_bin > 0] + 0.6 * np.array([40, 210, 60])).astype(np.uint8)
    removed_only = cv2.bitwise_and(printed_mask, cv2.bitwise_not(final_bin))
    overlay[removed_only > 0] = (0.4 * overlay[removed_only > 0] + 0.6 * np.array([40, 50, 230])).astype(np.uint8)
    overlay[cv2.bitwise_and(final_bin, ambiguous_mask) > 0] = (
        0.3 * overlay[cv2.bitwise_and(final_bin, ambiguous_mask) > 0] + 0.7 * np.array([0, 220, 255])
    ).astype(np.uint8)

    isolated = np.full_like(crop_bgr, 255)
    isolated[final_bin > 0] = crop_bgr[final_bin > 0]
    skel = _morphological_skeleton(final_bin)
    num_cc, _, _, _ = cv2.connectedComponentsWithStats(final_bin, connectivity=8)

    features = extract_stroke_features(crop_bgr, final_bin, skel) if quality_status != "INCONCLUSIVE" else {}

    return {
        "segmentation_method": method,
        "quality_status": quality_status,
        "segmentation_quality_score": heuristic_score,
        "heuristic_quality_note": "Heuristic indicator only; distinct from empirically measured Dice/IoU accuracy.",
        "needs_manual_correction": needs_review,
        "printed_text_contamination_ratio": round(remaining_printed_ratio, 4),
        "printed_text_removed_ratio": round(removed_printed_ratio, 4),
        "ambiguous_overlap_ratio": round(ambig_ratio, 4),
        "ink_ratio": round(ink_ratio, 4),
        "connected_components_kept": max(0, int(num_cc) - 1),
        "previews": {
            "original_crop_b64": _encode_png_b64(crop_bgr),
            "mask_b64": _encode_png_b64(final_bin),
            "overlay_b64": _encode_png_b64(overlay),
            "isolated_signature_b64": _encode_png_b64(isolated),
            "skeleton_b64": _encode_png_b64(skel),
        },
        "stroke_features": features,
        "mask_array": final_bin,
    }


def segment_signature_opencv(
    crop_bgr: np.ndarray,
    auto_clean: bool = True,
    printed_boxes_rel: Optional[List[Tuple[int, int, int, int]]] = None,
) -> Dict[str, Any]:
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    colored_ink = ((hsv[:, :, 1] >= 42) & (hsv[:, :, 2] <= 220)).astype(np.uint8) * 255
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    adapt = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 10)
    raw_fg = cv2.bitwise_or(colored_ink, adapt)

    k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    # Adaptive background noise reduction: gate adaptive threshold by local background margin
    # so faint paper texture never becomes white noise while thin/faint strokes are preserved
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    bg_med = float(np.median(gray))
    smooth = cv2.bilateralFilter(gray, d=5, sigmaColor=25, sigmaSpace=25)
    adapt = cv2.adaptiveThreshold(smooth, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 11)
    margin_gate = (gray < max(60.0, bg_med - 16.0)).astype(np.uint8) * 255
    adapt_clean = cv2.bitwise_and(adapt, margin_gate)
    raw_fg = cv2.bitwise_or(colored_ink, adapt_clean)

    # Remove isolated background speckles (< 12px) while preserving thin signature strokes
    num_sp, sp_lbl, sp_stats, _ = cv2.connectedComponentsWithStats(raw_fg, connectivity=8)
    denoised_fg = np.zeros_like(raw_fg)
    for sp_i in range(1, num_sp):
        if int(sp_stats[sp_i, cv2.CC_STAT_AREA]) >= 12:
            denoised_fg[sp_lbl == sp_i] = 255
    raw_fg = denoised_fg

    sig_mask, printed_mask, ambiguous_mask = _detect_printed_and_overlap(raw_fg, colored_ink, printed_boxes_rel)
    final_mask = sig_mask if auto_clean else raw_fg
    method = "opencv_autoclean_printed_sep_v3.3" if auto_clean else "opencv_denoised_segment_v3.3"
    return build_mask_report(crop_bgr, final_mask, printed_mask, ambiguous_mask, method=method, is_manually_edited=False)


def recompute_from_edited_mask(
    crop_bgr: np.ndarray,
    mask_png_b64: str,
    printed_boxes_rel: Optional[List[Tuple[int, int, int, int]]] = None,
) -> Dict[str, Any]:
    """Recompute ALL previews (binary, overlay, isolated, skeleton), features, and quality from an edited mask."""
    raw_b64 = mask_png_b64.split(",")[-1]
    buf = np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8)
    mask_u8 = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
    if mask_u8 is None:
        raise ValueError("Invalid mask PNG base64.")
    if mask_u8.shape[:2] != crop_bgr.shape[:2]:
        mh, mw = mask_u8.shape[:2]
        ch, cw = crop_bgr.shape[:2]
        if abs(mh - ch) > 4 or abs(mw - cw) > 4:
            # Stale mask from outdated box geometry: NEVER stretch/displace it onto the new crop.
            # Regenerate an aligned mask from the canonical current crop instead.
            regen = segment_signature_opencv(crop_bgr, auto_clean=True, printed_boxes_rel=printed_boxes_rel)
            regen["stale_mask_geometry"] = True
            regen["saved_mask_dimensions"] = [int(mh), int(mw)]
            regen["crop_dimensions"] = [int(ch), int(cw)]
            regen["quality_status"] = "NEEDS_REVIEW"
            regen["quality_warnings"] = list(regen.get("quality_warnings") or []) + [
                f"Saved mask ({mw}x{mh}) did not match current box geometry ({cw}x{ch}); regenerated aligned mask from current crop."
            ]
            return regen
        mask_u8 = cv2.resize(mask_u8, (cw, ch), interpolation=cv2.INTER_NEAREST)
    edited_bin = (mask_u8 > 127).astype(np.uint8) * 255

    # Re-run printed/overlap detector on original crop to measure remaining contamination in edited_bin
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    colored_ink = ((hsv[:, :, 1] >= 42) & (hsv[:, :, 2] <= 220)).astype(np.uint8) * 255
    adapt = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 10)
    raw_fg = cv2.bitwise_or(colored_ink, adapt)
    _, printed_mask, ambiguous_mask = _detect_printed_and_overlap(raw_fg, colored_ink, printed_boxes_rel)

    return build_mask_report(crop_bgr, edited_bin, printed_mask, ambiguous_mask, method="manual_circular_brush_edit", is_manually_edited=True)


def extract_stroke_features(crop_bgr: np.ndarray, mask_u8: np.ndarray, skel_u8: Optional[np.ndarray] = None) -> Dict[str, Any]:
    h, w = mask_u8.shape[:2]
    fg = (mask_u8 > 0).astype(np.uint8)
    skel = skel_u8 if skel_u8 is not None else _morphological_skeleton(mask_u8)
    skel_bin = (skel > 0).astype(np.uint8)

    ink_density = float(fg.sum()) / float(max(1, h * w))
    dist_map = cv2.distanceTransform(fg, cv2.DIST_L2, 3)
    radii = dist_map[skel_bin > 0]
    sw_mean = float(np.mean(radii) * 2.0) if len(radii) > 0 else 0.0
    sw_std = float(np.std(radii) * 2.0) if len(radii) > 0 else 0.0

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
        ha = cv2.contourArea(cv2.convexHull(c))
        if ha > 0:
            solidities.append(area / ha)
        peri = cv2.arcLength(c, True)
        curvatures.append(len(cv2.approxPolyDP(c, 0.02 * peri, True)) / max(1.0, peri))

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

    all_keys = list(dict.fromkeys(k for r in existing for k in r.keys()))
    with FEATURES_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=all_keys, restval="")
        w.writeheader()
        w.writerows(existing)

    return record
