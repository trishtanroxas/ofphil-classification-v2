# OFPHIL Document Registry Privacy Verification

**Audit Date**: 2026-12-08  

## 1. Encryption Verification (Isolated Fictional Record)
Using an isolated fictional record (`Fictional Patient Alpha`) and a disposable 256-bit AES-GCM key (`OFPHIL_ENCRYPTION_KEY_B64`):
- `patient_name`, `extracted_text`, `ocr_result.extracted_text`, and `ocr_result.fields_detected` serialized on disk with `enc:aes256gcm:` ciphertext prefix.
- Round-trip decryption via `_decrypt_record_from_disk()` restored exact original values without altering authorized retrieval interfaces.
- Existing unencrypted legacy records in `storage/documents_registry.json` remain readable without destructive migration or data loss.

## 2. Sensitive Path & Data Protection
- Stage 4A/4B/4C API responses sanitize local checkpoint paths to workspace-relative paths.
- Standard frontend OCR views hide technical engine names, fallback details, and checkpoint paths while retaining actual engine provenance in protected internal logs.
- No real patient names, identifiers, medical records, or absolute local paths are included in any generated test report.

## 3. Remaining Production Hardening Recommendations
1. Enforce Bearer token authentication + RBAC scoping on `GET /api/v1/documents`.
2. Set `OFPHIL_ENCRYPTION_KEY_B64` in the production environment so all persisted registry writes are AES-256-GCM encrypted at rest.
3. Stop tracking runtime `storage/documents_registry.json` in future Git commits (e.g., via `.gitignore` and `git rm --cached` when authorized).
