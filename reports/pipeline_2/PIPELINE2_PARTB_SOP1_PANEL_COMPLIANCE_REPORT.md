# OFPHIL Pipeline 2 Part B — SOP 1 Panel Compliance & 16-Feature Selection Audit Report

**Date:** 2026-12-12  
**Scope:** Pipeline 2 Part B (Charity Patient Eligibility Classifier — CatBoost + EBM Equal Soft-Voting Ensemble)  
**Mode:** Audit Only (Zero training launched; zero artificial labels generated; Pipeline 1 & Part A untouched)

---

## 1. Panel-Aligned Feature Selection Justification (SOP 1)

In accordance with the panel's recommendation, only patient characteristics directly relevant to charity patient eligibility assessment were retained as model predictors. Age, sex, marital status, and educational attainment were excluded to reduce the influence of potentially irrelevant demographic characteristics. The selected features focused on socioeconomic conditions, financial capacity, clinical needs, and assistance-related information, subject to validation by the medical social worker.

---

## 2. Final Retained 16-Feature Schema (Verified Across YAML, Script, and CSVs)

| # | Feature Name | Type | Domain Category |
|---:|---|---|---|
| 1 | `household_size` | Numeric | Socioeconomic |
| 2 | `number_of_dependents` | Numeric | Socioeconomic |
| 3 | `monthly_family_income` | Numeric | Financial Capacity |
| 4 | `monthly_household_obligations_expenses` | Numeric | Financial Capacity |
| 5 | `monthly_utility_expenses` | Numeric | Financial Capacity |
| 6 | `cost_of_treatment` | Numeric | Financial / Clinical Cost |
| 7 | `employment_status` | Categorical | Socioeconomic |
| 8 | `residence_status` | Categorical | Socioeconomic |
| 9 | `housing_condition` | Categorical | Socioeconomic |
| 10 | `sectoral_membership` | Categorical | Socioeconomic / Assistance |
| 11 | `disability_status` | Categorical | Clinical / Vulnerability |
| 12 | `diagnosis_severity` | Categorical | Clinical Need |
| 13 | `type_of_treatment_surgery` | Categorical | Clinical Need |
| 14 | `laterality` | Categorical | Clinical Need |
| 15 | `patient_clinical_type` | Categorical | Clinical Need |
| 16 | `assistance_type` | Categorical | Assistance-Related *(pending MSW timing confirmation)* |

### Excluded Features (Preserved Separately Where Needed, Never Fed to ML Model)
- **Excluded Demographic Predictors:** `age`, `sex`/`gender`, `marital_status`, `educational_attainment`. Original `age` and `sex` are retained separately in `data/processed/pipeline2_ready/part_b_eligibility/eligibility_fairness_subgroups.csv` (`415` rows) strictly for post-hoc subgroup fairness auditing without deleting source records.
- **Excluded Leakage / Identifier Columns:** `record_id`, `patient_group_id` (grouping key only), `partition`, `cv_fold`, `label_name`, administrative status, status-derived eligibility labels (`PROMISSORY`/`MAX` raw status), patient PII, and post-decision fields.

---

## 3. Audit Findings

| Audit Check | Status | Verified Evidence |
|---|---|---|
| Exact 16-feature schema consistency (YAML, Script, Dev/Test CSVs) | **PASS** | `configs/pipeline2_consolidated_eligibility_assessment.yaml`, `scripts/training/train_pipeline2_partb_16feat_final.py`, `eligibility_dev_10fold_16feat.csv` (`332×22`), `eligibility_locked_test_16feat.csv` (`83×22`). |
| Zero patient-level leakage (`dev` vs. `locked_test`) | **PASS** | `0` overlapping `patient_group_id` between `dev` (`332` rows) and `locked_test` (`83` rows). |
| Original demographics preserved separately | **PASS** | `eligibility_fairness_subgroups.csv` (`415` rows, `age`, `sex`) intact; zero source records deleted. |
| 244-record MSW validation worksheet | **PASS** | `reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv` and `OFPHIL_MSW_ELIGIBILITY_CRITERIA_VALIDATION_FORM.md` present; fail-fast `--msw-confirmation-file` gate enforced in training script. |
| Identical features & CV partitions for CatBoost, EBM, and Soft-Voting Ensemble | **PASS** | Single `StratifiedGroupKFold(n_splits=10, random_state=42)` loop fits CatBoost and EBM on identical `X_tr`/`X_va` folds (`0.5 * oof_cb + 0.5 * oof_ebm`). |
| SMOTENC inside training folds only | **NOT CURRENTLY ENABLED** | `train_pipeline2_partb_16feat_final.py` currently trains on the moderately balanced dev split (`183` Eligible vs. `149` Ineligible, `1.23:1`) without SMOTENC. If SMOTENC is required by protocol, it must be fitted strictly inside each `tr_idx` fold (never on `va_idx` or `locked_test`). |
| Runtime inference alignment | **PENDING FINAL TRAINED ARTIFACT** | `models/pipeline_2/staging/part_b_16feat_final/` awaits MSW-confirmed training before wiring into `backend/app/services/pipeline2_orchestrator_service.py`. |

---

## 4. Remaining Blockers Before Training / Deployment
1. **MSW Confirmation Gate (Primary Blocker):** Signed/completed institutional confirmation via `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv` validating `PROMISSORY`/`MAX` eligibility mappings and confirming `assistance_type` is strictly pre-decision.
2. **SMOTENC Protocol Decision:** Confirm whether to keep natural `1.23:1` class balance or add fold-internal `SMOTENC` inside `train_pipeline2_partb_16feat_final.py`.
3. **Post-Training Runtime Wiring:** Wire the finalized `catboost_16feat.joblib` and `ebm_16feat.joblib` artifacts into `pipeline2_orchestrator_service.py` after MSW-approved training completes.
