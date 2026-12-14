# Eligibility Classification Feature Dependency & Ablation Audit (`dev_195`)

- **Dataset:** `dev_195` (`195` authentic development records, `125` Eligible / `70` Ineligible). The `49` held-out records were **never accessed or evaluated**.
- **CV Protocol:** `StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)` with `0` cross-fold patient group overlap (`group_overlap_across_folds = 0`).
- **Compute:** Strictly CPU-only (`OMP_NUM_THREADS=2`, CatBoost `thread_count=2`, EBM `n_jobs=1`).

## 1. Consolidated Ablation Results (`dev_195` OOF)

| Configuration | Model | Acc (%) | Bal Acc (%) | Prec (%) | Rec (%) | Macro F1 (%) | ROC-AUC | Brier | ECE | CM (TN/FP/FN/TP) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1. Baseline (12 Predictors) | CatBoost | 98.97 | 98.89 | 99.20 | 99.20 | 98.89 | 0.9987 | 0.0091 | 0.0141 | 69/1/1/124 |
| 1. Baseline (12 Predictors) | EBM | 99.49 | 99.29 | 99.21 | 100.00 | 99.44 | 0.9998 | 0.0051 | 0.0061 | 69/1/0/125 |
| 1. Baseline (12 Predictors) | Equal_Soft_Voting | 99.49 | 99.29 | 99.21 | 100.00 | 99.44 | 0.9991 | 0.0061 | 0.0079 | 69/1/0/125 |
| 2. Exclude monthly_family_income (11) | CatBoost | 97.95 | 98.40 | 100.00 | 96.80 | 97.80 | 0.9984 | 0.0160 | 0.0218 | 70/0/4/121 |
| 2. Exclude monthly_family_income (11) | EBM | 98.97 | 99.20 | 100.00 | 98.40 | 98.89 | 0.9991 | 0.0086 | 0.0173 | 70/0/2/123 |
| 2. Exclude monthly_family_income (11) | Equal_Soft_Voting | 98.97 | 99.20 | 100.00 | 98.40 | 98.89 | 0.9998 | 0.0096 | 0.0173 | 70/0/2/123 |
| 3. Exclude monthly_utility_expenses (11) | CatBoost | 97.95 | 97.77 | 98.40 | 98.40 | 97.77 | 0.9953 | 0.0141 | 0.0178 | 68/2/2/123 |
| 3. Exclude monthly_utility_expenses (11) | EBM | 97.95 | 97.77 | 98.40 | 98.40 | 97.77 | 0.9978 | 0.0149 | 0.0141 | 68/2/2/123 |
| 3. Exclude monthly_utility_expenses (11) | Equal_Soft_Voting | 98.46 | 97.86 | 97.66 | 100.00 | 98.31 | 0.9981 | 0.0118 | 0.0171 | 67/3/0/125 |
| 4. Exclude employment_status (11) | CatBoost | 97.44 | 97.37 | 98.39 | 97.60 | 97.22 | 0.9930 | 0.0225 | 0.0335 | 68/2/3/122 |
| 4. Exclude employment_status (11) | EBM | 97.44 | 97.37 | 98.39 | 97.60 | 97.22 | 0.9776 | 0.0282 | 0.0290 | 68/2/3/122 |
| 4. Exclude employment_status (11) | Equal_Soft_Voting | 97.44 | 97.06 | 97.62 | 98.40 | 97.21 | 0.9921 | 0.0221 | 0.0212 | 67/3/2/123 |
| 5. Exclude All Three (9) | CatBoost | 91.79 | 90.77 | 92.91 | 94.40 | 91.03 | 0.9485 | 0.0744 | 0.0605 | 61/9/7/118 |
| 5. Exclude All Three (9) | EBM | 88.72 | 88.06 | 91.87 | 90.40 | 87.82 | 0.9590 | 0.0800 | 0.0534 | 60/10/12/113 |
| 5. Exclude All Three (9) | Equal_Soft_Voting | 89.74 | 88.86 | 92.00 | 92.00 | 88.86 | 0.9611 | 0.0738 | 0.0400 | 60/10/10/115 |
| 6. Financial Predictors Only (3) | CatBoost | 96.41 | 96.57 | 98.36 | 96.00 | 96.14 | 0.9846 | 0.0362 | 0.0422 | 68/2/5/120 |
| 6. Financial Predictors Only (3) | EBM | 92.31 | 92.11 | 95.08 | 92.80 | 91.72 | 0.9698 | 0.0568 | 0.0377 | 64/6/9/116 |
| 6. Financial Predictors Only (3) | Equal_Soft_Voting | 94.36 | 94.66 | 97.50 | 93.60 | 93.96 | 0.9831 | 0.0414 | 0.0216 | 67/3/8/117 |
| 7. MPCI Only (1) | CatBoost | 93.33 | 92.91 | 95.16 | 94.40 | 92.78 | 0.9810 | 0.0510 | 0.0495 | 64/6/7/118 |
| 7. MPCI Only (1) | EBM | 95.90 | 95.23 | 96.06 | 97.60 | 95.51 | 0.9776 | 0.0383 | 0.0225 | 65/5/3/122 |
| 7. MPCI Only (1) | Equal_Soft_Voting | 95.38 | 94.51 | 95.31 | 97.60 | 94.94 | 0.9801 | 0.0415 | 0.0251 | 64/6/3/122 |
| 8. Logistic Regression (12 Predictors) | LogisticRegression | 97.95 | 97.46 | 97.64 | 99.20 | 97.76 | 0.9976 | 0.0207 | 0.0291 | 67/3/1/124 |

