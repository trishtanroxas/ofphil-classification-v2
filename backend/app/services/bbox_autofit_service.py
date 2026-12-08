"""OpenCV-based Auto-Fit Bounding Box refinement service for YOLO document elements.

Refines bounding boxes for SIGNATURE, SEAL_OR_STAMP, and LOGO strictly in
original-resolution image pixel coordinates using adaptive thresholding,
connected components, contour analysis, and edge detection.

No external trained models are used, and no locked test datasets are modified.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

YOLO_CLASS_MAP: Dict[str, int] = {
    "SIGNATURE": 0,
    "SEAL_OR_STAMP": 1,
    "LOGO": 2,
}


def normalize_yolo_class(box_type: str, label: str = "") -> str:
    """Map annotator box_type / label to one of the 3 YOLO classes."""
    bt = (box_type or "").strip().upper()
    lbl = (label or "").strip().lower()
    if bt == "SIGNATURE" or ("sign" in lbl and "name" not in lbl and "title" not in lbl):
        return "SIGNATURE"
    if bt in {"SEAL_OR_STAMP", "STAMP_OR_SEAL", "SEAL", "STAMP"} or "seal" in lbl or "stamp" in lbl:
        return "SEAL_OR_STAMP"
    if bt == "LOGO" or "logo" in lbl:
        return "LOGO"
    return bt or "SIGNATURE"


def to_yolo_normalized(
    x: float, y: float, w: float, h: float, img_w: int, img_h: int, yolo_class: str
) -> Dict[str, Any]:
    """Convert pixel bbox (x, y, w, h) to YOLO normalized format."""
    iw = max(1, int(img_w))
    ih = max(1, int(img_h))
    cx = max(0.0, min(1.0, (x + w / 2.0) / iw))
    cy = max(0.0, min(1.0, (y + h / 2.0) / ih))
    nw = max(0.0, min(1.0, w / iw))
    nh = max(0.0, min(1.0, h / ih))
    cls_id = YOLO_CLASS_MAP.get(yolo_class, 0)
    return {
        "class_id": cls_id,
        "class_name": yolo_class,
        "cx": round(cx, 6),
        "cy": round(cy, 6),
        "w": round(nw, 6),
        "h": round(nh, 6),
        "yolo_line": f"{cls_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}",
    }


def _estimate_paper_color(roi_bgr: np.ndarray) -> np.ndarray:
    """Estimate background paper color from the top-brightness quartile of pixels."""
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    thresh = np.percentile(gray, 80)
    bg_mask = gray >= thresh
    if np.count_nonzero(bg_mask) < 10:
        return np.median(roi_bgr.reshape(-1, 3), axis=0)
    return np.median(roi_bgr[bg_mask], axis=0)


def _build_foreground_mask(
    roi_bgr: np.ndarray,
    yolo_class: str,
    snap_edges: bool,
) -> np.ndarray:
    """Build a class-aware binary foreground mask inside the ROI."""
    h, w = roi_bgr.shape[:2]
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1]

    # Adaptive block size proportional to ROI but always odd and >= 11
    block_size = max(11, min(35, (min(h, w) // 4) | 1))
    if block_size % 2 == 0:
        block_size += 1

    # Light denoise to suppress scanner grain without erasing thin strokes
    blur = cv2.GaussianBlur(gray, (3, 3), 0)

    # Color distance from estimated paper background (captures blue/red/purple stamps & logos)
    paper_bgr = _estimate_paper_color(roi_bgr)
    color_dist = np.linalg.norm(roi_bgr.astype(np.float32) - paper_bgr.astype(np.float32), axis=2)

    if yolo_class == "SIGNATURE":
        # Sensitive adaptive threshold for faint pen strokes
        adapt = cv2.adaptiveThreshold(
            blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block_size, 7
        )
        # Edge detection for very faint strokes
        edges = cv2.Canny(blur, 35, 110)
        # Ink color mask (blue/dark ink)
        ink_mask = ((color_dist > 26.0) & (gray < 235)).astype(np.uint8) * 255
        mask = cv2.bitwise_or(adapt, cv2.bitwise_or(edges, ink_mask))
        # Connect slight gaps in cursive strokes unless strict edge-snapping is requested
        k = 2 if snap_edges else 3
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8), iterations=1)

    elif yolo_class == "SEAL_OR_STAMP":
        # Stamps often have faint colored ink (blue/red/purple) and circular/rectangular rings
        adapt = cv2.adaptiveThreshold(
            blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block_size, 6
        )
        color_mask = ((color_dist > 22.0) | (sat > 38)).astype(np.uint8) * 255
        edges = cv2.Canny(blur, 30, 100)
        mask = cv2.bitwise_or(adapt, cv2.bitwise_or(color_mask, edges))
        k = 3 if snap_edges else 5
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8), iterations=1)

    else:  # LOGO (and any other graphic element)
        adapt = cv2.adaptiveThreshold(
            blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block_size, 8
        )
        _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        color_mask = ((color_dist > 28.0) | (sat > 45)).astype(np.uint8) * 255
        edges = cv2.Canny(blur, 40, 120)
        mask = cv2.bitwise_or(adapt, cv2.bitwise_or(color_mask, edges))
        # Use Otsu only when contrast is meaningful
        if np.std(gray) > 18.0:
            mask = cv2.bitwise_or(mask, otsu)
        k = 2 if snap_edges else 4
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8), iterations=1)

    # Remove 1px isolated salt noise
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8), iterations=1)
    return mask


def _filter_components(
    mask: np.ndarray,
    yolo_class: str,
    snap_edges: bool,
) -> Tuple[Optional[Tuple[int, int, int, int]], List[str]]:
    """Filter connected components to exclude border-hugging noise, paper edges, and stray text."""
    h, w = mask.shape[:2]
    roi_area = max(1, h * w)
    warnings: List[str] = []

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if num_labels <= 1:
        return None, ["No foreground object detected inside bounding box; retained original box."]

    # Check if foreground floods >85% of ROI (e.g., dark photo background or inverted crop)
    fg_ratio = float(np.count_nonzero(mask)) / float(roi_area)
    if fg_ratio > 0.85:
        return None, ["Ambiguous high-density foreground (>85% of ROI); manual review recommended."]

    # Minimum component area to ignore speck noise
    min_area = max(3, int(roi_area * (0.0004 if yolo_class == "SIGNATURE" else 0.0008)))

    valid_comps: List[Tuple[int, int, int, int, int, float, float]] = []
    # Each entry: (x, y, cw, ch, area, cx, cy)
    for cid in range(1, num_labels):
        cx_box = int(stats[cid, cv2.CC_STAT_LEFT])
        cy_box = int(stats[cid, cv2.CC_STAT_TOP])
        cw = int(stats[cid, cv2.CC_STAT_WIDTH])
        ch = int(stats[cid, cv2.CC_STAT_HEIGHT])
        area = int(stats[cid, cv2.CC_STAT_AREA])
        if area < min_area:
            continue

        # Exclude thin full-width/full-height paper-edge or frame lines touching the ROI boundary
        touches_border = cx_box <= 1 or cy_box <= 1 or (cx_box + cw) >= (w - 1) or (cy_box + ch) >= (h - 1)
        is_thin_horiz = (cw > 0.88 * w) and (ch <= max(3, int(0.06 * h)))
        is_thin_vert = (ch > 0.88 * h) and (cw <= max(3, int(0.06 * w)))
        if touches_border and (is_thin_horiz or is_thin_vert):
            continue

        # Exclude tiny stray border-touching text fragments (< 1.5% area) near the outer 4% margin
        in_outer_margin = (
            (cx_box + cw < 0.06 * w)
            or (cx_box > 0.94 * w)
            or (cy_box + ch < 0.06 * h)
            or (cy_box > 0.94 * h)
        )
        if touches_border and in_outer_margin and area < 0.015 * roi_area:
            continue

        valid_comps.append((cx_box, cy_box, cw, ch, area, float(centroids[cid][0]), float(centroids[cid][1])))

    if not valid_comps:
        return None, ["Only border/noise components found; retained original box for manual review."]

    # Compute union of kept components; for LOGO/SEAL_OR_STAMP, keep components within
    # a reasonable proximity of the core cluster so integrated logo text is preserved
    # while distant unrelated corner text is excluded.
    if len(valid_comps) > 1 and yolo_class in {"LOGO", "SEAL_OR_STAMP"}:
        # Sort by area descending; largest component anchors the core
        valid_comps.sort(key=lambda c: c[4], reverse=True)
        largest = valid_comps[0]
        core_x1, core_y1 = largest[0], largest[1]
        core_x2, core_y2 = largest[0] + largest[2], largest[1] + largest[3]
        # Allow components within 25% of ROI dimension from the core (keeps integrated logo text)
        max_gap_x = max(12.0, 0.25 * w)
        max_gap_y = max(12.0, 0.25 * h)
        kept = [largest]
        for comp in valid_comps[1:]:
            x1, y1, cw, ch, area, _, _ = comp
            x2, y2 = x1 + cw, y1 + ch
            dx = max(0.0, max(core_x1 - x2, x1 - core_x2))
            dy = max(0.0, max(core_y1 - y2, y1 - core_y2))
            if dx <= max_gap_x and dy <= max_gap_y:
                kept.append(comp)
                core_x1 = min(core_x1, x1)
                core_y1 = min(core_y1, y1)
                core_x2 = max(core_x2, x2)
                core_y2 = max(core_y2, y2)
        valid_comps = kept

    # Union bounding box in ROI coordinates
    rx1 = min(c[0] for c in valid_comps)
    ry1 = min(c[1] for c in valid_comps)
    rx2 = max(c[0] + c[2] for c in valid_comps)
    ry2 = max(c[1] + c[3] for c in valid_comps)

    # Optional contour-based edge snapping refinement
    if snap_edges:
        sub_mask = np.zeros_like(mask)
        for x1, y1, cw, ch, _, _, _ in valid_comps:
            sub_mask[y1 : y1 + ch, x1 : x1 + cw] = mask[y1 : y1 + ch, x1 : x1 + cw]
        contours, _ = cv2.findContours(sub_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            all_pts = np.vstack(contours)
            cx_s, cy_s, cw_s, ch_s = cv2.boundingRect(all_pts)
            rx1, ry1, rx2, ry2 = cx_s, cy_s, cx_s + cw_s, cy_s + ch_s

    rw = rx2 - rx1
    rh = ry2 - ry1
    if rw < 4 or rh < 4:
        return None, ["Refined bounding box collapsed below 4px; retained original box for manual review."]

    refined_area = rw * rh
    if refined_area < 0.03 * roi_area:
        return None, ["Refined region is <3% of original box (possible faint object); retained original box."]

    return (rx1, ry1, rw, rh), warnings


def autofit_single_box(
    img_bgr: np.ndarray,
    box: Dict[str, Any],
    padding_px: int = 2,
    snap_edges: bool = True,
) -> Dict[str, Any]:
    """Refine a single bounding box in original-resolution image coordinates.

    Returns a dictionary containing original and refined pixel coordinates,
    YOLO normalized coordinates, status ('refined' | 'unchanged' | 'manual_review'),
    and any manual-review warnings.
    """
    img_h, img_w = img_bgr.shape[:2]
    pad = max(0, min(10, int(round(padding_px))))

    orig_x = float(box.get("x", 0.0))
    orig_y = float(box.get("y", 0.0))
    orig_w = float(box.get("w", 0.0))
    orig_h = float(box.get("h", 0.0))
    box_type = str(box.get("box_type", "SIGNATURE") or "SIGNATURE")
    label = str(box.get("label", "") or "")
    yolo_class = normalize_yolo_class(box_type, label)

    # Clamp ROI to original image bounds
    x1 = max(0, min(img_w - 1, int(np.floor(orig_x))))
    y1 = max(0, min(img_h - 1, int(np.floor(orig_y))))
    x2 = max(x1 + 1, min(img_w, int(np.ceil(orig_x + orig_w))))
    y2 = max(y1 + 1, min(img_h, int(np.ceil(orig_y + orig_h))))

    orig_yolo = to_yolo_normalized(orig_x, orig_y, orig_w, orig_h, img_w, img_h, yolo_class)

    if (x2 - x1) < 4 or (y2 - y1) < 4:
        return {
            "status": "manual_review",
            "retained_original": True,
            "warning": "Bounding box is too small (<4px) for automatic fitting; retained original.",
            "yolo_class": yolo_class,
            "original_box": {"x": orig_x, "y": orig_y, "w": orig_w, "h": orig_h},
            "refined_box": {"x": orig_x, "y": orig_y, "w": orig_w, "h": orig_h},
            "original_yolo": orig_yolo,
            "refined_yolo": orig_yolo,
            "padding_px": pad,
            "snap_edges": snap_edges,
            "image_width": img_w,
            "image_height": img_h,
        }

    roi_bgr = img_bgr[y1:y2, x1:x2]
    mask = _build_foreground_mask(roi_bgr, yolo_class=yolo_class, snap_edges=snap_edges)
    bounds, warnings = _filter_components(mask, yolo_class=yolo_class, snap_edges=snap_edges)

    if bounds is None:
        return {
            "status": "manual_review",
            "retained_original": True,
            "warning": warnings[0] if warnings else "Ambiguous object boundary; retained original box.",
            "yolo_class": yolo_class,
            "original_box": {"x": orig_x, "y": orig_y, "w": orig_w, "h": orig_h},
            "refined_box": {"x": orig_x, "y": orig_y, "w": orig_w, "h": orig_h},
            "original_yolo": orig_yolo,
            "refined_yolo": orig_yolo,
            "padding_px": pad,
            "snap_edges": snap_edges,
            "image_width": img_w,
            "image_height": img_h,
        }

    rx, ry, rw, rh = bounds
    # Map back to original-resolution image coordinates and apply adjustable padding
    new_x1 = max(0, x1 + rx - pad)
    new_y1 = max(0, y1 + ry - pad)
    new_x2 = min(img_w, x1 + rx + rw + pad)
    new_y2 = min(img_h, y1 + ry + rh + pad)

    new_x = float(new_x1)
    new_y = float(new_y1)
    new_w = float(max(1, new_x2 - new_x1))
    new_h = float(max(1, new_y2 - new_y1))

    changed = (
        abs(new_x - orig_x) >= 1.0
        or abs(new_y - orig_y) >= 1.0
        or abs(new_w - orig_w) >= 1.0
        or abs(new_h - orig_h) >= 1.0
    )

    refined_yolo = to_yolo_normalized(new_x, new_y, new_w, new_h, img_w, img_h, yolo_class)

    return {
        "status": "refined" if changed else "unchanged",
        "retained_original": not changed,
        "warning": warnings[0] if warnings else None,
        "yolo_class": yolo_class,
        "original_box": {"x": orig_x, "y": orig_y, "w": orig_w, "h": orig_h},
        "refined_box": {"x": new_x, "y": new_y, "w": new_w, "h": new_h},
        "original_yolo": orig_yolo,
        "refined_yolo": refined_yolo,
        "padding_px": pad,
        "snap_edges": snap_edges,
        "image_width": img_w,
        "image_height": img_h,
    }


def autofit_all_boxes(
    img_bgr: np.ndarray,
    boxes: List[Dict[str, Any]],
    padding_px: int = 2,
    snap_edges: bool = True,
) -> Dict[str, Any]:
    """Refine a list of bounding boxes in original-resolution image coordinates."""
    results: List[Dict[str, Any]] = []
    refined_count = 0
    manual_review_count = 0
    unchanged_count = 0

    for idx, box in enumerate(boxes):
        res = autofit_single_box(img_bgr, box, padding_px=padding_px, snap_edges=snap_edges)
        res["index"] = idx
        results.append(res)
        if res["status"] == "refined":
            refined_count += 1
        elif res["status"] == "manual_review":
            manual_review_count += 1
        else:
            unchanged_count += 1

    return {
        "status": "ok",
        "total_boxes": len(boxes),
        "refined_count": refined_count,
        "unchanged_count": unchanged_count,
        "manual_review_count": manual_review_count,
        "padding_px": max(0, min(10, int(round(padding_px)))),
        "snap_edges": snap_edges,
        "results": results,
    }
