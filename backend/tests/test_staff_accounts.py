import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from itsdangerous import BadSignature

from app.api.v1.endpoints import auth_recovery, staff
from app.core.security import create_access_token, verify_access_token
from app.services import recovery_service, staff_service


@pytest.fixture
def staff_api(tmp_path, monkeypatch):
    monkeypatch.setattr(staff_service, "STAFF_DB", tmp_path / "staff_accounts.db")
    monkeypatch.setattr(recovery_service, "OTP_SESSIONS_FILE", tmp_path / "otp_sessions.json")
    monkeypatch.setattr(recovery_service, "PATIENT_CREDENTIALS_FILE", tmp_path / "patient_credentials.json")
    monkeypatch.setattr(auth_recovery, "recovery_service", recovery_service.PasswordRecoveryService())
    monkeypatch.setattr(staff, "log_audit_event", lambda *args, **kwargs: None)
    monkeypatch.setattr(recovery_service, "log_audit_event", lambda *args, **kwargs: None)
    delivered = {}

    def send_test_otp(**email):
        delivered[email["to_email"]] = email["code"]
        return True, None

    monkeypatch.setattr(recovery_service, "send_login_2fa_otp_email", send_test_otp)
    app = FastAPI()
    app.include_router(staff.router)
    app.include_router(auth_recovery.router)
    return TestClient(app), delivered


@pytest.mark.parametrize(("role", "login_role", "destination"), [
    ("nurse", "admin", "/admin/patient-records"),
    ("msw", "msw", "/dashboard"),
    ("admin", "admin", "/admin/patient-records"),
])
def test_created_staff_can_sign_in_and_suspension_revokes_access(staff_api, monkeypatch, role, login_role, destination):
    client, delivered = staff_api
    admin_headers = {"Authorization": f"Bearer {create_access_token('test-admin', 'admin')}"}
    nurse_headers = {"Authorization": f"Bearer {create_access_token('test-nurse', 'nurse')}"}
    account = {
        "username": "New_Staff", "name": "Test Staff", "email": "staff@example.test",
        "role": role, "department": "Synthetic Test", "contactNumber": "09123456789",
        "password": "test-only-password!",
    }

    assert client.post("/admin/staff", json=account).status_code == 401
    assert client.post("/admin/staff", json=account, headers=nurse_headers).status_code == 403
    created = client.post("/admin/staff", json=account, headers=admin_headers)
    assert created.status_code == 201
    staff_id = created.json()["id"]
    assert "password" not in created.text and "auth_version" not in created.text
    assert staff_service.staff_by_username("new_staff")["password_hash"].startswith("$argon2id$")
    assert client.post("/admin/staff", json=account, headers=admin_headers).status_code == 409
    assert any(row["id"] == staff_id for row in client.get("/admin/staff", headers=admin_headers).json())

    # A fresh recovery service reads the same persisted account when authenticating.
    monkeypatch.setattr(auth_recovery, "recovery_service", recovery_service.PasswordRecoveryService())
    login = {"username": "new_staff", "password": account["password"], "role": login_role}
    assert client.post("/auth/login", json={**login, "password": "incorrect"}).status_code == 401
    wrong_portal = "admin" if role == "msw" else "msw"
    assert client.post("/auth/login", json={**login, "role": wrong_portal}).status_code == 401
    authenticated = client.post("/auth/login", json=login)
    assert authenticated.status_code == 200
    assert authenticated.json()["role"] == role
    assert authenticated.json()["status"] == "2fa_required"
    session_id = authenticated.json()["session_id"]
    assert client.post("/auth/2fa/send-otp", json={"session_id": session_id, "delivery_method": "email"}).status_code == 200
    verified = client.post("/auth/verify-2fa", json={
        "session_id": session_id, "otp_code": delivered[account["email"]], "role": role,
    })
    assert verified.status_code == 200
    assert verified.json()["redirect_url"] == destination
    token = verified.json()["access_token"]
    assert verify_access_token(token)["sub"] == staff_id

    changes = {key: account[key] for key in ("name", "email", "role", "department")}
    assert client.put(f"/admin/staff/{staff_id}", json={**changes, "status": "Suspended"}, headers=admin_headers).status_code == 200
    assert client.post("/auth/login", json=login).status_code == 401
    with pytest.raises(BadSignature):
        verify_access_token(token)
    assert client.put(f"/admin/staff/{staff_id}", json={**changes, "status": "Active"}, headers=admin_headers).status_code == 200
    with pytest.raises(BadSignature):
        verify_access_token(token)
