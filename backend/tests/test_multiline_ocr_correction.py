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
    has_multiline_transcription,
    split_transcription_lines,
    validate_single_line_transcription,
)

client = TestClient(app)


def _make_two_line_image() -> np.ndarray:
    """Create a clean white canvas with two distinct horizontal printed text lines."""
    img = np.full((240, 520, 3), 255, dtype=np.uint8)
    cv2.putText(img, "BARANGAY 475 ZONE 47", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 20, 20), 2, cv2.LINE_AA)
    cv2.putText(img, "SAMPALOC MANILA", (40, 165), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 20, 20), 2, cv2.LINE_AA)
    return img


def test_transcription_validation_detects_literal_and_actual_newlines():
    assert has_multiline_transcription("LINE 1\nLINE 2") is True
    assert has_multiline_transcription(r"LINE 1\nLINE 2") is True
    assert has_multiline_transcription(r"LINE 1\r\nLINE 2") is True
    assert has_multiline_transcription("SINGLE LINE TEXT") is False

    v_lit = validate_single_line_transcription(r"LINE 1\nLINE 2", "FORM_SECTION")
    assert v_lit["is_valid"] is False
    assert v_lit["has_literal_newline"] is True
    assert v_lit["line_count"] == 2

    v_act = validate_single_line_transcription("LINE 1\nLINE 2", "HANDWRITTEN_ENTRY")
    assert v_act["is_valid"] is False
    assert v_act["has_actual_newline"] is True
    assert v_act["line_count"] == 2

    # Non-recognition box types are exempt from single-line CTC check
    v_sig = validate_single_line_transcription("[signature]\nnote", "SIGNATURE")
    assert v_sig["is_valid"] is True

    assert split_transcription_lines(r"LINE 1\nLINE 2") == ["LINE 1", "LINE 2"]
    assert split_transcription_lines("LINE 1\nLINE 2") == ["LINE 1", "LINE 2"]


def test_save_boxes_blocks_multiline_transcription_on_ocr_export(tmp_path: Path):
    det_csv = tmp_path / "det.csv"
    ocr_csv = tmp_path / "ocr.csv"

    with pytest.raises(HTTPException) as exc_info:
        svc.save_boxes(
            file_name="ml_doc.jpg",
            rel_path="",
            boxes=[{
                "x": 10, "y": 10, "w": 200, "h": 80,
                "label": "address",
                "box_type": "FORM_SECTION",
                "text": r"BARANGAY 475\nSAMPALOC MANILA",
            }],
            export_csv=True,
            export_ocr=True,
            export_img=False,
            csv_path=det_csv,
            ocr_csv_path=ocr_csv,
        )
    assert exc_info.value.status_code == 400
    assert "Export blocked" in str(exc_info.value.detail)
    assert not ocr_csv.exists()


def test_detect_and_split_text_lines_rect_rotated_and_polygon():
    img = _make_two_line_image()

    # 1. Rectangular annotation with matching 2-line verified transcription
    res = detect_and_split_text_lines(
        img,
        {
            "x": 20, "y": 30, "w": 460, "h": 170,
            "label": "issuing_authority",
            "box_type": "FORM_SECTION",
            "text": r"BARANGAY 475 ZONE 47\nSAMPALOC MANILA",
            "notes": "verified_gt",
        },
        use_paddle=False,
        include_previews=True,
    )
    assert res["status"] == "ok"
    assert res["line_count"] == 2
    assert res["is_multiline"] is True
    assert res["transcription_aligned"] is True
    assert len(res["lines"]) == 2
    assert res["lines"][0]["label"] == "issuing_authority"
    assert res["lines"][0]["notes"] == "verified_gt"
    assert res["lines"][0]["text"] == "BARANGAY 475 ZONE 47"
    assert res["lines"][1]["text"] == "SAMPALOC MANILA"
    assert len(res["lines"][0]["polygon_points"]) == 4
    assert res["lines"][0]["crop_base64"].startswith("data:image/png;base64,")

    # 2. Rotated annotation preserves orientation & maps back to image coordinates
    res_rot = detect_and_split_text_lines(
        img,
        {
            "x": 20, "y": 30, "w": 460, "h": 170,
            "rotation_angle": 3.5,
            "label": "address",
            "box_type": "FORM_SECTION",
            "text": "UNALIGNED SINGLE LINE",
        },
        use_paddle=False,
        include_previews=False,
    )
    assert res_rot["line_count"] == 2
    assert res_rot["transcription_aligned"] is False
    assert res_rot["lines"][0]["text"] == ""
    assert abs(res_rot["lines"][0]["rotation_angle"] - 3.5) < 1.5

    # 3. 4-point polygon annotation
    res_poly = detect_and_split_text_lines(
        img,
        {
            "polygon_points": [[20, 30], [480, 30], [480, 200], [20, 200]],
            "label": "address",
            "box_type": "FORM_SECTION",
            "text": "LINE A\nLINE B",
        },
        use_paddle=False,
        include_previews=False,
    )
    assert res_poly["line_count"] == 2
    assert res_poly["transcription_aligned"] is True


def test_validate_transcriptions_endpoint():
    r = client.post(
        "/api/v1/annotator/validate_transcriptions",
        json={
            "boxes": [
                {"label": "patient_name", "box_type": "FORM_SECTION", "text": "JUAN DELA CRUZ"},
                {"label": "address", "box_type": "FORM_SECTION", "text": r"LINE 1\nLINE 2"},
                {"label": "remarks", "box_type": "HANDWRITTEN_ENTRY", "text": "LINE A\nLINE B"},
            ]
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["valid"] is False
    assert data["flagged_count"] == 2
    assert data["flagged_indices"] == [1, 2]
