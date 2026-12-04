"""
OFPHIL Annotator — Dry Seal and Embossed Seal Segmentation Service
Supports: INKED_SEAL, DRY_EMBOSSED_SEAL, PRINTED_SEAL, PHOTOCOPIED_SEAL, UNKNOWN.
- 100% local OpenCV + NumPy processing.
- Separate feature & mask storage for dry/embossed seals vs inked seals.
- Preserves faint embossed details; returns INCONCLUSIVE when visibility is insufficient.
- Never claims physical embossing depth from a single 2D image.
"""
from __future__ import annotations

import base64
import csv
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.services import signature_segmentation_service as sig_svc

ROOT = sig_svc.ROOT
DRY_SEAL_DIR = ROOT / "data/interim/document_processing/element_masks/dry_seal"
DRY_SEAL_DIR.mkdir(parents=True, exist_ok=True)

VALID_SEAL_TYPES = (
    "INKED_SEAL",
    "DRY_EMBOSSED_SEAL",
    "PRINTED_SEAL",
    "PHOTOCOPIED_SEAL",
    "UNKNOWN",
)


def _encode_png(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        return ""
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def estimate_seal_type(crop_bgr: np.ndarray) -> Tuple[str, Dict[str, float]]:
    """
    Estimate seal type from color saturation, contrast, and edge sharpness.
    Returns (seal_type, diagnostics).
    """
    h, w = crop_bgr.shape[:2]
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)

    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    colored_frac = float(np.count_nonzero((sat >= 38) & (val <= 232))) / float(max(1, h * w))
    contrast_std = float(np.std(gray))
    p5, p95 = np.percentile(gray, [5, 95])
    dynamic_range = float(p95 - p5)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Check if image is near-monochrome
    b, g, r = cv2.split(crop_bgr)
    chroma_diff = float(
        np.mean(np.abs(r.astype(np.float32) - g.astype(np.float32)))
        + np.mean(np.abs(g.astype(np.float32) - b.astype(np.float32)))
    )

    diag = {
        "colored_frac": round(colored_frac, 4),
        "contrast_std": round(contrast_std, 2),
        "dynamic_range": round(dynamic_range, 2),
        "laplacian_var": round(lap_var, 2),
        "chroma_diff": round(chroma_diff, 2),
    }

    if colored_frac >= 0.045:
        return "INKED_SEAL", diag
    if contrast_std < 26.0 and dynamic_range < 95.0:
        return "DRY_EMBOSSED_SEAL", diag
    if chroma_diff < 5.0 and contrast_std >= 26.0:
        # Grayscale high-contrast: distinguish crisp printed vs degraded photocopy
        if lap_var < 120.0 or dynamic_range < 140.0:
            return "PHOTOCOPIED_SEAL", diag
        return "PRINTED_SEAL", diag
    if contrast_std < 36.0:
        return "DRY_EMBOSSED_SEAL", diag
    return "UNKNOWN", diag


def _compute_lbp_features(gray: np.ndarray, mask: np.ndarray) -> Tuple[float, float]:
    """Fast 8-neighbor Local Binary Pattern uniformity & entropy inside mask."""
    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return 0.0, 0.0
    c = gray[1:-1, 1:-1]
    lbp = np.zeros_like(c, dtype=np.uint8)
    offsets = [
        (-1, -1), (-1, 0), (-1, 1), (0, 1),
        (1, 1), (1, 0), (1, -1), (0, -1),
    ]
    h, w = c.shape
    for bit, (dy, dx) in enumerate(offsets):
        nb = gray[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]
        lbp |= ((nb >= c).astype(np.uint8) << bit)

    sub_mask = mask[1:-1, 1:-1] > 127
    vals = lbp[sub_mask] if np.any(sub_mask) else lbp.ravel()
    if vals.size == 0:
        return 0.0, 0.0

    # Uniformity: fraction of LBP codes with <= 2 bitwise transitions
    transitions = np.zeros(256, dtype=np.uint8)
    for code in range(256):
        b = [(code >> i) & 1 for i in range(8)]
        transitions[code] = sum(b[i] != b[(i + 1) % 8] for i in range(8))
    uniform_frac = float(np.mean(transitions[vals] <= 2))

    hist, _ = np.histogram(vals, bins=16, range=(0, 256))
    probs = hist.astype(np.float64) / float(max(1, hist.sum()))
    probs = probs[probs > 0]
    entropy = float(-np.sum(probs * np.log2(probs)))
    return round(uniform_frac, 4), round(entropy, 4)


