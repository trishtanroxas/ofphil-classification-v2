# OFPHIL SOP 1 — Bias and Fairness Audit Report

## 1. Identified Bias Dimensions
- **Selection & Evidence-Availability Bias (Disclosed):** Selecting `244` records from `503` based on independent evidence availability (`313`) and 16-feature completeness (`244`) may underrepresent patients with incomplete intake documentation.
- **Class Imbalance (Provisional):** `159` disbursement-corroborated (`65.16%`) vs. `85` explicit MSW disapproval (`34.84%`) — moderate imbalance (`1.87:1`), to be addressed via fold-isolated `1:1` SMOTENC only after MSW label sign-off.
- **Missing-Data Bias:** `sectoral_membership` has `35.66%` missingness (`87/244`), handled via explicit `"Unknown / Missing"` category rather than listwise deletion.
- **Small Subgroup Representation:** `34` categorical levels have `n < 10`, requiring rare-category monitoring and group-stratified evaluation.

## 2. Demographic Proxy Audit (Audit-Only `age` and `sex` — Never Model Predictors)
| feature | age_assoc_spearman_abs | sex_assoc_eta | age_assoc_eta | sex_assoc_cramers_v |
| --- | --- | --- | --- | --- |
| household_size | 0.0731 | 0.0169 |  |  |
| number_of_dependents | 0.1889 | 0.1096 |  |  |
| monthly_family_income | 0.0763 | 0.0277 |  |  |
| monthly_household_obligations_expenses | 0.0285 | 0.0491 |  |  |
| monthly_utility_expenses | 0.1108 | 0.2154 |  |  |
| cost_of_treatment | 0.0375 | 0.0466 |  |  |
| employment_status |  |  | 0.3696 | 0.0479 |
| residence_status |  |  | 0.1359 | 0.0 |
| housing_condition |  |  | 0.4497 | 0.0799 |
| sectoral_membership |  |  | 0.8229 | 0.1841 |
| disability_status |  |  | 0.1622 | 0.0 |
| diagnosis_severity |  |  | 0.1162 | 0.1161 |
| type_of_treatment_surgery |  |  | 0.055 | 0.0 |
| laterality |  |  | 0.1797 | 0.0 |
| patient_clinical_type |  |  | 0.1383 | 0.0432 |
| assistance_type |  |  | 0.0503 | 0.0902 |

> **Transparency Statement:** The dataset is **not** claimed to be bias-free. Selection bias, moderate class imbalance, and small subgroup sizes are explicitly disclosed as Chapter 4 limitations.

## 3. Corrective Audit Updates
- **`sectoral_membership` as Age Proxy (`Eta = 0.8229`):** Driven by the statutory `"Senior Citizen"` (`age >= 60`) category. Retained as a legally mandated institutional eligibility criterion, with mandatory age-stratified fairness auditing once MSW labels are finalized.
- **Unresolved Selection Bias Disclosed:** Selecting `244` of `503` records via independent evidence availability (`313`) and 16-feature completeness (`244`) introduces unresolved selection bias against under-documented patients; explicitly disclosed for Chapter 4.
