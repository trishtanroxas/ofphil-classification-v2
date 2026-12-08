# OFPHIL Final Security Validation Report

Complete evidence package generated under `reports/security/final_validation/` with JUnit XML (`OFPHIL_SECURITY_REGRESSION_RESULTS.xml`) and 5 300-DPI graphs.


---

## Document Registry Security & Legacy Record Audit Addendum (2026-12-08)

An additional audit of `storage/documents_registry.json` (14 records: 6 seeded, 8 non-seeded) was completed and documented in `OFPHIL_DOCUMENT_REGISTRY_SECURITY_AUDIT.md`:
- **Encryption-at-Rest Remediation**: Implemented backward-compatible AES-256-GCM field encryption (`enc:aes256gcm:`) for sensitive registry fields (`patient_name`, `extracted_text`, `ocr_result.extracted_text`, `ocr_result.fields_detected`) in `DocumentAuthenticityService` when `OFPHIL_ENCRYPTION_KEY_B64` is configured; verified via isolated round-trip test (PASS).
- **SHA-256 Integrity**: Added `verify_document_integrity()` and verified unmodified, tampered, missing-file, and unknown-ID cases on isolated disposable files (5/5 PASS).
- **Identified Gaps**: (1) `GET /api/v1/documents` returned `200` without authentication (static `/storage/documents_registry.json` properly returned `404`); (2) `storage/documents_registry.json` is currently tracked in Git (reported without rewriting history).
