"""
Automatic Multiline Text-Line Detection, Splitting & Transcription Validation
for the OFPHIL OCR Annotator.

Prevents multiline crops and literal ``\\n`` / newline transcriptions from
contaminating the single-line CTC PaddleOCR recognition dataset.
"""
from __future__ import annotations

import logging
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from app.services import polygon_crop_utils as pcu

logger = logging.getLogger(__name__)

# Non-recognition / graphical box types that do not go into single-line CTC recognition
NON_RECOGNITION_BOX_TYPES = {
    "SIGNATURE",
    "SEAL",
    "STAMP",
    "STAMP_OR_SEAL",
    "LOGO",
    "THUMBMARK",
    "CHECKMARK_OR_CHECKBOX",
}

# Literal backslash-n (\n, \r\n, \r) OR actual newline/carriage-return characters
_MULTILINE_RE = re.compile(r"(\\r\\n|\\n|\\r|\r\n|\n|\r)")

# Lazy-loaded PaddleOCR text detector singleton
_PADDLE_DETECTOR: Any = None
_PADDLE_DETECTOR_INIT_FAILED = False


def has_multiline_transcription(text: Optional[str]) -> bool:
    """Return True if *text* contains actual newlines or literal ``\\n`` / ``\\r`` sequences."""
    if not text:
        return False
    return bool(_MULTILINE_RE.search(str(text)))


def split_transcription_lines(text: Optional[str]) -> List[str]:
    """Split a transcription on both actual newlines and literal ``\\n`` sequences."""
    if not text:
        return []
    raw = str(text)
    normalized = raw.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\r", "\n")
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    return [line.strip() for line in normalized.split("\n") if line.strip()]


def validate_single_line_transcription(
    text: Optional[str],
    box_type: str = "FORM_SECTION",
) -> Dict[str, Any]:
    """Validate a single-line recognition annotation's transcription.

    Returns a structured dict with ``is_valid``, ``is_multiline``,
    ``has_literal_newline``, ``has_actual_newline``, ``line_count``, and ``reason``.
    """
    raw = "" if text is None else str(text)
    btype = (box_type or "FORM_SECTION").strip().upper()
    if btype in NON_RECOGNITION_BOX_TYPES:
        return {
            "is_valid": True,
            "is_multiline": False,
            "has_literal_newline": False,
            "has_actual_newline": False,
            "line_count": 1 if raw.strip() else 0,
            "reason": "",
        }

    has_literal = ("\\n" in raw) or ("\\r" in raw)
    has_actual = ("\n" in raw) or ("\r" in raw)
    is_ml = has_literal or has_actual
    lines = split_transcription_lines(raw) if is_ml else ([raw.strip()] if raw.strip() else [])

    reason = ""
    if is_ml:
        kinds = []
        if has_literal:
            kinds.append("literal '\\n'")
        if has_actual:
            kinds.append("newline character")
        reason = (
            f"Multiline transcription detected ({' and '.join(kinds)}, {len(lines)} line(s)). "
            "Single-line CTC recognition requires one text line per annotation; use Auto Split Lines (Alt+S)."
        )

    return {
        "is_valid": not is_ml,
        "is_multiline": is_ml,
        "has_literal_newline": has_literal,
        "has_actual_newline": has_actual,
        "line_count": len(lines),
        "reason": reason,
    }


def _get_paddle_text_detector() -> Any:
    """Lazy-load PaddleOCR text detector (supports PaddleOCR 3.x and 2.x)."""
    global _PADDLE_DETECTOR, _PADDLE_DETECTOR_INIT_FAILED
    if _PADDLE_DETECTOR is not None:
        return _PADDLE_DETECTOR
    if _PADDLE_DETECTOR_INIT_FAILED:
        return None

    try:
        # PaddleOCR 3.x lightweight TextDetection API
        from paddleocr import TextDetection  # type: ignore[import-not-found]

        _PADDLE_DETECTOR = ("v3_det", TextDetection())
        return _PADDLE_DETECTOR
    except Exception:
        pass

    try:
        # PaddleOCR 2.x API
        from paddleocr import PaddleOCR  # type: ignore[import-not-found]

        _PADDLE_DETECTOR = (
            "v2_det",
            PaddleOCR(use_angle_cls=False, lang="en", det=True, rec=False, show_log=False),
        )
        return _PADDLE_DETECTOR
    except Exception as exc:
        logger.warning("PaddleOCR text detector unavailable, falling back to OpenCV line detector: %s", exc)
        _PADDLE_DETECTOR_INIT_FAILED = True
        return None


