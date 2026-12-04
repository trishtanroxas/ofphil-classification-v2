# Pipeline 2 — SBERT v3 Final Integration, Verification & Chapter 4 (SOP 2) Report

**Date:** December 2, 2026  
**Selected Semantic Model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (Fine-Tuned v3)  
**Active Checkpoint:** `experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model`  
**Selected Threshold (Validation-Only):** `0.37` (Cosine Similarity)  
**Configuration File:** `experiments/configs/pipeline_2/sbert_interview_config.yaml`

---

## 1. Raw Prediction CSV Verification & Locked Evaluation Results (SOP 2 Ready)

All metrics were independently recomputed directly from `experiments/reports/pipeline_2/sbert/locked_eval_108_predictions.csv` (`n = 108`, threshold = `0.37`) and matched `sbert_v3_generalized_evaluation.json` to 4 decimal places.

> [!IMPORTANT]
> **Explicit Synthetic Scope Statement:** The **89.81%** accuracy (and all metrics below) was obtained from an **independent, locked, balanced synthetic evaluation dataset of 108 samples** (`54 RELEVANT`, `54 IRRELEVANT`; `36 English`, `36 Filipino`, `36 Taglish`). This evaluation **does not** constitute authentic patient validation, and SBERT semantic similarity is **not** proof of factual truthfulness or charity eligibility.

### Overall Locked Synthetic Evaluation (`n = 108`, `threshold = 0.37`)

| Metric | Verified Value |
|---|---:|
| **Accuracy** | **89.81%** |
| **Balanced Accuracy** | **89.81%** |
| **Macro F1-Score** | **89.79%** |
| **Weighted F1-Score** | **89.79%** |
| **Precision** | **86.44%** |
| **Recall / Sensitivity** | **94.44%** |
| **Specificity** | **85.19%** |
| **ROC-AUC** | **96.91%** |
| **PR-AUC** | **97.36%** |
| **Confusion Matrix** (`[[TN, FP], [FN, TP]]`) | `[[46, 8], [3, 51]]` |
| **Average Inference Latency** | **44.71 ms** (P95: `73.85 ms`) |

### Per-Language Breakdown (`n = 36` each: 18 RELEVANT / 18 IRRELEVANT)

| Language | n | Accuracy | Macro F1 | Balanced Accuracy | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **English** | 36 | 94.44% | 94.43% | 94.44% | 97.84% |
| **Filipino** | 36 | 83.33% | 83.28% | 83.33% | 94.44% |
| **Taglish** | 36 | 91.67% | 91.66% | 91.67% | 95.68% |

### Comparative Progression (Synthetic Benchmarks)

| Model / Version | Evaluation Split | Threshold | Accuracy | Balanced Acc | Macro F1 | ROC-AUC |
|---|---|---:|---:|---:|---:|---:|
| Baseline Pretrained MiniLM | Val (`n=18`) | 0.35 | 50.00% | 71.88% | 45.82% | 84.38% |
| SBERT v2 (First Fine-Tune) | Orig Test (`n=18`) | 0.46 | 66.67% | 59.38% | 51.79% | 71.88% |
| **SBERT v3 (Generalized)** | Val (`n=48`) | **0.37** | **87.50%** | **87.50%** | **87.48%** | **93.23%** |
| **SBERT v3 (Generalized)** | Preserved Orig Test (`n=18`) | **0.37** | **83.33%** | **68.75%** | **65.16%** | **78.12%** |
| **SBERT v3 (Generalized)** | **Locked Balanced Eval (`n=108`)** | **0.37** | **89.81%** | **89.81%** | **89.79%** | **96.91%** |

---

## 2. Dataset Independence, Leakage Audit & Overfitting Verification

- **Locked Evaluation Independence:** `data/processed/pipeline_2_sbert/locked_eval_balanced_108.csv` was constructed independently and frozen prior to v3 evaluation; never used for training or threshold selection.
- **Zero-Leakage Audit (`PASS`):**
  - `train_v3_balanced.csv`: `284` pairs (`142 pos / 142 neg`)
  - `val_v3_balanced_48.csv`: `48` pairs (`24 pos / 24 neg`)
  - `locked_eval_balanced_108.csv`: `108` pairs (`54 pos / 54 neg`)
  - Cross-split response overlap: `train ∩ val = 0`, `train ∩ locked = 0`, `val ∩ locked = 0`.
- **Loss Curve / Overfitting Check:**
  - `train_loss`: `0.2448 → 0.1698 → 0.1290 → 0.1068 → 0.0921 → 0.0859`
  - `val_loss`: `0.1897 → 0.1618 → 0.1462 → 0.1372 → 0.1338 → 0.1338`
  - Monotonic validation loss convergence with `AdamW(lr=2e-5, weight_decay=0.05)` and cosine schedule — **no overfitting divergence**.

---

## 3. Backend / Pre-Interview & Post-Interview Integration Verification

- **Pre-Interview Semantic Analysis (`PreInterviewProcessor`, `relevance_min = 0.37`):** Verified live with `sbert_multilingual_minilm_v3/best_model` — accurately scores question-response relevance and triggers rule-based field extraction.
- **Post-Interview Semantic Consistency (`PostInterviewProcessor` + `InterviewConsistencyChecker`):** Verified live — accurately distinguishes `CONSISTENT` pre/post answers from `NUMERICAL_DISCREPANCY` / `CONTRADICTORY` statements.
- **Authentic Evaluation Status:** `0` authentic paired pre/post patient transcripts are available; `task_c_pre_post_consistency_annotation_template.csv` is preserved without fabricated ground truth.

---

## 4. Archiving & Preserved Deliverables

- **Archived Previous SBERT Checkpoints (no historical results deleted):**
  - `experiments/archive/pipeline_2_sbert_previous_versions/sbert_multilingual_minilm_v1`
  - `experiments/archive/pipeline_2_sbert_previous_versions/sbert_multilingual_minilm_v2_optimized`
- **Active Checkpoint:** `experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model`
- **Preserved Deliverables:**
  - Executed Notebook: `experiments/notebooks/pipeline_2_interview_llm/05C_pipeline2_sbert_evaluation.ipynb`
  - HTML Report: `experiments/reports/pipeline_2/sbert/05C_pipeline2_sbert_evaluation.html`
  - Metrics JSON: `experiments/reports/pipeline_2/sbert/sbert_v3_generalized_evaluation.json`
  - Threshold Config: `experiments/reports/pipeline_2/sbert/final_threshold_config_v3.json`
  - Leakage Audit JSON: `experiments/reports/pipeline_2/sbert/sbert_v3_leakage_audit.json`
  - Predictions CSV (`n=108`): `experiments/reports/pipeline_2/sbert/locked_eval_108_predictions.csv`
  - 9 Publication-Ready 300-DPI Figures: `experiments/reports/pipeline_2/sbert/figures/fig01_*.png` – `fig09_*.png`
- **Untouched Pipelines:** Pipeline 1 and Pipeline 3 were **not** modified.
