# Alternative 16-Predictor vs. Current 12-Predictor Eligibility Comparison (`dev_195`)

- **Dataset:** `dev_195` (`195` authentic development records; `49` held-out records **untouched**).
- **CV Protocol:** `StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)` (identical folds, seed, hyperparameters, `0.5/0.5` weights, `0.50` threshold).
- **Compute:** Strictly CPU-only (`OMP_NUM_THREADS=2`, CatBoost `thread_count=2`, EBM `n_jobs=1`).

## 1. Pooled Out-of-Fold Performance Comparison

| Configuration | Model | Acc (%) | Bal Acc (%) | Prec (%) | Rec (%) | Spec (%) | F1 (%) | ROC-AUC | Brier | ECE | CM (TN/FP/FN/TP) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Current 12 Predictors (Baseline) | CatBoost | 98.97 | 98.89 | 99.20 | 99.20 | 98.57 | 99.20 | 0.9987 | 0.0091 | 0.0141 | 69/1/1/124 |
| Current 12 Predictors (Baseline) | EBM | 99.49 | 99.29 | 99.21 | 100.00 | 98.57 | 99.60 | 0.9998 | 0.0051 | 0.0061 | 69/1/0/125 |
| Current 12 Predictors (Baseline) | Equal_Soft_Voting | 99.49 | 99.29 | 99.21 | 100.00 | 98.57 | 99.60 | 0.9991 | 0.0061 | 0.0079 | 69/1/0/125 |
| Alternative 16 Predictors | CatBoost | 97.44 | 97.37 | 98.39 | 97.60 | 97.14 | 97.99 | 0.9977 | 0.0184 | 0.0240 | 68/2/3/122 |
| Alternative 16 Predictors | EBM | 98.97 | 98.89 | 99.20 | 99.20 | 98.57 | 99.20 | 0.9994 | 0.0099 | 0.0101 | 69/1/1/124 |
| Alternative 16 Predictors | Equal_Soft_Voting | 98.46 | 98.17 | 98.41 | 99.20 | 97.14 | 98.80 | 0.9986 | 0.0120 | 0.0134 | 68/2/1/124 |
| 12 + educational_attainment (13) | CatBoost | 98.46 | 98.17 | 98.41 | 99.20 | 97.14 | 98.80 | 0.9974 | 0.0151 | 0.0169 | 68/2/1/124 |
| 12 + educational_attainment (13) | EBM | 98.46 | 98.17 | 98.41 | 99.20 | 97.14 | 98.80 | 0.9981 | 0.0134 | 0.0161 | 68/2/1/124 |
| 12 + educational_attainment (13) | Equal_Soft_Voting | 98.46 | 98.17 | 98.41 | 99.20 | 97.14 | 98.80 | 0.9984 | 0.0125 | 0.0113 | 68/2/1/124 |
| 12 + occupational_category (13) | CatBoost | 97.95 | 97.77 | 98.40 | 98.40 | 97.14 | 98.40 | 0.9985 | 0.0142 | 0.0243 | 68/2/2/123 |
| 12 + occupational_category (13) | EBM | 98.46 | 98.49 | 99.19 | 98.40 | 98.57 | 98.80 | 0.9995 | 0.0110 | 0.0124 | 69/1/2/123 |
| 12 + occupational_category (13) | Equal_Soft_Voting | 98.46 | 98.49 | 99.19 | 98.40 | 98.57 | 98.80 | 0.9989 | 0.0113 | 0.0093 | 69/1/2/123 |
| 12 + cost_of_treatment (13) | CatBoost | 98.97 | 98.89 | 99.20 | 99.20 | 98.57 | 99.20 | 0.9987 | 0.0089 | 0.0135 | 69/1/1/124 |
| 12 + cost_of_treatment (13) | EBM | 99.49 | 99.29 | 99.21 | 100.00 | 98.57 | 99.60 | 0.9991 | 0.0055 | 0.0072 | 69/1/0/125 |
| 12 + cost_of_treatment (13) | Equal_Soft_Voting | 99.49 | 99.29 | 99.21 | 100.00 | 98.57 | 99.60 | 0.9987 | 0.0062 | 0.0070 | 69/1/0/125 |
| 12 + patient_clinical_type (13) | CatBoost | 98.97 | 98.89 | 99.20 | 99.20 | 98.57 | 99.20 | 0.9993 | 0.0082 | 0.0140 | 69/1/1/124 |
| 12 + patient_clinical_type (13) | EBM | 98.97 | 98.89 | 99.20 | 99.20 | 98.57 | 99.20 | 0.9994 | 0.0073 | 0.0103 | 69/1/1/124 |
| 12 + patient_clinical_type (13) | Equal_Soft_Voting | 98.97 | 98.89 | 99.20 | 99.20 | 98.57 | 99.20 | 0.9991 | 0.0072 | 0.0111 | 69/1/1/124 |

## 2. Pre-Decision Workflow Verification
- **`cost_of_treatment`:** Matches `estimated_treatment_expenses` in `95.90%` of records (`n=244`) and `total_amount` in `95.49%`, representing the initial clinical treatment quotation rather than the post-decision `approved_financial_assistance` (`r=0.6306`). Remaining uncertainty: `4.1%` of rows show minor discrepancies between `cost_of_treatment` and `estimated_treatment_expenses` (likely revised quotations).
- **`patient_clinical_type`:** Binary clinic registration status (`Old` = `138`, `New` = `106`) assigned at intake before MSW charity assessment. Remaining uncertainty: returning (`Old`) patients may have prior charity history that correlates indirectly with eligibility.

## 3. Anonymized Misclassifications
- Total patients misclassified by either Current 12 or Alternative 16 Ensemble: **3** (see `anonymized_misclassifications.csv`).

## 4. Recommendation
- Compare `Current 12` vs. `Alternative 16` strictly on pooled accuracy, calibration (Brier/ECE), parsimony, and fairness subgroup stability (see `fairness_subgroup_audit.csv`). Neither configuration should be deployed without final locked evaluation on the untouched `49` held-out records.