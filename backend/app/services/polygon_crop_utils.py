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
    Deskew a 4-point OR 6-point polygon text/element region into a straight rectangular crop:
      - 4-point: standard cv2.getPerspectiveTransform() + cv2.warpPerspective().
      - 6-point [P1(TL), P2(TM), P3(TR), P4(BR), P5(BM), P6(BL)]: 2-segment piecewise
        perspective rectification (left quad [P1,P2,P5,P6] + right quad [P2,P3,P4,P5])
        preserving all 6 vertices without discarding any point.
      - Other N-point (>4): polygon masking & tight bounding crop preserving original pixels.
    """
    arr = np.asarray(pts, dtype=np.float32).reshape(-1, 2)
    n_pts = len(arr)

    if n_pts == 6:
        p1, p2, p3, p4, p5, p6 = arr
        w_left = max(4, int(round(max(float(np.linalg.norm(p2 - p1)), float(np.linalg.norm(p5 - p6))))))
        w_right = max(4, int(round(max(float(np.linalg.norm(p3 - p2)), float(np.linalg.norm(p4 - p5))))))
        h_all = max(
            8,
            int(round(max(
                float(np.linalg.norm(p6 - p1)),
                float(np.linalg.norm(p5 - p2)),
                float(np.linalg.norm(p4 - p3)),
            ))),
        )
        src_l = np.array([p1, p2, p5, p6], dtype=np.float32)
        dst_l = np.array([[0, 0], [w_left - 1, 0], [w_left - 1, h_all - 1], [0, h_all - 1]], dtype=np.float32)
        ml = cv2.getPerspectiveTransform(src_l, dst_l)
        crop_l = cv2.warpPerspective(img_bgr, ml, (w_left, h_all), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

        src_r = np.array([p2, p3, p4, p5], dtype=np.float32)
        dst_r = np.array([[0, 0], [w_right - 1, 0], [w_right - 1, h_all - 1], [0, h_all - 1]], dtype=np.float32)
        mr = cv2.getPerspectiveTransform(src_r, dst_r)
        crop_r = cv2.warpPerspective(img_bgr, mr, (w_right, h_all), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

        stitched = np.concatenate([crop_l, crop_r], axis=1)
        if pad_px > 0:
            stitched = cv2.copyMakeBorder(stitched, pad_px, pad_px, pad_px, pad_px, cv2.BORDER_REPLICATE)
        return stitched

    if n_pts != 4:
        ih, iw = img_bgr.shape[:2]
        x1 = max(0, int(math.floor(float(arr[:, 0].min()))) - pad_px)
        y1 = max(0, int(math.floor(float(arr[:, 1].min()))) - pad_px)
        x2 = min(iw, int(math.ceil(float(arr[:, 0].max()))) + pad_px)
        y2 = min(ih, int(math.ceil(float(arr[:, 1].max()))) + pad_px)
        crop = img_bgr[y1:y2, x1:x2].copy()
        if crop.size == 0:
            return img_bgr[:8, :8].copy()
        mask = np.zeros(crop.shape[:2], dtype=np.uint8)
        shifted = np.round(arr - np.array([[x1, y1]], dtype=np.float32)).astype(np.int32)
        cv2.fillPoly(mask, [shifted], 255)
        out = np.full_like(crop, 255)
        out[mask > 0] = crop[mask > 0]
        return out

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
        if b.get("polygon_points") and len(b["polygon_points"]) >= 4:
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
