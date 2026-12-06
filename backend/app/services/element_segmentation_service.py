"""
OFPHIL Annotator V3.3 — Unified Local Element Segmentation Service
Supports: signature, stamp (colored/grayscale), and seal (colored/inked/printed/embossed).
- 100% local OpenCV processing (zero external APIs).
- Separate mask & feature storage per element type (never mixes masks).
- Returns INCONCLUSIVE for faint embossed seals or unrecoverable degradation.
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

from app.services import dry_seal_segmentation_service as dry_seal_svc
from app.services import logo_segmentation_service as logo_svc
from app.services import signature_segmentation_service as sig_svc

ROOT = sig_svc.ROOT
ELEMENT_DIRS = {
    "signature": ROOT / "data/interim/document_processing/element_masks/signature",
    "stamp": ROOT / "data/interim/document_processing/element_masks/stamp",
    "seal": ROOT / "data/interim/document_processing/element_masks/seal",
    "dry_seal": ROOT / "data/interim/document_processing/element_masks/dry_seal",
    "logo": ROOT / "data/interim/document_processing/element_masks/logo",
}
for d in ELEMENT_DIRS.values():
    d.mkdir(parents=True, exist_ok=True)


def _encode_png(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        return ""
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _extract_stamp_seal_features(crop_bgr: np.ndarray, mask_u8: np.ndarray) -> Dict[str, Any]:
    h, w = mask_u8.shape[:2]
    fg = (mask_u8 > 127).astype(np.uint8)
    ink_cov = float(fg.sum()) / float(max(1, h * w))

    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    total_area = sum(cv2.contourArea(c) for c in contours)
    total_peri = sum(cv2.arcLength(c, True) for c in contours)
    largest = max(contours, key=cv2.contourArea) if contours else None
    if largest is not None and cv2.arcLength(largest, True) > 0:
        la = cv2.contourArea(largest)
        lp = cv2.arcLength(largest, True)
        circularity = min(1.0, (4.0 * math.pi * la) / (lp * lp))
    else:
        circularity = 0.0

    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    mean_sat = float(np.mean(hsv[:, :, 1][fg > 0])) if np.any(fg > 0) else 0.0
    mean_hue = float(np.mean(hsv[:, :, 0][fg > 0])) if np.any(fg > 0) else 0.0

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = float(np.count_nonzero(edges)) / float(max(1, h * w))
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    num_cc, _, _, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)

    return {
        "circularity": round(circularity, 4),
        "contour_area_px": round(total_area, 1),
        "contour_perimeter_px": round(total_peri, 1),
        "aspect_ratio": round(float(w) / float(max(1, h)), 4),
        "ink_coverage": round(ink_cov, 4),
        "mean_hue": round(mean_hue, 2),
        "mean_saturation": round(mean_sat, 2),
        "edge_density": round(edge_density, 4),
        "texture_laplacian_var": round(lap_var, 2),
        "connected_components": max(0, int(num_cc) - 1),
    }


def segment_stamp_opencv(crop_bgr: np.ndarray, auto_clean: bool = True) -> Dict[str, Any]:
    """Isolate colored or grayscale stamp impressions while preserving internal stamp text & emblems."""
    h, w = crop_bgr.shape[:2]
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)

    # Colored stamp ink (blue/red/purple/green)
    colored = ((hsv[:, :, 1] >= 38) & (hsv[:, :, 2] <= 230)).astype(np.uint8) * 255
    color_frac = float(np.count_nonzero(colored)) / float(max(1, h * w))

    if color_frac >= 0.03:
        raw_mask = colored
        method = "opencv_stamp_hsv_color_v3.3"
    else:
        adapt = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 10)
        raw_mask = adapt
        method = "opencv_stamp_adaptive_gray_v3.3"

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    clean = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, k)
    clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, k)

    if auto_clean:
        # Remove tiny isolated dust (< 12 px) while keeping all internal stamp text & emblems
        num_l, labels, stats, _ = cv2.connectedComponentsWithStats(clean, connectivity=8)
        final_mask = np.zeros_like(clean)
        for i in range(1, num_l):
            if int(stats[i, cv2.CC_STAT_AREA]) >= 12:
                final_mask[labels == i] = 255
    else:
        final_mask = clean

    ink_cov = float(np.count_nonzero(final_mask)) / float(max(1, h * w))
    if ink_cov < 0.015 or ink_cov > 0.65:
        status = "INCONCLUSIVE"
        score = 0.45
    elif ink_cov < 0.03 or ink_cov > 0.48:
        status = "NEEDS_REVIEW"
        score = 0.72
    else:
        status = "UNVERIFIED_CLEAN"
        score = 0.86

    overlay = crop_bgr.copy()
    overlay[final_mask > 0] = (0.4 * overlay[final_mask > 0] + 0.6 * np.array([255, 160, 40])).astype(np.uint8)
    isolated = np.full_like(crop_bgr, 255)
    isolated[final_mask > 0] = crop_bgr[final_mask > 0]
    edges = cv2.Canny(gray, 50, 150)

    feats = _extract_stamp_seal_features(crop_bgr, final_mask) if status != "INCONCLUSIVE" else {}
    return {
        "element_type": "stamp",
        "segmentation_method": method,
        "quality_status": status,
        "segmentation_quality_score": score,
        "needs_manual_correction": status != "UNVERIFIED_CLEAN",
        "printed_text_contamination_ratio": 0.0,
        "ambiguous_overlap_ratio": 0.0,
        "ink_ratio": round(ink_cov, 4),
        "connected_components_kept": feats.get("connected_components", 0),
        "previews": {
            "original_crop_b64": _encode_png(crop_bgr),
            "mask_b64": _encode_png(final_mask),
            "overlay_b64": _encode_png(overlay),
            "isolated_signature_b64": _encode_png(isolated),
            "skeleton_b64": _encode_png(edges),  # Edge preview for stamps
        },
        "stroke_features": feats,
    }


def segment_seal_opencv(crop_bgr: np.ndarray, auto_clean: bool = True) -> Dict[str, Any]:
    """
    Isolate institutional seals (colored, inked, printed, OR embossed/dry seals).
    Embossed seals use CLAHE + Sobel/Canny relief edge map; returns INCONCLUSIVE when faint.
    """
    h, w = crop_bgr.shape[:2]
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)

    colored = ((hsv[:, :, 1] >= 40) & (hsv[:, :, 2] <= 230)).astype(np.uint8) * 255
    color_frac = float(np.count_nonzero(colored)) / float(max(1, h * w))

    # Relief / embossed edge map via CLAHE + Sobel magnitude
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)
    gx = cv2.Sobel(clahe, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(clahe, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    mag_u8 = np.clip(mag / max(1.0, float(mag.max())) * 255.0, 0, 255).astype(np.uint8)

    if color_frac >= 0.04:
        raw_mask = colored
        method = "opencv_seal_colored_v3.3"
        is_embossed = False
    else:
        # Check if low-contrast embossed/dry seal vs high-contrast black-and-white seal
        contrast_std = float(np.std(gray))
        if contrast_std < 28.0:
            is_embossed = True
            _, raw_mask = cv2.threshold(mag_u8, 45, 255, cv2.THRESH_BINARY)
            method = "opencv_seal_embossed_relief_v3.3"
        else:
            is_embossed = False
            raw_mask = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 10)
            method = "opencv_seal_bw_adaptive_v3.3"

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    final_mask = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, k)
    if auto_clean:
        num_l, labels, stats, _ = cv2.connectedComponentsWithStats(final_mask, connectivity=8)
        cleaned = np.zeros_like(final_mask)
        for i in range(1, num_l):
            if int(stats[i, cv2.CC_STAT_AREA]) >= 12:
                cleaned[labels == i] = 255
        final_mask = cleaned

    ink_cov = float(np.count_nonzero(final_mask)) / float(max(1, h * w))
    # Faint embossed seals or extreme coverage -> INCONCLUSIVE (never reconstruct missing details)
    if is_embossed or ink_cov < 0.02 or ink_cov > 0.70:
        status = "INCONCLUSIVE"
        score = 0.48 if is_embossed else 0.35
    else:
        status = "UNVERIFIED_CLEAN"
        score = 0.84

    overlay = crop_bgr.copy()
    overlay[final_mask > 0] = (0.4 * overlay[final_mask > 0] + 0.6 * np.array([180, 60, 220])).astype(np.uint8)
    isolated = np.full_like(crop_bgr, 255)
    isolated[final_mask > 0] = crop_bgr[final_mask > 0]

    feats = _extract_stamp_seal_features(crop_bgr, final_mask) if status != "INCONCLUSIVE" else {}
    return {
        "element_type": "seal",
        "is_embossed_detected": is_embossed,
        "segmentation_method": method,
        "quality_status": status,
        "segmentation_quality_score": score,
        "needs_manual_correction": True if is_embossed else (status != "UNVERIFIED_CLEAN"),
        "printed_text_contamination_ratio": 0.0,
        "ambiguous_overlap_ratio": 0.0,
        "ink_ratio": round(ink_cov, 4),
        "connected_components_kept": feats.get("connected_components", 0),
        "previews": {
            "original_crop_b64": _encode_png(crop_bgr),
            "mask_b64": _encode_png(final_mask),
            "overlay_b64": _encode_png(overlay),
            "isolated_signature_b64": _encode_png(isolated),
            "skeleton_b64": _encode_png(mag_u8),  # Relief / edge map preview for seals
        },
        "stroke_features": feats,
    }


def segment_element(
    element_type: str,
    crop_bgr: np.ndarray,
    auto_clean: bool = True,
    printed_boxes_rel: Optional[List[Tuple[int, int, int, int]]] = None,
    seal_type: Optional[str] = None,
    capture_condition: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    et = element_type.lower().strip()
    if et == "signature":
        res = sig_svc.segment_signature_opencv(crop_bgr, auto_clean=auto_clean, printed_boxes_rel=printed_boxes_rel)
        res.pop("mask_array", None)
        res["element_type"] = "signature"
        return res
    if et == "stamp":
        return segment_stamp_opencv(crop_bgr, auto_clean=auto_clean)
    if et in ("seal", "dry_seal"):
        return dry_seal_svc.segment_dry_or_typed_seal(
            crop_bgr,
            seal_type=seal_type,
            auto_clean=auto_clean,
            capture_condition=capture_condition,
        )
    if et == "logo":
        return logo_svc.segment_logo_opencv(
            crop_bgr,
            auto_clean=auto_clean,
            printed_boxes_rel=printed_boxes_rel,
            capture_condition=capture_condition,
        )
    raise ValueError(f"Unsupported element_type: {element_type}")


def recompute_element_from_mask(
    element_type: str,
    crop_bgr: np.ndarray,
    mask_png_b64: str,
    printed_boxes_rel: Optional[List[Tuple[int, int, int, int]]] = None,
    seal_type: Optional[str] = None,
    capture_condition: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Unified element-aware mask recomputation after Brush, Eraser, Undo, Redo, or Reset.
    Recalculates only the appropriate element-specific previews, features, and quality status.
    """
    et = element_type.lower().strip()
    if et == "signature":
        res = sig_svc.recompute_from_edited_mask(crop_bgr, mask_png_b64, printed_boxes_rel=printed_boxes_rel)
        res.pop("mask_array", None)
        res["element_type"] = "signature"
        return res

    raw_b64 = mask_png_b64.split(",")[-1]
    mask_u8 = cv2.imdecode(np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if mask_u8 is None:
        raise ValueError("Invalid mask PNG.")
    h, w = crop_bgr.shape[:2]
    if mask_u8.shape[:2] != (h, w):
        mask_u8 = cv2.resize(mask_u8, (w, h), interpolation=cv2.INTER_NEAREST)
    mask_bin = (mask_u8 > 127).astype(np.uint8) * 255
    cov = float(np.count_nonzero(mask_bin)) / float(max(1, h * w))

    if et == "stamp":
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        overlay = crop_bgr.copy()
        overlay[mask_bin > 0] = (0.4 * overlay[mask_bin > 0] + 0.6 * np.array([255, 160, 40])).astype(np.uint8)
        isolated = np.full_like(crop_bgr, 255)
        isolated[mask_bin > 0] = crop_bgr[mask_bin > 0]
        feats = _extract_stamp_seal_features(crop_bgr, mask_bin)
        status = "INCONCLUSIVE" if (cov < 0.005 or cov > 0.85) else "MANUALLY_EDITED"
        return {
            "element_type": "stamp",
            "segmentation_method": "manual_mask_recompute_stamp_v3.4",
            "quality_status": status,
            "segmentation_quality_score": 0.45 if status == "INCONCLUSIVE" else 0.90,
            "needs_manual_correction": status == "INCONCLUSIVE",
            "printed_text_contamination_ratio": 0.0,
            "ambiguous_overlap_ratio": 0.0,
            "ink_ratio": round(cov, 4),
            "connected_components_kept": int(feats.get("connected_components", 0)),
            "previews": {
                "original_crop_b64": _encode_png(crop_bgr),
                "mask_b64": _encode_png(mask_bin),
                "overlay_b64": _encode_png(overlay),
                "isolated_signature_b64": _encode_png(isolated),
                "skeleton_b64": _encode_png(edges),
            },
            "stroke_features": feats,
        }

    if et in ("seal", "dry_seal"):
        est_type, est_diag = dry_seal_svc.estimate_seal_type(crop_bgr)
        active_type = (seal_type or "").upper().strip()
        if active_type not in dry_seal_svc.VALID_SEAL_TYPES:
            active_type = est_type
        is_dry_pipeline = active_type in ("DRY_EMBOSSED_SEAL", "PHOTOCOPIED_SEAL", "UNKNOWN")
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        clahe_gray = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8)).apply(gray)
        blur = cv2.GaussianBlur(clahe_gray, (3, 3), 0)
        sx = cv2.Sobel(blur, cv2.CV_32F, 1, 0, ksize=3)
        sy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=3)
        grad_mag = 0.5 * cv2.magnitude(sx, sy) + 0.5 * (
            cv2.magnitude(cv2.Scharr(blur, cv2.CV_32F, 1, 0), cv2.Scharr(blur, cv2.CV_32F, 0, 1)) / 3.0
        )
        g_max = max(1.0, float(np.percentile(grad_mag, 99.5)))
        grad_u8 = np.clip((grad_mag / g_max) * 255.0, 0, 255).astype(np.uint8)
        med = float(np.median(blur))
        edges = cv2.Canny(blur, int(max(12, 0.55 * med)), int(min(240, max(37, 1.35 * med))))

        feats = dry_seal_svc.extract_dry_seal_features(
            crop_bgr=crop_bgr,
            mask_u8=mask_bin,
            clahe_gray=clahe_gray,
            grad_mag=grad_mag,
            edges=edges,
            gx=sx,
            gy=sy,
            seal_type=active_type,
            capture_condition=capture_condition,
        )
        warnings: List[str] = []
        if active_type == "PHOTOCOPIED_SEAL":
            warnings.append("Photocopied seal: missing dry-seal relief details are expected and NOT automatic manipulation.")
        status = "INCONCLUSIVE" if (cov < 0.005 or cov > 0.88) else "MANUALLY_EDITED"
        overlay = crop_bgr.copy()
        overlay[mask_bin > 0] = (0.4 * overlay[mask_bin > 0] + 0.6 * np.array([180, 60, 220])).astype(np.uint8)
        isolated = np.full_like(crop_bgr, 255)
        isolated[mask_bin > 0] = crop_bgr[mask_bin > 0]
        return {
            "element_type": "seal",
            "seal_type": active_type,
            "estimated_seal_type": est_type,
            "seal_type_diagnostics": est_diag,
            "is_embossed_detected": active_type == "DRY_EMBOSSED_SEAL",
            "is_dry_pipeline": is_dry_pipeline,
            "segmentation_method": f"manual_mask_recompute_{active_type.lower()}_v3.4",
            "quality_status": status,
            "segmentation_quality_score": 0.45 if status == "INCONCLUSIVE" else 0.90,
            "quality_warnings": warnings,
            "needs_manual_correction": status == "INCONCLUSIVE",
            "printed_text_contamination_ratio": 0.0,
            "ambiguous_overlap_ratio": 0.0,
            "ink_ratio": round(cov, 4),
            "connected_components_kept": int(feats.get("connected_components", 0)),
            "previews": {
                "original_crop_b64": _encode_png(crop_bgr),
                "contrast_enhanced_b64": _encode_png(clahe_gray),
                "gradient_magnitude_b64": _encode_png(grad_u8),
                "edge_map_b64": _encode_png(edges),
                "mask_b64": _encode_png(mask_bin),
                "overlay_b64": _encode_png(overlay),
                "isolated_signature_b64": _encode_png(isolated),
                "skeleton_b64": _encode_png(grad_u8),
            },
            "stroke_features": feats,
        }

    if et == "logo":
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        overlay = crop_bgr.copy()
        overlay[mask_bin > 0] = (0.45 * overlay[mask_bin > 0] + 0.55 * np.array([40, 210, 140])).astype(np.uint8)
        isolated = np.full_like(crop_bgr, 255)
        isolated[mask_bin > 0] = crop_bgr[mask_bin > 0]
        edges = cv2.Canny(gray, 50, 150)
        contour_preview = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        contours, _ = cv2.findContours(mask_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(contour_preview, contours, -1, (0, 220, 120), 1)
        feats = logo_svc.extract_logo_features(crop_bgr, mask_bin, capture_condition=capture_condition)
        border_touch = float(
            np.count_nonzero(mask_bin[0, :])
            + np.count_nonzero(mask_bin[-1, :])
            + np.count_nonzero(mask_bin[:, 0])
            + np.count_nonzero(mask_bin[:, -1])
        ) / float(max(1, 2 * (h + w)))
        status = "INCONCLUSIVE" if (h < 20 or w < 20 or cov < 0.005 or cov > 0.92) else "MANUALLY_EDITED"
        return {
            "element_type": "logo",
            "segmentation_method": "manual_mask_recompute_logo_v3.4",
            "quality_status": status,
            "segmentation_quality_score": 0.42 if status == "INCONCLUSIVE" else 0.90,
            "quality_warnings": ["Low resolution or empty mask."] if status == "INCONCLUSIVE" else [],
            "needs_manual_correction": status == "INCONCLUSIVE",
            "printed_text_contamination_ratio": 0.0,
            "ambiguous_overlap_ratio": round(border_touch, 4),
            "ink_ratio": round(cov, 4),
            "connected_components_kept": int(feats.get("connected_components", 0)),
            "previews": {
                "original_crop_b64": _encode_png(crop_bgr),
                "overlay_b64": _encode_png(overlay),
                "mask_b64": _encode_png(mask_bin),
                "isolated_signature_b64": _encode_png(isolated),
                "skeleton_b64": _encode_png(contour_preview),
                "contour_edge_b64": _encode_png(contour_preview),
            },
            "stroke_features": feats,
        }

    raise ValueError(f"Unsupported element_type: {element_type}")


def normalize_segmentation_quality(raw_status: str) -> str:
    """Map internal segmentation status to canonical 3-value Segmentation Quality."""
    s = (raw_status or "").upper().strip()
    if s in ("CLEAN", "UNVERIFIED_CLEAN", "MANUALLY_EDITED", "RELIABLE"):
        return "CLEAN"
    if s == "NEEDS_REVIEW":
        return "NEEDS_REVIEW"
    return "INCONCLUSIVE"


def _evaluate_mask_quality(element_type: str, crop_bgr: np.ndarray, mask_bin: np.ndarray, seal_type: Optional[str] = None) -> str:
    """Recompute Segmentation Quality (CLEAN | NEEDS_REVIEW | INCONCLUSIVE) from the actual mask."""
    h, w = mask_bin.shape[:2]
    cov = float(np.count_nonzero(mask_bin)) / float(max(1, h * w))
    et = element_type.lower().strip()
    if h < 20 or w < 20 or cov < 0.008 or cov > 0.88:
        return "INCONCLUSIVE"
    if et in ("seal", "dry_seal"):
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        raw_rms = float(np.std(gray))
        if raw_rms < 10.0:
            return "INCONCLUSIVE"
        if (seal_type or "").upper() in ("DRY_EMBOSSED_SEAL", "PHOTOCOPIED_SEAL") and raw_rms < 18.0:
            return "NEEDS_REVIEW"
    if et == "logo":
        border_touch = float(
            np.count_nonzero(mask_bin[0, :])
            + np.count_nonzero(mask_bin[-1, :])
            + np.count_nonzero(mask_bin[:, 0])
            + np.count_nonzero(mask_bin[:, -1])
        ) / float(max(1, 2 * (h + w)))
        if border_touch > 0.50:
            return "NEEDS_REVIEW"
    if cov > 0.72:
        return "NEEDS_REVIEW"
    return "CLEAN"


def delete_element_mask(element_type: str, file_name: str, box_index: int) -> Dict[str, Any]:
    """Delete a saved segmentation mask & feature record without touching original documents or boxes."""
    et = element_type.lower().strip()
    targets = ["seal", "dry_seal"] if et == "seal" else [et]
    deleted_any = False
    for t in targets:
        out_dir = ELEMENT_DIRS.get(t)
        if out_dir is None:
            continue
        f_json = sig_svc.FEATURES_JSON if t == "signature" else (out_dir / f"{t}_features.json")
        f_csv = sig_svc.FEATURES_CSV if t == "signature" else (out_dir / f"{t}_features.csv")
        if f_json.exists():
            try:
                existing = json.loads(f_json.read_text(encoding="utf-8"))
            except Exception:
                existing = []
            kept = []
            for r in existing:
                if str(r.get("source_document", "")).lower() == file_name.lower() and int(r.get("box_index", -1)) == int(box_index):
                    deleted_any = True
                    for path_key in ("mask_path", "original_crop_path"):
                        if r.get(path_key):
                            p = ROOT / str(r[path_key])
                            if p.exists() and p.is_file():
                                p.unlink(missing_ok=True)
                else:
                    kept.append(r)
            if deleted_any:
                f_json.write_text(json.dumps(kept, indent=2), encoding="utf-8")
                if kept:
                    all_keys = list(dict.fromkeys(k for r in kept for k in r.keys()))
                    with f_csv.open("w", newline="", encoding="utf-8") as f:
                        w = csv.DictWriter(f, fieldnames=all_keys)
                        w.writeheader()
                        w.writerows(kept)
                elif f_csv.exists():
                    f_csv.unlink(missing_ok=True)
    return {"deleted": deleted_any, "element_type": et, "source_document": file_name, "box_index": box_index}


def save_element_mask(
    element_type: str,
    file_name: str,
    box_index: int,
    mask_png_b64: str,
    crop_bgr: np.ndarray,
    verification_status: str = "VERIFIED",
    seal_type: Optional[str] = None,
    capture_condition: Optional[Dict[str, Any]] = None,
    geometry: Optional[Dict[str, Any]] = None,
    document_category: str = "",
    patient_group_id: str = "",
    manipulation_label: str = "",
) -> Dict[str, Any]:
    et = element_type.lower().strip()
    raw_b64 = mask_png_b64.split(",")[-1]
    mask_u8_chk = cv2.imdecode(np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if mask_u8_chk is None:
        raise ValueError("Invalid mask PNG.")
    if mask_u8_chk.shape[:2] != crop_bgr.shape[:2]:
        mask_u8_chk = cv2.resize(mask_u8_chk, (crop_bgr.shape[1], crop_bgr.shape[0]), interpolation=cv2.INTER_NEAREST)
    mask_bin_chk = (mask_u8_chk > 127).astype(np.uint8) * 255

    # Recompute independent Segmentation Quality from the corrected mask
    seg_quality = _evaluate_mask_quality(et, crop_bgr, mask_bin_chk, seal_type=seal_type)
    mask_ver = "VERIFIED" if str(verification_status).upper().strip() == "VERIFIED" else "UNVERIFIED"
    auth_lbl = (manipulation_label or "UNVERIFIED").upper().strip()
    if auth_lbl not in ("AUTHENTIC", "MANIPULATED", "UNVERIFIED"):
        auth_lbl = "UNVERIFIED"
    clean_eligible = bool(mask_ver == "VERIFIED" and seg_quality == "CLEAN")

    def _enrich_and_persist(rec: Dict[str, Any], target_et: str) -> Dict[str, Any]:
        rec["segmentation_quality"] = seg_quality
        rec["mask_verification_status"] = mask_ver
        rec["authenticity_label"] = auth_lbl
        rec["verified_manipulation_label"] = auth_lbl
        rec["verification_status"] = mask_ver
        rec["clean_training_eligible"] = clean_eligible
        f_json = sig_svc.FEATURES_JSON if target_et == "signature" else (ELEMENT_DIRS[target_et] / f"{target_et}_features.json")
        f_csv = sig_svc.FEATURES_CSV if target_et == "signature" else (ELEMENT_DIRS[target_et] / f"{target_et}_features.csv")
        if f_json.exists():
            try:
                rows = json.loads(f_json.read_text(encoding="utf-8"))
            except Exception:
                rows = []
            rows = [r for r in rows if not (str(r.get("source_document", "")).lower() == file_name.lower() and int(r.get("box_index", -1)) == int(box_index))]
            rows.append(rec)
            f_json.write_text(json.dumps(rows, indent=2), encoding="utf-8")
            all_keys = list(dict.fromkeys(k for r in rows for k in r.keys()))
            with f_csv.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=all_keys)
                w.writeheader()
                w.writerows(rows)
        return rec

    if et == "signature":
        rec = sig_svc.save_verified_signature_mask(file_name, box_index, mask_png_b64, crop_bgr, mask_ver)
        return _enrich_and_persist(rec, "signature")
    if et == "logo":
        rec = logo_svc.save_logo_mask(
            file_name=file_name,
            box_index=box_index,
            mask_png_b64=mask_png_b64,
            crop_bgr=crop_bgr,
            verification_status=mask_ver,
            geometry=geometry,
            document_category=document_category,
            capture_condition=capture_condition,
            patient_group_id=patient_group_id,
            manipulation_label=auth_lbl,
        )
        return _enrich_and_persist(rec, "logo")
    if et == "dry_seal" or (et == "seal" and (seal_type or "").upper().strip() in ("DRY_EMBOSSED_SEAL", "PHOTOCOPIED_SEAL", "UNKNOWN")):
        rec = dry_seal_svc.save_dry_seal_mask(
            file_name=file_name,
            box_index=box_index,
            mask_png_b64=mask_png_b64,
            crop_bgr=crop_bgr,
            seal_type=(seal_type or "DRY_EMBOSSED_SEAL").upper().strip(),
            verification_status=mask_ver,
            capture_condition=capture_condition,
        )
        return _enrich_and_persist(rec, "dry_seal")

    out_dir = ELEMENT_DIRS.get(et)
    if out_dir is None:
        raise ValueError(f"Unsupported element_type: {element_type}")

    raw_b64 = mask_png_b64.split(",")[-1]
    mask_u8 = cv2.imdecode(np.frombuffer(base64.b64decode(raw_b64), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if mask_u8 is None:
        raise ValueError("Invalid mask PNG.")
    if mask_u8.shape[:2] != crop_bgr.shape[:2]:
        mask_u8 = cv2.resize(mask_u8, (crop_bgr.shape[1], crop_bgr.shape[0]), interpolation=cv2.INTER_NEAREST)
    mask_bin = (mask_u8 > 127).astype(np.uint8) * 255

    stem = Path(file_name).stem
    mask_path = out_dir / f"{stem}_{et}{box_index:02d}_mask.png"
    cv2.imwrite(str(mask_path), mask_bin)

    feats = _extract_stamp_seal_features(crop_bgr, mask_bin)
    record = {
        "element_type": et,
        "source_document": file_name,
        "box_index": box_index,
        "mask_path": str(mask_path.relative_to(ROOT)),
        "segmentation_quality": seg_quality,
        "mask_verification_status": mask_ver,
        "authenticity_label": auth_lbl,
        "verification_status": mask_ver,
        "verified_manipulation_label": auth_lbl,
        "clean_training_eligible": clean_eligible,
        **feats,
    }
    f_json = out_dir / f"{et}_features.json"
    f_csv = out_dir / f"{et}_features.csv"
    existing = json.loads(f_json.read_text(encoding="utf-8")) if f_json.exists() else []
    existing = [r for r in existing if not (r.get("source_document") == file_name and r.get("box_index") == box_index)]
    existing.append(record)
    f_json.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    all_keys = list(dict.fromkeys(k for r in existing for k in r.keys()))
    with f_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=all_keys, restval="")
        w.writeheader()
        w.writerows(existing)
    return record
