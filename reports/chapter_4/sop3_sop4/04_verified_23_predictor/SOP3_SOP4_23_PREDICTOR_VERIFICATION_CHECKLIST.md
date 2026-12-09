# OFPHIL — Revised 23-Predictor Eligibility Evaluation Verification & Readiness Checklist

**Status:** **PARTIALLY VERIFIED — DO NOT MARK 23-PREDICTOR PACKAGE COMPLETE UNTIL MISSING OOF/HOLDOUT ARTIFACTS ARE GENERATED VIA APPROVED REPRODUCIBLE RUN**

## 1. Readiness Checklist (Every Required Artifact)

| Artifact / Requirement | Status | Details & Evidence |
|---|---|---|
| **23-Predictor Checkpoints (`CatBoost`, `EBM`, `Preprocessor`)** | **VERIFIED** | `models/pipeline_2/eligibility_classification/experimental_23_predictors/{catboost_exp_23.cbm, ebm_exp_23.joblib, preprocessor_exp_23.joblib}` (`23` features confirmed). Status: **EXPERIMENTAL** (not active production). |
| **Confusion Matrix Internal Consistency (`n=733` OOF)** | **VERIFIED** | CatBoost (`TN=334,FP=31,FN=17,TP=351`), EBM (`TN=335,FP=30,FN=36,TP=332`), Ensemble (`TN=335,FP=30,FN=16,TP=352`) all match JSON Acc/Prec/Rec/F1/BalAcc within `<= 0.00005`. |
| **23-Predictor Feature Order & Global Importance** | **VERIFIED** | Extracted directly from `catboost_exp_23.cbm` and `ebm_exp_23.joblib` (`06_23pred_catboost_feature_importance_300dpi.png`, `07_23pred_ebm_global_importance_300dpi.png`). |
| **Original 23-Predictor Ablation Script** | **MISSING** | Not present in `experiments/scripts/` (only summary output `ablation_24_vs_23_results.json` exists). |
| **Row-Level 23-Predictor OOF Predictions & Fold Assignments** | **MISSING** | No `oof_predictions_23.csv` saved; fold-by-fold accuracy/F1 curves cannot be plotted without fabricating data. |
| **23-Predictor ROC & Calibration Curves** | **UNAVAILABLE** | Cannot be generated without row-level 23-predictor OOF probabilities; 27-predictor curves strictly excluded. |
| **Fitted 23-Predictor Probability Calibrators & Leakage Check** | **MISSING / UNVERIFIED** | No `platt_calibrators_23.joblib` in `experimental_23_predictors/`; independent calibration partition cannot be verified without the original script. |
| **23-Predictor Historical Holdout Evaluation (`n=183`)** | **UNAVAILABLE** | Not executed; `catboost_exp_23.cbm` & `ebm_exp_23.joblib` exist, but without fitted calibrators and verified holdout script, holdout evaluation requires an approved reproducible run. |

## 2. Verified 23-Predictor Pooled OOF Metrics (`n = 733`, Recomputed from Confusion Matrices)

| Model | Accuracy | Precision | Recall | Pos F1 | Macro F1 | Balanced Acc | Specificity | ROC-AUC (JSON) | Brier (JSON) | ECE (JSON) | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **CatBoost** | 0.9345 | 0.9188 | 0.9538 | 0.9360 | 0.9345 | 0.9344 | 0.9151 | 0.9826 | 0.0459 | 0.0419 | 334 / 31 / 17 / 351 |
| **EBM** | 0.9100 | 0.9171 | 0.9022 | 0.9096 | 0.9100 | 0.9100 | 0.9178 | 0.9786 | 0.0528 | 0.0688 | 335 / 30 / 36 / 332 |
| **Soft-Voting Ensemble** | 0.9372 | 0.9215 | 0.9565 | 0.9387 | 0.9372 | 0.9372 | 0.9178 | 0.9834 | 0.0446 | 0.0451 | 335 / 30 / 16 / 352 |

## 3. What Is Required to Complete Full 23-Predictor Verification
To recover the missing fold-by-fold curves, ROC curves, independent calibration curves, SHAP summary, and holdout evaluation **without fabricating any numbers**, an **approved reproducible 10-fold StratifiedGroupKFold training & evaluation run** using the exact 23-predictor schema is required that explicitly saves:
1. `oof_predictions_23_predictors.csv` (with `cv_fold`, `patient_group`, `data_source`, `y_true`, raw & nested-calibrated probabilities)
2. `heldout_predictions_23_predictors.csv` (`n = 183`, combined + authentic-only + synthetic-only)
3. `platt_calibrators_23.joblib` (fitted strictly inside inner CV folds / independent calibration split)
