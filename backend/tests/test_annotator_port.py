import shutil
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import annotator_service as svc

client = TestClient(app)


def test_labels_and_box_types():
    r1 = client.get("/api/v1/annotator/labels")
    assert r1.status_code == 200
    assert isinstance(r1.json()["labels"], list)
    assert len(r1.json()["labels"]) > 0

    r2 = client.get("/api/v1/annotator/box_types")
    assert r2.status_code == 200
    ids = {bt["id"] for bt in r2.json()["box_types"]}
    assert "FORM_SECTION" in ids
    assert "HANDWRITTEN_ENTRY" in ids
    assert "SIGNATURE" in ids


def test_images_list_and_path_traversal():
    r = client.get("/api/v1/annotator/images")
    assert r.status_code == 200
    data = r.json()
    assert "images" in data
    assert data["total"] == len(data["images"])

    r_bad = client.get("/api/v1/annotator/image_file", params={"path": "../../.env"})
    assert r_bad.status_code == 403


def test_save_and_get_boxes_preserves_schema_and_other_docs(tmp_path: Path):
    det_csv = tmp_path / "text_detection_annotations.csv"
    ocr_csv = tmp_path / "ocr_transcription_annotations.csv"
    vis_dir = tmp_path / "bounding_box_visualizations"

    # Seed with another document's row
    pd.DataFrame([{
        "annotation_id": "DET_other_01",
        "file_name": "other_doc.jpg",
        "relative_path": "data/raw/supporting document/supporting_docu/capture/government_id/other_doc.jpg",
        "document_category": "government_id",
        "box_id": 1,
        "bbox_x": 10, "bbox_y": 20, "bbox_width": 100, "bbox_height": 40,
        "box_type": "FORM_SECTION",
        "confidence_score": "",
        "annotation_status": "VERIFIED",
        "label_name": "patient_name",
        "image_name": "other_doc.jpg",
        "image_width": 1000, "image_height": 1000,
    }]).to_csv(det_csv, index=False)

    res = svc.save_boxes(
        file_name="test_doc.jpg",
        rel_path="data/raw/supporting document/supporting_docu/capture/government_id/test_doc.jpg",
        boxes=[{
            "x": 50, "y": 60, "w": 200, "h": 45,
            "label": "surname", "box_type": "HANDWRITTEN_ENTRY", "text": "DELA CRUZ",
        }],
        export_csv=True,
        export_ocr=True,
        export_img=False,
        csv_path=det_csv,
        ocr_csv_path=ocr_csv,
        vis_dir=vis_dir,
    )
    assert res["status"] == "ok"
    assert res["saved_boxes"] == 1

    df_det = pd.read_csv(det_csv)
    assert set(df_det["file_name"]) == {"other_doc.jpg", "test_doc.jpg"}
    assert "bbox_x" in df_det.columns and "label_name" in df_det.columns

    loaded = svc.get_boxes("test_doc.jpg", csv_path=det_csv, ocr_csv_path=ocr_csv)
    assert len(loaded["boxes"]) == 1
    assert loaded["boxes"][0]["label"] == "surname"
    assert loaded["boxes"][0]["text"] == "DELA CRUZ"


def test_excel_permission_error_fallback(tmp_path: Path):
    det_csv = tmp_path / "text_detection_annotations.csv"
    ocr_csv = tmp_path / "ocr_transcription_annotations.csv"
    with patch.object(pd.DataFrame, "to_csv", side_effect=[PermissionError("Locked"), None]):
        res = svc.save_boxes(
            file_name="locked_doc.jpg",
            rel_path="",
            boxes=[{"x": 1, "y": 2, "w": 30, "h": 20, "label": "surname", "box_type": "FORM_SECTION", "text": ""}],
            export_csv=True,
            export_ocr=False,
            export_img=False,
            csv_path=det_csv,
            ocr_csv_path=ocr_csv,
        )
    assert res["status"] == "warning"
    assert "locked by Excel" in res["message"]


