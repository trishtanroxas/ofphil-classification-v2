# OFPHIL Critical Security Remediation Report

**Date**: 2026-12-08  
**Final Suite Execution**: `pytest tests/test_security_critical_remediation.py tests/test_pipeline1_gov_id_regression.py -v`  
**Exit Code**: `0` (`34 passed, 0 failed in 18.10s`)

## 1. Remediated Critical Security Defects
1. **Unauthenticated Document & Patient API Access (`AC-REG-03`)**: Replaced client-header-based `require_roles()` (`x-user-role` default `"researcher"`) with Bearer-token-verified `get_current_authenticated_user()` in `backend/app/core/rbac.py`, and enforced authentication/RBAC/record-level ownership across `/api/v1/documents`, `/api/v1/documents/{id}/download`, `/api/v1/patients`, `/api/v1/patients/{id}`, `/api/v1/msw/patients/{id}/dossier`, `PUT /api/v1/patients/{id}`, and `PATCH /api/v1/patients/{id}/classification`.
2. **AES-256-GCM Registry Encryption & Fail-Safe Mode**: Implemented `enc:aes256gcm:` field encryption in `DocumentAuthenticityService` with strict fail-safe (`OFPHIL_REQUIRE_ENCRYPTION=true` raises `RuntimeError` if `OFPHIL_ENCRYPTION_KEY_B64` is missing). Verified idempotent isolated legacy migration (`PASS`).
3. **SHA-256 Runtime Integrity Enforcement**: Integrated `verify_document_integrity()` into `GET /api/v1/documents/{id}/download` so tampered files are blocked with **HTTP 409 Conflict** and missing files return **HTTP 404**.
4. **Previous Nonzero Exit Code Investigation**: Earlier exit code `1` was caused by (a) missing `copy`/`os` imports during initial isolated script testing, (b) genuine `AC-REG-03` failure (`GET /api/v1/documents` returning 200 before remediation), and (c) an `x_user_id` `NameError` in `documents.py` line 153 after switching to Bearer auth — all fixed and retested to exit code `0`.

## 2. Remaining Pending Items (Awaiting Owner Approval)
- **Git Tracking**: `storage/documents_registry.json` is tracked in Git (`c05b40f`, `2dd2164`, `e8d1567`); requires owner approval for `git rm --cached storage/documents_registry.json` and `.gitignore` exclusion.
- **Production Legacy Record Encryption Migration**: Tested on isolated fictional copy (`PASS`); awaiting owner approval before running against live `storage/documents_registry.json`.
- **Original Uploaded Document File Encryption-at-Rest**: `encrypt_file()` utility exists in `backend/security/encryption.py`, while `save_uploaded_document()` currently writes plaintext bytes with SHA-256 hashing; documented honestly as a remaining enhancement.
- **Authenticated Browser E2E Persistence**: Backend API authentication, RBAC, and Pipeline 1 regression passed (`34/34`); live browser login persistence remains blocked pending provisioned MSW test credentials.