def _run_paddle_det_on_crop(crop_bgr: np.ndarray) -> List[np.ndarray]:
    """Run PaddleOCR text detection on a deskewed crop and return list of (4, 2) float32 quads."""
    detector = _get_paddle_text_detector()
    if detector is None:
        return []

    mode, engine = detector
    quads: List[np.ndarray] = []
    try:
        if mode == "v3_det":
            results = engine.predict(crop_bgr)
            for res in results or []:
                polys = None
                if isinstance(res, dict):
                    polys = res.get("dt_polys")
                elif hasattr(res, "get"):
                    polys = res.get("dt_polys")
                elif hasattr(res, "dt_polys"):
                    polys = res.dt_polys
                if polys is not None:
                    for poly in polys:
                        arr = np.asarray(poly, dtype=np.float32).reshape(-1, 2)
                        if arr.shape[0] == 4:
                            quads.append(pcu.order_quad_points(arr.tolist()))
        else:
            # PaddleOCR 2.x: ocr(img, det=True, rec=False, cls=False)
            results = engine.ocr(crop_bgr, det=True, rec=False, cls=False)
            lines = results[0] if (results and isinstance(results[0], list)) else []
            for poly in lines or []:
                arr = np.asarray(poly, dtype=np.float32).reshape(-1, 2)
                if arr.shape[0] == 4:
                    quads.append(pcu.order_quad_points(arr.tolist()))
    except Exception as exc:
        logger.warning("PaddleOCR text detection failed on crop: %s", exc)
        return []

    return quads


def _detect_lines_opencv_fallback(crop_bgr: np.ndarray) -> List[np.ndarray]:
    """Fallback text-line detector using adaptive thresholding + horizontal projection & contours.

    Detects actual text-line boundaries (never naive equal-height slicing).
    """
    ch, cw = crop_bgr.shape[:2]
    if ch < 8 or cw < 8:
        return []

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    # Remove light background noise
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    binary = cv2.adaptiveThreshold(
        blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 8
    )

    # Clear 1px border to avoid border-replication artifacts
    binary[0, :] = 0
    binary[-1, :] = 0
    binary[:, 0] = 0
    binary[:, -1] = 0

    # Horizontal projection profile to find distinct text-line bands
    row_sums = (binary > 0).sum(axis=1)
    min_row_pixels = max(2, int(cw * 0.015))
    in_line = False
    bands: List[Tuple[int, int]] = []
    start_y = 0
    for y_idx, val in enumerate(row_sums):
        if val >= min_row_pixels and not in_line:
            in_line = True
            start_y = y_idx
        elif val < min_row_pixels and in_line:
            in_line = False
            if y_idx - start_y >= 5:
                bands.append((start_y, y_idx))
    if in_line and (ch - start_y) >= 5:
        bands.append((start_y, ch))

    # Merge bands separated by tiny vertical gaps (e.g. dotted i / diacritics)
    merged_bands: List[Tuple[int, int]] = []
    for y1, y2 in bands:
        if merged_bands and (y1 - merged_bands[-1][1]) <= max(2, int(ch * 0.02)):
            merged_bands[-1] = (merged_bands[-1][0], y2)
        else:
            merged_bands.append((y1, y2))

    quads: List[np.ndarray] = []
    for y1, y2 in merged_bands:
        band = binary[y1:y2, :]
        col_sums = (band > 0).sum(axis=0)
        xs = np.where(col_sums > 0)[0]
        if len(xs) == 0:
            continue
        x1 = max(0, int(xs[0]) - 2)
        x2 = min(cw - 1, int(xs[-1]) + 2)
        if (x2 - x1) < 6 or (y2 - y1) < 5:
            continue
        py1 = max(0, y1 - 1)
        py2 = min(ch - 1, y2 + 1)
        quad = np.array(
            [[x1, py1], [x2, py1], [x2, py2], [x1, py2]],
            dtype=np.float32,
        )
        quads.append(quad)

    return quads


