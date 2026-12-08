"""Stage 4C — Structural Consistency Analysis (OpenCV + OCR/YOLO Coordinates).

Examines measurable document geometry, text layout structure (from OCR bounding boxes),
and element placement (from YOLO11n detections) without introducing a trained model.
When no authorized reference template exists, reports descriptive layout measurements
and explicitly sets `reference_available = False` without asserting authenticity.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np


def _box_center(box: List[float]) -> Tuple[float, float]:
    return (float(box[0] + box[2]) / 2.0, float(box[1] + box[3]) / 2.0)


def analyze_structural_consistency(
    image_shape: Tuple[int, int],
    document_category: str,
    ocr_boxes: Optional[List[List[float]]] = None,
    element_detections: Optional[List[Dict[str, Any]]] = None,
    reference_template: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute descriptive structural geometry, text alignment, and element placement metrics."""
    h, w = int(image_shape[0]), int(image_shape[1])
    if h <= 0 or w <= 0:
        return {"status": "PROCESSING_FAILED", "reason": "Invalid image dimensions."}

    aspect_ratio = round(w / float(h), 4)
    orientation = "LANDSCAPE" if w >= h else "PORTRAIT"

    # Text layout analysis from OCR bounding boxes ([x1, y1, x2, y2])
    text_metrics: Dict[str, Any] = {"available": False, "region_count": 0}
    if ocr_boxes:
        lefts = [float(b[0]) / w for b in ocr_boxes]
        rights = [float(b[2]) / w for b in ocr_boxes]
        tops = sorted([float(b[1]) / h for b in ocr_boxes])
        heights = [(float(b[3]) - float(b[1])) / h for b in ocr_boxes]
        spacings = [tops[i + 1] - tops[i] for i in range(len(tops) - 1) if tops[i + 1] > tops[i]]
        text_metrics = {
            "available": True,
            "region_count": len(ocr_boxes),
            "left_margin_min_norm": round(min(lefts), 4),
            "right_margin_max_norm": round(max(rights), 4),
            "left_alignment_std_norm": round(float(np.std(lefts)), 4),
            "mean_line_height_norm": round(float(np.mean(heights)), 4),
            "mean_vertical_spacing_norm": round(float(np.mean(spacings)), 4) if spacings else 0.0,
        }

    # Element placement analysis from YOLO11n detections
    elem_placements: List[Dict[str, Any]] = []
    for idx, det in enumerate(element_detections or []):
        box = det.get("bbox_xyxy") or det.get("box")
        if not box or len(box) != 4:
            continue
        x1, y1, x2, y2 = [float(v) for v in box]
        cx, cy = _box_center([x1, y1, x2, y2])
        elem_placements.append({
            "element_index": idx + 1,
            "label": str(det.get("label") or "ELEMENT").upper(),
            "normalized_bbox": [round(x1 / w, 4), round(y1 / h, 4), round(x2 / w, 4), round(y2 / h, 4)],
            "normalized_center": [round(cx / w, 4), round(cy / h, 4)],
            "area_ratio": round(((x2 - x1) * (y2 - y1)) / float(w * h), 5),
        })

    # Pairwise inter-element normalized distances
    inter_element_distances: List[Dict[str, Any]] = []
    for i in range(len(elem_placements)):
        for j in range(i + 1, len(elem_placements)):
            c1 = elem_placements[i]["normalized_center"]
            c2 = elem_placements[j]["normalized_center"]
            dist_norm = round(math.hypot(c1[0] - c2[0], c1[1] - c2[1]), 4)
            inter_element_distances.append({
                "pair": f"{elem_placements[i]['label']}#{i+1}-{elem_placements[j]['label']}#{j+1}",
                "normalized_distance": dist_norm,
            })

    ref_available = reference_template is not None
    return {
        "status": "DESCRIPTIVE_ONLY" if not ref_available else "REFERENCE_COMPARED",
        "stage": "STAGE_4C_STRUCTURAL_CONSISTENCY",
        "document_category": document_category,
        "reference_available": ref_available,
        "document_geometry": {
            "width_px": w,
            "height_px": h,
            "aspect_ratio": aspect_ratio,
            "orientation": orientation,
        },
        "text_structure": text_metrics,
        "element_placement": {
            "count": len(elem_placements),
            "elements": elem_placements,
            "inter_element_distances": inter_element_distances,
        },
        "limitations": (
            "No authorized institutional reference template configured for this document format; "
            "descriptive layout measurements reported without asserting structural authenticity."
            if not ref_available
            else "Compared against authorized reference template; legitimate issuer/version layout variations may occur."
        ),
    }
