# Master Experiment Report — Synthetic V2.1 & Controlled 10-Fold CV (`dev_195`)

## 1. Executive Summary
This report consolidates **Phase 1 (Synthetic V2.1 independent audit corrections)** in `PATIENT_ELIGIBILITY_SYNTHETIC_V2_1/` and **Phases 2–5 (Controlled 10-fold patient-grouped CV experiments on `dev_195`)** in `PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/`.

All strict governance restrictions were upheld:
- Original 244 authentic records, Synthetic V1, Synthetic V2, and production models: **Unmodified**
- 49 held-out records (`held_out_49`): **Never accessed or evaluated**
- Inside-fold isolation: Preprocessing, SMOTENC, V2.1 synthetic generation, and weighting were fitted **exclusively inside each training fold**; validation folds contained **only actual patient records**.

## 2. Baseline Model Comparison (`ExpA_Actual_Only_16feat`, 10-Fold CV on `dev_195`)

| Model | Balanced Acc | Macro F1 | ROC-AUC | PR-AUC | Brier | ECE | OOF Confusion (TN/FP/FN/TP) |
|---|---:|---:|---:|---:|---:|---:|---|
| `MPCI_Only_Baseline` | 0.9815 ± 0.0456 | 0.9826 | 0.9967 | 0.9982 | 0.0203 | 0.0740 | 68 / 2 / 1 / 124 |
| `LogisticRegression` | 0.9852 ± 0.0255 | 0.9836 | 0.9989 | 0.9995 | 0.0155 | 0.0421 | 69 / 1 / 2 / 123 |
| `RandomForest` | 0.9857 ± 0.0452 | 0.9881 | 1.0000 | 1.0000 | 0.0227 | 0.0976 | 68 / 2 / 0 / 125 |
| **`CatBoost`** | **0.9929 ± 0.0226** | **0.9943** | **1.0000** | **1.0000** | **0.0085** | **0.0209** | **69 / 1 / 0 / 125** |
| `EBM` | 0.9813 ± 0.0316 | 0.9786 | 1.0000 | 1.0000 | 0.0196 | 0.0246 | 69 / 1 / 3 / 122 |
| `Equal_Soft_Voting_CB_EBM` | 0.9813 ± 0.0316 | 0.9786 | 1.0000 | 1.0000 | 0.0124 | 0.0228 | 69 / 1 / 3 / 122 |

**Beyond Income-Only Baseline:** Multi-feature `CatBoost` and `Equal_Soft_Voting_CB_EBM` substantially improve probability calibration over `MPCI_Only_Baseline` (Brier `0.0085`/`0.0124` vs. `0.0203`; ECE `0.0209`/`0.0228` vs. `0.0740`) and achieve perfect `1.0000` ROC-AUC/PR-AUC on `dev_195`.

## 3. Controlled Experiments A–G (`Equal_Soft_Voting_CB_EBM`, 10-Fold CV)

| Experiment | Balanced Acc | Macro F1 | ROC-AUC | Brier | ECE | Borderline MPCI (`₱4.2k–₱8k`, n=36) Acc |
|---|---:|---:|---:|---:|---:|---:|
| `ExpA_Actual_Only_16feat` | 0.9813 | 0.9786 | 1.0000 | 0.0124 | 0.0228 | 97.22% |
| `ExpB_Actual_ClassWeighted` | 0.9813 | 0.9786 | 1.0000 | 0.0132 | 0.0232 | 97.22% |
| `ExpC_Actual_FinTierWeighted` | 0.9813 | 0.9786 | 1.0000 | 0.0134 | 0.0243 | 97.22% |
| `ExpD_Actual_SMOTENC` | 0.9813 | 0.9786 | 1.0000 | 0.0125 | 0.0224 | 97.22% |
| `ExpE1_Actual_SynV21_0.25_Exploratory` | **0.9890** | **0.9890** | 1.0000 | 0.0115 | 0.0251 | **100.00%** |
| `ExpE2_Actual_SynV21_0.50_Exploratory` | **0.9890** | **0.9890** | 1.0000 | **0.0102** | 0.0302 | **100.00%** |
| `ExpE3_Actual_SynV21_1.00_Exploratory` | 0.9819 | 0.9828 | 1.0000 | 0.0135 | 0.0311 | 97.22% |
| `ExpF_Actual_SynV21_0.50_Weighted_Exploratory` | **0.9890** | **0.9890** | 1.0000 | 0.0112 | 0.0329 | **100.00%** |
| **`ExpG_Actual_Reduced_12feat`** | **0.9852** | **0.9839** | 0.9989 | **0.0112** | **0.0204** | 97.22% |

### Key Conclusions
1. **Synthetic Augmentation (Exploratory):** Inside-fold V2.1 augmentation at 0.25–0.50 ratio (`ExpE1`/`ExpE2`) improved ensemble Balanced Accuracy (`0.9813` → `0.9890`), Brier (`0.0124` → `0.0102`), and Borderline MPCI accuracy (`97.22%` → `100.0%`), while 1.00 ratio (`ExpE3`) showed diminishing returns and slightly worse ECE (`0.0311`). Because V2.1 synthetic labels are provisional, these gains remain **exploratory** until blinded MSW validation is completed.
2. **Feature Ablation (`ExpG` 12-feat):** Removing the 3 timing-unverified predictors (`cost_of_treatment`, `patient_clinical_type`, `assistance_type`) plus `sectoral_membership` improved ensemble Balanced Accuracy (`0.9852`), Brier (`0.0112`), and achieved the **lowest ECE (`0.0204`)** of all experiments—confirming zero reliance on post-intake timing leakage.
3. **Defensible Recommended Configuration (Pending Held-Out Approval):**
   - **Primary (Leak-Free, Timing-Safe, Authentic-Only):** `ExpG_Actual_Reduced_12feat` (or `ExpA_Actual_Only_16feat` once intake timestamps are verified) using `CatBoost` / `Equal_Soft_Voting_CB_EBM`.
   - **Exploratory Secondary (Pending MSW Validation):** `ExpE2_Actual_SynV21_0.50_Exploratory`.

## 4. Readiness Verdict
> **CONDITIONAL — READY FOR INDEPENDENT REVIEW BEFORE HELD-OUT (`held_out_49`) EVALUATION**

Do not evaluate `held_out_49` until MSW reviewers complete the blinded assessment sheets (`PATIENT_ELIGIBILITY_SYNTHETIC_V2_1/BLINDED_MSW_ASSESSMENT_SHEET_*.csv`) and formally approve the final model configuration.
