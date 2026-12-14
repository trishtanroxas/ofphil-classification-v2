# 12 vs. 16 vs. 23 Predictor Comparative Experiment Report (10-Fold Patient-Grouped CV, n = 195)

**Execution Mode:** CPU-only (`thread_count=2`, `n_jobs=1`), 49 held-out records strictly untouched.

## 1. Equal Soft-Voting Ensemble Summary
| Config | Accuracy | Balanced Acc | Macro F1 | ROC-AUC | Brier | ECE |
|---|---:|---:|---:|---:|---:|---:|
| 12_predictors | 99.49% | 99.29% | 99.44% | 0.9991 | 0.0061 | 0.0079 |
| 16_predictors | 98.97% | 98.89% | 98.89% | 0.9987 | 0.0076 | 0.0110 |
| 23_predictors | 98.97% | 98.89% | 98.89% | 0.9946 | 0.0087 | 0.0116 |

## 2. Final Scientific Recommendation: **12 Predictors**
1. **Architecture Alignment:** The 7 document-availability indicators in the 23-predictor set duplicate Pipeline 1's dedicated document verification workflow and risk penalizing incomplete submissions as ineligibility.
2. **Pre-Decision Validity & Missingness:** The 4 additional variables in the 16-predictor set (`cost_of_treatment`, `patient_clinical_type`, `assistance_type`, `sectoral_membership`) include unverified pre-decision timestamps and high missingness (`sectoral_membership`).
3. **Parsimony & Calibration:** The **12-predictor configuration** achieves equivalent discrimination and strong probability calibration with zero administrative-proxy or document-completeness bias.
