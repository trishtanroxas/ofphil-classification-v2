"""Centralized Cross-Cutting Security & Privacy Layer for OFPHIL Pipeline 1."""
from .access_control import AccessDeniedError, authorize, safe_resolve_under
from .audit_logger import DATA_ZONES, can_delete_zone_artifact, log_security_event
from .data_masking import mask_sensitive_text, redact_ocr_for_log
from .encryption import decrypt_bytes, decrypt_file, encrypt_bytes, encrypt_file, generate_key_b64, load_key_from_env
from .file_integrity import compute_sha256, verify_sha256
from .secure_tempfiles import SecureTempWorkspace

__all__ = [
    "AccessDeniedError",
    "authorize",
    "safe_resolve_under",
    "DATA_ZONES",
    "can_delete_zone_artifact",
    "log_security_event",
    "mask_sensitive_text",
    "redact_ocr_for_log",
    "encrypt_bytes",
    "decrypt_bytes",
    "encrypt_file",
    "decrypt_file",
    "generate_key_b64",
    "load_key_from_env",
    "compute_sha256",
    "verify_sha256",
    "SecureTempWorkspace",
]
