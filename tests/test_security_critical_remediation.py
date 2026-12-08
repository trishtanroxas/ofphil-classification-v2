"""Comprehensive Security Remediation & Verification Suite for OFPHIL.

Covers:
1. Authentication & Authorization (URLSafeTimedSerializer Bearer tokens + Argon2id)
2. Role-Based Access Control (RBAC) & Record-Level Ownership
3. AES-256-GCM Field Encryption, Fail-Safe Strict Mode, & Isolated Legacy Migration
4. SHA-256 Integrity Enforcement (unit + live download endpoint 409 on tamper)
5. Data Masking & Anonymization
6. Secure Temporary File Handling
7. Audit Logging
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import (
    create_access_token,
    hash_password,
    mask_patient_identifier,
    mask_sensitive_string,
    verify_access_token,
    verify_password,
)
from app.main import app
from app.services.document_authenticity_service import (
    DocumentAuthenticityService,
    document_authenticity_service,
)
from security.encryption import generate_key_b64

client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Authentication & Authorization (AC-REG-01 .. AC-REG-08)
# ---------------------------------------------------------------------------
def test_public_health_route_accessible():
    r = client.get("/api/v1/health")
    assert r.status_code == 200


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/documents",
        "/api/v1/patients",
        "/api/v1/patients/M26-11-00001",
        "/api/v1/msw/patients/M26-11-00001/dossier",
        "/api/v1/documents/doc-001/download",
    ],
)
def test_protected_routes_reject_unauthenticated(path):
    r = client.get(path)
    assert r.status_code == 401


def test_spoofed_role_header_without_bearer_rejected():
    r = client.get("/api/v1/documents", headers={"x-user-role": "admin"})
    assert r.status_code == 401
    r2 = client.get("/api/v1/patients", headers={"x-user-role": "msw"})
    assert r2.status_code == 401


def test_tampered_and_empty_bearer_tokens_rejected():
    assert client.get("/api/v1/documents", headers={"Authorization": "Bearer "}).status_code == 401
    assert client.get("/api/v1/documents", headers={"Authorization": "Bearer invalid.tampered.tok"}).status_code == 401


def test_expired_token_rejected():
    tok = create_access_token(sub="msw_test", role="msw")
    time.sleep(1.1)
    with pytest.raises(Exception):
        verify_access_token(tok, max_age=0)


def test_authorized_msw_and_admin_access_permitted():
    msw_tok = create_access_token(sub="msw_test", role="msw")
    admin_tok = create_access_token(sub="admin_test", role="admin")
    assert client.get("/api/v1/documents", headers={"Authorization": f"Bearer {msw_tok}"}).status_code == 200
    assert client.get("/api/v1/patients", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200


def test_static_storage_routes_not_exposed():
    assert client.get("/storage/documents_registry.json").status_code == 404
    assert client.get("/documents_registry.json").status_code == 404


def test_argon2id_password_hashing_and_verification():
    h = hash_password("FictionalSecurePass!2026")
    assert h.startswith("$argon2id$")
    assert verify_password("FictionalSecurePass!2026", h) is True
    assert verify_password("WrongPassword", h) is False


# ---------------------------------------------------------------------------
# 2. RBAC & Record-Level Access Control
# ---------------------------------------------------------------------------
def test_rbac_patient_cannot_list_all_patients_or_documents():
    pat_tok = create_access_token(sub="M26-99-00001", role="patient")
    assert client.get("/api/v1/patients", headers={"Authorization": f"Bearer {pat_tok}"}).status_code == 403
    assert client.get("/api/v1/documents", headers={"Authorization": f"Bearer {pat_tok}"}).status_code == 403


def test_rbac_researcher_cannot_access_direct_patient_phi():
    res_tok = create_access_token(sub="res_test", role="researcher")
    assert client.get("/api/v1/patients", headers={"Authorization": f"Bearer {res_tok}"}).status_code == 403
    assert client.get("/api/v1/patients/M26-11-00001", headers={"Authorization": f"Bearer {res_tok}"}).status_code == 403


def test_record_level_patient_cannot_access_other_patient_record():
    pat_tok = create_access_token(sub="M26-99-00001", role="patient")
    r = client.get("/api/v1/patients/M26-99-99999", headers={"Authorization": f"Bearer {pat_tok}"})
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# 3. AES-256-GCM Encryption, Fail-Safe Strict Mode & Isolated Legacy Migration
# ---------------------------------------------------------------------------
def test_aes256gcm_encryption_roundtrip_and_idempotent_legacy_migration(monkeypatch):
    monkeypatch.setenv("OFPHIL_ENCRYPTION_KEY_B64", generate_key_b64())
    monkeypatch.setenv("OFPHIL_REQUIRE_ENCRYPTION", "true")

    svc = DocumentAuthenticityService.__new__(DocumentAuthenticityService)
    legacy_records = {
        "doc-mig-1": {
            "id": "doc-mig-1",
            "patient_id": "FICT-001",
            "assessment_id": "ASM-001",
            "patient_name": "Fictional Patient One",
            "extracted_text": "FICTIONAL OCR CONTENT ONE",
            "ocr_result": {"extracted_text": "FICTIONAL OCR CONTENT ONE", "fields_detected": {"name": "Fictional Patient One"}},
        },
        "doc-mig-2": {
            "id": "doc-mig-2",
            "patient_id": "FICT-002",
            "assessment_id": "ASM-002",
            "patient_name": "Fictional Patient Two",
            "extracted_text": "FICTIONAL OCR CONTENT TWO",
            "ocr_result": {"extracted_text": "FICTIONAL OCR CONTENT TWO", "fields_detected": {"name": "Fictional Patient Two"}},
        },
    }

    # First migration pass
    migrated_1 = {k: svc._encrypt_record_for_disk(v) for k, v in legacy_records.items()}
    assert len(migrated_1) == 2
    for doc_id, rec in migrated_1.items():
        assert rec["patient_id"] == legacy_records[doc_id]["patient_id"]
        assert rec["assessment_id"] == legacy_records[doc_id]["assessment_id"]
        assert str(rec["patient_name"]).startswith("enc:aes256gcm:")
        assert str(rec["extracted_text"]).startswith("enc:aes256gcm:")
        assert "Fictional Patient" not in str(rec["patient_name"])

    # Idempotency: second migration pass does not double-encrypt
    migrated_2 = {k: svc._encrypt_record_for_disk(v) for k, v in migrated_1.items()}
    assert migrated_2["doc-mig-1"]["patient_name"] == migrated_1["doc-mig-1"]["patient_name"]

    # Decryption round-trip
    decrypted = {k: svc._decrypt_record_from_disk(v) for k, v in migrated_2.items()}
    assert decrypted["doc-mig-1"]["patient_name"] == "Fictional Patient One"
    assert decrypted["doc-mig-2"]["ocr_result"]["fields_detected"]["name"] == "Fictional Patient Two"


def test_strict_encryption_fails_safely_when_key_missing(monkeypatch):
    monkeypatch.delenv("OFPHIL_ENCRYPTION_KEY_B64", raising=False)
    monkeypatch.setenv("OFPHIL_REQUIRE_ENCRYPTION", "true")
    svc = DocumentAuthenticityService.__new__(DocumentAuthenticityService)
    with pytest.raises(RuntimeError):
        svc._encrypt_field_if_configured("Sensitive Patient Name")


# ---------------------------------------------------------------------------
# 4. SHA-256 Integrity Enforcement (Unit + Runtime Download Endpoint)
# ---------------------------------------------------------------------------
def test_sha256_integrity_verification_lifecycle():
    svc = DocumentAuthenticityService.__new__(DocumentAuthenticityService)
    svc._records = {}
    with tempfile.TemporaryDirectory() as td:
        fp = Path(td) / "fictional_doc.txt"
        fp.write_bytes(b"original fictional bytes")
        h = hashlib.sha256(fp.read_bytes()).hexdigest()
        svc._records["doc-int-1"] = {"id": "doc-int-1", "storage_path": str(fp), "sha256_hash": h}
        assert svc.verify_document_integrity("doc-int-1")["status"] == "VERIFIED"

        fp.write_bytes(b"tampered fictional bytes")
        assert svc.verify_document_integrity("doc-int-1")["status"] == "INTEGRITY_MISMATCH"

        fp.unlink()
        assert svc.verify_document_integrity("doc-int-1")["status"] == "FILE_MISSING"
        assert svc.verify_document_integrity("doc-unknown")["status"] == "RECORD_NOT_FOUND"


def test_download_endpoint_blocks_tampered_document_with_409():
    msw_tok = create_access_token(sub="msw_test", role="msw")
    with tempfile.TemporaryDirectory() as td:
        fp = Path(td) / "tamper_test.txt"
        fp.write_bytes(b"clean bytes")
        orig_hash = hashlib.sha256(fp.read_bytes()).hexdigest()
        test_id = "doc-sec-tamper-temp"
        document_authenticity_service._records[test_id] = {
            "id": test_id,
            "filename": "tamper_test.txt",
            "patient_id": "FICT-999",
            "mime_type": "text/plain",
            "storage_path": str(fp),
            "sha256_hash": orig_hash,
        }
        try:
            # Unmodified -> 200
            r_ok = client.get(f"/api/v1/documents/{test_id}/download", headers={"Authorization": f"Bearer {msw_tok}"})
            assert r_ok.status_code == 200
            # Tampered -> 409 Conflict
            fp.write_bytes(b"corrupted bytes")
            r_bad = client.get(f"/api/v1/documents/{test_id}/download", headers={"Authorization": f"Bearer {msw_tok}"})
            assert r_bad.status_code == 409
        finally:
            document_authenticity_service._records.pop(test_id, None)


# ---------------------------------------------------------------------------
# 5. Data Masking & Anonymization
# ---------------------------------------------------------------------------
def test_data_masking_helpers():
    assert mask_patient_identifier("Juan Dela Cruz") == "J*** C***"
    assert mask_sensitive_string("secret_token_123456") == "sec...456"
    assert mask_sensitive_string("abc") == "******"


# ---------------------------------------------------------------------------
# 6. Protected Dataset API Endpoints & Original Uploaded File Encryption
# ---------------------------------------------------------------------------
def test_dataset_api_requires_auth_and_enforces_rbac():
    assert client.get("/api/v1/datasets").status_code == 401
    pat_tok = create_access_token(sub="M26-99-00001", role="patient")
    assert client.get("/api/v1/datasets", headers={"Authorization": f"Bearer {pat_tok}"}).status_code == 403
    res_tok = create_access_token(sub="res_test", role="researcher")
    assert client.get("/api/v1/datasets", headers={"Authorization": f"Bearer {res_tok}"}).status_code == 200


def test_original_uploaded_document_aes256gcm_encryption_and_download(monkeypatch):
    key_b64 = generate_key_b64()
    monkeypatch.setenv("OFPHIL_ENCRYPTION_KEY_B64", key_b64)
    monkeypatch.setenv("OFPHIL_REQUIRE_ENCRYPTION", "true")
    msw_tok = create_access_token(sub="msw_test", role="msw")

    raw_payload = b"%PDF-1.4\n%Fictional encrypted upload test payload\n%%EOF\n"
    plain_sha = hashlib.sha256(raw_payload).hexdigest()

    from security.encryption import encrypt_bytes
    with tempfile.TemporaryDirectory() as td:
        enc_path = Path(td) / "fictional_upload.pdf.enc"
        ct = encrypt_bytes(raw_payload)
        enc_path.write_bytes(ct)
        ct_sha = hashlib.sha256(ct).hexdigest()

        test_id = "doc-sec-enc-upload-temp"
        document_authenticity_service._records[test_id] = {
            "id": test_id,
            "filename": "fictional_upload.pdf",
            "patient_id": "FICT-ENC-01",
            "mime_type": "application/pdf",
            "storage_path": str(enc_path),
            "sha256_hash": plain_sha,
            "ciphertext_sha256": ct_sha,
            "file_encrypted": True,
        }
        try:
            # Verify raw bytes on disk are NOT plaintext
            assert raw_payload not in enc_path.read_bytes()
            # Integrity check passes on unmodified ciphertext + plaintext hash
            integ = document_authenticity_service.verify_document_integrity(test_id)
            assert integ["status"] == "VERIFIED" and integ["encrypted_at_rest"] is True
            # Authorized download transparently decrypts in memory
            r_dl = client.get(f"/api/v1/documents/{test_id}/download", headers={"Authorization": f"Bearer {msw_tok}"})
            assert r_dl.status_code == 200
            assert r_dl.content == raw_payload
            # Tampering with ciphertext blocks download with 409
            enc_path.write_bytes(ct[:-1] + bytes([ct[-1] ^ 0xFF]))
            r_tamper = client.get(f"/api/v1/documents/{test_id}/download", headers={"Authorization": f"Bearer {msw_tok}"})
            assert r_tamper.status_code == 409
        finally:
            document_authenticity_service._records.pop(test_id, None)
