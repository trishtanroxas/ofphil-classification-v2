# Pipeline 1 Security Implementation Report

| Control | Module | Status |
|---|---|---|
| AES-256-GCM Encryption at Rest | `backend/security/encryption.py` (`cryptography 50.0.2`) | `IMPLEMENTED` / `TESTED` |
| Encryption in Transit (HTTPS/TLS) | Deployment reverse-proxy / FastAPI TLS | `CONFIGURED` (localhost HTTP dev exception documented) |
| RBAC (`Admin`, `MSW`, `Patient`) & Path Traversal | `backend/security/access_control.py` | `IMPLEMENTED` / `TESTED` |
| Patient PII & OCR Log Masking | `backend/security/data_masking.py` | `IMPLEMENTED` / `TESTED` |
| SHA-256 File & Checkpoint Integrity | `backend/security/file_integrity.py` | `IMPLEMENTED` / `TESTED` |
| Secure Temporary File Management (Zone B) | `backend/security/secure_tempfiles.py` | `IMPLEMENTED` / `TESTED` |
| Security Audit Logging & Data Zone Retention | `backend/security/audit_logger.py` | `IMPLEMENTED` / `TESTED` |
| SQLite Database Encryption | N/A | `NOT_IMPLEMENTED` (honestly reported; not claimed active) |
