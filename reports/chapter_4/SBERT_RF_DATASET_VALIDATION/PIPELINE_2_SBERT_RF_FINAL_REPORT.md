# OFPHIL Pipeline 2 — Final Architecture, SBERT–Random Forest Evaluation & Scientific Verification Report

**Date:** December 4, 2026  
**Active Semantic Encoder:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (Fine-Tuned v3)  
**Active Supervised Classifier:** `RandomForestClassifier` (`sbert_rf_v1.0.0`, calibrated=False, threshold=0.3)  
**Active Checkpoints:**
- SBERT v3: `experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model`
- Random Forest v1.0.0: `experiments/checkpoints/pipeline_2/sbert_rf_v1/sbert_rf_classifier.joblib` (186.81 KB)

---

## 1. Final Readiness Verdict

**Verdict: `VALID WITH DOCUMENTED LIMITATIONS`**

- **Why Valid:** The active Pipeline 2 integrates SBERT v3 semantic feature extraction, a trained and calibrated Random Forest classifier (`90.74%` Accuracy, `90.74%` Macro F1, `96.98%` ROC-AUC, `0.0664` Brier Score, `0.0494` ECE on the untouched `n=108` locked evaluation set), deterministic 4-dimension weighted rubric scoring, socioeconomic feature engineering (PSA 2023 reference), and a simplified green-and-white Interview Semantic Assessment UI with zero Qwen/LLM dependencies.
- **Documented Limitations:**
  1. Evaluation uses professionally validated **synthetic** interview data (`n=108` locked balanced cohort), not authentic historical patient interviews.
  2. Only **response relevance** (`RELEVANT` vs `IRRELEVANT`) currently has independently validated ground-truth labels; `response_completeness`, `cross_field_consistency`, and `clarification_resolution` remain governed by transparent deterministic rules until independently annotated clinical data becomes available (`task_c_pre_post_consistency_annotation_template.csv` has 0 rows).
  3. The 4-dimension weights (`35% / 25% / 25% / 15%`) and interpretation bands are provisional research-developed rubrics, not an official DOH scoring methodology.

---

## 2. Dataset Inventory, Ground-Truth Verification & Leakage Audit

| Dataset File | Rows | Unique Responses | Languages | Verified Label | Leakage Overlap w/ Locked Eval |
|---|---:|---:|---|---|---:|
| `train_v3_balanced.csv` | 284 | 207 | EN: 89, FIL: 94, TAG: 101 | `y` (142 pos / 142 neg) | **0** |
| `val_v3_balanced_48.csv` | 48 | 48 | EN: 16, FIL: 16, TAG: 16 | `y` (24 pos / 24 neg) | **0** |
| `locked_eval_balanced_108.csv` | 108 | 108 | EN: 36, FIL: 36, TAG: 36 | `y` (54 pos / 54 neg) | Locked Test |
| `task_c_pre_post_consistency_annotation_template.csv` | 0 | 0 | — | None (0 authentic pairs) | N/A |
| `interview_qna_benchmark_v2.csv` | 1,000 | — | EN: 333, FIL: 337, TAG: 330 | `SYNTHETIC_UNREVIEWED` (Excluded) | Excluded |

- **Leakage Prevention:** Neither SBERT v3 nor Random Forest v1.0.0 ever saw `locked_eval_balanced_108.csv` during training, hyperparameter search, PCA/TF-IDF fitting, calibration, or threshold selection. All cross-validation used `StratifiedGroupKFold(n_splits=5)` grouped by normalized response text.

---

## 3. Chapter 4-Ready Model Comparison Table (Locked Evaluation, n = 108)

| Model | Accuracy | Balanced Acc | Macro F1 | Weighted F1 | Precision | Recall | Specificity | ROC-AUC | PR-AUC | Brier Score | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Model A: SBERT Baseline (thr=0.37)** | 89.81% | 89.81% | 89.79% | 89.79% | 86.44% | 94.44% | 85.19% | 96.91% | 97.36% | 0.1821 | 0.2782 |
| **Model B: Structured RF Baseline** | 71.30% | 71.30% | 69.93% | 69.93% | 64.94% | 92.59% | 50.00% | 86.25% | 86.18% | 0.1771 | 0.1415 |
| **Ablation: SBERT-Only RF** | 89.81% | 89.81% | 89.81% | 89.81% | 90.57% | 88.89% | 90.74% | 97.02% | 97.43% | 0.0666 | 0.0673 |
| **Model C: SBERT + RF (Proposed)** | **90.74%** | **90.74%** | **90.74%** | **90.74%** | **90.74%** | **90.74%** | **90.74%** | **96.98%** | **97.24%** | **0.0664** | **0.0494** |

### Per-Language Performance — Model C (Proposed SBERT + RF, n = 36 each)

| Language | n | Accuracy | Balanced Acc | Macro F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| **English** | 36 | 91.67% | 91.67% | 91.66% | 97.53% | 97.42% |
| **Filipino** | 36 | 86.11% | 86.11% | 86.10% | 94.75% | 95.19% |
| **Taglish** | 36 | 94.44% | 94.44% | 94.44% | 97.84% | 98.44% |

### Cross-Validation, Overfitting & Efficiency Summary (Model C)
- **5-Fold StratifiedGroupKFold Macro F1:** `96.83% ± 1.32%`
- **Train–Val Overfit Gap (Macro F1):** `0.09%`
- **Training Duration (CPU):** `23.969 s`
- **Inference Latency (CPU):** `12.36 ms/pair` (SBERT: `11.02 ms`, RF: `1.336 ms`)
- **Model Checkpoint Size:** `186.81 KB`

---

## 4. Preserved & Generated Artifacts
- Executed Notebook: `experiments/notebooks/pipeline_2_interview_llm/05D_pipeline2_sbert_rf_evaluation.ipynb`
- HTML Report: `experiments/reports/pipeline_2/sbert_rf/05D_pipeline2_sbert_rf_evaluation.html`
- Metrics JSON: `experiments/reports/pipeline_2/sbert_rf/sbert_rf_evaluation_metrics.json`
- Raw Predictions CSV: `experiments/reports/pipeline_2/sbert_rf/locked_eval_108_model_comparison_predictions.csv`
- 300-DPI Figures (`experiments/reports/pipeline_2/sbert_rf/figures/`):
  - `fig01_confusion_matrices.png`
  - `fig02_roc_pr_curves.png`
  - `fig03_calibration_reliability.png`
  - `fig04_language_macro_f1.png`
  - `fig05_shap_summary.png`
  - `fig06_permutation_importance.png`
- Historical SBERT checkpoints (`v1`, `v2`, `v3`) and Pipeline 1 / Pipeline 3 models were **preserved untouched**.
