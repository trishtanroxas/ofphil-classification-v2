"""Unit tests for OpenCV Auto-Fit Bounding Box service (SIGNATURE, SEAL_OR_STAMP, LOGO)."""

import cv2
import numpy as np

from app.services.bbox_autofit_service import (
    autofit_all_boxes,
    autofit_single_box,
    normalize_yolo_class,
)


def _blank_paper(w: int = 400, h: int = 300) -> np.ndarray:
    return np.full((h, w, 3), 248, dtype=np.uint8)


def test_autofit_signature_faint_strokes_and_padding():
    img = _blank_paper()
    # Draw a faint blue cursive-like signature inside [60..220, 80..140]
    cv2.line(img, (80, 110), (140, 95), (185, 130, 110), 2)
    cv2.line(img, (140, 95), (190, 125), (185, 130, 110), 2)

    loose_box = {"x": 40, "y": 60, "w": 200, "h": 100, "box_type": "SIGNATURE", "label": "doctor_signature"}
    res = autofit_single_box(img, loose_box, padding_px=4, snap_edges=True)

    assert res["status"] == "refined"
    assert res["retained_original"] is False
    assert res["yolo_class"] == "SIGNATURE"
    assert res["refined_yolo"]["class_id"] == 0
    rb = res["refined_box"]
    # Tightly wraps [80..190, 95..125] with ~4px padding
    assert 72 <= rb["x"] <= 80
    assert 87 <= rb["y"] <= 95
    assert 110 <= rb["w"] <= 130
    assert 30 <= rb["h"] <= 48


def test_autofit_seal_or_stamp_and_logo_batch():
    img = _blank_paper(500, 400)
    # Circular red stamp centered at (150, 150), radius 35
    cv2.circle(img, (150, 150), 35, (60, 60, 210), 3)
    # Logo rectangle + integrated text inside [300..420, 220..300]
    cv2.rectangle(img, (320, 235), (360, 275), (40, 120, 40), -1)
    cv2.putText(img, "OFPHIL", (365, 265), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (30, 30, 30), 2)

    boxes = [
        {"x": 90, "y": 90, "w": 130, "h": 130, "box_type": "SEAL_OR_STAMP", "label": "barangay_seal"},
        {"x": 290, "y": 210, "w": 160, "h": 110, "box_type": "LOGO", "label": "hospital_logo"},
    ]
    batch = autofit_all_boxes(img, boxes, padding_px=3, snap_edges=True)
    assert batch["status"] == "ok"
    assert batch["total_boxes"] == 2
    assert batch["refined_count"] == 2
    assert batch["results"][0]["refined_yolo"]["class_id"] == 1
    assert batch["results"][1]["refined_yolo"]["class_id"] == 2


def test_autofit_ambiguous_blank_roi_retains_original():
    img = _blank_paper()
    blank_box = {"x": 50, "y": 50, "w": 120, "h": 80, "box_type": "SIGNATURE", "label": "sign"}
    res = autofit_single_box(img, blank_box, padding_px=2, snap_edges=True)

    assert res["status"] == "manual_review"
    assert res["retained_original"] is True
    assert res["warning"] is not None
    assert res["refined_box"] == res["original_box"]


def test_normalize_yolo_class_mapping():
    assert normalize_yolo_class("SIGNATURE") == "SIGNATURE"
    assert normalize_yolo_class("STAMP_OR_SEAL") == "SEAL_OR_STAMP"
    assert normalize_yolo_class("SEAL") == "SEAL_OR_STAMP"
    assert normalize_yolo_class("LOGO") == "LOGO"