def test_counterpart_scaling():
    res = svc.copy_counterpart_boxes(
        source_boxes=[{"x": 100, "y": 200, "w": 300, "h": 50, "label": "surname", "box_type": "HANDWRITTEN_ENTRY", "text": "TEST"}],
        source_width=1000,
        source_height=2000,
        target_width=2000,
        target_height=4000,
    )
    b = res["boxes"][0]
    assert (b["x"], b["y"], b["w"], b["h"]) == (200, 400, 600, 100)


def test_image_quality_labels_save_and_restore(tmp_path: Path):
    meta_csv = tmp_path / "image_quality_authenticity_annotations.csv"
    for idx, q_label in enumerate(("CLEAR", "BLURRED", "LOW_RESOLUTION"), start=1):
        fname = f"doc_{idx}.jpg"
        rpath = f"data/raw/supporting document/supporting_docu/authentic/government_id/{fname}"
        res = svc.save_image_metadata(
            file_name=fname,
            rel_path=rpath,
            image_quality_label=q_label,
            authenticity_label="UNVERIFIED",
            verification_status="UNVERIFIED",
            annotator="tester",
            notes=f"quality={q_label}",
            metadata_csv_path=meta_csv,
        )
        assert res["status"] == "ok"
        loaded = svc.get_image_metadata(fname, rpath, metadata_csv_path=meta_csv)
        assert loaded["found"] is True
        assert loaded["metadata"]["image_quality_label"] == q_label


def test_authenticity_labels_and_unverified_guard(tmp_path: Path):
    meta_csv = tmp_path / "image_quality_authenticity_annotations.csv"
    all_labels = [
        ("AUTHENTIC", "VERIFIED"),
        ("COUNTERFEIT", "VERIFIED"),
        ("SYNTHETIC_AUTHENTIC", "VERIFIED"),
        ("SYNTHETIC_MANIPULATED", "VERIFIED"),
        ("UNVERIFIED", "UNVERIFIED"),
        ("NEEDS_VERIFICATION", "NEEDS_VERIFICATION"),
    ]
    for idx, (auth_lbl, vstatus) in enumerate(all_labels, start=1):
        fname = f"auth_{idx}.jpg"
        rpath = f"data/raw/supporting document/supporting_docu/fake/water_bill/{fname}"
        res = svc.save_image_metadata(
            file_name=fname,
            rel_path=rpath,
            image_quality_label="CLEAR",
            authenticity_label=auth_lbl,
            verification_status=vstatus,
            annotator="reviewer_1",
            metadata_csv_path=meta_csv,
        )
        assert res["status"] == "ok"
        loaded = svc.get_image_metadata(fname, rpath, metadata_csv_path=meta_csv)
        assert loaded["metadata"]["authenticity_label"] == auth_lbl
        assert loaded["metadata"]["verification_status"] == vstatus

    # Unverified sample must NOT be marked as AUTHENTIC or COUNTERFEIT
    from fastapi import HTTPException
    for forbidden in ("AUTHENTIC", "COUNTERFEIT"):
        with pytest.raises(HTTPException) as exc_info:
            svc.save_image_metadata(
                file_name="bad.jpg",
                rel_path="data/raw/supporting document/supporting_docu/authentic/water_bill/bad.jpg",
                image_quality_label="CLEAR",
                authenticity_label=forbidden,
                verification_status="UNVERIFIED",
                metadata_csv_path=meta_csv,
            )
        assert exc_info.value.status_code == 400


def test_no_leakage_between_images_and_no_folder_auto_label(tmp_path: Path):
    meta_csv = tmp_path / "image_quality_authenticity_annotations.csv"
    svc.save_image_metadata(
        file_name="img_a.jpg",
        rel_path="data/raw/supporting document/supporting_docu/authentic/water_bill/img_a.jpg",
        image_quality_label="BLURRED",
        authenticity_label="AUTHENTIC",
        verification_status="VERIFIED",
        annotator="reviewer_a",
        notes="confirmed",
        metadata_csv_path=meta_csv,
    )
    # Navigating to an unannotated image in authentic/ folder must NOT inherit img_a or folder label
    other = svc.get_image_metadata(
        "img_b.jpg",
        "data/raw/supporting document/supporting_docu/authentic/water_bill/img_b.jpg",
        metadata_csv_path=meta_csv,
    )
    assert other["found"] is False
    assert other["metadata"]["image_quality_label"] == ""
    assert other["metadata"]["authenticity_label"] == ""
    assert other["metadata"]["verification_status"] == "UNVERIFIED"


