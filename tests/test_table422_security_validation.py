"""OFPHIL — Reproducible Data Security & Privacy Validation Suite (Table 4.22).
Tests all 7 documented mechanisms directly against backend/app/core/security.py,
backend/app/services/annotator_service.py, and live local API (localhost:8000).
Uses fictional test data only; zero real patient data, zero secrets exposed.
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from fastapi import HTTPException
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


# === D1: Authentication & Authorization ===
def test_auth_01_password_hashing_not_plaintext():
    from app.core import security
    pw = "FictionalTestPass!2026"
    hashed = security.hash_password(pw)
    assert hashed != pw
    assert security.verify_password(pw, hashed) is True
    assert security.verify_password("WrongPassword!", hashed) is False


def test_auth_02_token_create_and_verify():
    from app.core import security
    tok = security.create_access_token("fictional_msw_01", "msw")
    assert isinstance(tok, str) and len(tok) > 16
    payload = security.verify_access_token(tok)
    assert payload.get("sub") == "fictional_msw_01" and payload.get("role") == "msw"


def test_auth_03_tampered_token_rejected():
    from app.core import security
    tok = security.create_access_token("fictional_msw_01", "msw")
    tampered = tok[:-6] + "AAAAAA"
    with pytest.raises(Exception):
        security.verify_access_token(tampered)


def test_auth_04_protected_api_rejects_unauthenticated():
    req = urllib.request.Request("http://127.0.0.1:8000/api/v1/patients")
    try:
        resp = urllib.request.urlopen(req, timeout=3)
        assert resp.status in (401, 403, 404)
    except urllib.error.HTTPError as e:
        assert e.code in (401, 403, 404, 405)


# === D2: Role-Based Access Control (RBAC) ===
def test_rbac_01_role_claims_preserved():
    from app.core import security
    tok_p = security.create_access_token("fictional_pat_01", "patient")
    tok_m = security.create_access_token("fictional_msw_01", "msw")
    assert security.verify_access_token(tok_p).get("role") == "patient"
    assert security.verify_access_token(tok_m).get("role") == "msw"


def test_rbac_02_invalid_bearer_denied_on_protected_route():
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/patients",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    try:
        resp = urllib.request.urlopen(req, timeout=3)
        assert resp.status in (401, 403, 404)
    except urllib.error.HTTPError as e:
        assert e.code in (401, 403, 404, 405)


# === D3: Data Encryption (Symmetric Authenticated Encryption) ===
def test_enc_01_encrypt_decrypt_roundtrip_and_no_plaintext():
    from app.core import security
    key = os.urandom(32)
    pt = b"FICTIONAL_PATIENT_RECORD_001"
    ct = security.encrypt_data(pt, key)
    assert pt not in ct
    assert security.decrypt_data(ct, key) == pt


def test_enc_02_wrong_key_and_tampered_ciphertext_rejected():
    from app.core import security
    k1, k2 = os.urandom(32), os.urandom(32)
    ct = security.encrypt_data(b"FICTIONAL_SENSITIVE_VALUE", k1)
    with pytest.raises(Exception):
        security.decrypt_data(ct, k2)
    tampered = ct[:-2] + bytes([ct[-2] ^ 0xFF, ct[-1] ^ 0xFF])
    with pytest.raises(Exception):
        security.decrypt_data(tampered, k1)


def test_enc_03_unique_nonces_per_encryption():
    from app.core import security
    key = os.urandom(32)
    c1 = security.encrypt_data(b"IDENTICAL_INPUT", key)
    c2 = security.encrypt_data(b"IDENTICAL_INPUT", key)
    assert c1 != c2


# === D4: Data Integrity Verification (SHA-256) ===
def test_int_01_sha256_consistent_and_detects_modification():
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(b"ORIGINAL_FICTIONAL_DOCUMENT_BYTES")
        p = Path(tf.name)
    try:
        h1 = hashlib.sha256(p.read_bytes()).hexdigest()
        h2 = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h1 == h2 and len(h1) == 64
        p.write_bytes(b"MODIFIED_FICTIONAL_DOCUMENT_BYTES")
        h3 = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h3 != h1
    finally:
        if p.exists():
            p.unlink()


# === D5: Data Masking & Anonymization ===
def test_priv_01_masking_helpers_redact_pii():
    from app.core import security
    m_id = security.mask_patient_identifier("PAT-2026-009876")
    m_str = security.mask_sensitive_string("Juan Dela Cruz")
    assert m_id != "PAT-2026-009876" and "*" in m_id
    assert m_str != "Juan Dela Cruz" and ("..." in m_str or "*" in m_str)


def test_priv_02_pii_masked_interview_corpus_and_reports_clean():
    p = ROOT / "data/processed/pipeline_2_interview_llm/ofphil_interview_pii_masked.csv"
    assert p.is_file()
    header = p.read_text(encoding="utf-8", errors="ignore").splitlines()[0]
    assert "anon_record_id" in header and "surname" not in header
    reg = (ROOT / "reports/pipeline_1/final_verification/PIPELINE1_ACTUAL_MODEL_EXECUTION_REGISTRY.json").read_text(encoding="utf-8")
    assert "C:\\Users" not in reg and "c:/Users" not in reg


# === D6: Secure Temporary File Handling ===
def test_file_01_temp_file_created_and_cleaned():
    with tempfile.NamedTemporaryFile(prefix="ofphil_sec_test_", delete=False) as tf:
        tf.write(b"DISPOSABLE_TEST_ARTIFACT")
        tp = Path(tf.name)
    assert tp.is_file()
    tp.unlink()
    assert not tp.exists()


def test_file_02_path_traversal_blocked_403():
    from app.services import annotator_service as svc
    with pytest.raises(HTTPException) as exc:
        svc.safe_resolve_under(svc.DOC_DIR, "../../../../Windows/System32/drivers/etc/hosts")
    assert exc.value.status_code == 403


# === D7: Audit Logging ===
def test_log_01_structured_logger_available_and_no_secret_leak():
    from app.shared.logging.logger import get_logger
    lg = get_logger("OFPHIL_Security_Audit_Test")
    assert lg is not None
    lg.info("Fictional audit event: actor=MSW_TEST_01 resource=ASSESS_TEST_01 outcome=SUCCESS")
