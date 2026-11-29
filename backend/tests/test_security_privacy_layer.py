"""Automated Security & Privacy Layer Tests (all 12 required categories)."""
import os
from pathlib import Path
import pytest

from security import (
    AccessDeniedError,
    SecureTempWorkspace,
    authorize,
    can_delete_zone_artifact,
    compute_sha256,
    decrypt_bytes,
    decrypt_file,
    encrypt_bytes,
    encrypt_file,
    generate_key_b64,
    load_key_from_env,
    log_security_event,
    mask_sensitive_text,
    redact_ocr_for_log,
    safe_resolve_under,
    verify_sha256,
)


def test_aes256_gcm_encryption_decryption_and_tamper_detection(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("OFPHIL_ENCRYPTION_KEY_B64", generate_key_b64())
    key = load_key_from_env()
    plaintext = b"Sensitive OFPHIL patient document bytes"
    ct = encrypt_bytes(plaintext, key=key)
    assert ct != plaintext
    assert decrypt_bytes(ct, key=key) == plaintext

    # Tampered ciphertext must fail authentication
    bad = bytearray(ct)
    bad[-1] ^= 0xFF
    with pytest.raises(Exception):
        decrypt_bytes(bytes(bad), key=key)

    src = tmp_path / "doc.bin"
    enc = tmp_path / "doc.bin.enc"
    dec = tmp_path / "doc.bin.dec"
    src.write_bytes(plaintext)
    encrypt_file(src, enc, key=key)
    decrypt_file(enc, dec, key=key)
    assert dec.read_bytes() == plaintext


def test_rbac_enforcement_and_unauthorized_rejection():
    assert authorize("Admin", "checkpoint:write") is True
    assert authorize("MSW", "human_review:write") is True
    with pytest.raises(AccessDeniedError):
        authorize("Patient", "raw_document:read")
    with pytest.raises(AccessDeniedError):
        authorize("MSW", "checkpoint:write")
    with pytest.raises(AccessDeniedError):
        authorize("UnknownRole", "pipeline:execute")


def test_sha256_integrity_and_tamper_detection(tmp_path: Path):
    f = tmp_path / "original.jpg"
    f.write_bytes(b"original-image-bytes")
    h = compute_sha256(f)
    assert verify_sha256(f, h)["integrity_verified"] is True
    f.write_bytes(b"modified-image-bytes")
    assert verify_sha256(f, h)["integrity_verified"] is False


def test_path_traversal_protection(tmp_path: Path):
    base = tmp_path / "zone_a"
    base.mkdir()
    ok = safe_resolve_under(base, "doc.jpg")
    assert ok.parent == base.resolve()
    with pytest.raises(AccessDeniedError):
        safe_resolve_under(base, "../../etc/passwd")


def test_secure_tempfiles_cleanup_and_audit_retention(tmp_path: Path):
    with SecureTempWorkspace(tmp_path, retain_for_audit=False) as ws:
        tmp_file = ws / "crop.png"
        tmp_file.write_bytes(b"crop")
        assert tmp_file.exists()
    assert not ws.exists()

    with SecureTempWorkspace(tmp_path, retain_for_audit=True) as ws2:
        (ws2 / "audit.png").write_bytes(b"audit")
    assert ws2.exists()


def test_pii_masking_audit_logging_and_retention_policy(tmp_path: Path):
    masked = mask_sensitive_text("Contact 09171234567 or juan@example.com, income PHP 12,500.00")
    assert "09171234567" not in masked
    assert "juan@example.com" not in masked
    assert "12,500" not in masked
    assert "[OCR_REDACTED" in redact_ocr_for_log("Juan Dela Cruz 123 Street")

    log_file = tmp_path / "audit.log"
    rec = log_security_event(
        log_file, "DOC_ACCESS", "MSW", "ALLOWED",
        resource="ind_p_001.jpeg",
        details={"password": "secret", "note": "Called 09171234567"},
    )
    assert rec["details"]["password"] == "[REDACTED_SECRET]"
    assert "09171234567" not in rec["details"]["note"]
    assert log_file.exists()

    assert can_delete_zone_artifact("Zone_A_Raw_Documents", age_days=9999) is False
    assert can_delete_zone_artifact("Zone_B_Processing_Storage", age_days=2) is True
    assert can_delete_zone_artifact("Zone_B_Processing_Storage", age_days=0.2) is False
