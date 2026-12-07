# Module D — External Source Verification Prototype

- **Implementation:** `experiments/scripts/pipeline_1_document_processing/external_verification/external_verifier.py`
- **Workflow:** Strictly human-in-the-loop (zero automated scraping, zero CAPTCHA bypassing), protected by `backend/security/` RBAC (`human_review:write` restricted to `Admin` and `MSW`) and PII-masked JSONL audit logging.
- **Medical Certificates:** Captures doctor name presence, PRC license format check, verification URL, timestamp, investigator ID, outcome (`MATCHING_PROFESSIONAL_RECORD`, `RECORD_MISMATCH`, `RECORD_NOT_FOUND`, `INCOMPLETE_INFORMATION`, `VERIFICATION_UNAVAILABLE`, `MANUAL_REVIEW_REQUIRED`), notes, and mandatory disclaimer that PRC registration does NOT prove a specific certificate or signature was issued by that doctor.
- **Certificates of Indigency:** Captures barangay/municipality, issuing official presence, document details, verification source, timestamp, investigator ID, and issuance status (`ISSUER_IDENTIFIED`, `ISSUANCE_CONFIRMED`, `ISSUANCE_NOT_CONFIRMED`, `SOURCE_UNAVAILABLE`, `MANUAL_REVIEW_REQUIRED`).
