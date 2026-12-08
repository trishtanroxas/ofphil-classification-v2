# OFPHIL Legacy Registry Encryption Migration Readiness

**Date**: 2026-12-08  
**Current Status**: **READY — AWAITING PROJECT OWNER APPROVAL** (production `storage/documents_registry.json` untouched).

## Pre-Migration Checklist & Procedure
1. **Protected Backup**: Copy `storage/documents_registry.json` to a timestamped offline backup before running migration.
2. **Key Verification**: Confirm `OFPHIL_ENCRYPTION_KEY_B64` (32-byte URL-safe base64 AES-256 key) and `OFPHIL_REQUIRE_ENCRYPTION=true` are set in the deployment environment.
3. **Dry-Run & Idempotency**: Verified on an isolated fictional copy (`OFPHIL_LEGACY_ENCRYPTION_MIGRATION_TEST_RESULTS.json`): 2/2 records preserved, IDs and assessment associations intact, `enc:aes256gcm:` applied to `patient_name`, `extracted_text`, `ocr_result.extracted_text`, and `ocr_result.fields_detected`, second pass idempotent (no double encryption), exact round-trip decryption verified.
4. **Rollback**: Restore the timestamped pre-migration backup if any anomaly occurs; `_load_registry()` remains backward-compatible with plaintext records.
