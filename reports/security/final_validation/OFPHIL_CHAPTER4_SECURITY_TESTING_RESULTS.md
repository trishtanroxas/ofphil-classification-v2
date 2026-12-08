# Chapter 4 — Data Security and Privacy Testing Results (Table 4.22)

Total Planned: `15` | Executed: `15` | Passed: `13` | Failed: `2` | Pass Rate: **`86.67%`** | Execution Coverage: **`100.0%`**.

Encryption (3/3), SHA-256 Integrity (1/1), PII Masking (2/2), Secure Temp Files & Path Traversal (2/2), and Audit Logging (1/1) passed all executed tests. Authentication (3/4) and RBAC (1/2) passed cryptographic/claim checks but exposed an unauthenticated `GET /api/v1/patients` endpoint in the local development server.


---

## Chapter 4 Addendum — Document Registry Security & Legacy Provenance Audit (2026-12-08)

Supplementary validation of the runtime document registry (`storage/documents_registry.json`) confirmed that while static storage routes are blocked (`404`) and SHA-256 file integrity checks detect tampering and missing files (`5/5 PASS`), sensitive JSON registry fields were previously stored in plaintext and `GET /api/v1/documents` lacked authentication enforcement. Backward-compatible AES-256-GCM field-level encryption was added to `DocumentAuthenticityService` for sensitive registry fields, seeded/historical records were cataloged separately from runtime inference (`OFPHIL_LEGACY_RECORD_PROVENANCE_AUDIT.csv`), and Git tracking of the runtime registry was documented as a deployment hygiene gap without altering historical patient records or Git history.
