"""Stage 4B — Element-Level Forensic Analysis (OpenCV + scikit-image).

Replaces experimental element-level Random Forest classification with explicit,
measurable forensic characteristics for signatures, logos, and stamps/seals:
- Stroke length (diagonal-weighted skeleton length in pixels, no double-counting)
- Stroke thickness (min, max, mean, median, std via Euclidean distance transform)
- Stroke continuity, endpoints, junctions, connected components
- Geometric characteristics (contours, aspect ratio, solidity, circularity, edge density)
- Visible ink appearance (dominant RGB/HSV/LAB statistics, foreground intensity)

Note: Reports observable pixel-level and visible ink appearance metrics only;
does not claim chemical ink analysis, pen pressure, signing dynamics, or signer identity.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    from skimage.morphology import skeletonize as _sk_skeletonize
except Exception:
    _sk_skeletonize = None


def _skeletonize_binary(fg_bool: np.ndarray) -> np.ndarray:
    """Return 1-pixel-wide binary skeleton (uint8 0/1)."""
    if not np.any(fg_bool):
        return np.zeros(fg_bool.shape, dtype=np.uint8)
    if _sk_skeletonize is not None:
        return _sk_skeletonize(fg_bool).astype(np.uint8)
    # Fallback morphological thinning via OpenCV
    img = (fg_bool.astype(np.uint8)) * 255
    skel = np.zeros_like(img)
    elem = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    while True:
        eroded = cv2.erode(img, elem)
        temp = cv2.dilate(eroded, elem)
        temp = cv2.subtract(img, temp)
        skel = cv2.bitwise_or(skel, temp)
        img = eroded
        if cv2.countNonZero(img) == 0:
            break
    return (skel > 0).astype(np.uint8)


def _compute_skeleton_length_px(skel: np.ndarray) -> float:
    """Compute diagonal-weighted skeleton length without double-counting undirected edges."""
    if not np.any(skel):
        return 0.0
    s = (skel > 0).astype(np.uint8)
    # Count each undirected 8-connected edge once: right, down, down-right, down-left
    horiz = int(np.sum(s[:, :-1] & s[:, 1:]))
    vert = int(np.sum(s[:-1, :] & s[1:, :]))
    diag_dr = int(np.sum(s[:-1, :-1] & s[1:, 1:]))
    diag_dl = int(np.sum(s[:-1, 1:] & s[1:, :-1]))
    return round(float(horiz + vert) + math.sqrt(2.0) * float(diag_dr + diag_dl), 2)


def _count_endpoints_and_junctions(skel: np.ndarray) -> Tuple[int, int]:
    """Count skeleton endpoints (1 neighbor) and junctions (>=3 neighbors) in 8-connectivity."""
    if not np.any(skel):
        return 0, 0
    s = (skel > 0).astype(np.uint8)
    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
    neighbors = cv2.filter2D(s, cv2.CV_16S, kernel, borderType=cv2.BORDER_CONSTANT)
    endpoints = int(np.sum((s == 1) & (neighbors == 1)))
    junctions = int(np.sum((s == 1) & (neighbors >= 3)))
    return endpoints, junctions


def analyze_element_crop(
    crop_bgr: np.ndarray,
    element_type: str,
    element_id: str = "element_1",
    bbox_xyxy: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Extract measurable Stage 4B forensic features from an original-resolution element crop."""
    if crop_bgr is None or crop_bgr.size == 0:
        return {
            "element_id": element_id,
            "element_type": element_type,
            "status": "INSUFFICIENT_IMAGE_QUALITY",
            "reason": "Empty element crop.",
        }

    h, w = crop_bgr.shape[:2]
    if h < 10 or w < 10:
        return {
            "element_id": element_id,
            "element_type": element_type,
            "status": "INSUFFICIENT_IMAGE_QUALITY",
            "crop_dimensions": {"width_px": w, "height_px": h},
            "reason": "Element crop too small for reliable morphological measurement.",
        }

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    fg_bool = mask > 127
    fg_pixels = int(np.sum(fg_bool))
    fg_ratio = round(fg_pixels / float(max(1, h * w)), 4)

    if fg_pixels < 5:
        return {
            "element_id": element_id,
            "element_type": element_type,
            "status": "INSUFFICIENT_IMAGE_QUALITY",
            "crop_dimensions": {"width_px": w, "height_px": h},
            "reason": "Foreground segmentation yielded insufficient visible foreground pixels.",
        }

    # Stroke & skeleton measurements
    skel = _skeletonize_binary(fg_bool)
    skel_len_px = _compute_skeleton_length_px(skel)
    endpoints, junctions = _count_endpoints_and_junctions(skel)

    dist = cv2.distanceTransform(fg_bool.astype(np.uint8), cv2.DIST_L2, 5)
    skel_radii = dist[skel > 0]
    if skel_radii.size == 0:
        skel_radii = dist[fg_bool]
    widths = 2.0 * skel_radii

    n_cc_raw, _ = cv2.connectedComponents(fg_bool.astype(np.uint8))
    n_cc = max(0, int(n_cc_raw) - 1)
    continuity = round(skel_len_px / float(max(1, n_cc)), 2)

    # Geometry & contours
    cnts, _ = cv2.findContours(fg_bool.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour_len = round(float(sum(cv2.arcLength(c, True) for c in cnts)), 2)
    area_sum = float(sum(cv2.contourArea(c) for c in cnts))
    hull_area = float(sum(cv2.contourArea(cv2.convexHull(c)) for c in cnts)) if cnts else 0.0
    solidity = round(fg_pixels / hull_area, 4) if hull_area > 0 else 0.0
    circularity = round((4.0 * math.pi * area_sum) / (contour_len ** 2), 4) if contour_len > 0 else 0.0
    edge_density = round(float((cv2.Canny(gray, 50, 150) > 0).mean()), 4)

    # Visible ink appearance (RGB / HSV / LAB + foreground intensity)
    fg_bgr = crop_bgr[fg_bool]
    fg_rgb = fg_bgr[:, ::-1].astype(np.float32)
    hsv_img = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    fg_hsv = hsv_img[fg_bool].astype(np.float32)
    fg_gray = gray[fg_bool].astype(np.float32)

    mean_rgb = [round(float(v), 1) for v in fg_rgb.mean(axis=0)]
    std_rgb = [round(float(v), 1) for v in fg_rgb.std(axis=0)]
    mean_hsv = [round(float(v), 1) for v in fg_hsv.mean(axis=0)]

    subtype_note = None
    seal_subtype = None
    etype_u = str(element_type).upper()
    if etype_u in ("SEAL_OR_STAMP", "SEAL", "STAMP"):
        p90_sat = float(np.percentile(hsv_img[:, :, 1], 90))
        std_gray = float(np.std(gray))
        if p90_sat < 30.0 and std_gray < 28.0:
            seal_subtype = "dry_or_embossed_seal"
            subtype_note = "SEAL_OR_STAMP (dry/embossed seal appearance): low saturation/contrast; visible ink is not required and zero ink is not evidence of forgery."
        elif p90_sat >= 35.0 or fg_ratio >= 0.04:
            seal_subtype = "ink_stamp"
            subtype_note = "SEAL_OR_STAMP (inked stamp appearance): contour, circularity, and visible ink distribution measured."
        else:
            seal_subtype = "unknown"
            subtype_note = "Ambiguous SEAL_OR_STAMP subtype; general observable geometric and texture measurements reported."

    mean_w_px = round(float(widths.mean()), 2)
    min_w_px = round(float(widths.min()), 2)
    max_w_px = round(float(widths.max()), 2)
    std_w_px = round(float(widths.std()), 2)
    aspect_r = round(w / float(max(1, h)), 4)

    return {
        "element_id": element_id,
        "element_type": element_type,
        "status": "EVALUATED",
        "bbox_xyxy": bbox_xyxy,
        # Top-level flat measurement keys for direct frontend rendering
        "stroke_length_px": skel_len_px,
        "stroke_thickness_mean_px": mean_w_px,
        "stroke_thickness_min_px": min_w_px,
        "stroke_thickness_max_px": max_w_px,
        "stroke_thickness_std_px": std_w_px,
        "stroke_continuity": continuity,
        "foreground_ratio": fg_ratio,
        "ink_coverage_pct": round(fg_ratio * 100.0, 2),
        "circularity": circularity,
        "aspect_ratio": aspect_r,
        "edge_density": edge_density,
        "seal_subtype": seal_subtype,
        "crop_dimensions": {"width_px": w, "height_px": h, "aspect_ratio": aspect_r},
        "image_quality": {"laplacian_blur_var": round(blur_var, 2)},
        "stroke_characteristics": {
            "skeleton_length_px": skel_len_px,
            "stroke_width_min_px": min_w_px,
            "stroke_width_max_px": max_w_px,
            "stroke_width_mean_px": mean_w_px,
            "stroke_width_median_px": round(float(np.median(widths)), 2),
            "stroke_width_std_px": std_w_px,
            "stroke_continuity_px_per_cc": continuity,
            "endpoints_count": endpoints,
            "junctions_count": junctions,
            "connected_components": n_cc,
        },
        "geometric_characteristics": {
            "foreground_pixels": fg_pixels,
            "foreground_coverage_ratio": fg_ratio,
            "contour_length_px": contour_len,
            "solidity": solidity,
            "circularity": circularity,
            "edge_density": edge_density,
        },
        "visible_ink_characteristics": {
            "mean_rgb": mean_rgb,
            "std_rgb": std_rgb,
            "mean_hsv": mean_hsv,
            "foreground_intensity_mean": round(float(fg_gray.mean()), 2),
            "foreground_intensity_std": round(float(fg_gray.std()), 2),
            "scope_disclaimer": "Visible ink appearance from RGB/HSV pixel values only; does not establish chemical ink composition or pen pressure.",
        },
        "notes": subtype_note,
    }


def analyze_document_elements_forensics(
    img_bgr: Optional[np.ndarray],
    detections: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Run Stage 4B forensic measurement across all YOLO11n localized elements."""
    if img_bgr is None:
        return {"status": "NOT_EVALUATED", "elements_localized": len(detections), "elements_evaluated": 0, "elements": []}
    if not detections:
        return {"status": "NOT_APPLICABLE", "elements_localized": 0, "elements_evaluated": 0, "elements": []}

    h, w = img_bgr.shape[:2]
    results: List[Dict[str, Any]] = []
    counters: Dict[str, int] = {}
    for det in detections:
        box = det.get("bbox_xyxy") or det.get("box")
        if not box or len(box) != 4:
            continue
        x1, y1, x2, y2 = [max(0, int(v)) for v in box]
        x2, y2 = min(w, x2), min(h, y2)
        etype = str(det.get("label") or "element").upper()
        counters[etype] = counters.get(etype, 0) + 1
        eid = f"{etype.lower()}_{counters[etype]}"
        crop = img_bgr[y1:y2, x1:x2]
        res = analyze_element_crop(crop, element_type=etype, element_id=eid, bbox_xyxy=[x1, y1, x2, y2])
        res["localization_confidence"] = det.get("confidence")
        results.append(res)

    evaluated = sum(1 for r in results if r.get("status") == "EVALUATED")
    return {
        "status": "EVALUATED" if evaluated > 0 else "INCONCLUSIVE",
        "stage": "STAGE_4B_ELEMENT_FORENSIC_ANALYSIS",
        "method": "OpenCV + scikit-image morphological & visible ink analysis",
        "elements_localized": len(detections),
        "elements_evaluated": evaluated,
        "elements": results,
    }
