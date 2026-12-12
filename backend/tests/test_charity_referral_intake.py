import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints import endpoints
from app.core.security import create_access_token
from app.services import inquiry_service, patient_id_service, recovery_service, referral_service


def headers(role: str) -> dict:
    return {"Authorization": f"Bearer {create_access_token(f'test-{role}', role)}"}


@pytest.fixture
def intake(tmp_path, monkeypatch):
    db = tmp_path / "inquiries.db"
    referrals = referral_service.ReferralService(db)
    notifications = inquiry_service.InquiryService(db, tmp_path / "uploads")
    monkeypatch.setattr(referral_service, "referral_service", referrals)
    monkeypatch.setattr(inquiry_service, "inquiry_service", notifications)
    monkeypatch.setattr(endpoints, "REGISTERED_PATIENTS_REGISTRY", [])
    monkeypatch.setattr(endpoints, "PATIENTS_REGISTRY_FILE", tmp_path / "patients_registry.json")
    monkeypatch.setattr(patient_id_service, "patient_id_service", patient_id_service.PatientIDService(tmp_path / "ids.db"))
    monkeypatch.setattr(recovery_service, "PATIENT_CREDENTIALS_FILE", tmp_path / "patient_credentials.json")
    monkeypatch.setattr(recovery_service.recovery_service, "_patient_creds", {})
    app = FastAPI()
    app.include_router(endpoints.router)
    return TestClient(app), notifications


def test_only_approved_referral_adds_charity_case_to_regular_patient(intake):
    client, notifications = intake
    admin = headers("admin")
    msw = headers("msw")
    account = {
        "patient_id": "M26-11-099998", "first_name": "Sample", "last_name": "Patient",
        "birthdate": "1980-01-01", "sex": "Female", "send_credentials_email": False,
    }
    assert client.post("/patients/register", headers=admin, json={**account, "category": "CHARITY"}).status_code == 409
    assert client.post("/patients/register", headers=admin, json={**account, "patient_id": "MSW_FA_1126-99"}).status_code == 409
    registration = client.post("/patients/register", headers=admin, json=account)
    assert registration.status_code == 200
    patient_id = registration.json()["patient"]["patient_id"]
    patient = endpoints.REGISTERED_PATIENTS_REGISTRY[0]
    assert patient["category"] == "REGULAR" and patient["has_account"]
    assert not patient["is_charity_beneficiary"]
    with notifications._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM msw_notifications").fetchone()[0] == 0

    assert client.patch(f"/patients/{patient_id}/classification", headers=admin, json={"classification": "CHARITY"}).status_code == 409
    assert client.put(f"/patients/{patient_id}", headers=admin, json={"category": "CHARITY"}).status_code == 409
    assert patient["category"] == "REGULAR"

    slip = {"diagnosis": "Sample diagnosis", "procedure": "Sample procedure", "total_quotation": 1000, "status": "MSW APPROVED"}
    assert client.post(f"/patients/{patient_id}/referral", headers=msw, json=slip).status_code == 403
    assert client.post("/patients/missing/referral", headers=admin, json=slip).status_code == 404
    submitted = client.post(f"/patients/{patient_id}/referral", headers=headers("nurse"), json=slip)
    assert submitted.status_code == 200
    referral = submitted.json()["referral"]
    assert referral["status"] == "PENDING"
    assert not patient["is_charity_beneficiary"]
    with notifications._connect() as conn:
        notification = conn.execute("SELECT recipient_user_id FROM msw_notifications WHERE related_patient_id = ?", (patient_id,)).fetchone()
        assert notification["recipient_user_id"] == "ALL_MSW"

    assert client.get("/referrals", headers=admin).status_code == 403
    assert client.get("/referrals", headers=msw).json()["referrals"][0]["id"] == referral["id"]
    status_url = f"/referrals/{referral['id']}/status"
    approve_url = f"/referrals/{referral['id']}/approve"
    assert client.patch(status_url, headers=admin, json={"status": "MSW APPROVED"}).status_code == 400
    assert client.post(approve_url, headers=admin, json={}).status_code == 403

    approved = client.post(approve_url, headers=msw, json={"patient_id": patient_id})
    assert approved.status_code == 200
    assert approved.json()["referral"]["approved_by"] == "test-msw"
    assert patient["charity_case_no"].startswith("MSW_FA_")
    assert patient["is_charity_beneficiary"]
    assert patient["category"] == patient["registration_type"] == "REGULAR"
    assert patient["patient_id"] == patient_id and patient["has_account"]
    assert len(endpoints.REGISTERED_PATIENTS_REGISTRY) == 1
    assert client.patch(status_url, headers=admin, json={"status": "CANCELLED"}).status_code == 409

    follow_up = client.post(f"/patients/{patient_id}/referral", headers=admin, json=slip)
    assert follow_up.status_code == 200
    follow_up_url = f"/referrals/{follow_up.json()['referral']['id']}"
    assert client.patch(f"{follow_up_url}/status", headers=admin, json={"status": "CANCELLED"}).status_code == 200
    assert client.post(f"{follow_up_url}/approve", headers=msw, json={}).status_code == 400
