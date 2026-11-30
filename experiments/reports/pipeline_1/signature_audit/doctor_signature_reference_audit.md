# Doctor Signature Reference Audit (`DOCTOR_OR_CLINICIAN`)

**Total Doctor Candidate Crops:** 62 (from `medical_certificate` documents; de-identified inventory in `signatory_identity_candidate_inventory.csv`)

## Classification Summary

| Classification | Count |
|---|---:|
| `VERIFIED_SIGNATORY_REFERENCE` | **0** |
| `CANDIDATE_IDENTITY_REQUIRES_CONFIRMATION` | **25** (17 de-identified candidate groups: `CAND_DOC_001`–`CAND_DOC_017`) |
| `IDENTITY_UNVERIFIED` | **37** |
| `INSUFFICIENT_IMAGE_QUALITY` | **0** |

## Candidate Multi-Specimen Groups (Unconfirmed)
- **6 candidate groups** have `>= 2` specimens from `AUTHENTIC` (`VERIFIED`) certificates: `CAND_DOC_016` (4 specimens) and `CAND_DOC_004`, `CAND_DOC_005`, `CAND_DOC_010`, `CAND_DOC_014`, `CAND_DOC_015` (2 specimens each).
- **11 candidate groups** have only 1 specimen each.

## PRC Verification Requirements
- **49 / 62** doctor certificates contain an OCR-transcribed `license_no` field, but **0** have an authorized PRC registry verification record.
- **Strict rule applied:** Appearance of a doctor's name or PRC number on a certificate does **not** prove the signature is genuine or that two specimens were signed by the same individual. Independent PRC license & hospital/clinic signatory confirmation is required before upgrading any group to `VERIFIED_SIGNATORY_REFERENCE`.
