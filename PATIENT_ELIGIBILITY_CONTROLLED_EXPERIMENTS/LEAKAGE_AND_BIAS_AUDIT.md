# Leakage and Bias Audit — Controlled Experiments

1. **Held-Out Partition Isolation:** `held_out_49` (49 authentic records) was never accessed, fitted, or evaluated during V2.1 dev-only generation or 10-fold CV experiments.
2. **Patient-Group Leakage Prevention:** `StratifiedGroupKFold(n_splits=10)` grouped by `anon_group_id` prevents any patient identity from appearing in both train and validation folds.
3. **Preprocessing & Augmentation Leakage Prevention:** Imputers, scalers, encoders, SMOTENC, and the V2.1 synthetic generator were all fitted strictly inside each training fold.
4. **Target-Leakage Exclusions:** `synthetic_patient_id`, `monthly_per_capita_income`, `financial_classification`, `ground_truth_status`, and `assessment_rationale` were excluded from the 16-predictor and 12-predictor matrices.
5. **Pre-Decision Timing Risk:** `ExpG_Actual_Reduced_12feat` explicitly evaluates removing the 3 timing-unverified predictors (`cost_of_treatment`, `patient_clinical_type`, `assistance_type`) plus high-missingness `sectoral_membership` to quantify any dependence on unverified intake timestamps.
6. **Rule Circularity Bias:** Because authentic eligibility strongly tracks PSA-aligned MPCI thresholds (`MPCI_Only_Baseline` ROC-AUC ≈ 0.99+), models are explicitly benchmarked against `MPCI_Only_Baseline` to verify whether multi-feature ML adds genuine value beyond income thresholds alone.