def test_metadata_validation_and_csv_export_import(tmp_path: Path):
    meta_csv = tmp_path / "image_quality_authenticity_annotations.csv"
    # Write a CSV with intentional validation issues
    pd.DataFrame([
        {
            "image_filename": "ok.jpg",
            "image_path": "data/raw/supporting document/supporting_docu/authentic/water_bill/ok.jpg",
            "document_type": "water_bill",
            "image_quality_label": "CLEAR",
            "authenticity_label": "AUTHENTIC",
            "verification_status": "VERIFIED",
            "annotator": "a1",
            "annotation_timestamp": "2026-11-29T18:00:00",
            "notes": "",
        },
        {
            "image_filename": "ok.jpg",
            "image_path": "data/raw/supporting document/supporting_docu/authentic/water_bill/ok.jpg",
            "document_type": "water_bill",
            "image_quality_label": "INVALID_Q",
            "authenticity_label": "INVALID_A",
            "verification_status": "UNVERIFIED",
            "annotator": "a1",
            "annotation_timestamp": "",
            "notes": "",
        },
        {
            "image_filename": "no_path.jpg",
            "image_path": "",
            "document_type": "water_bill",
            "image_quality_label": "",
            "authenticity_label": "COUNTERFEIT",
            "verification_status": "UNVERIFIED",
            "annotator": "",
            "annotation_timestamp": "",
            "notes": "",
        },
    ]).to_csv(meta_csv, index=False)

    report = svc.validate_image_metadata_csv(metadata_csv_path=meta_csv, include_dataset_images=False)
    assert report["issue_counts"]["duplicate_records"] == 1
    assert report["issue_counts"]["invalid_label_values"] == 2
    assert report["issue_counts"]["missing_image_path"] == 1
    assert report["issue_counts"]["missing_quality_label"] == 1
    assert report["issue_counts"]["unverified_marked_verified_label"] == 1

    # Export and re-import into a fresh CSV
    reimport_csv = tmp_path / "reimported.csv"
    imp = svc.import_image_metadata_csv(meta_csv.read_bytes(), metadata_csv_path=reimport_csv)
    assert imp["imported_count"] == 1
    assert imp["rejected_count"] == 2
    df_re = pd.read_csv(reimport_csv)
    assert len(df_re) == 1
    assert df_re.iloc[0]["image_filename"] == "ok.jpg"


def test_save_metadata_without_annotator_name(tmp_path: Path):
    meta_csv = tmp_path / "image_quality_authenticity_annotations.csv"
    res = svc.save_image_metadata(
        file_name="no_annotator.jpg",
        rel_path="data/raw/supporting document/supporting_docu/authentic/water_bill/no_annotator.jpg",
        image_quality_label="CLEAR",
        authenticity_label="AUTHENTIC",
        verification_status="VERIFIED",
        notes="verified without annotator name",
        metadata_csv_path=meta_csv,
    )
    assert res["status"] == "ok"
    assert res["metadata"]["annotator"] == ""
    assert res["metadata"]["annotation_timestamp"] != ""
    loaded = svc.get_image_metadata(
        "no_annotator.jpg",
        "data/raw/supporting document/supporting_docu/authentic/water_bill/no_annotator.jpg",
        metadata_csv_path=meta_csv,
    )
    assert loaded["found"] is True
    assert loaded["metadata"]["authenticity_label"] == "AUTHENTIC"
    assert loaded["metadata"]["verification_status"] == "VERIFIED"
