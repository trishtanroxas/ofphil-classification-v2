# Model Training Configuration — Controlled Experiments (dev_195)

- **Development Cohort:** `dev_195` (`n = 195` authentic patient records; `held_out_49` strictly untouched and never evaluated).
- **Cross-Validation Protocol:** Patient-level `StratifiedGroupKFold(n_splits=10)` grouped by `anon_group_id` so repeated patient identities never span training and validation folds.
- **Inside-Fold Isolation:** Median numeric imputation, `"MISSING"` categorical encoding, residence canonicalization (`Owned`→`Owner`, `Renting`/`Rented`→`Renter`), SMOTENC oversampling, V2.1 synthetic generation (ratios 0.25, 0.50, 1.00), and sample weighting are fitted **exclusively inside each training fold**. Validation folds contain **only actual patient records**.
- **Pending Cases Excluded:** All `PENDING_MSW_VALIDATION` synthetic records are excluded from supervised training. Provisional rule/precedent-labeled synthetic experiments (Exp E1–E3, Exp F) are explicitly tagged as **Exploratory**.
- **Models Evaluated:**
  1. `MPCI_Only_Baseline`: Standardized Logistic Regression on `monthly_per_capita_income` alone.
  2. `LogisticRegression`: One-Hot + StandardScaler + L2 Logistic Regression (`max_iter=1000`).
  3. `RandomForest`: `n_estimators=200, max_depth=8, random_state=42`.
  4. `CatBoost`: `iterations=220, depth=4, learning_rate=0.05, random_seed=42`.
  5. `EBM`: `ExplainableBoostingClassifier(max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=42)`.
  6. `Equal_Soft_Voting_CB_EBM`: `0.5 * P_CatBoost + 0.5 * P_EBM`.
- **Isolated Experimental Checkpoints:** Saved in `PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/checkpoints/` (`catboost_dev195_expA_experimental.cbm`, `ebm_dev195_expA_experimental.joblib`). Production models were **not** modified.
