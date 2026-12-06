# OFPHIL — Final Eligibility Classification Scientific Verification Report (Chapter 4)

**Architecture:** Two-Pipeline Hybrid Multimodal Fusion Architecture (Pipeline 2 — Patient Eligibility Classification)  
**Final Models:** CatBoost Classifier, Explainable Boosting Machine (EBM), and 50/50 Soft-Voting Ensemble  
**Positive Class:** `ELIGIBLE` (`target = 1`; Negative Class: `INELIGIBLE`, `target = 0`)  
**Generated:** 2026-12-05  

---

## 1. Reconciliation of Historical Evaluation Cohorts

| Evaluation Cohort / Artifact | Records ($n$) | Patient Groups | Corresponds to Active Unified Checkpoints? | Source Artifact |
|---|---:|---:|:---:|---|
| **Unified Cleaned Dataset (Primary)** | 916 (133 authentic + 783 synthetic) | 128 | **YES (Primary)** | `data/processed/tabular/ofphil_unified_cleaned.csv` |
| **Unified Development 10-Fold CV (Primary)** | 733 (109 authentic + 624 synthetic) | 104 | **YES (Primary CV)** | `reports/pipeline_2/eligibility_classification/final_evaluation_metrics.json` |
| **Unified Combined Held-Out Test** | 183 (24 authentic + 159 synthetic) | 24 | **YES (Active Checkpoints)** | `reports/pipeline_2/eligibility_classification/heldout_predictions.csv` |
| **Unified Authentic-Only Held-Out Subset** | 24 authentic encounters | 24 | **YES (Active Checkpoints)** | `reports/pipeline_2/eligibility_classification/heldout_predictions.csv` |
| Authentic-Only 10-Fold CV (Supplementary) | 119 unique authentic patients | 119 | No (Separate authentic-only CV) | `reports/pipeline_2/two_pipeline_fusion/two_pipeline_eligibility_10fold_metrics.json` |
| Phase 05 Legacy Authentic OOF / Test | 95 dev / 24 test authentic | 95 / 24 | No (Archived Phase 05) | `models/pipeline_2/eligibility_classification/phase_05_oof/` |
| Feature-Selection Optimization Experiments | 733 dev / 183 test | 104 / 24 | No (Archived ablation) | `reports/pipeline_2/eligibility_unified_optimized/` |

Metrics from different cohorts are **never combined** into a single table.

---

## 2. Final Dataset Methodology & Leakage Audit

Verified directly from `data/processed/tabular/ofphil_unified_cleaned.csv` and `data/processed/tabular/ofphil_authentic_patients.csv`:

- **Unified Cleaned Dataset:** `916` total records (`459` Eligible / `457` Ineligible; 50.11% / 49.89%), comprising `133` authentic encounters (`115` unique `patient_group`s) and `783` synthetic records (`117` unique `patient_group`s; `104` overlapping with authentic groups + `13` synthetic-only groups = **`128` unique patient groups**).
- **Authentic Patients Table:** `119` unique authentic patients (`75` Eligible, `44` Ineligible), of which `110 / 119` (`92.4%`) have non-empty `case_study_narrative` entries.
- **Locked Patient-Level Split (0 Group Overlap):**
  - **Development Cohort:** `733` records (`109` authentic + `624` synthetic) across `104` independent patient groups.
  - **Held-Out Test Cohort:** `183` records (`24` authentic + `159` synthetic) across `24` independent patient groups.
- **Leakage Verification:** `patient_group` and `data_source_norm` are strictly excluded from all 27 predictors; `dev_test_patient_group_overlap = 0`; `cv_10fold_max_patient_group_overlap = 0`; `FoldSafePreprocessor` is fit strictly inside each training fold.

---

## 3. Final 27-Predictor Feature Schema

All 27 predictors are pre-decision intake/clinical/document-availability fields (7 numerical, 13 structured categorical, 7 document-availability indicators). Target-derived administrative fields (`approved_financial_assistance`, `social_worker_assessment_rating`, `status`, `eligibility`) are strictly excluded.

