# OFPHIL — Final Pipeline 2 Scientific Verification & Multimodal Dataset Reconciliation Report

**Date:** December 4, 2026  
**Verification Script:** `experiments/scripts/pipeline_2_multimodal_fusion/verify_scientific_reconciliation.py`  
**Scope:** Read-only scientific audit prior to locking Pipeline 2 for Chapter 4. No models were retrained, and no checkpoints, splits, or evaluation results were modified.

---

## 1. Eligibility Dataset Reconciliation (`n = 119` vs `n = 916`)

| Dataset File | Rows | Authentic | Synthetic | Role in OFPHIL Methodology |
|---|---:|---:|---:|---|
| `data/processed/tabular/ofphil_authentic_patients.csv` | 119 | 119 | 0 | Authentic patient cohort (`75 Eligible`, `44 Ineligible`), grouped by `patient_group_id` (`MSW_FA_*`). |
| `data/processed/tabular/ofphil_synthetic_augmentation.csv` | 840 | 0 | 840 | Full synthetic augmentation pool (73 columns). |
| `data/processed/tabular/ofphil_synthetic_train_eligible_dedup.csv` | 658 | 0 | 658 | Deduplicated synthetic training-eligible pool. |
| `data/processed/tabular/ofphil_unified_cleaned.csv` | 916 | 133 | 783 | Unified cleaned dataset (`data_source_norm`: 133 AUTHENTIC, 783 SYNTHETIC; 31 columns). |

### Reconciliation Explanation
- **Why the latest 10-fold CV used `n = 119`:** `evaluate_two_pipeline_fusion.py` ran a **strictly authentic-only 10-fold StratifiedKFold** on `ofphil_authentic_patients.csv` (`n = 119`), fitting fresh CatBoost and EBM models independently inside each fold **without** synthetic augmentation.
- **How this aligns with the previously approved Unified Methodology (`models/pipeline_3_unified/` & `models/phase_05/`):** The approved unified methodology trains on **authentic + deduplicated synthetic training records** (keeping synthetic derivatives strictly within the same `patient_group_id` training fold) and evaluates exclusively on **authentic patients** (`n = 95` 10-fold OOF: **93.68% Acc, 95.43% ROC-AUC, 0.0524 Brier**; `n = 24` held-out authentic test: **95.83% Acc, 100.0% ROC-AUC, 0.0389 Brier**).
- **Chapter 4 Reporting Rule:** Report **both** transparently side-by-side: (1) *Authentic-Only 10-Fold CV (`n = 119`)* as the unaugmented baseline (`90.76%` Acc, `95.64%` ROC-AUC), and (2) *Unified Authentic + Synthetic Training (`n = 916` pool, authentic evaluation)* as the production checkpoint methodology (`93.68%` OOF Acc / `95.83%` Held-out Test Acc).

---

## 2. SBERT–Random Forest Evaluation Verification (`n = 108`)

Independently recomputed directly from `experiments/reports/pipeline_2/sbert_rf/locked_eval_108_model_comparison_predictions.csv`:
- **Accuracy:** `90.74%` | **Balanced Accuracy:** `90.74%` | **Macro F1:** `90.74%`
- **ROC-AUC:** `96.98%` | **PR-AUC:** `97.24%` | **Brier Score:** `0.0664` | **ECE:** `0.0494`
- **Confusion Matrix (`[[TN, FP], [FN, TP]]`):** `[[49, 5], [5, 49]]` (perfectly symmetric error profile).
- **Independence Audit:** `locked_eval_balanced_108.csv` has **0 answer/pair overlap** with `train_v3_balanced.csv` (`284`) and `val_v3_balanced_48.csv` (`48`), and was never used for RF training, PCA/TF-IDF fitting, hyperparameter search, calibration, or threshold selection. **Disclosure:** Because it was previously used as the locked benchmark for SBERT v3, it is a *shared locked synthetic benchmark*, not a newly collected post-hoc clinical cohort.
- **Target Scope:** Validated strictly for **response relevance** (`RELEVANT` vs `IRRELEVANT`); completeness, factual consistency, and clarification resolution remain deterministic rules.

---

## 3. Multimodal Dataset Correspondence Inventory

| Modality / Source | Records | Identifier Format | Verified 3-Way Linkage? |
|---|---:|---|---|
| Authentic Tabular (`ofphil_authentic_patients.csv`) | 119 | `patient_group_id` (`MSW_FA_0626-06`, ...) | Contains 20 structured features + 7 doc availability flags + `case_study_narrative`. |
| Masked Interviews (`ofphil_interview_pii_masked.csv`) | 110 | `anon_record_id` (`ANON_0001`, ...) | **No public mapping table** linking `ANON_*` to `MSW_FA_*`. |
| Validated Synthetic Interviews (`pipeline_2_sbert/*.csv`) | 440 | `eval_id` / `test_case_id` | Synthetic; **not linked** to authentic patients. |
| Pipeline 1 Document Images (`pipeline1_final_v2/`) | Document-level | Image filenames | **No patient-level linkage** to `MSW_FA_*` or `ANON_*`. |

