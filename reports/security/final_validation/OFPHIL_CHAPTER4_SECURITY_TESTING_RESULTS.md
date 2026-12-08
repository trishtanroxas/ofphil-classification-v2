# Chapter 4 — Data Security and Privacy Testing Results (Table 4.22)

Total Planned: `15` | Executed: `15` | Passed: `13` | Failed: `2` | Pass Rate: **`86.67%`** | Execution Coverage: **`100.0%`**.

Encryption (3/3), SHA-256 Integrity (1/1), PII Masking (2/2), Secure Temp Files & Path Traversal (2/2), and Audit Logging (1/1) passed all executed tests. Authentication (3/4) and RBAC (1/2) passed cryptographic/claim checks but exposed an unauthenticated `GET /api/v1/patients` endpoint in the local development server.