- **Numerical (7):** `age`, `household_size`, `number_of_dependents`, `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `cost_of_treatment`.
- **Structured Categorical (13):** `sex`, `marital_status`, `employment_status`, `residence_status`, `educational_attainment`, `housing_condition`, `sectoral_membership`, `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`, `patient_clinical_type`, `assistance_type`.
- **Document Availability Indicators (7):** `certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, `medical_record_diagnosis_treatment_plan`.

---

## 4. Final Results Tables

### Table A — Patient-Level Stratified 10-Fold Cross-Validation (Mean Across Folds, $n=733$, 104 Groups, Threshold = 0.50)

| Metric | CatBoost | EBM | Soft-Voting Ensemble (50/50) |
|---|---:|---:|---:|
| Accuracy | 0.9439 | 0.9562 | **0.9590** |
| Precision | 0.9312 | **0.9470** | 0.9370 |
| Recall (Sensitivity) | 0.9728 | 0.9838 | **1.0000** |
| F1-Score | 0.9492 | 0.9614 | **0.9646** |
| Balanced Accuracy | 0.9437 | 0.9559 | **0.9587** |
| ROC-AUC | **0.9872** | 0.9649 | 0.9849 |
| PR-AUC | **0.9888** | 0.9676 | 0.9874 |
| Brier Score | 0.0425 | 0.0403 | **0.0359** |
| ECE (10-bin) | 0.0579 | **0.0461** | 0.0506 |

### Table B — Cross-Validation Stability (Mean ± SD Across 10 Independent Patient-Level Folds)

| Metric | CatBoost (Mean ± SD) | EBM (Mean ± SD) | Soft-Voting Ensemble (Mean ± SD) |
|---|---:|---:|---:|
| Accuracy | 0.9439 ± 0.0796 | 0.9562 ± 0.0660 | 0.9590 ± 0.0674 |
| Precision | 0.9312 ± 0.1038 | 0.9470 ± 0.1002 | 0.9370 ± 0.0994 |
| Recall | 0.9728 ± 0.0402 | 0.9838 ± 0.0324 | 1.0000 ± 0.0000 |
| F1-Score | 0.9492 ± 0.0695 | 0.9614 ± 0.0556 | 0.9646 ± 0.0570 |
| Macro F1 | 0.9430 ± 0.0814 | 0.9550 ± 0.0684 | 0.9578 ± 0.0698 |
| Weighted F1 | 0.9431 ± 0.0813 | 0.9551 ± 0.0682 | 0.9579 ± 0.0697 |
| Balanced Accuracy | 0.9437 ± 0.0801 | 0.9559 ± 0.0667 | 0.9587 ± 0.0681 |
| Specificity | 0.9146 ± 0.1348 | 0.9279 ± 0.1381 | 0.9174 ± 0.1362 |
| ROC-AUC | 0.9872 ± 0.0249 | 0.9649 ± 0.0732 | 0.9849 ± 0.0279 |
| PR-AUC | 0.9888 ± 0.0201 | 0.9676 ± 0.0682 | 0.9874 ± 0.0223 |
| Brier Score | 0.0425 ± 0.0571 | 0.0403 ± 0.0683 | 0.0359 ± 0.0577 |
| ECE | 0.0579 ± 0.0651 | 0.0461 ± 0.0696 | 0.0506 ± 0.0611 |

#### Individual 10-Fold Validation Results (Zero Group Overlap in Every Fold)

| Fold | Train $n$ | Val $n$ | Val Groups | CB Acc / F1 / AUC | EBM Acc / F1 / AUC | Ensemble Acc / F1 / AUC |
|---:|---:|---:|---:|---|---|---|
| 1 | 660 | 73 | 10 | 0.9863 / 0.9867 / 0.9850 | 0.9863 / 0.9867 / 0.9865 | 0.9863 / 0.9867 / 0.9850 |
| 2 | 659 | 74 | 11 | 0.7973 / 0.8276 / 0.9898 | 0.8108 / 0.8409 / 0.7648 | 0.8108 / 0.8409 / 0.9489 |
| 3 | 659 | 74 | 10 | 0.9730 / 0.9714 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| 4 | 660 | 73 | 10 | 1.0000 / 1.0000 / 1.0000 | 0.9589 / 0.9577 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| 5 | 659 | 74 | 11 | 0.9865 / 0.9863 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| 6 | 660 | 73 | 10 | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| 7 | 661 | 72 | 9 | 0.7778 / 0.8000 / 0.9151 | 0.8472 / 0.8706 / 0.8981 | 0.8472 / 0.8706 / 0.9151 |
| 8 | 660 | 73 | 11 | 0.9863 / 0.9867 / 0.9992 | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| 9 | 660 | 73 | 11 | 0.9863 / 0.9863 / 1.0000 | 0.9589 / 0.9577 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| 10 | 659 | 74 | 11 | 0.9459 / 0.9474 / 0.9825 | 1.0000 / 1.0000 / 1.0000 | 0.9459 / 0.9474 / 1.0000 |

