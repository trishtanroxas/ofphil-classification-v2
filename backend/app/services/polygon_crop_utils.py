"""
OpenCV Perspective-Transform Polygon & Rotated-Box Crop Utilities
for OFPHIL OCR Annotation System Upgrade (Backward-Compatible with Rectangles).
"""
from __future__ import annotations

import base64
import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


def order_quad_points(pts: List[List[float]]) -> np.ndarray:
    """Order 4 polygon points consistently as [top-left, top-right, bottom-right, bottom-left]."""
    arr = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = arr.sum(axis=1)
    diff = np.diff(arr, axis=1).reshape(-1)
    rect = np.zeros((4, 2), dtype=np.float32)
    rect[0] = arr[np.argmin(s)]      # top-left
    rect[2] = arr[np.argmax(s)]      # bottom-right
    rect[1] = arr[np.argmin(diff)]   # top-right
    rect[3] = arr[np.argmax(diff)]   # bottom-left
    return rect


def rect_to_polygon(x: float, y: float, w: float, h: float, angle_deg: float = 0.0) -> List[List[float]]:
    """Convert an axis-aligned or rotated bounding box into a 4-point polygon."""
    cx, cy = x + w / 2.0, y + h / 2.0
    hw, hh = w / 2.0, h / 2.0
    corners = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float32)
    if abs(angle_deg) > 1e-6:
        rad = math.radians(angle_deg)
        c, s = math.cos(rad), math.sin(rad)
        rot = np.array([[c, -s], [s, c]], dtype=np.float32)
        corners = corners @ rot.T
    corners[:, 0] += cx
    corners[:, 1] += cy
    return [[round(float(px), 2), round(float(py), 2)] for px, py in corners]


def polygon_to_bbox(pts: List[List[float]]) -> Tuple[float, float, float, float]:
    """Compute backward-compatible axis-aligned (x, y, w, h) from a 4-point polygon."""
    arr = np.asarray(pts, dtype=np.float32).reshape(-1, 2)
    x1, y1 = float(arr[:, 0].min()), float(arr[:, 1].min())
    x2, y2 = float(arr[:, 0].max()), float(arr[:, 1].max())
    return round(x1, 2), round(y1, 2), round(max(1.0, x2 - x1), 2), round(max(1.0, y2 - y1), 2)


def warp_polygon_crop(img_bgr: np.ndarray, pts: List[List[float]], pad_px: int = 2) -> np.ndarray:
    """
    Deskew a tilted 4-point polygon text region into a straight rectangular crop
    using cv2.getPerspectiveTransform() and cv2.warpPerspective(), preserving aspect ratio.
    """
    rect = order_quad_points(pts)
    tl, tr, br, bl = rect

    width_a = float(np.linalg.norm(br - bl))
    width_b = float(np.linalg.norm(tr - tl))
    max_w = max(8, int(round(max(width_a, width_b))))

    height_a = float(np.linalg.norm(tr - br))
    height_b = float(np.linalg.norm(tl - bl))
    max_h = max(8, int(round(max(height_a, height_b))))

    dst = np.array(
        [
            [pad_px, pad_px],
            [max_w + pad_px - 1, pad_px],
            [max_w + pad_px - 1, max_h + pad_px - 1],
            [pad_px, max_h + pad_px - 1],
        ],
        dtype=np.float32,
    )
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(
        img_bgr,
        M,
        (max_w + 2 * pad_px, max_h + 2 * pad_px),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return warped


def encode_crop_png_base64(crop_bgr: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", crop_bgr)
    if not ok:
        return ""
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def box_iou(b1: Tuple[float, float, float, float], b2: Tuple[float, float, float, float]) -> float:
    """IoU for (x, y, w, h) boxes to flag overlapping text regions."""
    x1, y1, w1, h1 = b1
    x2, y2, w2, h2 = b2
    ix1, iy1 = max(x1, x2), max(y1, y2)
    ix2, iy2 = min(x1 + w1, x2 + w2), min(y1 + h1, y2 + h2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    union = w1 * h1 + w2 * h2 - inter
    return inter / max(1e-6, union)


def flag_overlapping_boxes(boxes: List[Dict], iou_threshold: float = 0.20) -> List[Dict]:
    """Flag overlapping annotations without overwriting verified transcriptions."""
    rects = []
    for b in boxes:
        if b.get("polygon_points") and len(b["polygon_points"]) == 4:
            rects.append(polygon_to_bbox(b["polygon_points"]))
        else:
            rects.append((float(b.get("x", 0)), float(b.get("y", 0)), float(b.get("w", 1)), float(b.get("h", 1))))

    flagged = []
    for i, b in enumerate(boxes):
        overlaps = []
        for j in range(len(boxes)):
            if i != j and box_iou(rects[i], rects[j]) >= iou_threshold:
                overlaps.append(j)
        item = dict(b)
        item["overlap_flagged"] = len(overlaps) > 0
        item["overlapping_indices"] = overlaps
        flagged.append(item)
    return flagged