**Conclusion:** `0` authentic patient records currently possess verified 3-way linkage (`patient_group_id` ↔ Pipeline 1 CNN images ↔ Pipeline 2 Q&A transcripts). No linkages were guessed or fabricated.

---

## 4. Actual Feature-Level Fusion Status

- **Exact Features Consumed by Active Eligibility Checkpoints (`catboost_unified.cbm` & `ebm_unified.joblib`):** **27 features total** = **20 structured socioeconomic/medical features** + **7 binary/categorical document-availability indicators** (`certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, `medical_record_diagnosis_treatment_plan`).
- **Not Yet Consumed by Eligibility Classifiers:** CNN forensic scores, OCR extracted text, SBERT embeddings, Random Forest relevance probabilities, and 4D interview rubric scores.
- **Production Behavior:** `MultimodalPatientFeatureVector` (`schema_version = "2.0.0"`) consolidates all three modalities for MSW decision-support display and future prospective multimodal retraining, without silently claiming that CatBoost/EBM were trained on CNN/SBERT outputs.

---

## 5. Decision-Level Fusion Verification (50/50 Soft Voting)

- **Class Ordering:** Verified identical `classes_ = [0, 1]` (`1 = Eligible`) on both `catboost_unified.cbm` and `ebm_unified.joblib`.
- **Random Forest Exclusion:** Verified `random_forest_in_eligibility_vote = False`.
- **Recomputed 10-Fold OOF Metrics (`n = 119`, threshold = `0.50`):**
  - CatBoost: Acc = `92.44%`, Macro F1 = `91.85%`, ROC-AUC = `94.03%`, PR-AUC = `94.06%`, Brier = `0.0603`, ECE = `0.0714`, CM = `[[39, 5], [4, 71]]`
  - EBM: Acc = `85.71%`, Macro F1 = `84.88%`, ROC-AUC = `93.15%`, PR-AUC = `94.64%`, Brier = `0.0981`, ECE = `0.0930`, CM = `[[37, 7], [10, 65]]`
  - **50/50 Soft Voting:** Acc = `90.76%`, Macro F1 = `90.04%`, **ROC-AUC = `95.64%`**, **PR-AUC = `97.00%`**, Brier = `0.0691`, **ECE = `0.0708`**, CM = `[[38, 6], [5, 70]]`
- **Why CatBoost has higher accuracy while 50/50 Soft Voting has higher ROC-AUC & PR-AUC:** Accuracy evaluates a single fixed cutoff (`0.50`), where EBM's lower standalone accuracy (`85.71%`) shifts 2 borderline cases across `0.50`. ROC-AUC and PR-AUC measure global probability ranking across all thresholds; averaging CatBoost's non-linear tree interactions with EBM's smooth additive main effects reduces variance, yielding superior ranking (`+1.61%` ROC-AUC, `+2.94%` PR-AUC) and the best calibration (`ECE = 0.0708`).

---

## 6. Assessment Scoring & PSA Reference Audit

- **4D Weighted Rubric (`35% / 25% / 25% / 15%`):** Explicitly documented as a provisional research-developed framework, not an official DOH scoring methodology. Zero-income handling, missing answers, and non-applicable clarification (`100.0%` no-penalty policy) are verified.
- **PSA Reference Reconciliation:** `interview_scoring_service.py` uses **PSA 2023 Full Year Official Poverty Statistics** (National: `₱13,873/month` for a family of 5 = `₱2,774.60/person/month`), which is the latest official biennial PSA FIES release. Note that `classification_service.py` uses OFPHIL's institutional reference (`₱16,842.00/month` for a family of 5 = `₱3,368.40/person/month`); Chapter 4 should explicitly document both the national PSA 2023 benchmark and the institutional OFPHIL financial bracket.

---

## 7. Production Integration & `FoldSafePreprocessor` Verification

- **Shim Equivalence:** Verified `preprocessor_unified.joblib` stores `num_cols` (7), `cat_cols` (20), `medians_`, and `sklearn.preprocessing.OrdinalEncoder`. The `FoldSafePreprocessor` shim in `pipeline2_orchestrator_service.py` reproduces the exact median imputation and `OrdinalEncoder.transform` in identical column order.
- **Test Scope Honesty:** All 7 passing tests (`test_two_pipeline_fusion.py` + `test_pipeline2_sbert_rf.py`) execute **real live model inference** (zero mocks), confirming inference correctness, PII stripping, and graceful fallback — but they are **not** comprehensive proof of clinical system validity (full API/UI UAT with licensed MSWs remains required).

---

## 8. Recommended Next Action
1. **Lock Pipeline 2 documentation for Chapter 4** using the side-by-side reconciled tables (Authentic-Only `n=119` 10-Fold CV + Unified `n=916` Authentic Evaluation + Locked `n=108` SBERT–RF Evaluation) with explicit disclosure of the `0` matched 3-way multimodal records limitation.
2. **Prospective Multimodal Collection (Post-Thesis / Deployment Phase):** Log `anonymous_case_id` consistently across Pipeline 1 document uploads and Pipeline 2 MSW interviews so future retraining can empirically evaluate Models C and D without synthetic stitching.
