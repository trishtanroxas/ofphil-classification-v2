# SOP 1 — Final Verified Dataset Analysis Report

## 1. Recomputed Dataset Verification
All previously reported figures were independently recomputed from the authoritative CSV files:
- **Unique Authentic Patients:** `119` (Matches prior report: 119) — Eligible: `75` (63.03%), Ineligible: `44` (36.97%)
- **Authentic Encounters in Unified Dataset:** `133` (Matches prior report: 133; `115` unique `patient_group` IDs) — Eligible: `91` (68.42%), Ineligible: `42` (31.58%)
- **Synthetic Records in Unified Dataset:** `783` (Matches prior report: 783) — Eligible: `368` (47.0%), Ineligible: `415` (53.0%)
- **Unified Dataset Total:** `916` (Matches prior report: 916) — Eligible: `459` (50.11%), Ineligible: `457` (49.89%)
- **Selected Eligibility Predictors:** `23` (All 23 verified present in `ofphil_unified_cleaned.csv`; missing = `0`)

## 2. Scientific Validity & Leakage Notes
- Descriptive statistics for real patients use **only** the `n = 119` authentic unique patients; synthetic records (`n = 783`) are never treated as independent real patients.
- **Potential Leakage Flag:** `assistance_type` requires explicit confirmation that it reflects pre-decision requested assistance rather than post-decision approved assistance.
- **Interview Narrative Separation:** Social worker interview responses (`n = 110` PII-masked records) are processed in Pipeline 2 Stage 01 (SBERT + Random Forest) for semantic relevance and consistency validation, and are **not** direct tabular inputs to the 23-feature eligibility classifiers.