#### Pooled Out-of-Fold Metrics ($n=733$, Development-Selected Thresholds, 95% Bootstrap CIs)

| Model | Thr | Accuracy [95% CI] | F1-Score [95% CI] | ROC-AUC [95% CI] | PR-AUC | Brier [95% CI] | ECE |
|---|---:|---|---|---|---:|---|---:|
| CatBoost | 0.30 | 0.9468 [0.9291, 0.9618] | 0.9486 [0.9319, 0.9634] | 0.9830 [0.9745, 0.9904] | 0.9801 | 0.0423 [0.0306, 0.0553] | 0.0404 |
| EBM | 0.55 | 0.9536 [0.9372, 0.9686] | 0.9549 [0.9386, 0.9692] | 0.9766 [0.9659, 0.9859] | 0.9722 | 0.0402 [0.0274, 0.0543] | 0.0436 |
| Ensemble | 0.49 | **0.9591** [0.9427, 0.9727] | **0.9608** [0.9452, 0.9739] | **0.9832** [0.9752, 0.9905] | 0.9799 | **0.0358** [0.0250, 0.0475] | **0.0392** |

### Table C — Held-Out Evaluation (Active Unified Checkpoints)

> **Historical Exposure Disclosure:** The 24-group held-out test partition (`n=183` combined; `n=24` authentic) was previously evaluated during unified pipeline verification and feature-selection benchmarking. No model was trained on this partition, and `dev_test_patient_group_overlap = 0`, but repeated historical inspection is disclosed for scientific transparency.

| Cohort | Model | Thr | Acc | Prec | Rec | F1 | Bal. Acc | Spec | ROC-AUC | PR-AUC | Brier | ECE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Combined ($n=183$) | CatBoost | 0.30 | 0.7705 | 0.6842 | 1.0000 | 0.8125 | 0.7717 | 0.5435 | **0.9557** | **0.9582** | 0.1601 | 0.1802 |
| Combined ($n=183$) | EBM | 0.55 | 0.6667 | 0.6744 | 0.6374 | 0.6554 | 0.6665 | **0.6957** | 0.8260 | 0.8300 | 0.3022 | 0.3130 |
| Combined ($n=183$) | Ensemble | 0.49 | 0.7596 | **0.6975** | 0.9121 | 0.7905 | 0.7604 | 0.6087 | 0.9134 | 0.9189 | **0.1510** | **0.1284** |
| Combined ($n=183$, thr=0.50) | CatBoost | 0.50 | **0.8415** | 0.7583 | 1.0000 | **0.8626** | **0.8424** | 0.6848 | 0.9557 | 0.9582 | 0.1601 | 0.1802 |
| Combined ($n=183$, thr=0.50) | Ensemble | 0.50 | 0.8087 | **0.7745** | 0.8681 | 0.8187 | 0.8091 | **0.7500** | 0.9134 | 0.9189 | 0.1510 | 0.1284 |
| Authentic-Only ($n=24$) | CatBoost | 0.30 | **0.8750** | 0.8421 | 1.0000 | **0.9143** | **0.8125** | 0.6250 | **0.9453** | **0.9723** | **0.0903** | **0.0948** |
| Authentic-Only ($n=24$) | EBM | 0.55 | 0.7083 | 0.8462 | 0.6875 | 0.7586 | 0.7188 | **0.7500** | 0.8516 | 0.9157 | 0.2661 | 0.2749 |
| Authentic-Only ($n=24$) | Ensemble | 0.49 | 0.8333 | **0.8750** | 0.8750 | 0.8750 | 0.8125 | **0.7500** | 0.9219 | 0.9611 | 0.1121 | 0.1090 |
| Authentic-Only ($n=24$, thr=0.50) | CatBoost | 0.50 | **0.9167** | 0.8889 | 1.0000 | **0.9412** | **0.8750** | 0.7500 | 0.9453 | 0.9723 | 0.0903 | 0.0948 |