def _merge_same_line_quads(quads: List[np.ndarray]) -> List[np.ndarray]:
    """Merge horizontally adjacent word/segment detections that belong to the same text line."""
    if len(quads) <= 1:
        return quads

    items = []
    for q in quads:
        ys = q[:, 1]
        xs = q[:, 0]
        y_min, y_max = float(ys.min()), float(ys.max())
        x_min, x_max = float(xs.min()), float(xs.max())
        items.append({
            "quad": q,
            "y_min": y_min,
            "y_max": y_max,
            "y_mid": 0.5 * (y_min + y_max),
            "h": max(1.0, y_max - y_min),
            "x_min": x_min,
            "x_max": x_max,
        })

    # Sort top-to-bottom, then left-to-right
    items.sort(key=lambda it: (it["y_mid"], it["x_min"]))

    groups: List[List[Dict[str, Any]]] = []
    for it in items:
        placed = False
        for grp in groups:
            # Compare vertical overlap with group's average y-span
            g_ymin = min(g["y_min"] for g in grp)
            g_ymax = max(g["y_max"] for g in grp)
            g_h = max(1.0, g_ymax - g_ymin)
            overlap = min(it["y_max"], g_ymax) - max(it["y_min"], g_ymin)
            min_h = min(it["h"], g_h)
            if overlap >= 0.45 * min_h:
                grp.append(it)
                placed = True
                break
        if not placed:
            groups.append([it])

    merged: List[np.ndarray] = []
    for grp in groups:
        if len(grp) == 1:
            merged.append(grp[0]["quad"])
        else:
            all_pts = np.vstack([g["quad"] for g in grp]).astype(np.float32)
            # Fit minimum-area rotated rect to preserve slight line tilt
            rect = cv2.minAreaRect(all_pts)
            box = cv2.boxPoints(rect)
            merged.append(pcu.order_quad_points(box.tolist()))

    # Final sort top-to-bottom
    merged.sort(key=lambda q: float(q[:, 1].mean()))
    return merged


def _classify_line_modality(
    line_crop_bgr: np.ndarray,
    parent_box_type: str = "FORM_SECTION",
) -> Tuple[str, str]:
    """Estimate whether a detected text line is 'printed' or 'handwritten'.

    Returns ``(text_modality, suggested_box_type)``.
    """
    parent_bt = (parent_box_type or "FORM_SECTION").strip().upper()
    if line_crop_bgr is None or line_crop_bgr.size == 0:
        mod = "handwritten" if parent_bt == "HANDWRITTEN_ENTRY" else "printed"
        return mod, ("HANDWRITTEN_ENTRY" if mod == "handwritten" else parent_bt)

    gray = cv2.cvtColor(line_crop_bgr, cv2.COLOR_BGR2GRAY)
    ch, cw = gray.shape[:2]
    if ch < 8 or cw < 12:
        mod = "handwritten" if parent_bt == "HANDWRITTEN_ENTRY" else "printed"
        return mod, ("HANDWRITTEN_ENTRY" if mod == "handwritten" else parent_bt)

    binary = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 8
    )
    # Heuristic: printed text has uniform character heights and regular horizontal baseline;
    # handwritten text tends to have higher height variance among connected components.
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    heights = []
    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        comp_h = stats[i, cv2.CC_STAT_HEIGHT]
        if area >= 8 and comp_h >= 4:
            heights.append(float(comp_h))

    if len(heights) >= 4:
        arr = np.asarray(heights, dtype=np.float32)
        cv_ratio = float(arr.std() / max(1.0, arr.mean()))
        # High height variance suggests handwritten strokes
        if cv_ratio > 0.42:
            return "handwritten", "HANDWRITTEN_ENTRY"
        if cv_ratio < 0.26:
            return "printed", (parent_bt if parent_bt != "HANDWRITTEN_ENTRY" else "FORM_SECTION")

    mod = "handwritten" if parent_bt == "HANDWRITTEN_ENTRY" else "printed"
    return mod, ("HANDWRITTEN_ENTRY" if mod == "handwritten" else parent_bt)


