# CHAPTER 4 – SOP 4: PERFORMANCE EVALUATION OF PATIENT ELIGIBILITY CLASSIFICATION MODELS

This document presents the complete manuscript-ready results, tables, and interpretations for **Chapter 4 – SOP 4**, strictly aligned with **Specific Objective 3**:

> *"Evaluate the performance of the patient eligibility classification models using Stratified K-Fold Cross-Validation in terms of Accuracy, Precision, Recall, F1-Score, Confusion Matrix, ROC-AUC, and Probability Calibration."*

All results are derived from the verified **actual-only, 12-predictor configuration** (`ExpG_Actual_Reduced_12feat`) evaluated via **Patient-Level Stratified 10-Fold Cross-Validation** (`StratifiedGroupKFold(n_splits=10, shuffle=False)`) on the institutional development cohort (`dev_195`, $n = 195$). The reserved held-out partition (`held_out_49`, $n = 49$) remained strictly locked and unevaluated.

---

## 1. Evaluation Dataset and Experimental Setup

| Partition | Total Records | % of Total | Unique Patients | Eligible ($n$) | Eligible (%) | Ineligible ($n$) | Ineligible (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Total Institutional Dataset | 244 | 100.00% | 243 | 157 | 64.34% | 87 | 35.66% |
| Development Partition (10-Fold CV) | 195 | 79.92% | 195 | 125 | 64.10% | 70 | 35.90% |
| Reserved Held-Out Partition (Locked) | 49 | 20.08% | 48 | 32 | 65.31% | 17 | 34.69% |

**Verified Experimental Configuration:**
- **Cross-Validation Protocol:** Patient-level `StratifiedGroupKFold(n_splits=10)` (`shuffle=False`, deterministic), grouped by `anon_group_id` to guarantee **zero patient overlap** between training and validation folds.
- **Selected Predictors:** 12 pre-decision structured predictors (5 numerical, 7 categorical); actual institutional records only; no class weighting, no SMOTENC, no synthetic augmentation.
- **Positive Class & Threshold:** `Eligible = 1` (`Ineligible = 0`); classification decision threshold = `0.50`.
- **Inside-Fold Preprocessing:** Training-fold median imputation for numerical features and `"MISSING"` encoding + `residence_status` canonicalization fitted strictly inside each training fold.
- **Model Hyperparameters:** CatBoost (`iterations=220, depth=4, learning_rate=0.05, random_seed=42`); EBM (`max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=42`); Equal Soft-Voting Ensemble ($P_{\text{Ensemble}} = 0.50 \cdot P_{\text{CatBoost}} + 0.50 \cdot P_{\text{EBM}}$).

---

## 2. Stratified 10-Fold Cross-Validation Distribution

| Fold | Train Records | Val Records | Eligible Train | Ineligible Train | Eligible Val | Ineligible Val | Unique Train Patients | Unique Val Patients | Patient Overlap |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 175 | 20 | 112 | 63 | 13 | 7 | 175 | 20 | 0 |
| 2 | 175 | 20 | 112 | 63 | 13 | 7 | 175 | 20 | 0 |
| 3 | 176 | 19 | 113 | 63 | 12 | 7 | 176 | 19 | 0 |
| 4 | 176 | 19 | 113 | 63 | 12 | 7 | 176 | 19 | 0 |
| 5 | 176 | 19 | 113 | 63 | 12 | 7 | 176 | 19 | 0 |
| 6 | 175 | 20 | 112 | 63 | 13 | 7 | 175 | 20 | 0 |
| 7 | 175 | 20 | 112 | 63 | 13 | 7 | 175 | 20 | 0 |
| 8 | 176 | 19 | 113 | 63 | 12 | 7 | 176 | 19 | 0 |
| 9 | 175 | 20 | 112 | 63 | 13 | 7 | 175 | 20 | 0 |
| 10 | 176 | 19 | 113 | 63 | 12 | 7 | 176 | 19 | 0 |

Every development record ($n = 195$) received exactly one out-of-fold (OOF) prediction per model. Figures: `02_STRATIFIED_10_FOLD_CROSS_VALIDATION/cv_train_val_distribution_across_folds.png`, `cv_class_validation_distribution_across_folds.png`, and `cv_performance_variation_across_folds.png`.

---

## 3–5. Individual Model Performance Evaluation (CatBoost, EBM, Equal Soft-Voting Ensemble)

Complete 10-fold per-fold tables for each model are provided in `COMPLETE_SOP4_TABLES.xlsx` (Sheets `03_CatBoost_10Fold`, `04_EBM_10Fold`, `05_Ensemble_10Fold`) and in their respective subdirectories (`03_CATBOOST_EVALUATION/`, `04_EBM_EVALUATION/`, `05_EQUAL_SOFT_VOTING_ENSEMBLE_EVALUATION/`), accompanied by all 8 required individual 300-DPI figures per model (Accuracy, Precision, Recall, F1-Score across folds; Confusion Matrix; ROC Curve; Precision-Recall Curve; Probability Calibration Curve).

### Per-Class Pooled Out-of-Fold Performance (All Three Models)

Because all three models produced identical thresholded pooled OOF confusion matrices (`TN = 69, FP = 1, FN = 2, TP = 123`) at the `0.50` threshold:

| Class | Precision | Recall | F1-Score | Support |
|---|---:|---:|---:|---:|
| **Eligible (Positive Class)** | 99.19% | 98.40% | 98.80% | 125 |
| **Ineligible (Negative Class)** | 97.18% | 98.57% | 97.87% | 70 |

---

## 6. Comparative Performance Analysis

### Table 6A: Mean 10-Fold Cross-Validation Performance (Mean ± SD)

| Evaluation Metric | CatBoost | EBM | Equal Soft-Voting Ensemble |
|---|---:|---:|---:|
| **Accuracy** | 98.50% ± 2.42% | 98.50% ± 3.37% | 98.50% ± 3.37% |
| **Precision** | 99.29% ± 2.26% | 99.29% ± 2.26% | 99.29% ± 2.26% |
| **Recall** | 98.46% ± 3.24% | 98.46% ± 4.87% | 98.46% ± 4.87% |
| **F1-Score** | 98.83% ± 1.89% | 98.80% ± 2.76% | 98.80% ± 2.76% |
| **Balanced Accuracy** | 98.52% ± 2.55% | 98.52% ± 3.13% | 98.52% ± 3.13% |
| **Macro F1-Score** | 98.36% ± 2.64% | 98.39% ± 3.57% | 98.39% ± 3.57% |
| **Specificity** | 98.57% ± 4.52% | 98.57% ± 4.52% | 98.57% ± 4.52% |
| **ROC-AUC** | 0.9989 ± 0.0035 | **1.0000 ± 0.0000** | 0.9989 ± 0.0035 |
| **PR-AUC** | 0.9995 ± 0.0017 | **1.0000 ± 0.0000** | 0.9995 ± 0.0017 |
| **Brier Score (Lower is Better)** | **0.0099 ± 0.0166** | 0.0151 ± 0.0333 | 0.0112 ± 0.0217 |
| **Expected Calibration Error (ECE)** | 0.0220 ± 0.0216 | **0.0188 ± 0.0343** | 0.0204 ± 0.0268 |

### Table 6B: Pooled Out-of-Fold (OOF) Classification Performance ($n = 195$)

| Evaluation Metric | CatBoost | EBM | Equal Soft-Voting Ensemble |
|---|---:|---:|---:|
| **Accuracy** | 98.46% | 98.46% | 98.46% |
| **Precision** | 99.19% | 99.19% | 99.19% |
| **Recall** | 98.40% | 98.40% | 98.40% |
| **F1-Score** | 98.80% | 98.80% | 98.80% |
| **Balanced Accuracy** | 98.49% | 98.49% | 98.49% |
| **Macro F1-Score** | 98.33% | 98.33% | 98.33% |
| **Weighted F1-Score** | 98.46% | 98.46% | 98.46% |
| **Specificity** | 98.57% | 98.57% | 98.57% |
| **ROC-AUC** | 0.9987 | **0.9997** | 0.9990 |
| **PR-AUC** | 0.9993 | **0.9998** | 0.9994 |
| **Brier Score (Lower is Better)** | **0.0099** | 0.0151 | 0.0112 |
| **Expected Calibration Error (ECE)** | 0.0149 | 0.0119 | **0.0117** |

**Interpretation:** No single model dominates every metric. **CatBoost** achieved the lowest fold-to-fold variance (`Accuracy SD = 2.42%`) and lowest Brier score (`0.0099`). **EBM** achieved the highest rank discrimination (`mean ROC-AUC = 1.0000`, `pooled ROC-AUC = 0.9997`). The **Equal Soft-Voting Ensemble** achieved the lowest pooled ECE (`0.0117`) and reduced EBM's Brier score (`0.0151 -> 0.0112`), providing a balanced compromise between CatBoost's calibration stability and EBM's additive glass-box interpretability.

---

## 7. Confusion Matrix and Classification Error Analysis

| Model | TP | TN | FP | FN | FPR | FNR | Total Evaluated |
|---|---:|---:|---:|---:|---:|---:|---:|
| CatBoost | 123 | 69 | 1 | 2 | 1.43% | 1.60% | 195 |
| EBM | 123 | 69 | 1 | 2 | 1.43% | 1.60% | 195 |
| Equal Soft-Voting Ensemble | 123 | 69 | 1 | 2 | 1.43% | 1.60% | 195 |

**Practical Implications:**
- **False Negatives (`FN = 2`, `1.60%`):** Eligible charity patients predicted as Ineligible risk delayed or missed financial assistance if automated. Retaining mandatory Medical Social Worker (MSW) review ensures these borderline cases are escalated rather than denied.
- **False Positives (`FP = 1`, `1.43%`):** Ineligible patients predicted as Eligible represent minor screening overhead that is readily caught during standard MSW financial verification.
- **True Positives (`123`) & True Negatives (`69`):** Accurate screening accelerates triage while preserving human-in-the-loop institutional authority. Anonymized misclassified case profiles are documented in `07_CONFUSION_MATRIX_AND_ERROR_ANALYSIS/misclassified_cases_anonymized.csv`.

---

## 8. Probability Calibration

Raw out-of-fold predicted probabilities (no post-hoc Platt scaling, isotonic regression, or temperature scaling applied) were evaluated using Brier Score and Expected Calibration Error (ECE) across **10 uniform-width bins** over `[0.0, 1.0]` (`n = 195`). Full bin-level counts, mean predicted probabilities, and observed positive frequencies are provided in `09_PROBABILITY_CALIBRATION/calibration_bins_summary.csv` and `COMPLETE_SOP4_TABLES.xlsx` (Sheet `10_Calibration_Bins`). All three models demonstrated strong probability reliability (`Brier <= 0.0151`, `pooled ECE <= 0.0149`), with predicted probabilities closely tracking observed eligibility rates.

---

## 9–14. Controlled Experiments, Ablation, Integrity, Fairness, Statistics, and Held-Out Status

- **Controlled Experiments (`10_CONTROLLED_EXPERIMENTS/`):** Comparing `ExpA` (16-feat) through `ExpG` (12-feat) showed that removing timing-unverified predictors (`cost_of_treatment`, `patient_clinical_type`, `assistance_type`) plus `sectoral_membership` improved ensemble Balanced Accuracy (`98.13% -> 98.52%`), Brier (`0.0124 -> 0.0112`), and achieved the lowest fold-level ECE (`0.0204`) without synthetic augmentation.
- **Feature Ablation (`11_FEATURE_ABLATION_AND_ROBUSTNESS/`):** `MPCI_Only_Baseline` (`ROC-AUC = 0.9967`, `Brier = 0.0203`, `ECE = 0.0740`) confirms strong institutional alignment with income thresholds, while multi-feature models (`CatBoost`, `EBM`, `Ensemble`) cut Brier score nearly in half (`0.0099–0.0151`) and reduce ECE by more than 70%.
- **Evaluation Integrity (`12_EVALUATION_INTEGRITY/` & `METRIC_CONSISTENCY_VERIFICATION.md`):** Verified zero patient overlap across folds, strict inside-fold preprocessing, exclusion of PII/post-decision proxies, and transparent documentation of the `shuffle=False` vs. `shuffle=True` OOF discrepancy.
- **Subgroup Fairness & Statistical Comparison (`13_FAIRNESS_AND_STATISTICAL_ANALYSIS/`):** All 3 errors occurred in the `Indigent` subgroup (`n = 116`, `97.41%` accuracy); `Incapacitated B1` (`n = 9`), `Incapacitated B2` (`n = 10`), and `Financially Capacitated` (`n = 60`) achieved `100.00%` accuracy. Small-n subgroups preclude formal statistical parity claims, and paired fold-level t-tests (`p > 0.05` across all model pairs) confirm no statistically significant difference between the three models.
- **Held-Out Status (`14_HELD_OUT_EVALUATION_STATUS/`):** The `49` reserved held-out records (`32` Eligible, `17` Ineligible) remain **strictly locked and unevaluated** pending formal researcher and MSW authorization.

---

## 15. Overall Evaluation Findings

Across all seven evaluation measures required by Specific Objective 3 (Accuracy, Precision, Recall, F1-Score, Confusion Matrix, ROC-AUC, and Probability Calibration), CatBoost, EBM, and the Equal Soft-Voting Ensemble demonstrated consistently strong internal 10-fold cross-validation performance on the 195-record institutional development cohort. Because strong internal cross-validation performance does not equate to external generalization, the models are recommended strictly as **probabilistic decision-support tools** with medical social workers and authorized institutional personnel retained as the final decision-makers.
