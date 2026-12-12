# OFPHIL SOP 1 — Data Leakage Audit Report (Corrected)

| Leakage Check | Status | Supporting Evidence |
|---|---|---|
| Administrative `status` & `eligibility` excluded | **PASS** | Excluded from 16-feature schema and target derivation. |
| Post-decision fields (`approved_financial_assistance`, MSW remarks) excluded | **PASS** | Verified absent from all 16 predictors. |
| `assistance_type` pre-decision verification | **PASS** | Confirmed as pre-decision encounter tier (`FIRST`/`SECOND`/`THIRD ASSISTANCE`); disbursement > 0 occurs in ~65% of each tier, not 100%. |
| Exact duplicate rows (all 70 cols) | **PASS** | `0` exact 70-column duplicates. |
| Genuine unique patients (internal `surname+first_name+birthday`) | **PASS (Corrected)** | `243` genuinely unique patients across `244` rows (`1` repeated patient with 2 encounter IDs). Grouping key updated to hashed `(surname, first_name, birthday)`. |
| Identical 16-predictor profiles | **PREPARED** | `1` identical 16-predictor profile pair identified; future patient-grouped partitions will verify no cross-split leakage. |
| Patient-grouped 80:20 dev/test & 10-fold `StratifiedGroupKFold` | **PREPARED** | Configured in `train_pipeline2_partb_fresh_5models.py`; not yet executed (awaiting MSW sign-off). |
| Fold-isolated preprocessing & SMOTENC | **PREPARED** | Scalers, encoders, imputers, and SMOTENC restricted to training folds only; unexecuted pending MSW sign-off. |
| Historical checkpoints / superseded metrics excluded | **PASS** | Legacy administrative-status runs archived and never reused. |
| Final MSW-validated target labels | **PENDING** | `0/244` signed off in `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv`. |
