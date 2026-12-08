# Privacy, Security & Data Governance Requirements

Preserves `backend/security/` (`encryption.py`, `file_integrity.py`, `access_control.py`, `data_masking.py`, `secure_tempfiles.py`, `audit_logger.py`):
- **RBAC:** Restrict signature reference datasets and external verification logs to authorized OFPHIL investigators.
- **No Public Signature Exposure:** Never return raw signature crops in public API responses.
- **PII Redaction:** Mask patient names, phone numbers, emails, and raw OCR text in application logs (RA 10173 / Philippine Data Privacy Act compliance).
- **Third-Party Transfer Restriction:** Never upload patient documents to unauthorized external websites.
