# OFPHIL Document Registry Security and Legacy Record Audit

**Audit Date**: 2026-12-08  
**Target Artifact**: `storage/documents_registry.json` (14 records: 6 seeded, 8 non-seeded historical/runtime)  
**Scope**: Encryption-at-rest, access control, legacy provenance, processing consistency, SHA-256 integrity, and Git data protection.  
**Privacy Notice**: All evidence in this report is sanitized; no real patient PII or absolute local paths are exposed.

---

## 1. Executive Summary of Findings

| Area | Status | Key Finding & Action |
|---|---|---|
| Registry Encryption-at-Rest | **GAP REMEDIATED** | `storage/documents_registry.json` previously wrote plaintext JSON. Implemented backward-compatible AES-256-GCM field encryption (`enc:aes256gcm:`) in `DocumentAuthenticityService._save_registry()` / `_load_registry()` for `patient_name`, `extracted_text`, `ocr_result.extracted_text`, and `ocr_result.fields_detected` when `OFPHIL_ENCRYPTION_KEY_B64` is configured. |
| Static Route Exposure | **PASS** | `/storage/documents_registry.json` and `/documents_registry.json` return `404` (not publicly served). |
| API Endpoint Auth | **GAP IDENTIFIED** | `GET /api/v1/documents` currently returns `200` without authentication; documented as a required production hardening item. |
| Legacy & Seeded Provenance | **AUDITED** | 6 records (`doc-001`–`doc-006`) are seeded (`engine_used="Seeded"`); 5 are historical legacy/incomplete; 2 are historical completed; 1 is recent runtime (`EasyOCR`). Seeded records are excluded from formal ML metrics. |
| Legacy `FLAGGED_FOR_MANUAL_REVIEW` | **VERIFIED** | Originates solely from the legacy 3-tier migration block in `_load_registry()` (mapping historical `"Counterfeit"` -> `"FLAGGED_FOR_MANUAL_REVIEW"`). Active automated Pipeline 1 does not mandate manual review. |
| SHA-256 Integrity | **PASS** | All 14 records contain SHA-256 hashes. Added `verify_document_integrity()` and verified `VERIFIED`, `INTEGRITY_MISMATCH`, `FILE_MISSING`, and `RECORD_NOT_FOUND` on isolated disposable files (5/5 PASS). |
| Git Tracking | **GAP IDENTIFIED** | `storage/documents_registry.json` is tracked in Git (`c05b40f`, `2dd2164`, `e8d1567`). Reported without rewriting Git history; must be excluded from future commits. |

## 2. Companion Artifacts
- [OFPHIL_REGISTRY_ENCRYPTION_COVERAGE.csv](OFPHIL_REGISTRY_ENCRYPTION_COVERAGE.csv)
- [OFPHIL_REGISTRY_ACCESS_CONTROL_RESULTS.json](OFPHIL_REGISTRY_ACCESS_CONTROL_RESULTS.json)
- [OFPHIL_LEGACY_RECORD_PROVENANCE_AUDIT.csv](OFPHIL_LEGACY_RECORD_PROVENANCE_AUDIT.csv)
- [OFPHIL_REGISTRY_INTEGRITY_TEST_RESULTS.csv](OFPHIL_REGISTRY_INTEGRITY_TEST_RESULTS.csv)
- [OFPHIL_REGISTRY_PRIVACY_VERIFICATION.md](OFPHIL_REGISTRY_PRIVACY_VERIFICATION.md)
