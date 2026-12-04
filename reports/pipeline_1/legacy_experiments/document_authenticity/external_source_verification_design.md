# Module D — External Source Verification Design

**Strict Compliance Rule:** No web scraping, no CAPTCHA bypassing, and no unauthorized automated access. Official APIs only where documented and authorized; otherwise human-in-the-loop manual verification with recorded source URL, timestamp, and investigator ID.

## A. Medical Certificate (PRC Registration Verification)
- OCR extracts doctor name + PRC license number → authorized personnel verify via official PRC portal → system logs outcome (`MATCHING_PROFESSIONAL_RECORD`, `RECORD_MISMATCH`, `RECORD_NOT_FOUND`, `INCOMPLETE_INFORMATION`, `VERIFICATION_UNAVAILABLE`, `MANUAL_REVIEW_REQUIRED`).
- **Caveat:** PRC registration confirms professional license status, NOT that a specific certificate or signature is authentic.

## B. Certificate of Indigency (Barangay / LGU Verification)
- OCR extracts barangay/municipality + issuing official → authorized personnel verify issuer/issuance → logs outcome (`ISSUER_IDENTIFIED`, `ISSUANCE_CONFIRMED`, `ISSUANCE_NOT_CONFIRMED`, `SOURCE_UNAVAILABLE`, `MANUAL_REVIEW_REQUIRED`).
