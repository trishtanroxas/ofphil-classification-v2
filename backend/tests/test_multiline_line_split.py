"""Unit tests for automatic multiline OCR detection, splitting, and transcription validation."""
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.services import annotator_service as svc
from app.services.multiline_line_split import (
    detect_and_split_text_lines,
    validate_single_line_transcription,
)

client = TestClient(app)


def _make_two_line_image(width: int = 420, height: int = 160) -> np.ndarray:
    """Create a clean white image with two distinct dark text lines."""
    img = np.full((height, width, 3), 255, dtype=np.uint8)
    cv2.putText(img, "BARANGAY 475 ZONE 47", (24, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (15, 15, 15), 2, cv2.LINE_AA)
    cv2.putText(img, "SAMPALOC MANILA", (24, 122), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (15, 15, 15), 2, cv2.LINE_AA)
    return img


def test_validate_single_line_transcription_flags_literal_and_actual_newlines():
    ok = validate_single_line_transcription("HON. ROLANDO T. PEREZ", "FORM_SECTION")
    assert ok["is_valid"] is True
    assert ok["is_multiline"] is False

    lit = validate_single_line_transcription(r"LINE ONE\nLINE TWO", "FORM_SECTION")
    assert lit["is_valid"] is False
    assert lit["has_literal_newline"] is True
    assert lit["line_count"] == 2

    actual = validate_single_line_transcription("LINE ONE\nLINE TWO", "HANDWRITTEN_ENTRY")
    assert actual["is_valid"] is False
    assert actual["has_actual_newline"] is True
    assert actual["line_count"] == 2

    # Non-recognition graphical box types should not be blocked
    seal = validate_single_line_transcription("LINE ONE\nLINE TWO", "SEAL")
    assert seal["is_valid"] is True


def test_detect_and_split_text_lines_rect_and_transcription_reuse():
    img = _make_two_line_image()
    box = {
        "x": 10,
        "y": 10,
        "w": 400,
        "h": 140,
        "label": "issuing_authority",
        "box_type": "FORM_SECTION",
        "text": r"BARANGAY 475 ZONE 47\nSAMPALOC MANILA",
        "notes": "verified header",
    }
    res = detect_and_split_text_lines(img, box, use_paddle=False, include_previews=True)
    assert res["status"] == "ok"
    assert res["is_multiline_crop"] is True
    assert res["line_count"] == 2
    assert res["transcription_aligned"] is True
    assert len(res["lines"]) == 2
    assert res["lines"][0]["label"] == "issuing_authority"
    assert res["lines"][0]["notes"] == "verified header"
    assert res["lines"][0]["text"] == "BARANGAY 475 ZONE 47"
    assert res["lines"][1]["text"] == "SAMPALOC MANILA"
    assert res["lines"][0]["crop_base64"].startswith("data:image/png;base64,")
    assert len(res["lines"][0]["polygon_points"]) == 4


def test_detect_and_split_text_lines_polygon_and_misaligned_transcription():
    img = _make_two_line_image()
    box = {
        "x": 10,
        "y": 10,
        "w": 400,
        "h": 140,
        "polygon_points": [[10, 10], [410, 10], [410, 150], [10, 150]],
        "label": "address",
        "box_type": "FORM_SECTION",
        "text": "ONLY ONE LINE TEXT",
    }
    res = detect_and_split_text_lines(img, box, use_paddle=False, include_previews=True)
    assert res["line_count"] == 2
    assert res["transcription_aligned"] is False
    assert res["lines"][0]["text"] == ""
    assert res["lines"][1]["text"] == ""


def test_save_boxes_blocks_multiline_transcription_on_ocr_export(tmp_path: Path):
    det_csv = tmp_path / "det.csv"
    ocr_csv = tmp_path / "ocr.csv"
    with pytest.raises(HTTPException) as exc_info:
        svc.save_boxes(
            file_name="multi.jpg",
            rel_path="",
            boxes=[{
                "x": 10, "y": 10, "w": 200, "h": 80,
                "label": "address",
                "box_type": "FORM_SECTION",
                "text": r"Line 1\nLine 2",
            }],
            export_csv=True,
            export_ocr=True,
            export_img=False,
            csv_path=det_csv,
            ocr_csv_path=ocr_csv,
        )
    assert exc_info.value.status_code == 400
    assert "Auto Split Lines" in str(exc_info.value.detail)


def test_validate_transcriptions_endpoint():
    resp = client.post(
        "/api/v1/annotator/validate_transcriptions",
        json={
            "boxes": [
                {"label": "patient_name", "box_type": "FORM_SECTION", "text": "JUAN DELA CRUZ"},
                {"label": "address", "box_type": "FORM_SECTION", "text": "LINE 1\\nLINE 2"},
            ]
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is False
    assert data["flagged_count"] == 1
    assert data["flagged_indices"] == [1]