def _compute_gabor_features(gray: np.ndarray, mask: np.ndarray) -> Tuple[float, float]:
    """4-orientation Gabor filter bank energy & orientation variability."""
    gray_f = gray.astype(np.float32) / 255.0
    sub_mask = mask > 127
    has_fg = bool(np.any(sub_mask))
    energies: List[float] = []
    for theta in (0.0, math.pi / 4.0, math.pi / 2.0, 3.0 * math.pi / 4.0):
        kernel = cv2.getGaborKernel((11, 11), sigma=2.2, theta=theta, lambd=6.0, gamma=0.5, psi=0.0, ktype=cv2.CV_32F)
        resp = np.abs(cv2.filter2D(gray_f, cv2.CV_32F, kernel))
        energies.append(float(np.mean(resp[sub_mask])) if has_fg else float(np.mean(resp)))
    return round(float(np.mean(energies)), 5), round(float(np.std(energies)), 5)


def extract_dry_seal_features(
    crop_bgr: np.ndarray,
    mask_u8: np.ndarray,
    clahe_gray: np.ndarray,
    grad_mag: np.ndarray,
    edges: np.ndarray,
    gx: np.ndarray,
    gy: np.ndarray,
    seal_type: str = "DRY_EMBOSSED_SEAL",
    capture_condition: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Extract measurable 2D visual/relief features for dry & embossed seals.
    Does NOT claim physical embossing depth from a single 2D image.
    """
    h, w = mask_u8.shape[:2]
    area_total = float(max(1, h * w))
    fg = (mask_u8 > 127).astype(np.uint8)
    fg_bool = fg > 0
    fg_pixels = int(fg.sum())
    coverage = float(fg_pixels) / area_total

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)

    # Contours & circularity
    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    total_area = float(sum(cv2.contourArea(c) for c in contours))
    total_peri = float(sum(cv2.arcLength(c, True) for c in contours))
    largest = max(contours, key=cv2.contourArea) if contours else None
    if largest is not None and cv2.arcLength(largest, True) > 0:
        la = cv2.contourArea(largest)
        lp = cv2.arcLength(largest, True)
        circularity = min(1.0, (4.0 * math.pi * la) / (lp * lp))
    else:
        circularity = 0.0

    # Edge density & continuity
    edge_in_mask = edges[fg_bool] if np.any(fg_bool) else edges
    edge_density = float(np.count_nonzero(edge_in_mask)) / float(max(1, edge_in_mask.size))
    edge_contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    if edge_contours:
        lengths = [cv2.arcLength(c, False) for c in edge_contours]
        long_edges = sum(l for l in lengths if l >= 12.0)
        edge_continuity = float(long_edges) / float(max(1.0, sum(lengths)))
    else:
        edge_continuity = 0.0

    # Gradient magnitude statistics
    gm_vals = grad_mag[fg_bool] if np.any(fg_bool) else grad_mag.ravel()
    gm_mean = float(np.mean(gm_vals)) if gm_vals.size else 0.0
    gm_std = float(np.std(gm_vals)) if gm_vals.size else 0.0
    gm_p90 = float(np.percentile(gm_vals, 90)) if gm_vals.size else 0.0

    # Local contrast (RMS on original gray vs CLAHE)
    raw_rms = float(np.std(gray[fg_bool])) if np.any(fg_bool) else float(np.std(gray))
    clahe_rms = float(np.std(clahe_gray[fg_bool])) if np.any(fg_bool) else float(np.std(clahe_gray))
    clahe_gain = clahe_rms / max(1e-3, raw_rms)

    # Directional texture analysis (gradient orientation coherence)
    angles = np.arctan2(gy, gx)
    ang_vals = angles[fg_bool] if np.any(fg_bool) else angles.ravel()
    if ang_vals.size > 0:
        # 2*angle resultant length captures axial/ridge coherence
        coh = float(math.hypot(float(np.mean(np.cos(2.0 * ang_vals))), float(np.mean(np.sin(2.0 * ang_vals)))))
    else:
        coh = 0.0

    # LBP & Gabor texture
    lbp_uniformity, lbp_entropy = _compute_lbp_features(clahe_gray, mask_u8)
    gabor_mean, gabor_std = _compute_gabor_features(clahe_gray, mask_u8)

    # Visible 2D relief-pattern characteristics (radial/quadrant symmetry of gradient energy)
    cy, cx = h // 2, w // 2
    q_means = [
        float(np.mean(grad_mag[:cy, :cx])) if cy > 0 and cx > 0 else 0.0,
        float(np.mean(grad_mag[:cy, cx:])) if cy > 0 and w - cx > 0 else 0.0,
        float(np.mean(grad_mag[cy:, :cx])) if h - cy > 0 and cx > 0 else 0.0,
        float(np.mean(grad_mag[cy:, cx:])) if h - cy > 0 and w - cx > 0 else 0.0,
    ]
    q_mean_all = max(1e-5, float(np.mean(q_means)))
    relief_quadrant_symmetry = max(0.0, 1.0 - float(np.std(q_means)) / q_mean_all)

    # Segmentation completeness: fraction of non-empty quadrants in mask
    q_cov = [
        1.0 if np.any(fg[:cy, :cx]) else 0.0,
        1.0 if np.any(fg[:cy, cx:]) else 0.0,
        1.0 if np.any(fg[cy:, :cx]) else 0.0,
        1.0 if np.any(fg[cy:, cx:]) else 0.0,
    ]
    seg_completeness = float(np.mean(q_cov)) * min(1.0, coverage / 0.12) if coverage > 0 else 0.0

    num_cc, _, _, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)

    return {
        "seal_type": seal_type,
        "circularity": round(circularity, 4),
        "contour_area_px": round(total_area, 1),
        "contour_perimeter_px": round(total_peri, 1),
        "aspect_ratio": round(float(w) / float(max(1, h)), 4),
        "visible_region_coverage": round(coverage, 4),
        "edge_density": round(edge_density, 4),
        "edge_continuity": round(edge_continuity, 4),
        "gradient_magnitude_mean": round(gm_mean, 3),
        "gradient_magnitude_std": round(gm_std, 3),
        "gradient_magnitude_p90": round(gm_p90, 3),
        "local_contrast_rms": round(raw_rms, 3),
        "local_contrast_clahe_gain": round(clahe_gain, 3),
        "lbp_uniformity": lbp_uniformity,
        "lbp_entropy": lbp_entropy,
        "gabor_mean_energy": gabor_mean,
        "gabor_orientation_std": gabor_std,
        "directional_texture_coherence": round(coh, 4),
        "visible_relief_quadrant_symmetry": round(relief_quadrant_symmetry, 4),
        "segmentation_completeness": round(seg_completeness, 4),
        "connected_components": max(0, int(num_cc) - 1),
        "capture_condition": json.dumps(capture_condition or {}),
    }


def segment_dry_or_typed_seal(
    crop_bgr: np.ndarray,
    seal_type: Optional[str] = None,
    auto_clean: bool = True,
    capture_condition: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Full seal segmentation supporting INKED_SEAL, DRY_EMBOSSED_SEAL, PRINTED_SEAL,
    PHOTOCOPIED_SEAL, and UNKNOWN.
    Uses alternative relief/gradient/texture pipeline for dry/embossed/inkless seals.
    """
    h, w = crop_bgr.shape[:2]
    est_type, est_diag = estimate_seal_type(crop_bgr)
    active_type = (seal_type or "").upper().strip()
    if active_type not in VALID_SEAL_TYPES:
        active_type = est_type

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    # Conservative CLAHE to reveal faint embossed ridges without amplifying paper noise
    clahe_gray = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8)).apply(gray)
    blur = cv2.GaussianBlur(clahe_gray, (3, 3), 0)

    # Sobel + Scharr gradient extraction
    sx = cv2.Sobel(blur, cv2.CV_32F, 1, 0, ksize=3)
    sy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=3)
    sobel_mag = cv2.magnitude(sx, sy)

    sch_x = cv2.Scharr(blur, cv2.CV_32F, 1, 0)
    sch_y = cv2.Scharr(blur, cv2.CV_32F, 0, 1)
    scharr_mag = cv2.magnitude(sch_x, sch_y) / 3.0  # normalize scale relative to Sobel

    grad_mag = 0.5 * sobel_mag + 0.5 * scharr_mag
    g_max = max(1.0, float(np.percentile(grad_mag, 99.5)))
    grad_u8 = np.clip((grad_mag / g_max) * 255.0, 0, 255).astype(np.uint8)

    # Adaptive Canny edge detection
    med = float(np.median(blur))
    low_t = int(max(12, 0.55 * med))
    high_t = int(min(240, max(low_t + 25, 1.35 * med)))
    edges = cv2.Canny(blur, low_t, high_t)

    is_dry_pipeline = active_type in ("DRY_EMBOSSED_SEAL", "PHOTOCOPIED_SEAL", "UNKNOWN")

    if active_type == "INKED_SEAL":
        hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
        raw_mask = ((hsv[:, :, 1] >= 38) & (hsv[:, :, 2] <= 232)).astype(np.uint8) * 255
        method = "opencv_inked_seal_hsv_v3.4"
    elif active_type == "PRINTED_SEAL":
        raw_mask = cv2.adaptiveThreshold(
            cv2.GaussianBlur(gray, (3, 3), 0),
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            25,
            10,
        )
        method = "opencv_printed_seal_adaptive_v3.4"
    else:
        # Dry / embossed / photocopied / unknown inkless seal pipeline:
        # Combine gradient magnitude (Otsu/percentile) + Canny edges with conservative morphology
        p75 = float(np.percentile(grad_u8, 75))
        thr_val = max(24.0, min(90.0, p75 * 1.15))
        _, grad_bin = cv2.threshold(grad_u8, thr_val, 255, cv2.THRESH_BINARY)
        raw_mask = cv2.bitwise_or(grad_bin, edges)
        # Conservative closing to connect faint embossed ridges without fabricating solid blobs
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        raw_mask = cv2.morphologyEx(raw_mask, cv2.MORPH_CLOSE, k_close)
        method = f"opencv_{active_type.lower()}_relief_v3.4"

    # Conservative morphological cleanup (preserve faint embossed details)
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    final_mask = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, k_open)

    # Dark printed-ink suppression for dry/embossed seals (e.g. "NOT VALID WITHOUT A SEAL")
    printed_ink_removed_ratio = 0.0
    if is_dry_pipeline and auto_clean:
        bg_med = float(np.median(gray))
        dark_thr = max(65.0, min(145.0, bg_med - 42.0))
        dark_ink = (gray < dark_thr).astype(np.uint8) * 255
        # Dilate by 3px to suppress the strong Sobel/Canny halo around dark printed letters
        k_ink = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        dark_ink_halo = cv2.dilate(dark_ink, k_ink, iterations=1)
        before_fg = int((final_mask > 127).sum())
        if before_fg > 0:
            overlap_ink = int(((final_mask > 127) & (dark_ink_halo > 0)).sum())
            printed_ink_removed_ratio = round(overlap_ink / float(before_fg), 4)
            final_mask = cv2.bitwise_and(final_mask, cv2.bitwise_not(dark_ink_halo))

    if auto_clean:
        min_area = 18 if is_dry_pipeline else 12
        num_l, labels, stats, _ = cv2.connectedComponentsWithStats(final_mask, connectivity=8)
        cleaned = np.zeros_like(final_mask)
        for i in range(1, num_l):
            if int(stats[i, cv2.CC_STAT_AREA]) >= min_area:
                cleaned[labels == i] = 255
        final_mask = cleaned

    feats = extract_dry_seal_features(
        crop_bgr=crop_bgr,
        mask_u8=final_mask,
        clahe_gray=clahe_gray,
        grad_mag=grad_mag,
        edges=edges,
        gx=sx,
        gy=sy,
        seal_type=active_type,
        capture_condition=capture_condition,
    )

    cov = float(feats["visible_region_coverage"])
    gm_mean = float(feats["gradient_magnitude_mean"])
    raw_rms = float(feats["local_contrast_rms"])

    # Quality assessment: return INCONCLUSIVE when insufficient evidence is available
    warnings: List[str] = []
    if active_type == "PHOTOCOPIED_SEAL":
        warnings.append("Photocopied seal: missing dry-seal relief details are expected and NOT automatic manipulation.")
    if raw_rms < 10.0 or gm_mean < 6.0 or cov < 0.015 or cov > 0.78:
        status = "INCONCLUSIVE"
        score = 0.42
        warnings.append("Low contrast or insufficient visible seal evidence; manual review required.")
    elif is_dry_pipeline and (raw_rms < 18.0 or float(feats["segmentation_completeness"]) < 0.45):
        status = "NEEDS_REVIEW"
        score = 0.65
        warnings.append("Faint embossed relief detected; verify mask with circular brush/eraser.")
    else:
        status = "UNVERIFIED_CLEAN"
        score = 0.84

    overlay = crop_bgr.copy()
    overlay[final_mask > 0] = (0.4 * overlay[final_mask > 0] + 0.6 * np.array([180, 60, 220])).astype(np.uint8)
    isolated = np.full_like(crop_bgr, 255)
    isolated[final_mask > 0] = crop_bgr[final_mask > 0]

    return {
        "element_type": "seal",
        "seal_type": active_type,
        "estimated_seal_type": est_type,
        "seal_type_diagnostics": est_diag,
        "is_embossed_detected": active_type == "DRY_EMBOSSED_SEAL",
        "is_dry_pipeline": is_dry_pipeline,
        "segmentation_method": method,
        "quality_status": status,
        "segmentation_quality_score": score,
        "quality_warnings": warnings,
        "needs_manual_correction": status != "UNVERIFIED_CLEAN",
        "printed_text_contamination_ratio": 0.0,
        "ambiguous_overlap_ratio": 0.0,
        "ink_ratio": round(cov, 4),
        "connected_components_kept": int(feats.get("connected_components", 0)),
        "previews": {
            "original_crop_b64": _encode_png(crop_bgr),
            "contrast_enhanced_b64": _encode_png(clahe_gray),
            "gradient_magnitude_b64": _encode_png(grad_u8),
            "edge_map_b64": _encode_png(edges),
            "mask_b64": _encode_png(final_mask),
            "overlay_b64": _encode_png(overlay),
            "isolated_signature_b64": _encode_png(isolated),
            "skeleton_b64": _encode_png(grad_u8),
        },
        "stroke_features": feats,
    }


