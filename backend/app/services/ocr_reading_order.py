"""
Spatial Reading-Order Sorting for OCR Detections (EasyOCR / RapidOCR / PaddleOCR).

Fixes word-order reversals caused by arbitrary detector output ordering (e.g.,
"Barangay Punong" -> "Punong Barangay", "of May 2025 19th day" -> "19th day of May 2025"):
- Clusters tokens into text lines (preserving superscript ordinal suffixes like st/nd/rd/th).
- Sorts text lines top-to-bottom.
- Sorts words left-to-right within each line.
- Attaches superscript ordinal suffixes directly to their preceding number.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

_ORDINAL_SUFFIX_RE = re.compile(r"^(st|nd|rd|th)$", re.IGNORECASE)
_TRAILING_DIGIT_RE = re.compile(r"\d$")


def _extract_box_metrics(bbox: Any) -> Tuple[float, float, float, float, float, float]:
    """Return (x_min, y_min, x_max, y_max, y_mid, h) from a 4-point polygon or [x1,y1,x2,y2]."""
    arr = np.asarray(bbox, dtype=np.float32).reshape(-1, 2)
    x_min = float(arr[:, 0].min())
    x_max = float(arr[:, 0].max())
    y_min = float(arr[:, 1].min())
    y_max = float(arr[:, 1].max())
    y_mid = 0.5 * (y_min + y_max)
    h = max(1.0, y_max - y_min)
    return x_min, y_min, x_max, y_max, y_mid, h


def sort_ocr_detections_reading_order(
    detections: Sequence[Tuple[Any, str, float]],
) -> Tuple[str, float, int, List[str]]:
    """
    Sort raw OCR detections ``[(bbox, text, conf), ...]`` into proper spatial reading order.

    Returns ``(combined_text, avg_confidence, line_count, sorted_lines)``.
    """
    items: List[Dict[str, Any]] = []
    for det in detections or []:
        if len(det) < 3:
            continue
        bbox, raw_text, conf = det[0], det[1], det[2]
        text = str(raw_text).strip()
        if not text:
            continue
        x_min, y_min, x_max, y_max, y_mid, h = _extract_box_metrics(bbox)
        items.append({
            "text": text,
            "conf": float(conf),
            "x_min": x_min,
            "y_min": y_min,
            "x_max": x_max,
            "y_max": y_max,
            "y_mid": y_mid,
            "h": h,
            "is_ordinal": bool(_ORDINAL_SUFFIX_RE.match(text)),
        })

    if not items:
        return "", 0.0, 0, []

    # Sort initially by y_mid then x_min for deterministic line clustering
    items.sort(key=lambda it: (it["y_mid"], it["x_min"]))

    # Cluster into horizontal text lines
    lines: List[List[Dict[str, Any]]] = []
    for it in items:
        placed = False
        for line in lines:
            l_ymin = min(t["y_min"] for t in line)
            l_ymax = max(t["y_max"] for t in line)
            l_h = max(1.0, l_ymax - l_ymin)
            l_ymid = 0.5 * (l_ymin + l_ymax)

            overlap = min(it["y_max"], l_ymax) - max(it["y_min"], l_ymin)
            min_h = min(it["h"], l_h)

            # Standard vertical overlap check OR superscript ordinal suffix sitting in upper band
            same_line = overlap >= 0.35 * min_h
            if not same_line and it["is_ordinal"]:
                if (it["y_max"] >= l_ymin - 0.30 * l_h) and (it["y_min"] <= l_ymid + 0.15 * l_h):
                    same_line = True

            if same_line:
                line.append(it)
                placed = True
                break
        if not placed:
            lines.append([it])

    # Sort lines top-to-bottom by average y_mid
    lines.sort(key=lambda ln: float(sum(t["y_mid"] for t in ln) / len(ln)))

    # Within each line, sort left-to-right by x_min and attach superscript ordinals
    sorted_line_texts: List[str] = []
    all_confs: List[float] = []
    for line in lines:
        line.sort(key=lambda t: t["x_min"])
        parts: List[str] = []
        prev_item: Dict[str, Any] | None = None
        for tok in line:
            all_confs.append(tok["conf"])
            if (
                prev_item is not None
                and tok["is_ordinal"]
                and _TRAILING_DIGIT_RE.search(prev_item["text"])
                and (tok["x_min"] - prev_item["x_max"]) <= max(12.0, 0.75 * prev_item["h"])
            ):
                parts[-1] = parts[-1] + tok["text"]
            else:
                parts.append(tok["text"])
            prev_item = tok
        sorted_line_texts.append(" ".join(parts))

    combined = " ".join(sorted_line_texts)
    avg_conf = float(sum(all_confs) / len(all_confs)) if all_confs else 0.0
    return combined, avg_conf, len(sorted_line_texts), sorted_line_texts


def reconstruct_layout_aware_reading_order(
    detections: Sequence[Tuple[Any, str, float]],
) -> str:
    """Layout-aware reading order separating header, main body, and left sidebar columns."""
    if not detections:
        return ""
    metrics = []
    for det in detections:
        if len(det) < 3 or not str(det[1]).strip():
            continue
        x_min, y_min, x_max, y_max, y_mid, h = _extract_box_metrics(det[0])
        metrics.append((det, x_min, y_min, x_max, y_max))
    if not metrics:
        return ""

    page_w = max(m[3] for m in metrics)
    page_h = max(m[4] for m in metrics)
    if page_w <= 0 or page_h <= 0:
        return sort_ocr_detections_reading_order(detections)[0]

    header_dets, sidebar_dets, body_dets = [], [], []
    for det, x_min, y_min, x_max, _ in metrics:
        if y_min < 0.16 * page_h:
            header_dets.append(det)
        elif x_max < 0.34 * page_w:
            sidebar_dets.append(det)
        else:
            body_dets.append(det)

    # Only separate sidebar if both sidebar (>=3 boxes) and main body (>=3 boxes) are substantial
    if len(sidebar_dets) >= 3 and len(body_dets) >= 3:
        parts = []
        if header_dets:
            parts.append(sort_ocr_detections_reading_order(header_dets)[0])
        parts.append(sort_ocr_detections_reading_order(body_dets)[0])
        parts.append("[Sidebar]\n" + sort_ocr_detections_reading_order(sidebar_dets)[0])
        return "\n\n".join(p for p in parts if p.strip())

    return sort_ocr_detections_reading_order(detections)[0]