### Table D — Confusion Matrix Summary

| Cohort | Model | Thr | TN | FP | FN | TP | FPR | FNR |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Pooled OOF ($n=733$) | CatBoost | 0.30 | 334 | 31 | 8 | 360 | 0.0849 | 0.0217 |
| Pooled OOF ($n=733$) | EBM | 0.55 | 339 | 26 | 8 | 360 | 0.0712 | 0.0217 |
| Pooled OOF ($n=733$) | Ensemble | 0.49 | 335 | 30 | 0 | 368 | 0.0822 | 0.0000 |
| Held-Out Combined ($n=183$) | CatBoost | 0.30 | 50 | 42 | 0 | 91 | 0.4565 | 0.0000 |
| Held-Out Combined ($n=183$) | EBM | 0.55 | 64 | 28 | 33 | 58 | 0.3043 | 0.3626 |
| Held-Out Combined ($n=183$) | Ensemble | 0.49 | 56 | 36 | 8 | 83 | 0.3913 | 0.0879 |
| Held-Out Authentic ($n=24$) | CatBoost | 0.30 | 5 | 3 | 0 | 16 | 0.3750 | 0.0000 |
| Held-Out Authentic ($n=24$) | EBM | 0.55 | 6 | 2 | 5 | 11 | 0.2500 | 0.3125 |
| Held-Out Authentic ($n=24$) | Ensemble | 0.49 | 6 | 2 | 2 | 14 | 0.2500 | 0.1250 |

### Table E — Model Configuration & Efficiency

| Property | CatBoost (`unified_v1`) | EBM (`unified_v1`) | Soft-Voting Ensemble (`unified_v1`) |
|---|---|---|---|
| Checkpoint Path | `models/pipeline_2/eligibility_classification/unified/catboost_unified.cbm` | `models/pipeline_2/eligibility_classification/unified/ebm_unified.joblib` | `models/pipeline_2/eligibility_classification/unified/ensemble_config.json` |
| Key Hyperparameters | `iterations=400`, `depth=6`, `lr=0.05`, `l2_leaf_reg=3`, `seed=42`, `Logloss` | `max_rounds=1500`, `lr=0.05`, `max_bins=64`, `interactions=5`, `min_samples_leaf=4`, `early_stopping=100`, `outer_bags=14`, `seed=42` | `0.50 * P_CatBoost + 0.50 * P_EBM` (RF excluded) |
| Features / Classes | 27 predictors / `[0: INELIGIBLE, 1: ELIGIBLE]` | 27 predictors (32 terms) / `[0: INELIGIBLE, 1: ELIGIBLE]` | 27 predictors / `[0: INELIGIBLE, 1: ELIGIBLE]` |
| Dev-Selected Threshold | 0.30 | 0.55 | 0.49 |
| Avg CV Train Duration | 18.413 s / fold | 8.400 s / fold | 26.813 s / fold |
| Inference Latency | 0.0230 ms / patient | 0.0079 ms / patient | 0.0310 ms / patient |
| Artifact Size | 424.07 KB | 114.79 KB (+7.57 KB preprocessor) | 546.43 KB total |

### Table F — Generalization and Overfitting Analysis

| Model | CV Train F1 | CV Val F1 | Train − CV Val Gap | Held-Out Combined F1 (thr=0.49/0.30/0.55) | Train − Held-Out Gap | Key Diagnostic |
|---|---:|---:|---:|---:|---:|---|
| CatBoost | 0.9983 | 0.9492 | +0.0491 | 0.8125 (0.8626 @ 0.50) | +0.1858 (+0.1357 @ 0.50) | Strongest held-out ranking (AUC=0.9557); thr=0.30 is overly permissive on held-out. |
| EBM | 1.0000 | 0.9614 | +0.0386 | 0.6554 | +0.3446 | Near-perfect training fit with higher held-out drop; sensitive to unseen patient-group shift. |
| Ensemble | 1.0000 | 0.9646 | +0.0354 | 0.7905 (0.8187 @ 0.50) | +0.2095 (+0.1813 @ 0.50) | Best OOF accuracy/F1/Brier/ECE and best held-out Brier/ECE; CatBoost leads held-out AUC. |

