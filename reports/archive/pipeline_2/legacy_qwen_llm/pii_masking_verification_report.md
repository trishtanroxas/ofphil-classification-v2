# Pipeline 2 — PII Masking Verification Report

## Scope & Safeguards
- **Original source (preserved untouched):** `data/interim/cleaned/ofphil_cleaned_tabular.csv` (952 rows)
- **De-identified output:** `data/processed/pipeline_2_interview_llm/ofphil_interview_pii_masked.csv` (110 deduplicated non-empty records)
- **Policy:** Raw PII records are **never** used for model training. All direct identifier columns were dropped before writing the evaluation copy.

## Dropped Direct PII Columns (11)
`charity_patient_no, surname, first_name, middle_name, contact_no, address, birthday, philhealth_no, doctor, ap_consultant, referred_by`

## Free-Text Scrubbing & Verification Results
| Check | Residual Count in Masked Output | Status |
| :--- | :---: | :---: |
| Patient names (from name dictionary & lead-in pattern) | 0 | PASS |
| Contact / phone numbers | 0 | PASS |
| Email addresses | 0 | PASS |
| PhilHealth numbers (`XX-XXXXXXXXX-X`) | 0 | PASS |
| Raw PII columns present in output CSV | 0 | PASS |

- Total `[MASKED_NAME]` redactions applied in deduplicated text: **29**
- Deduplication removed **794** exact duplicate interview responses (retaining **110** unique records from **904** non-empty rows).