def save_dry_seal_mask(
    file_name: str,
    box_index: int,
    mask_png_b64: str,
    crop_bgr: np.ndarray,
    seal_type: str = "DRY_EMBOSSED_SEAL",
    verification_status: str = "VERIFIED",
    capture_condition: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Save verified dry/embossed seal mask & features separately from inked seals."""
    raw_b64 = mask_png_b64.split(",")[-1]
    mask_u8 = cv2.imdecode(np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if mask_u8 is None:
        raise ValueError("Invalid mask PNG.")
    if mask_u8.shape[:2] != crop_bgr.shape[:2]:
        mask_u8 = cv2.resize(mask_u8, (crop_bgr.shape[1], crop_bgr.shape[0]), interpolation=cv2.INTER_NEAREST)
    mask_bin = (mask_u8 > 127).astype(np.uint8) * 255

    stem = Path(file_name).stem
    mask_path = DRY_SEAL_DIR / f"{stem}_dryseal{box_index:02d}_mask.png"
    crop_path = DRY_SEAL_DIR / f"{stem}_dryseal{box_index:02d}_crop.png"
    cv2.imwrite(str(mask_path), mask_bin)
    cv2.imwrite(str(crop_path), crop_bgr)

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    clahe_gray = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8)).apply(gray)
    blur = cv2.GaussianBlur(clahe_gray, (3, 3), 0)
    sx = cv2.Sobel(blur, cv2.CV_32F, 1, 0, ksize=3)
    sy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = 0.5 * cv2.magnitude(sx, sy) + 0.5 * (cv2.magnitude(cv2.Scharr(blur, cv2.CV_32F, 1, 0), cv2.Scharr(blur, cv2.CV_32F, 0, 1)) / 3.0)
    edges = cv2.Canny(blur, 25, 90)

    feats = extract_dry_seal_features(
        crop_bgr=crop_bgr,
        mask_u8=mask_bin,
        clahe_gray=clahe_gray,
        grad_mag=grad_mag,
        edges=edges,
        gx=sx,
        gy=sy,
        seal_type=seal_type,
        capture_condition=capture_condition,
    )
    record = {
        "element_type": "dry_seal",
        "seal_type": seal_type,
        "source_document": file_name,
        "box_index": box_index,
        "original_crop_path": str(crop_path.relative_to(ROOT)),
        "mask_path": str(mask_path.relative_to(ROOT)),
        "verification_status": verification_status,
        **feats,
    }
    f_json = DRY_SEAL_DIR / "dry_seal_features.json"
    f_csv = DRY_SEAL_DIR / "dry_seal_features.csv"
    existing = json.loads(f_json.read_text(encoding="utf-8")) if f_json.exists() else []
    existing = [r for r in existing if not (r.get("source_document") == file_name and r.get("box_index") == box_index)]
    existing.append(record)
    f_json.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    all_keys = list(dict.fromkeys(k for r in existing for k in r.keys()))
    with f_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=all_keys)
        w.writeheader()
        w.writerows(existing)
    return record
