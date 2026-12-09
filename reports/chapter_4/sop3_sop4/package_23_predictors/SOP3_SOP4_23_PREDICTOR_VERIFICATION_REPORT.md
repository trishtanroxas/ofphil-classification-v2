# OFPHIL — Revised 23-Predictor Eligibility Classification Verification Report

## 1. Verified 23-Predictor Checkpoints & Status
- **Checkpoint Directory:** `models/pipeline_2/eligibility_classification/experimental_23_predictors/`
  - `catboost_exp_23.cbm` (`171,540` bytes; verified `23` input features)
  - `ebm_exp_23.joblib` (`49,003` bytes; verified `23` input features)
  - `preprocessor_exp_23.joblib` (`6,812` bytes; pickled with `__main__.FoldSafePreprocessor`)
- **Deployment Status:** **EXPERIMENTAL** (not promoted to active production registry; active production remains separate).
- **Exact 23 Verified Features:** `household_size, number_of_dependents, monthly_family_income, monthly_household_obligations_expenses, monthly_utility_expenses, cost_of_treatment, employment_status, residence_status, housing_condition, sectoral_membership, disability_status, diagnosis_severity, type_of_treatment_surgery, laterality, patient_clinical_type, assistance_type, certificate_of_indigency, proof_of_income_employment, government_id, utility_bill_document, referral_letter, philhealth_document, medical_record_diagnosis_treatment_plan`

## 2. Verified 23-Predictor Metrics & Confusion Matrix Agreement
All reported Accuracy, Precision, Recall, and F1-Score values in `ablation_24_vs_23_results.json` (`v2_23`) mathematically agree with their confusion matrices (`cm_metric_agreement = True` for all 6 model × partition evaluations):

| Model | Partition | Accuracy | Precision | Recall | F1-Score | Macro F1 (Recomputed) | ROC-AUC | Brier | ECE | CM (TN / FP / FN / TP) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Soft-Voting Ensemble** | Pooled OOF ($n=733$) | **0.9372** | 0.9215 | **0.9565** | **0.9387** | **0.9372** | 0.9818 | **0.0447** | 0.0512 | `335 / 30 / 16 / 352` |
| **CatBoost** | Pooled OOF ($n=733$) | 0.9345 | 0.9188 | 0.9538 | 0.9360 | 0.9345 | **0.9826** | 0.0459 | **0.0419** | `334 / 31 / 17 / 351` |
| **EBM** | Pooled OOF ($n=733$) | 0.9100 | 0.9171 | 0.9022 | 0.9096 | 0.9100 | 0.9786 | 0.0528 | 0.0688 | `335 / 30 / 36 / 332` |
| **Soft-Voting Ensemble** | Authentic Dev ($n=109$) | **0.9541** | **0.9730** | **0.9600** | **0.9664** | **0.9462** | 0.9882 | **0.0364** | 0.0607 | `32 / 2 / 3 / 72` |
| **CatBoost** | Authentic Dev ($n=109$) | 0.9450 | 0.9600 | 0.9600 | 0.9600 | 0.9359 | 0.9765 | 0.0416 | **0.0479** | `31 / 3 / 3 / 72` |
| **EBM** | Authentic Dev ($n=109$) | 0.9266 | 0.9718 | 0.9200 | 0.9452 | 0.9172 | **0.9890** | 0.0450 | 0.0854 | `32 / 2 / 6 / 69` |

- **10-Fold CV Summary (Mean ± SD from `v2_23`):**
  - **Soft-Voting Ensemble:** Acc = `0.9371 ± 0.0785`, F1 = `0.9412 ± 0.0702`, Train F1 = `0.9971`, Gen Gap = `0.0560`
  - **CatBoost:** Acc = `0.9343 ± 0.0797`, F1 = `0.9385 ± 0.0712`, Train F1 = `0.9949`, Gen Gap = `0.0564`
  - **EBM:** Acc = `0.9097 ± 0.1234`, F1 = `0.8996 ± 0.1524`, Train F1 = `0.9992`, Gen Gap = `0.0996`

## 3. Explicitly Unavailable 23-Predictor Artifacts (NOT Substituted with 27-Predictor)
1. **Per-Row 23-Predictor OOF Prediction CSV & Fold-by-Fold Logs:** **UNAVAILABLE.** `ablation_24_vs_23_results.json` saved only aggregated metrics (mean±SD Acc/F1 and pooled OOF confusion matrices), not per-row probabilities or per-fold breakdowns. Consequently, **Fold-by-Fold Accuracy**, **Fold-by-Fold F1**, **Consolidated ROC Curves**, and **Individual Calibration Curves** cannot be plotted for the 23-predictor models without re-running OOF inference.
2. **Independent Calibration Verification:** **NOT VERIFIED** from saved per-row probabilities (requires inspecting the ablation script's inner-fold calibrator or saving out-of-fold calibrated probabilities).
3. **23-Predictor Historical Holdout Evaluation:** **UNAVAILABLE / BLOCKED WITHOUT SCRIPT IMPORT.** `preprocessor_exp_23.joblib` depends on `__main__.FoldSafePreprocessor`, and no standalone 23-predictor probability calibrator artifact is saved in `experimental_23_predictors/`.
4. **23-Predictor SHAP Summary Plot:** **UNAVAILABLE** (replaced by verified 23-predictor `CatBoost PredictionValuesChange` feature importance extracted directly from `catboost_exp_23.cbm`).
