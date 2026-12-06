# Synthetic-Augmented Machine Learning Model Evaluation

## 1. Experiment Configuration & Scope

- **Primary Experiment:** Synthetic-Augmented Machine Learning Model (`pipeline_3_ml_eligibility`)
- **Active Models:** CatBoost, Explainable Boosting Machine (EBM), Equal Soft Voting Ensemble (`0.5 / 0.5`)
- **Active Predictors:** 27 verified predictors (`7` numerical + `20` categorical)
- **Validation Protocol:** 10-Fold Stratified Group Cross-Validation (`random_seed = 42`) with strict patient-group containment
- **Retraining Performed:** **No** (existing verified checkpoints and out-of-fold probabilities evaluated directly without modification)
- **Historical Reports Archived:** `experiments/reports/pipeline_3/archive_historical_tracks/experiments_model_configuration_audit.md`

---

## 2. Dataset Composition & Data Integrity Audit

| Dataset Role | Source | Records | Class Distribution | Containment / Integrity |
| :--- | :--- | :---: | :--- | :--- |
| **Synthetic-Augmented Training Dataset** | `ofphil_authentic_patients.csv` (train-dev) + `ofphil_synthetic_train_eligible_dedup.csv` | **95** authentic + **658** deduplicated synthetic | Auth train-dev: `60 ELIGIBLE / 35 INELIGIBLE` | **30** exact synthetic duplicates removed from the 688 training-eligible pool (`synthetic_deduplication_log.json`). Original `ofphil_synthetic_augmentation.csv` (840 rows) preserved untouched. |
| **Authentic-Only Validation Dataset** | Per-fold validation splits of the 95 authentic train-dev patients | **9–10** authentic patients per fold | Stratified by `eligibility` | **0** authentic train/val patient overlap; **46–89** synthetic rows associated with each fold's validation patient groups are excluded from that fold's training set. |
| **Authentic-Only Held-Out Test Dataset** | `ofphil_authentic_patients.csv` (`auth_test_indices`) | **24** authentic patients | `15 ELIGIBLE / 9 INELIGIBLE` | **0** patient overlap with training/validation; **0** synthetic records from test patient groups in training or validation (`strict_containment_verified: true`). |

### Checkpoint Provenance Verification
- **CatBoost:** `models/trained/gradient_boosting/catboost_model.joblib` (`Pipeline`, OOF shape `(95,)`, evaluated cleanly on the 24 held-out test patients with 27 predictors).
- **EBM:** `models/trained/interpretable/ebm_model.joblib` (`Pipeline`, OOF shape `(95,)`, `feature_count_match: true`, `exact_feature_order_match: true`).

---

## 3. Stratified Group Cross-Validation Results (Authentic-Only Validation, `n = 95`)

### 3.1 Per-Fold Mean ± Standard Deviation (10 Folds)
| Model | Accuracy (Mean ± Std) | Macro-F1 (Mean ± Std) | ROC-AUC (Mean ± Std) | PR-AUC (Mean ± Std) | Brier Score (Mean ± Std) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **CatBoost** | 0.9489 ± 0.0717 | 0.9412 ± 0.0841 | 0.9625 ± 0.0844 | 0.9751 ± 0.0558 | 0.0496 ± 0.0672 |
| **EBM** | 0.9267 ± 0.0962 | 0.9188 ± 0.1061 | 0.9500 ± 0.0896 | 0.9719 ± 0.0505 | 0.0650 ± 0.0741 |
| **Equal Soft Voting Ensemble** | 0.9389 ± 0.0972 | 0.9321 ± 0.1075 | 0.9625 ± 0.0844 | 0.9751 ± 0.0558 | 0.0512 ± 0.0682 |

*(Full per-fold table: `experiments/reports/pipeline_3/fold_level_performance_summary.csv`)*

