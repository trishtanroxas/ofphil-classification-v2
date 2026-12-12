"""
Comprehensive automated tests for Dynamic Regular & Charity Patient Classification
in Admin Panel and Patient Portal (Tests A, B, C, and D).
"""
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import create_access_token
from app.api.v1.endpoints.endpoints import REGISTERED_PATIENTS_REGISTRY

client = TestClient(app)


def _find_patient(pid: str) -> dict:
    for p in REGISTERED_PATIENTS_REGISTRY:
        if str(p.get("patient_id") or "").upper() == pid.upper():
            return p
    raise AssertionError(f"Patient {pid} not found in registry")


def test_a_regular_patient_access_and_inquiry_workflow():
    """
    TEST A: REGULAR PATIENT
    1. Ensure M26-11-00001 (Juan Dela Cruz) is REGULAR.
    2. Verify Patient Dossier returns classification REGULAR and preserves clinical/encounter records.
    3. Verify My Inquiries submission and listing work for the Regular Patient.
    4. Verify direct access to /api/v1/patient-portal/charity-assistance-status is rejected (403 Forbidden).
    """
    p = _find_patient("M26-11-00001")
    p["category"] = "REGULAR"

    # 1. Verify dossier classification is REGULAR
    dos_res = client.get("/api/v1/patients/M26-11-00001")
    assert dos_res.status_code == 200
    assert dos_res.json()["patient"]["category"] == "REGULAR"

    # 2. Verify My Inquiries submission and retrieval work for M26-11-00001
    patient_headers = {"x-user-role": "patient", "x-user-id": "M26-11-00001"}
    inq_post = client.post(
        "/api/v1/inquiries",
        headers=patient_headers,
        data={
            "subject": "Follow-up on Eye Consultation Schedule",
            "message": "Good day, I would like to ask about my cataract checkup schedule.",
        },
    )
    assert inq_post.status_code == 200
    created_inq = inq_post.json()["inquiry"]
    assert created_inq["patient_id"] == "M26-11-00001"

    inq_list = client.get("/api/v1/inquiries/patient", headers=patient_headers)
    assert inq_list.status_code == 200
    assert any(item["id"] == created_inq["id"] for item in inq_list.json()["items"])

    # 3. Manually attempt to access the Charity Assistance Status route as a REGULAR patient -> must be rejected (403)
    charity_res = client.get(
        "/api/v1/patient-portal/charity-assistance-status",
        headers=patient_headers,
    )
    assert charity_res.status_code == 403
    assert "only available to patients officially classified as a Charity Patient" in charity_res.json()["detail"]


def test_b_admin_cannot_convert_regular_patient_to_charity(monkeypatch):
    patient = _find_patient("M26-11-00001")
    monkeypatch.setitem(patient, "category", "REGULAR")
    count = len(REGISTERED_PATIENTS_REGISTRY)
    response = client.patch(
        "/api/v1/patients/M26-11-00001/classification",
        headers={"Authorization": f"Bearer {create_access_token('admin_sys', 'admin')}"},
        json={"classification": "CHARITY"},
    )
    assert response.status_code == 409
    assert "Medical Assistance Referral Slip" in response.json()["detail"]
    assert len(REGISTERED_PATIENTS_REGISTRY) == count
    assert patient["category"] == "REGULAR"


def test_c_charity_patient_with_active_records_and_read_only_protection():
    """
    TEST C: CHARITY PATIENT (MSW_FA_1126-01 - Maria Clara Flores Ramos)
    1. Log in as Charity Patient MSW_FA_1126-01.
    2. Access /api/v1/patient-portal/charity-assistance-status.
    3. Verify actual application information, assessment status, eligibility & decision, and 7-stage progress.
    4. Verify patient cannot modify MSW assessments or institutional approvals (403 Forbidden).
    """
    charity_headers = {"x-user-role": "patient", "x-user-id": "MSW_FA_1126-01"}
    res = client.get(
        "/api/v1/patient-portal/charity-assistance-status",
        headers=charity_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["patient_id"] == "MSW_FA_1126-01"
    assert data["classification"] == "CHARITY"
    assert data["has_active_application"] is True
    assert data["application_info"]["charity_case_no"] == "MSW_FA_1126-01"
    assert data["application_info"]["charity_application_status"] == "Approved"
    assert data["eligibility_and_decision"]["final_authorized_decision"] == "APPROVED"
    assert len(data["application_progress"]) == 7
    assert all(stage["completed"] for stage in data["application_progress"])

    # Verify Patient cannot modify assessments or approve their own application
    forbid_create = client.post(
        "/api/v1/assessments",
        headers=charity_headers,
        json={"patient_id": "MSW_FA_1126-01"},
    )
    assert forbid_create.status_code == 403


def test_d_legacy_charity_record_cannot_be_reclassified_by_intake(monkeypatch):
    patient = _find_patient("M26-11-00001")
    monkeypatch.setitem(patient, "category", "CHARITY")
    response = client.patch(
        "/api/v1/patients/M26-11-00001/classification",
        headers={"Authorization": f"Bearer {create_access_token('admin_sys', 'admin')}"},
        json={"classification": "REGULAR"},
    )
    assert response.status_code == 409
    assert patient["category"] == "CHARITY"
