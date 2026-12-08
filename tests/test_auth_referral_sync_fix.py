"""
Regression tests for OFPHIL Frontend Authentication, Referral State Synchronization,
and Previously Saved Assessment Restoration.
"""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app
from app.core.security import create_access_token, verify_access_token
from app.schemas.recovery_schemas import Verify2FAResponse

client = TestClient(app)


def test_verify_2fa_response_schema_includes_access_token():
    resp = Verify2FAResponse(
        status="authenticated",
        role="msw",
        user_id="STF-MSW-0012",
        user_name="Maria Santos, RSW",
        redirect_url="/dashboard",
        message="ok",
        access_token="sample-token",
    )
    assert resp.access_token == "sample-token"
    assert resp.token_type == "bearer"


def test_msw_bearer_token_authenticates_patients_assessments_and_accessibility():
    token = create_access_token(sub="STF-MSW-0012", role="msw")
    claims = verify_access_token(token)
    assert claims["sub"] == "STF-MSW-0012"
    assert claims["role"] == "msw"

    headers = {"Authorization": f"Bearer {token}"}

    r_patients = client.get("/api/v1/patients", headers=headers)
    assert r_patients.status_code == 200, r_patients.text

    r_assessments = client.get("/api/v1/assessments", headers=headers)
    assert r_assessments.status_code == 200, r_assessments.text
    assert isinstance(r_assessments.json(), list)

    r_a11y = client.get("/api/v1/admin/settings/accessibility", headers=headers)
    assert r_a11y.status_code == 200, r_a11y.text


def test_unauthenticated_and_forged_header_requests_still_return_401():
    forged = {"x-user-role": "msw", "x-user-id": "STF-MSW-0012"}
    assert client.get("/api/v1/patients", headers=forged).status_code == 401
    assert client.get("/api/v1/assessments", headers=forged).status_code == 401
    assert client.get("/api/v1/admin/settings/accessibility", headers=forged).status_code == 401


def test_msw_can_retrieve_saved_assessment_for_approved_referral():
    token = create_access_token(sub="STF-MSW-0012", role="msw")
    headers = {"Authorization": f"Bearer {token}"}
    r = client.get("/api/v1/assessments", headers=headers)
    assert r.status_code == 200
    assessments = r.json()
    # Verify saved assessment for M26-11-000001 / OFPHIL-FA-9845CF is intact and retrievable
    matched = [a for a in assessments if a.get("patient_id") == "M26-11-000001"]
    assert len(matched) >= 1
    aid = matched[0].get("assessment_id") or matched[0].get("id")
    r_detail = client.get(f"/api/v1/assessments/{aid}", headers=headers)
    assert r_detail.status_code == 200


def test_unauthenticated_document_upload_rejected_401():
    files = {"file": ("test_doc.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 32, "image/png")}
    data = {"document_type": "Barangay Indigency Certificate", "patient_id": "M26-11-TEST01"}
    r = client.post(
        "/api/v1/documents/upload",
        headers={"x-user-role": "msw", "x-user-id": "STF-MSW-0012"},
        files=files,
        data=data,
    )
    assert r.status_code == 401


def test_authenticated_msw_multipart_document_upload_and_rbac():
    msw_token = create_access_token(sub="STF-MSW-0012", role="msw")
    msw_headers = {"Authorization": f"Bearer {msw_token}"}
    # Minimal valid 1x1 PNG
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
        b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    r_up = client.post(
        "/api/v1/documents/upload",
        headers=msw_headers,
        files={"file": ("test_stage2_upload.png", png_bytes, "image/png")},
        data={
            "document_type": "Barangay Indigency Certificate",
            "patient_id": "M26-11-TEST01",
            "patient_name": "Test Patient",
        },
    )
    assert r_up.status_code in (200, 201), r_up.text
    doc = r_up.json()
    doc_id = doc.get("id")
    assert doc_id
    assert doc.get("sha256_hash")

    # Verify MSW can retrieve uploaded document
    r_get = client.get(f"/api/v1/documents/{doc_id}", headers=msw_headers)
    assert r_get.status_code == 200

    # Verify another patient cannot access this document
    other_pat_token = create_access_token(sub="M26-11-OTHER99", role="patient")
    r_other = client.get(
        f"/api/v1/documents/{doc_id}/download",
        headers={"Authorization": f"Bearer {other_pat_token}"},
    )
    assert r_other.status_code == 403

    # Clean up test document so no stray test records remain
    client.delete(f"/api/v1/documents/{doc_id}", headers=msw_headers)


def test_assessment_stage_reordering_and_authenticated_upload_wiring():
    src = (ROOT / "frontend" / "src" / "app" / "(caseworker)" / "assessment" / "page.tsx").read_text(encoding="utf-8")
    assert "Stage 2: Evidential Supporting Documents" in src
    assert "Stage 3: Structured MSW Clinical Intake Interview" in src
    assert "Proceed to Stage 3 &rarr;" in src
    assert "Disapprove Step {activeStage}" in src
    assert "fetchApi('/documents/upload'" in src
    assert "stage_order_version: 'v2_docs_before_interview'" in src


def test_document_authenticity_service_defines_logger_and_modal_uses_bearer_preview():
    from app.services import document_authenticity_service as das
    assert hasattr(das, "logger")
    assert callable(getattr(das.logger, "info", None))
    assert callable(getattr(das.logger, "warning", None))
    assert callable(getattr(das.logger, "error", None))

    modal_src = (ROOT / "frontend" / "src" / "components" / "DocumentAuthenticityModal.tsx").read_text(encoding="utf-8")
    assert "Authorization: `Bearer ${token}`" in modal_src
    assert "URL.createObjectURL(blob)" in modal_src