### 3.2 Out-of-Fold (OOF) Metrics, Calibration & Confusion Matrices (`n = 95`)
| Model | Accuracy | Macro-F1 | ROC-AUC | PR-AUC | Brier Score | ECE (10-bin) | Confusion Matrix `[[TN, FP], [FN, TP]]` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CatBoost** | 0.9474 | 0.9424 | 0.9600 | 0.9693 | 0.0514 | 0.0682 | `[[31, 4], [1, 59]]` |
| **EBM** | 0.9263 | 0.9203 | 0.9476 | 0.9604 | 0.0654 | 0.0801 | `[[31, 4], [3, 57]]` |
| **Equal Soft Voting Ensemble** | 0.9368 | 0.9313 | 0.9543 | 0.9639 | 0.0524 | 0.0561 | `[[31, 4], [2, 58]]` |

### 3.3 OOF Class-Specific Metrics (`INELIGIBLE: 35`, `ELIGIBLE: 60`)
| Model | INELIGIBLE Precision / Recall / F1 | ELIGIBLE Precision / Recall / F1 |
| :--- | :---: | :---: |
| **CatBoost** | 0.9688 / 0.8857 / 0.9254 | 0.9365 / 0.9833 / 0.9593 |
| **EBM** | 0.9118 / 0.8857 / 0.8986 | 0.9344 / 0.9500 / 0.9421 |
| **Equal Soft Voting Ensemble** | 0.9394 / 0.8857 / 0.9118 | 0.9355 / 0.9667 / 0.9508 |

---

## 4. Authentic-Only Held-Out Test Results (`n = 24`, Strictly Untouched)

### 4.1 Held-Out Test Metrics, Calibration & Confusion Matrices
| Model | Accuracy | Macro-F1 | ROC-AUC | PR-AUC | Brier Score | ECE (10-bin) | Confusion Matrix `[[TN, FP], [FN, TP]]` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CatBoost** | 0.7917 | 0.7822 | 0.9556 | 0.9749 | 0.0991 | 0.1812 | `[[7, 2], [3, 12]]` |
| **EBM** | 0.9583 | 0.9545 | 0.9852 | 0.9914 | 0.0399 | 0.0743 | `[[8, 1], [0, 15]]` |
| **Equal Soft Voting Ensemble** | 0.9167 | 0.9111 | 0.9704 | 0.9830 | 0.0599 | 0.0780 | `[[8, 1], [1, 14]]` |

### 4.2 Held-Out Test Class-Specific Metrics (`INELIGIBLE: 9`, `ELIGIBLE: 15`)
| Model | INELIGIBLE Precision / Recall / F1 | ELIGIBLE Precision / Recall / F1 |
| :--- | :---: | :---: |
| **CatBoost** | 0.7000 / 0.7778 / 0.7368 | 0.8571 / 0.8000 / 0.8276 |
| **EBM** | 1.0000 / 0.8889 / 0.9412 | 0.9375 / 1.0000 / 0.9677 |
| **Equal Soft Voting Ensemble** | 0.8889 / 0.8889 / 0.8889 | 0.9333 / 0.9333 / 0.9333 |

---

## 5. Limitations & Recommendations

1. **Small authentic sample size (`n = 119`, held-out test `n = 24`):** Single misclassifications on the 24-patient test set shift accuracy by 4.17 percentage points. Confidence intervals should be interpreted accordingly, and prospective authentic patient collection remains a priority.
2. **CatBoost threshold calibration on held-out test:** CatBoost achieved strong ranking (`ROC-AUC = 0.9556`) but lower default-threshold accuracy (`0.7917`) and higher ECE (`0.1812`) compared to EBM (`ECE = 0.0743`) and the Equal Soft Voting Ensemble (`ECE = 0.0780`).
3. **Deduplicated synthetic pool ready for future controlled retraining:** The 30 exact duplicates in the training-eligible synthetic pool have been removed into `ofphil_synthetic_train_eligible_dedup.csv` (658 rows). Any future retraining must be explicitly approved and must use the verified fold-level patient-group containment rules.
