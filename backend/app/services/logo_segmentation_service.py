"""
OFPHIL Annotator V3 — Dedicated Logo Segmentation & Feature Extraction Service
- 100% local OpenCV + NumPy processing (zero external APIs).
- Supports multicolored, monochrome, grayscale, photocopied, faded, tilted, and partially visible logos.
- Preserves original logo colors in isolated preview; skeletonization is NOT required.
- Computes supplementary forensic features directly from the original crop.
- Separate storage & CSV/JSON export in data/interim/document_processing/element_masks/logo/.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import math
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.services import dry_seal_segmentation_service as dry_svc
from app.services import signature_segmentation_service as sig_svc

ROOT = sig_svc.ROOT
LOGO_DIR = ROOT / "data/interim/document_processing/element_masks/logo"
LOGO_DIR.mkdir(parents=True, exist_ok=True)

_SEG_CACHE: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
_SEG_CACHE_MAX = 64


def _encode_png(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        return ""
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _estimate_paper_bg_lab(crop_bgr: np.ndarray) -> np.ndarray:
    """Estimate paper background LAB color from the outer 4px border ring."""
    lab = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    b = max(1, min(4, h // 8, w // 8))
    border = np.concatenate([
        lab[:b, :, :].reshape(-1, 3),
        lab[-b:, :, :].reshape(-1, 3),
        lab[:, :b, :].reshape(-1, 3),
        lab[:, -b:, :].reshape(-1, 3),
    ], axis=0)
    return np.median(border, axis=0)


def _compute_hog_stats(gray: np.ndarray) -> Tuple[float, float, float]:
    """Compute HOG descriptor mean, std, and L2 energy on a 64x64 normalized crop."""
    resized = cv2.resize(gray, (64, 64), interpolation=cv2.INTER_AREA)
    if hasattr(cv2, "HOGDescriptor"):
        hog = cv2.HOGDescriptor(
            _winSize=(64, 64),
            _blockSize=(16, 16),
            _blockStride=(8, 8),
            _cellSize=(8, 8),
            _nbins=9,
        )
        vec = hog.compute(resized)
        if vec is None or vec.size == 0:
            return 0.0, 0.0, 0.0
        v = vec.ravel().astype(np.float64)
        return round(float(np.mean(v)), 5), round(float(np.std(v)), 5), round(float(np.linalg.norm(v)), 4)

    # Fallback HOG (64x64, 8x8 cells, 16x16 blocks, 8px stride, 9 unsigned bins)
    img_f = resized.astype(np.float32)
    gx = cv2.Sobel(img_f, cv2.CV_32F, 1, 0, ksize=1)
    gy = cv2.Sobel(img_f, cv2.CV_32F, 0, 1, ksize=1)
    mag = np.hypot(gx, gy)
    ang = (np.rad2deg(np.arctan2(gy, gx)) % 180.0)
    bin_idx = np.clip((ang / 20.0).astype(np.int32), 0, 8)
    cells = np.zeros((8, 8, 9), dtype=np.float64)
    for cy in range(8):
        for cx in range(8):
            m_cell = mag[cy * 8:(cy + 1) * 8, cx * 8:(cx + 1) * 8]
            b_cell = bin_idx[cy * 8:(cy + 1) * 8, cx * 8:(cx + 1) * 8]
            cells[cy, cx] = np.bincount(b_cell.ravel(), weights=m_cell.ravel(), minlength=9)
    blocks: List[np.ndarray] = []
    eps = 1e-6
    for by in range(7):
        for bx in range(7):
            blk = cells[by:by + 2, bx:bx + 2].ravel()
            norm = math.sqrt(float(np.sum(blk * blk)) + eps * eps)
            blk = np.minimum(blk / norm, 0.2)
            norm2 = math.sqrt(float(np.sum(blk * blk)) + eps * eps)
            blocks.append(blk / norm2)
    v = np.concatenate(blocks)
    return round(float(np.mean(v)), 5), round(float(np.std(v)), 5), round(float(np.linalg.norm(v)), 4)


def _compute_forensic_features(crop_bgr: np.ndarray, mask_u8: np.ndarray) -> Dict[str, float]:
    """
    Calculate supplementary forensic features from the ORIGINAL crop:
    - Local noise consistency (high-pass residual inside vs outside logo)
    - Original-image texture consistency (Laplacian variance inside vs outside)
    - Compression-related indicators (8x8 JPEG blockiness ratio)
    - Surrounding-region consistency (LAB border vs inner background delta)
    """
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    h, w = gray.shape[:2]
    fg = mask_u8 > 127
    bg = ~fg

    # High-pass noise residual
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    resid = gray - blur
    fg_noise = float(np.std(resid[fg])) if np.any(fg) else float(np.std(resid))
    bg_noise = float(np.std(resid[bg])) if np.any(bg) else fg_noise
    noise_consistency = min(10.0, fg_noise / max(0.25, bg_noise))

    # Original-image texture consistency
    lap = cv2.Laplacian(gray, cv2.CV_32F)
    fg_tex = float(np.var(lap[fg])) if np.any(fg) else float(np.var(lap))
    bg_tex = float(np.var(lap[bg])) if np.any(bg) else fg_tex
    tex_consistency = min(20.0, fg_tex / max(1.0, bg_tex))

    # 8x8 JPEG blockiness indicator
    if h >= 16 and w >= 16:
        dx = np.abs(np.diff(gray, axis=1))
        dy = np.abs(np.diff(gray, axis=0))
        b_cols = [c for c in range(7, w - 1, 8)]
        nb_cols = [c for c in range(w - 1) if (c + 1) % 8 != 0]
        b_rows = [r for r in range(7, h - 1, 8)]
        nb_rows = [r for r in range(h - 1) if (r + 1) % 8 != 0]
        b_mean = 0.5 * (float(np.mean(dx[:, b_cols])) + float(np.mean(dy[b_rows, :])))
        nb_mean = 0.5 * (float(np.mean(dx[:, nb_cols])) + float(np.mean(dy[nb_rows, :])))
        jpeg_blockiness = b_mean / max(0.25, nb_mean)
    else:
        jpeg_blockiness = 1.0

    # Surrounding-region LAB consistency
    lab = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg_med = _estimate_paper_bg_lab(crop_bgr)
    if np.any(bg):
        bg_delta = float(np.mean(np.linalg.norm(lab[bg] - bg_med, axis=1)))
    else:
        bg_delta = 0.0

    return {
        "forensic_fg_noise_std": round(fg_noise, 4),
        "forensic_bg_noise_std": round(bg_noise, 4),
        "forensic_local_noise_consistency": round(noise_consistency, 4),
        "forensic_original_texture_consistency": round(tex_consistency, 4),
        "forensic_jpeg_blockiness_ratio": round(jpeg_blockiness, 4),
        "forensic_surrounding_lab_delta": round(bg_delta, 4),
    }


def extract_logo_features(
    crop_bgr: np.ndarray,
    mask_u8: np.ndarray,
    capture_condition: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Extract Shape, Color, Texture/Structural, and Supplementary Forensic features."""
    h, w = mask_u8.shape[:2]
    total_px = float(max(1, h * w))
    diag = float(math.hypot(w, h))
    fg = (mask_u8 > 127).astype(np.uint8)
    fg_bool = fg > 0
    fg_px = int(fg.sum())
    coverage = float(fg_px) / total_px

    # --- 1. Shape Features (scale-normalized + raw) ---
    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    total_area = float(sum(cv2.contourArea(c) for c in contours))
    total_peri = float(sum(cv2.arcLength(c, True) for c in contours))
    largest = max(contours, key=cv2.contourArea) if contours else None

    if largest is not None and cv2.arcLength(largest, True) > 0:
        la = float(cv2.contourArea(largest))
        lp = float(cv2.arcLength(largest, True))
        circularity = min(1.0, (4.0 * math.pi * la) / (lp * lp))
        hull = cv2.convexHull(largest)
        hull_area = float(cv2.contourArea(hull))
        hull_peri = float(cv2.arcLength(hull, True))
        solidity = la / max(1.0, hull_area)
        convexity = hull_peri / max(1.0, lp)
        _, _, bw, bh = cv2.boundingRect(largest)
        extent = la / max(1.0, float(bw * bh))
    else:
        circularity = solidity = convexity = extent = 0.0

    # Hu Moments (log-scaled)
    m = cv2.moments(fg)
    hu = cv2.HuMoments(m).flatten()
    hu_log = [
        round(float(-math.copysign(1.0, val) * math.log10(abs(val))) if abs(val) > 1e-12 else 0.0, 4)
        for val in hu
    ]

    num_cc, _, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    cc_count = max(0, int(num_cc) - 1)
    if cc_count > 0:
        cc_areas = stats[1:, cv2.CC_STAT_AREA].astype(np.float64)
        cc_largest_ratio = float(np.max(cc_areas)) / float(max(1, fg_px))
        cc_mean_area_norm = float(np.mean(cc_areas)) / total_px
    else:
        cc_largest_ratio = 0.0
        cc_mean_area_norm = 0.0

    # --- 2. Color Features (RGB, HSV, LAB) ---
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2LAB)
    fg_bgr = crop_bgr[fg_bool] if np.any(fg_bool) else crop_bgr.reshape(-1, 3)
    fg_hsv = hsv[fg_bool] if np.any(fg_bool) else hsv.reshape(-1, 3)
    fg_lab = lab[fg_bool] if np.any(fg_bool) else lab.reshape(-1, 3)

    sat_vals = fg_hsv[:, 1].astype(np.float32)
    sat_mean = float(np.mean(sat_vals))
    sat_std = float(np.std(sat_vals))
    sat_p90 = float(np.percentile(sat_vals, 90))
    color_cov_ratio = float(np.mean(sat_vals >= 35.0))
    color_variability = float(np.mean(np.std(fg_lab.astype(np.float32), axis=0)))
    is_grayscale_logo = color_cov_ratio < 0.05 and sat_p90 < 32.0

    # Dominant color distribution via fast 4-bin quantization per channel
    q_rgb = (fg_bgr // 64).astype(np.int32)
    codes = q_rgb[:, 0] * 16 + q_rgb[:, 1] * 4 + q_rgb[:, 2]
    counts = np.bincount(codes, minlength=64)
    top3 = np.sort(counts)[::-1][:3].astype(np.float64) / float(max(1, codes.size))

    # --- 3. Texture & Structural Features ---
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = float(np.count_nonzero(edges)) / total_px
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    gmag = cv2.magnitude(gx, gy)
    gm_fg = gmag[fg_bool] if np.any(fg_bool) else gmag.ravel()
    edge_sharpness = float(np.percentile(gm_fg, 90)) if gm_fg.size else 0.0

    lbp_u, lbp_e = dry_svc._compute_lbp_features(gray, mask_u8)
    gabor_m, gabor_s = dry_svc._compute_gabor_features(gray, mask_u8)
    hog_m, hog_s, hog_e = _compute_hog_stats(gray)

    # --- 4. Supplementary Forensic Features (from ORIGINAL crop) ---
    forensic = _compute_forensic_features(crop_bgr, mask_u8)

    feats: Dict[str, Any] = {
        # Shape
        "contour_area_px": round(total_area, 1),
        "contour_area_norm": round(total_area / total_px, 4),
        "contour_perimeter_px": round(total_peri, 1),
        "contour_perimeter_norm": round(total_peri / max(1.0, diag), 4),
        "aspect_ratio": round(float(w) / float(max(1, h)), 4),
        "circularity": round(circularity, 4),
        "solidity": round(solidity, 4),
        "convexity": round(convexity, 4),
        "extent": round(extent, 4),
        "hu_m1": hu_log[0],
        "hu_m2": hu_log[1],
        "hu_m3": hu_log[2],
        "hu_m4": hu_log[3],
        "hu_m5": hu_log[4],
        "hu_m6": hu_log[5],
        "hu_m7": hu_log[6],
        "connected_components": cc_count,
        "cc_largest_ratio": round(cc_largest_ratio, 4),
        "cc_mean_area_norm": round(cc_mean_area_norm, 5),
        # Color
        "rgb_mean_r": round(float(np.mean(fg_bgr[:, 2])), 2),
        "rgb_mean_g": round(float(np.mean(fg_bgr[:, 1])), 2),
        "rgb_mean_b": round(float(np.mean(fg_bgr[:, 0])), 2),
        "hsv_mean_h": round(float(np.mean(fg_hsv[:, 0])), 2),
        "hsv_mean_s": round(sat_mean, 2),
        "hsv_std_s": round(sat_std, 2),
        "hsv_p90_s": round(sat_p90, 2),
        "hsv_mean_v": round(float(np.mean(fg_hsv[:, 2])), 2),
        "lab_mean_l": round(float(np.mean(fg_lab[:, 0])), 2),
        "lab_mean_a": round(float(np.mean(fg_lab[:, 1])), 2),
        "lab_mean_b": round(float(np.mean(fg_lab[:, 2])), 2),
        "dominant_color_top1_ratio": round(float(top3[0]), 4),
        "dominant_color_top2_ratio": round(float(top3[1]), 4),
        "dominant_color_top3_ratio": round(float(top3[2]), 4),
        "color_coverage_ratio": round(color_cov_ratio, 4),
        "color_variability": round(color_variability, 3),
        "logo_color_mode": "GRAYSCALE" if is_grayscale_logo else "COLORED",
        # Texture & Structural
        "lbp_uniformity": lbp_u,
        "lbp_entropy": lbp_e,
        "hog_mean": hog_m,
        "hog_std": hog_s,
        "hog_energy": hog_e,
        "gabor_mean_energy": gabor_m,
        "gabor_orientation_std": gabor_s,
        "edge_density": round(edge_density, 4),
        "edge_sharpness": round(edge_sharpness, 3),
        "gradient_magnitude_mean": round(float(np.mean(gm_fg)) if gm_fg.size else 0.0, 3),
        "gradient_magnitude_std": round(float(np.std(gm_fg)) if gm_fg.size else 0.0, 3),
        "contour_count": len(contours),
        "logo_coverage": round(coverage, 4),
        # Forensic
        **forensic,
        "capture_condition": json.dumps(capture_condition or {}),
    }
    return feats


def segment_logo_opencv(
    crop_bgr: np.ndarray,
    auto_clean: bool = True,
    printed_boxes_rel: Optional[List[Tuple[int, int, int, int]]] = None,
    capture_condition: Optional[Dict[str, Any]] = None,
    use_grabcut: bool = True,
) -> Dict[str, Any]:
    """
    Automatic logo isolation using HSV/LAB color-space analysis, adaptive thresholding
    for monochrome/faded logos, optional fast GrabCut refinement, connected components,
    and conservative morphological cleanup.
    """
    h, w = crop_bgr.shape[:2]
    cache_key = hashlib.sha1(
        crop_bgr.tobytes()[:4096]
        + f"|{h}x{w}|{auto_clean}|{use_grabcut}|{printed_boxes_rel or []}".encode()
    ).hexdigest()
    if cache_key in _SEG_CACHE:
        _SEG_CACHE.move_to_end(cache_key)
        return _SEG_CACHE[cache_key]

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)

    bg_lab = _estimate_paper_bg_lab(crop_bgr)
    lab_dist = np.linalg.norm(lab - bg_lab.reshape(1, 1, 3), axis=2)

    # Color-based mask (HSV saturation + LAB distance from paper)
    color_mask = (((hsv[:, :, 1] >= 34) & (hsv[:, :, 2] <= 238)) | (lab_dist >= 22.0)).astype(np.uint8) * 255
    color_frac = float(np.count_nonzero(color_mask)) / float(max(1, h * w))

    # Adaptive monochrome mask for grayscale/photocopied/faded logos
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    adapt_mask = cv2.adaptiveThreshold(
        blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 9
    )

    if color_frac >= 0.03:
        raw_mask = cv2.bitwise_or(color_mask, cv2.bitwise_and(adapt_mask, (lab_dist >= 14.0).astype(np.uint8) * 255))
        method = "opencv_logo_hsv_lab_color_v3.4"
    else:
        raw_mask = adapt_mask
        method = "opencv_logo_adaptive_mono_v3.4"

    # Optional fast GrabCut refinement on medium/large crops with clear seed regions
    if use_grabcut and h >= 40 and w >= 40 and 0.03 <= (float(np.count_nonzero(raw_mask)) / float(h * w)) <= 0.85:
        try:
            scale = min(1.0, 220.0 / float(max(h, w)))
            sh, sw = max(24, int(round(h * scale))), max(24, int(round(w * scale)))
            small_bgr = cv2.resize(crop_bgr, (sw, sh), interpolation=cv2.INTER_AREA)
            small_seed = cv2.resize(raw_mask, (sw, sh), interpolation=cv2.INTER_NEAREST)
            gc_mask = np.full((sh, sw), cv2.GC_PR_BGD, dtype=np.uint8)
            gc_mask[small_seed > 127] = cv2.GC_PR_FGD
            # Outer 2px border is probable background
            gc_mask[:2, :] = cv2.GC_BGD
            gc_mask[-2:, :] = cv2.GC_BGD
            gc_mask[:, :2] = cv2.GC_BGD
            gc_mask[:, -2:] = cv2.GC_BGD
            if np.any(gc_mask == cv2.GC_PR_FGD) and np.any(gc_mask == cv2.GC_BGD):
                bgd_model = np.zeros((1, 65), np.float64)
                fgd_model = np.zeros((1, 65), np.float64)
                cv2.grabCut(small_bgr, gc_mask, None, bgd_model, fgd_model, 2, cv2.GC_INIT_WITH_MASK)
                gc_fg = np.where((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
                gc_fg_full = cv2.resize(gc_fg, (w, h), interpolation=cv2.INTER_NEAREST)
                # Blend conservatively: union of strong color/edge seed with GrabCut foreground
                if float(np.count_nonzero(gc_fg_full)) / float(h * w) >= 0.02:
                    raw_mask = cv2.bitwise_or(cv2.bitwise_and(raw_mask, gc_fg_full), color_mask)
                    method += "+grabcut"
        except Exception:
            pass

    # Conservative morphological cleanup
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    final_mask = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, k)
    final_mask = cv2.morphologyEx(final_mask, cv2.MORPH_CLOSE, k)

    # Suppress unrelated printed text boxes if provided
    printed_removed_px = 0
    if auto_clean and printed_boxes_rel:
        for (px1, py1, px2, py2) in printed_boxes_rel:
            x1, y1 = max(0, px1), max(0, py1)
            x2, y2 = min(w, px2), min(h, py2)
            if x2 > x1 and y2 > y1:
                printed_removed_px += int(np.count_nonzero(final_mask[y1:y2, x1:x2]))
                final_mask[y1:y2, x1:x2] = 0

    if auto_clean:
        num_l, labels, stats, _ = cv2.connectedComponentsWithStats(final_mask, connectivity=8)
        cleaned = np.zeros_like(final_mask)
        min_area = max(8, int(0.0004 * h * w))
        for i in range(1, num_l):
            area = int(stats[i, cv2.CC_STAT_AREA])
            if area >= min_area:
                cleaned[labels == i] = 255
        final_mask = cleaned

    # Quality assessment
    fg_px = int(np.count_nonzero(final_mask))
    cov = float(fg_px) / float(max(1, h * w))
    printed_contam = float(printed_removed_px) / float(max(1, fg_px + printed_removed_px))
    border_touch = float(
        np.count_nonzero(final_mask[0, :])
        + np.count_nonzero(final_mask[-1, :])
        + np.count_nonzero(final_mask[:, 0])
        + np.count_nonzero(final_mask[:, -1])
    ) / float(max(1, 2 * (h + w)))

    warnings: List[str] = []
    if h < 24 or w < 24:
        warnings.append("Low resolution logo crop (<24px).")
    if border_touch > 0.45:
        warnings.append("High border contact: possible background or paper shadow contamination.")

    if h < 20 or w < 20 or cov < 0.015 or cov > 0.88:
        status = "INCONCLUSIVE"
        score = 0.40
        warnings.append("Reliable logo isolation not possible; manual mask editing required.")
    elif border_touch > 0.45 or cov > 0.72:
        status = "NEEDS_REVIEW"
        score = 0.68
    else:
        status = "UNVERIFIED_CLEAN"
        score = 0.86

    # 5 Synchronized Previews (preserving original colors in isolated preview)
    overlay = crop_bgr.copy()
    overlay[final_mask > 0] = (0.45 * overlay[final_mask > 0] + 0.55 * np.array([40, 210, 140])).astype(np.uint8)
    isolated = np.full_like(crop_bgr, 255)
    isolated[final_mask > 0] = crop_bgr[final_mask > 0]

    # Contour & edge preview
    edges = cv2.Canny(gray, 50, 150)
    contour_preview = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    contours, _ = cv2.findContours(final_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(contour_preview, contours, -1, (0, 220, 120), 1)

    feats = extract_logo_features(crop_bgr, final_mask, capture_condition=capture_condition)

    result = {
        "element_type": "logo",
        "segmentation_method": method,
        "quality_status": status,
        "segmentation_quality_score": score,
        "quality_warnings": warnings,
        "needs_manual_correction": status != "UNVERIFIED_CLEAN",
        "printed_text_contamination_ratio": round(printed_contam, 4),
        "ambiguous_overlap_ratio": round(border_touch, 4),
        "ink_ratio": round(cov, 4),
        "connected_components_kept": int(feats.get("connected_components", 0)),
        "previews": {
            "original_crop_b64": _encode_png(crop_bgr),
            "overlay_b64": _encode_png(overlay),
            "mask_b64": _encode_png(final_mask),
            "isolated_signature_b64": _encode_png(isolated),
            "skeleton_b64": _encode_png(contour_preview),
            "contour_edge_b64": _encode_png(contour_preview),
        },
        "stroke_features": feats,
    }

    _SEG_CACHE[cache_key] = result
    if len(_SEG_CACHE) > _SEG_CACHE_MAX:
        _SEG_CACHE.popitem(last=False)
    return result


def save_logo_mask(
    file_name: str,
    box_index: int,
    mask_png_b64: str,
    crop_bgr: np.ndarray,
    verification_status: str = "VERIFIED",
    geometry: Optional[Dict[str, Any]] = None,
    document_category: str = "",
    capture_condition: Optional[Dict[str, Any]] = None,
    patient_group_id: str = "",
    manipulation_label: str = "",
) -> Dict[str, Any]:
    """
    Save verified logo crop, mask, geometry, revision, and features to separate
    logo dataset directory and CSV/JSON exports for future Random Forest training.
    Never auto-assigns manipulation_label from document-level label.
    """
    raw_b64 = mask_png_b64.split(",")[-1]
    mask_u8 = cv2.imdecode(np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if mask_u8 is None:
        raise ValueError("Invalid mask PNG.")
    if mask_u8.shape[:2] != crop_bgr.shape[:2]:
        mask_u8 = cv2.resize(mask_u8, (crop_bgr.shape[1], crop_bgr.shape[0]), interpolation=cv2.INTER_NEAREST)
    mask_bin = (mask_u8 > 127).astype(np.uint8) * 255

    stem = Path(file_name).stem
    f_json = LOGO_DIR / "logo_features.json"
    f_csv = LOGO_DIR / "logo_features.csv"
    existing = json.loads(f_json.read_text(encoding="utf-8")) if f_json.exists() else []
    prev_rev = 0
    for r in existing:
        if r.get("source_document") == file_name and int(r.get("box_index", -1)) == int(box_index):
            prev_rev = max(prev_rev, int(r.get("mask_revision", 0)))
    revision = prev_rev + 1

    mask_path = LOGO_DIR / f"{stem}_logo{box_index:02d}_mask.png"
    crop_path = LOGO_DIR / f"{stem}_logo{box_index:02d}_crop.png"
    cv2.imwrite(str(mask_path), mask_bin)
    cv2.imwrite(str(crop_path), crop_bgr)

    feats = extract_logo_features(crop_bgr, mask_bin, capture_condition=capture_condition)
    record = {
        "element_type": "logo",
        "source_document": file_name,
        "patient_group_id": patient_group_id or stem,
        "document_category": document_category,
        "box_index": box_index,
        "mask_revision": revision,
        "geometry_json": json.dumps(geometry or {}),
        "original_crop_path": str(crop_path.relative_to(ROOT)),
        "mask_path": str(mask_path.relative_to(ROOT)),
        "verification_status": verification_status,
        "verified_manipulation_label": manipulation_label,
        **feats,
    }

    existing = [r for r in existing if not (r.get("source_document") == file_name and int(r.get("box_index", -1)) == int(box_index))]
    existing.append(record)
    f_json.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    all_keys = list(dict.fromkeys(k for r in existing for k in r.keys()))
    with f_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=all_keys)
        w.writeheader()
        w.writerows(existing)
    return record