### Table G — Modality Ablation (Unified Development 10-Fold CV, $n=733$)

| Configuration | CatBoost F1 / AUC | EBM F1 / AUC | Ensemble F1 / AUC | Status |
|---|---|---|---|---|
| Structured features only (20 predictors) | 0.9346 / 0.9851 | 0.9423 / 0.9828 | 0.9581 / 0.9852 | Verified ($n=733$) |
| Structured + Document availability (27 predictors) | 0.9458 / 0.9830 | 0.9577 / 0.9766 | **0.9608** / 0.9832 | **Active Baseline ($n=733$)** |
| Structured + SBERT narrative features | — | — | — | Not applicable to 783 synthetic records (0 narratives); authentic-only (`n=110`) narrative audit documented separately. |
| Complete 3-modality fusion (Visual + Textual + Structured) | — | — | — | **NOT SUPPORTED** (0 matched patient-level records linking CNN forensic scores + SBERT-RF interviews + tabular eligibility). |

---

## 5. Production Integration Verification

Live end-to-end inference was verified on `backend/app/services/pipeline2_orchestrator_service.py` (`run_pipeline2`):
- Active checkpoints loaded from `models/pipeline_2/eligibility_classification/unified/` (`catboost_unified.cbm`, `ebm_unified.joblib`, `preprocessor_unified.joblib`, `ensemble_config.json`).
- Confirmed exact 50/50 soft-voting (`P_CatBoost = 0.9435`, `P_EBM = 1.0000`, `P_Ensemble = 0.9717 >= 0.49 → Eligible`).
- Confirmed `random_forest_in_eligibility_vote = False`, `msw_final_authority = True`, `auto_rejection_disabled = True`, and graceful missing-modality handling (`missing_modalities: ["textual"]`).

---

## 6. Final Readiness Verdicts

- **CatBoost (`unified_v1`):** **READY FOR CHAPTER 4 & PRODUCTION DECISION-SUPPORT (WITH DOCUMENTED LIMITATIONS)** — Strongest held-out discrimination (`ROC-AUC = 0.9557` combined, `0.9453` authentic) and fast inference (`0.023 ms/patient`).
- **EBM (`unified_v1`):** **READY FOR CHAPTER 4 & INTERPRETABLE DECISION-SUPPORT (WITH DOCUMENTED LIMITATIONS)** — Strong 10-fold CV (`F1 = 0.9614 ± 0.0556`, `ECE = 0.0461`) and transparent glass-box explanations, though more sensitive to patient-group shift on the held-out cohort (`F1 = 0.6554`).
- **50/50 Soft-Voting Ensemble (`unified_v1`):** **READY FOR CHAPTER 4 & ACTIVE PRODUCTION DECISION-SUPPORT (WITH DOCUMENTED LIMITATIONS)** — Best 10-fold CV accuracy (`0.9590 ± 0.0674`), F1 (`0.9646 ± 0.0570`), and Brier score (`0.0359 ± 0.0577`), and best held-out calibration (`Brier = 0.1510`, `ECE = 0.1284`); never auto-rejects and preserves licensed MSW final authority.
- **Feature-Level Multimodal Fusion:** **NOT YET READY FOR FULL 3-MODALITY TRAINING** — Only structured + document-availability indicators (27 predictors) are supported across the unified 916-record cohort; 0 matched patient records link Pipeline 1 CNN forensic scores and Pipeline 2 SBERT-RF interviews to the same patient IDs.
- **Complete Eligibility Classification Stage:** **FINALIZED & VERIFIED FOR CHAPTER 4** — All checkpoints, metrics, raw OOF/held-out predictions, fold manifests, leakage audits, 14 300-DPI figures, executed Chapter 4 SOP notebooks, and live production inference are consistent and verified.
