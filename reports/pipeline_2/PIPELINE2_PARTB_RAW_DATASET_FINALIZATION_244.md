# Pipeline 2 Part B — Finalized Raw Dataset (244 Authentic Records)

## 1. Summary
- **Active Raw Dataset Path:** `data/raw/tabular/samples/charity-patient.csv`
- **Data Row Count (excluding CSV header):** `244`
- **Total Columns Preserved:** `70` (original institutional schema & feature values intact)
- **Confirmed Pre-Decision Predictors:** `16` (`6` numerical + `10` categorical)
- **MSW Validation Gate Status:** `BLOCKED_AWAITING_MSW_SIGNOFF` (`0/244` finalized in `reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv`)

## 2. Original 503-to-244 Selection Process (Research Transparency)
1. **Original Institutional Extract:** `503` authentic patient records (external researcher backup preserved outside the repository).
2. **Exclusion of Administrative Status:** The operational `status` column (`FIRST-TIME`: 147, `PROMISSORY`: 100, `PENDING`: 88, `DISAPPROVED`: 87, `MAX`: 71, `APPROVED`: 10) and its deterministic `eligibility` mapping were excluded from both predictors and target-label derivation.
3. **Independent Institutional Corroboration:** Across the 503 records, `313` records contained independent institutional evidence (`227` with `approved_financial_assistance > 0` and no conflicting disapproval remarks; `86` with explicit MSW disapproval remarks in assessment fields), while `190` records lacked independent corroboration.
4. **Objective 244-Record Cohort Selection:** Records were ranked deterministically by `(has_independent_evidence DESC, pre_decision_16_feature_completeness DESC)` without using `status`, selecting the top `244` records (`159` disbursement-corroborated + `85` explicit MSW disapproval findings), aligned 1-to-1 with `reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv`.
5. **Disclosure:** Because selection prioritized evidence availability and 16-feature completeness, selection bias is explicitly documented for Chapter 4. Final supervised training remains gated on MSW sign-off of `msw_reviewer_final_label`.

## 3. Redundant Files Removed from `data/raw/tabular/`
- `data/raw/tabular/samples/archived/charity-patient.csv`
- `data/raw/tabular/samples/archived/charity-patient (synthetic-v2).csv`
- `data/raw/tabular/samples/archived/charity-patient_backup_20261127_191839.csv`
- `data/raw/tabular/samples/archived/charity-patient_backup_20261127_192327.csv`

All other pipeline datasets (including Pipeline 2 Part A `interview-qna-dataset.csv`), the MSW validation worksheet, screening reports, and the eligibility label validation gate were preserved untouched.