## 2. Institutional Eligibility Rules & Label Provenance
- Eligible `dev_195` MPCI median: **₱2,260.00** (95th pct: ₱4,720.00, max: ₱6,500.00).
- Ineligible `dev_195` MPCI median: **₱9,400.00** (5th pct: ₱6,673.33, min: ₱3,000.00).
- A single unregularized MPCI cutoff (`MPCI <= ₱6,000.00`) alone reproduces **97.95%** of `dev_195` eligibility labels.
- This confirms that the ground-truth `eligibility` labels are strongly anchored to institutional socioeconomic/financial means-testing thresholds (principally household income, household size / MPCI, and utility expenses) rather than independent non-financial clinical judgment alone.

## 3. Why EBM Produces Probabilities Near 0 and 1
- In the 12-predictor baseline, **93.8%** of EBM OOF probabilities fall below `0.01` or above `0.99` (vs. **77.4%** for CatBoost).
- Median `|log-odds|` for EBM is **17.27** (max **27.63**).
- **Root Cause:** EBM is a Generalized Additive Model (`logit(p) = b0 + sum_j f_j(x_j)`) trained via cyclic gradient boosting with `max_bins=32`. Because financial variables (`monthly_family_income`, `monthly_utility_expenses`, `household_size`) almost linearly separate the two classes, cyclic boosting pushes each main-effect shape function to large log-odds magnitudes, saturating the logistic sigmoid near `0.0` and `1.0`.

## 4. Anonymized `PAT_163` Misclassification Analysis
- **Fold:** `6` | **True Label:** `INELIGIBLE` (`y=0`) | **MPCI:** `₱3,000.00`.
- **OOF Probabilities (Baseline 12):** CatBoost=`0.936335`, EBM=`0.963795`, Ensemble=`0.950065`, LogReg=`0.845407`.
- **Interpretation:** `PAT_163` is a genuine borderline/exception case where the patient's recorded socioeconomic profile sits near or across the financial separation boundary relative to its assigned label. Its ground-truth label was **not modified**.

## 5. Leakage & Repeated Model-Selection Optimism
- **Preprocessing & Split Leakage:** Confirmed **zero** patient-group overlap across folds (`0`) and fold-isolated imputation/encoding.
- **Label-Rule Dependency (Non-Preprocessing):** High accuracy (`99.49%` ensemble, `96.41%` Logistic Regression, `95.38%+` financial-only) is primarily driven by **financial-rule alignment** in the underlying institutional eligibility labels, not data leakage from validation folds.
- **Repeated Selection Optimism:** Because the same `dev_195` 10-fold CV partition has been used across multiple feature-set and model comparisons, the `99.49%` OOF estimate carries mild **model-selection optimism** (winner's curse). The untouched `49` held-out records remain the only unbiased final evaluation partition.