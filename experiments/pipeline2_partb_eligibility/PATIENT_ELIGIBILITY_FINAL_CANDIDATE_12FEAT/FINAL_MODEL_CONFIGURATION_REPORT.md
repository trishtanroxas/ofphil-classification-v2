# Final Model Configuration Report — Actual-Only 12-Predictor Candidate

## 1. Selected Candidate Architecture
Based on the nine controlled 10-fold patient-grouped CV experiments (`PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/EXPERIMENT_COMPARISON.csv`), the **Actual-Only 12-Predictor Configuration (`ExpG_Actual_Reduced_12feat`)** is frozen as the preferred final candidate:
- **Models:** `CatBoost` + `Explainable Boosting Machine (EBM)` + `Equal Soft-Voting Ensemble (0.5 * P_CatBoost + 0.5 * P_EBM)`
- **Decision Threshold:** `0.50` (`INELIGIBLE = 0`, `ELIGIBLE = 1`)
- **10-Fold CV Benchmark (`dev_195`, Ensemble):** Balanced Accuracy `0.9852`, Macro F1 `0.9839`, ROC-AUC `0.9989`, Brier `0.0112`, ECE `0.0204` (lowest ECE across all 9 experiments).
- **Comparative Research Retained:** All 16-predictor (`ExpA`–`ExpD`) and exploratory synthetic V2.1 augmentation (`ExpE1`–`ExpE3`, `ExpF`) results remain preserved in `PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/`.

## 2. Frozen Feature Order & Preprocessing (`FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`)
- **Numerical (5):** `household_size`, `number_of_dependents`, `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses` (median-imputed strictly from `dev_195`).
- **Categorical (7):** `employment_status`, `residence_status` (`Owned`→`Owner`, `Renting`/`Rented`→`Renter`), `housing_condition`, `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality` (missing values encoded as `"MISSING"`).
- **Excluded vs. 16-Predictor Schema (4):** `assistance_type`, `patient_clinical_type`, `cost_of_treatment` (unverified pre-decision timestamps), and `sectoral_membership` (35.7% missingness).

## 3. Isolated Candidate Checkpoints
- `checkpoints/catboost_dev195_12feat_candidate.cbm` (`iterations=220, depth=4, learning_rate=0.05, random_seed=42`)
- `checkpoints/ebm_dev195_12feat_candidate.joblib` (`max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=42`)
- Production models were **not** overwritten.
