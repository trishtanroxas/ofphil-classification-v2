import time
from pathlib import Path

import pandas as pd
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.services import annotator_service as svc

client = TestClient(app)


def test_ind_p_001_and_ind_p_024_load_with_revision_and_batch_previews():
    for fname, expected_min_boxes in (("ind_p_001.jpeg", 15), ("ind_p_024.jpeg", 25)):
        r = client.get("/api/v1/annotator/boxes", params={"file_name": fname})
        assert r.status_code == 200
        data = r.json()
        assert len(data["boxes"]) >= expected_min_boxes
        assert isinstance(data.get("revision"), str) and len(data["revision"]) == 16

        # Batch crop previews performance & integrity check
        rel_path = f"data/raw/supporting document/physical/authentic/certificate_of_indigency/{fname}"
        t0 = time.perf_counter()
        rb = client.post(
            "/api/v1/annotator/batch_crop_previews",
            json={"relative_path": rel_path, "boxes": data["boxes"]},
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert rb.status_code == 200
        bdata = rb.json()
        assert bdata["count"] == len(data["boxes"])
        assert all(p["crop_base64"].startswith("data:image/png;base64,") for p in bdata["previews"])
        assert elapsed_ms < 8000.0


def test_polygon_persistence_and_stale_revision_conflict_guard(tmp_path: Path):
    det_csv = tmp_path / "det.csv"
    ocr_csv = tmp_path / "ocr.csv"

    # Seed an unrelated document to verify it is never lost
    pd.DataFrame([{
        "annotation_id": "DET_other_01",
        "file_name": "unrelated_doc.jpg",
        "relative_path": "data/raw/supporting document/physical/authentic/government_id/unrelated_doc.jpg",
        "document_category": "government_id",
        "box_id": 1,
        "bbox_x": 10, "bbox_y": 10, "bbox_width": 100, "bbox_height": 30,
        "box_type": "FORM_SECTION",
        "confidence_score": "",
        "annotation_status": "VERIFIED",
        "label_name": "patient_name",
        "image_name": "unrelated_doc.jpg",
        "image_width": 800, "image_height": 600,
    }]).to_csv(det_csv, index=False)

    poly = [[100.0, 200.0], [400.0, 210.0], [395.0, 260.0], [95.0, 250.0]]
    res1 = svc.save_boxes(
        file_name="poly_test.jpg",
        rel_path="data/raw/supporting document/physical/authentic/certificate_of_indigency/poly_test.jpg",
        boxes=[{
            "x": 95, "y": 200, "w": 305, "h": 60,
            "label": "address", "box_type": "FORM_SECTION", "text": "SAMPALOC MANILA",
            "geometry_type": "polygon", "rotation_angle": 1.9, "polygon_points": poly,
        }],
        export_csv=True, export_ocr=True, export_img=False,
        csv_path=det_csv, ocr_csv_path=ocr_csv,
    )
    rev1 = res1["revision"]
    assert rev1

    # Verify exact polygon vertices and unrelated doc preserved on reload
    loaded = svc.get_boxes("poly_test.jpg", csv_path=det_csv, ocr_csv_path=ocr_csv)
    assert loaded["revision"] == rev1
    assert loaded["boxes"][0]["geometry_type"] == "polygon"
    assert loaded["boxes"][0]["rotation_angle"] == 1.9
    assert loaded["boxes"][0]["polygon_points"] == poly
    assert "unrelated_doc.jpg" in set(pd.read_csv(det_csv)["file_name"])

    # Simulate newer backend edit
    res2 = svc.save_boxes(
        file_name="poly_test.jpg",
        rel_path="data/raw/supporting document/physical/authentic/certificate_of_indigency/poly_test.jpg",
        boxes=[{
            "x": 95, "y": 200, "w": 305, "h": 60,
            "label": "address", "box_type": "FORM_SECTION", "text": "SAMPALOC, MANILA",
            "geometry_type": "polygon", "rotation_angle": 1.9, "polygon_points": poly,
        }],
        export_csv=True, export_ocr=True, export_img=False,
        csv_path=det_csv, ocr_csv_path=ocr_csv,
        expected_revision=rev1,
    )
    assert res2["revision"] != rev1

    # Stale frontend save with old rev1 MUST be rejected with 409 Conflict
    with pytest.raises(HTTPException) as exc_info:
        svc.save_boxes(
            file_name="poly_test.jpg",
            rel_path="data/raw/supporting document/physical/authentic/certificate_of_indigency/poly_test.jpg",
            boxes=[{
                "x": 95, "y": 200, "w": 305, "h": 60,
                "label": "address", "box_type": "FORM_SECTION", "text": "STALE OVERWRITE",
            }],
            export_csv=True, export_ocr=True, export_img=False,
            csv_path=det_csv, ocr_csv_path=ocr_csv,
            expected_revision=rev1,
        )
    assert exc_info.value.status_code == 409
    assert "Stale revision conflict" in str(exc_info.value.detail)
