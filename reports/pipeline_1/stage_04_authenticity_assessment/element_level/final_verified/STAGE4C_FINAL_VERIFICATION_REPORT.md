# Stage 4C — Final Element-Level Authenticity Verification Report

## Verification Summary
- **Total Raw Valid Masks:** `1266`
- **Exact SHA-256 Duplicates Removed:** `79`
- **Unique Elements Audited:** `1187`
- **Verified Element-Level Ground Truth (`VERIFIED_AUTHENTIC` + `VERIFIED_MANIPULATED`):** `973` (`803` authentic, `170` manipulated)
- **Weak Document-Provenance Labels (kept strictly separate):** `214` (`94` weak authentic, `120` weak manipulated)
- **Strictly Unverified (no provenance):** `0`

## Per-Category Final Distribution
| element_category | unique_masks | VERIFIED_AUTHENTIC | VERIFIED_MANIPULATED | WEAK_AUTHENTIC_LABEL | WEAK_MANIPULATED_LABEL | UNVERIFIED | verified_auth_groups | verified_manip_groups | total_verified_groups | training_decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| signature | 373 | 273 | 41 | 1 | 58 | 0 | 86 | 41 | 122 | GO |
| logo | 530 | 335 | 85 | 93 | 17 | 0 | 229 | 75 | 287 | GO |
| stamp | 223 | 134 | 44 | 0 | 45 | 0 | 88 | 44 | 132 | GO |
| seal | 61 | 61 | 0 | 0 | 0 | 0 | 56 | 0 | 56 | NO-GO |
| dry_seal | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | NO-GO |