def _compute_warp_and_inverse(
    img_bgr: np.ndarray,
    pts: Sequence[Sequence[float]],
    pad_px: int = 4,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Warp polygon region to a straight crop and return ``(warped_crop, M, M_inv)``."""
    rect = pcu.order_quad_points([list(p) for p in pts])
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
    M_inv = cv2.getPerspectiveTransform(dst, rect)
    warped = cv2.warpPerspective(
        img_bgr,
        M,
        (max_w + 2 * pad_px, max_h + 2 * pad_px),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return warped, M, M_inv


def _quad_orientation_deg(quad: np.ndarray) -> float:
    """Estimate top-edge orientation angle in degrees for a 4-point quad."""
    tl, tr = quad[0], quad[1]
    dx = float(tr[0] - tl[0])
    dy = float(tr[1] - tl[1])
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return 0.0
    return round(math.degrees(math.atan2(dy, dx)), 2)


def detect_and_split_text_lines(
    img_bgr: np.ndarray,
    box: Dict[str, Any],
    *,
    use_paddle: bool = True,
    include_previews: bool = True,
) -> Dict[str, Any]:
    """Detect text lines inside a rectangular, rotated, or 4-point polygon annotation.

    Maps each detected line back to original image coordinates via inverse homography,
    preserving original orientation and applying independent perspective correction
    (``warp_polygon_crop``) to each line.
    """
    img_h, img_w = img_bgr.shape[:2]
    rotation_angle = float(box.get("rotation_angle") or 0.0)
    poly_pts = box.get("polygon_points")

    if poly_pts and len(poly_pts) == 4:
        src_pts = pcu.order_quad_points(poly_pts).tolist()
    else:
        x = float(box.get("x", box.get("bbox_x", 0)))
        y = float(box.get("y", box.get("bbox_y", 0)))
        w = max(1.0, float(box.get("w", box.get("bbox_width", 1))))
        h = max(1.0, float(box.get("h", box.get("bbox_height", 1))))
        src_pts = pcu.rect_to_polygon(x, y, w, h, rotation_angle)

    warped, _M, M_inv = _compute_warp_and_inverse(img_bgr, src_pts, pad_px=4)

    detector_used = "paddleocr"
    raw_quads: List[np.ndarray] = []
    if use_paddle:
        raw_quads = _run_paddle_det_on_crop(warped)
    if not raw_quads:
        detector_used = "opencv_fallback"
        raw_quads = _detect_lines_opencv_fallback(warped)

    line_quads = _merge_same_line_quads(raw_quads)

    # Transcription validation & line-alignment reuse
    orig_text = str(box.get("text", box.get("transcription_text", "")) or "")
    orig_label = str(box.get("label", box.get("label_name", "unlabeled")) or "unlabeled")
    orig_box_type = str(box.get("box_type", "FORM_SECTION") or "FORM_SECTION")
    orig_notes = str(box.get("notes", box.get("transcription_quality_notes", "")) or "")

    trans_validation = validate_single_line_transcription(orig_text, orig_box_type)
    source_lines = split_transcription_lines(orig_text)
    can_reuse_transcription = (
        len(line_quads) > 0
        and len(source_lines) == len(line_quads)
    )

    split_boxes: List[Dict[str, Any]] = []
    for idx, q_crop in enumerate(line_quads):
        # Map 4-point quad from deskewed crop back to original image space
        pts_in = q_crop.reshape(-1, 1, 2).astype(np.float32)
        pts_orig = cv2.perspectiveTransform(pts_in, M_inv).reshape(4, 2)
        # Clamp to image bounds
        pts_orig[:, 0] = np.clip(pts_orig[:, 0], 0, max(0, img_w - 1))
        pts_orig[:, 1] = np.clip(pts_orig[:, 1], 0, max(0, img_h - 1))
        ordered_orig = pcu.order_quad_points(pts_orig.tolist())

        bx, by, bw, bh = pcu.polygon_to_bbox(ordered_orig.tolist())
        line_angle = _quad_orientation_deg(ordered_orig)

        # Independent perspective correction per line
        line_crop = pcu.warp_polygon_crop(img_bgr, ordered_orig.tolist(), pad_px=2)
        modality, suggested_bt = _classify_line_modality(line_crop, orig_box_type)

        # Reuse verified transcription only when line alignment is confirmed
        line_text = source_lines[idx] if can_reuse_transcription else ""
        entry: Dict[str, Any] = {
            "x": round(bx, 2),
            "y": round(by, 2),
            "w": round(bw, 2),
            "h": round(bh, 2),
            "polygon_points": [[round(float(px), 2), round(float(py), 2)] for px, py in ordered_orig],
            "rotation_angle": line_angle,
            "label": orig_label,
            "box_type": suggested_bt,
            "text_modality": modality,
            "text": line_text,
            "notes": orig_notes,
            "image_width": int(img_w),
            "image_height": int(img_h),
            "line_index": idx,
            "transcription_aligned": can_reuse_transcription,
        }
        if include_previews:
            entry["crop_base64"] = pcu.encode_crop_png_base64(line_crop)
            entry["crop_width"] = int(line_crop.shape[1])
            entry["crop_height"] = int(line_crop.shape[0])
        split_boxes.append(entry)

    is_multiline_crop = len(split_boxes) > 1
    warning = ""
    if is_multiline_crop:
        warning = (
            f"Detected {len(split_boxes)} text lines inside this annotation. "
            "Use Auto Split Lines (Alt+S) to split into single-line recognition crops."
        )
    elif trans_validation["is_multiline"]:
        warning = trans_validation["reason"]

    return {
        "status": "ok",
        "detector_used": detector_used,
        "line_count": len(split_boxes),
        "is_multiline": is_multiline_crop or trans_validation["is_multiline"],
        "is_multiline_crop": is_multiline_crop,
        "warning": warning,
        "transcription_validation": trans_validation,
        "transcription_aligned": can_reuse_transcription,
        "lines": split_boxes,
    }
