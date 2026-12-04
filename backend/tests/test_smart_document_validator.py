import time
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_validate_document_endpoint_on_real_indigency_docs():
    for fname in ("ind_p_001.jpeg", "ind_p_024.jpeg"):
        r_load = client.get("/api/v1/annotator/boxes", params={"file_name": fname})
        assert r_load.status_code == 200
        d = r_load.json()

        t0 = time.perf_counter()
        r_val = client.post(
            "/api/v1/annotations/validate-document",
            json={
                "file_name": fname,
                "relative_path": f"data/raw/supporting document/physical/authentic/certificate_of_indigency/{fname}",
                "boxes": d["boxes"],
                "expected_revision": d["revision"],
                "run_ocr": False,
            },
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert r_val.status_code == 200
        v = r_val.json()
        assert v["status"] == "ok"
        assert v["summary"]["total"] == len(d["boxes"])
        assert elapsed_ms < 2000.0


def test_validate_document_detects_all_issue_types():
    boxes = [
        {"annotation_id": "A1", "x": 10, "y": 10, "w": 200, "h": 40, "label": "date_issue", "box_type": "FORM_SECTION", "text": "14\u1d57\u02b0 day of March"},
        {"annotation_id": "A2", "x": 10, "y": 80, "w": 200, "h": 40, "label": "signatory_title", "box_type": "FORM_SECTION", "text": "Hon. JUAN DELA CRUZ"},
        {"annotation_id": "A3", "x": 10, "y": 150, "w": 200, "h": 40, "label": "address", "box_type": "FORM_SECTION", "text": r"LINE 1\nLINE 2"},
        {"annotation_id": "A4", "x": 10, "y": 220, "w": 200, "h": 40, "label": "purpose", "box_type": "FORM_SECTION", "text": ""},
        {"annotation_id": "A5", "x": 10, "y": 220, "w": 200, "h": 40, "label": "purpose", "box_type": "FORM_SECTION", "text": "MEDICAL"},
        {"annotation_id": "A6", "x": 10, "y": 300, "w": 3, "h": 3, "label": "age", "box_type": "FORM_SECTION", "text": "20"},
    ]
    r = client.post(
        "/api/v1/annotations/validate-document",
        json={
            "file_name": "ind_p_001.jpeg",
            "relative_path": "",
            "boxes": boxes,
            "expected_revision": "stale_rev_000000",
            "run_ocr": False,
        },
    )
    assert r.status_code == 200
    data = r.json()
    issue_types = {i["issue_type"] for i in data["issues"]}
    assert "STALE_ANNOTATION_REVISION" in issue_types
    assert "UNSUPPORTED_UNICODE" in issue_types
    assert "CLASS_MISMATCH" in issue_types
    assert "MULTILINE_CROP" in issue_types
    assert "MISSING_TRANSCRIPTION" in issue_types
    assert "DUPLICATE_ANNOTATION" in issue_types
    assert "INVALID_GEOMETRY" in issue_types

    # Verify Unicode issue is marked auto_fixable with clean suggestion
    u_iss = next(i for i in data["issues"] if i["issue_type"] == "UNSUPPORTED_UNICODE")
    assert u_iss["auto_fixable"] is True
    assert u_iss["suggested_correction"] == "14th day of March"
