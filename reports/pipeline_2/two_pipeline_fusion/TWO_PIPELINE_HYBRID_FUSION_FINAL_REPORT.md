# OFPHIL — Final Two-Pipeline Hybrid Multimodal Fusion Architecture & Scientific Verification Report

**Research Title:** *A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*  
**Date:** December 4, 2026  
**Architecture Version:** OFPHIL Two-Pipeline Hybrid Multimodal Fusion v2.0

---

## 1. Component-Level Readiness Verdicts

| Component | Readiness Verdict | Justification |
|---|---|---|
| **Interview Classifier (SBERT v3 + Random Forest v1.0.0)** | **`VALID WITH DOCUMENTED LIMITATIONS`** | Achieves **90.74% Accuracy / 90.74% Macro F1 / 96.98% ROC-AUC / 0.0494 ECE** on the untouched locked `n=108` benchmark with 0.09% CV overfit gap; limited to validated synthetic data and relevance target only. |
| **Feature-Level Multimodal Fusion (`MultimodalFusionService`)** | **`VALID WITH DOCUMENTED LIMITATIONS`** | Production schema (`v2.0.0`) implemented, PII-stripped, and verified with explicit missing-modality handling; 0 matched authentic patient records currently link CNN forensic scores + SBERT-RF transcripts for end-to-end multimodal retraining. |
| **Eligibility Classifiers (CatBoost & EBM)** | **`READY TO LOCK`** (Structured + Doc Availability Baseline) | Verified via 10-Fold Stratified CV (`n=119` authentic patients): CatBoost **92.44% Acc / 94.03% AUC**, EBM **85.71% Acc / 93.15% AUC**; production checkpoints preserved untouched. |
| **Decision-Level Fusion (50/50 Soft-Voting Ensemble)** | **`READY TO LOCK`** | Strictly combines **0.50 × CatBoost + 0.50 × EBM** (Random Forest excluded from eligibility vote). Achieves **90.76% Acc / 90.04% Macro F1 / 95.64% ROC-AUC (highest) / 0.0708 ECE (best calibration)** across 10 folds. |
| **Complete Integrated Two-Pipeline System** | **`VALID WITH DOCUMENTED LIMITATIONS`** | End-to-end two-pipeline architecture is active, verified, explainable, and non-rejecting (MSW retains final authority); prospective matched multimodal collection is documented as future validation work. |

---

## 2. Final Two-Pipeline System Architecture

```mermaid
flowchart TD
    subgraph P1["Pipeline 1: Document Processing & Authenticity Assessment (Preserved)"]
        D1["ResNet-50 Document Classification"] --> D2["PaddleOCR Printed & Handwritten"]
        D2 --> D3["YOLO11n Signature/Stamp/Seal Localization"]
        D3 --> D4["EfficientNetV2-S Stage 4A (ID) & Stage 4B (Docs) + Forensics"]
        D4 --> D5["Pipeline 1 Visual Evidence Output"]
    end

    subgraph P2["Pipeline 2: Interview Semantic Analysis & Patient Eligibility Classification"]
        I1["Pre/Post Interview Responses"] --> I2["SBERT v3 Semantic Feature Extraction"]
        I2 --> I3["Random Forest v1.0.0 Relevance Classifier"]
        I3 --> I4["4-Dimension Weighted Rubric Scoring (35/25/25/15)"]
        S1["General Intake Sheet + Socioeconomic & Medical Engineering (PSA 2023)"] --> F1
        D5 --> F1
        I4 --> F1["Centralized Feature-Level Multimodal Fusion (Schema v2.0.0, PII-Free)"]
        F1 --> E1["CatBoost Eligibility Classifier"]
        F1 --> E2["Explainable Boosting Machine (EBM)"]
        E1 --> V1["Decision-Level Soft-Voting Fusion: 0.50 CatBoost + 0.50 EBM"]
        E2 --> V1
        V1 --> OUT["Explainable Eligibility Recommendation (MSW Final Authority)"]
    end
```

---

## 3. Complete Model Inventory

| Pipeline | Component | Model / Algorithm | Checkpoint / Artifact |
|---|---|---|---|
| **Pipeline 1** | Document Classification | ResNet-50 | `models/phase_01/resnet50_final_v2/` (Preserved) |
| **Pipeline 1** | OCR | PaddleOCR (Printed & Handwritten) | Active Pipeline 1 OCR (Preserved) |
| **Pipeline 1** | Element Localization | YOLO11n | `models/trained/yolo/` (Preserved) |
| **Pipeline 1** | Manipulation Screening | EfficientNetV2-S (Stage 4A & 4B) | `models/phase_04/` (Preserved) |
| **Pipeline 2** | Semantic Encoder | Multilingual SBERT v3 (`paraphrase-multilingual-MiniLM-L12-v2`) | `experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model` |
| **Pipeline 2** | Interview Classifier | Random Forest (`sbert_rf_v1.0.0`) | `experiments/checkpoints/pipeline_2/sbert_rf_v1/sbert_rf_classifier.joblib` |
| **Pipeline 2** | Eligibility Classifier 1 | CatBoost (`catboost_unified_v1`) | `models/pipeline_3_unified/catboost_unified.cbm` (Preserved) |
| **Pipeline 2** | Eligibility Classifier 2 | Explainable Boosting Machine (`ebm_unified_v1`) | `models/pipeline_3_unified/ebm_unified.joblib` (Preserved) |
| **Pipeline 2** | Decision-Level Fusion | Equal Soft-Voting (0.50 CatBoost + 0.50 EBM) | `backend/app/services/pipeline2_orchestrator_service.py` |

---

## 4. Chapter 4-Ready Performance Tables

### 4.1 Interview Response Classification (Locked Synthetic Benchmark, `n = 108`)
- **Model C (SBERT v3 + Random Forest v1.0.0):** Accuracy = **90.74%**, Balanced Acc = **90.74%**, Macro F1 = **90.74%**, ROC-AUC = **96.98%**, PR-AUC = **97.24%**, Brier = **0.0664**, ECE = **0.0494**.

### 4.2 Patient Eligibility Classification — 10-Fold Stratified CV (`n = 119` Authentic Patients)

| Model | Accuracy | Balanced Acc | Macro F1 | Weighted F1 | Sensitivity | Specificity | ROC-AUC | PR-AUC | Brier | ECE | Latency (ms/pt) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost** | 92.44% | 91.65% | 91.85% | 92.42% | 94.67% | 88.64% | 94.03% | 94.06% | 0.0603 | 0.0714 | 0.252 |
| **EBM** | 85.71% | 85.38% | 84.88% | 85.80% | 86.67% | 84.09% | 93.15% | 94.64% | 0.0981 | 0.0930 | 0.034 |
| **50/50 Soft-Voting Ensemble** | **90.76%** | **89.85%** | **90.04%** | **90.73%** | **93.33%** | **86.36%** | **95.64%** | **97.00%** | **0.0691** | **0.0708** | **0.286** |

- **10-Fold Mean ± Std (Ensemble):** Accuracy = `90.76% ± 7.86%`, Macro F1 = `89.79% ± 8.84%`.

### 4.3 Modality Ablation Study (10-Fold OOF, 50/50 Soft-Voting Ensemble)

| Ablation Model | Modalities Included | Accuracy | Macro F1 | ROC-AUC | Status |
|---|---|---:|---:|---:|---|
| **Model A** | Structured Socioeconomic & Medical Only (20 feats) | 90.76% | 89.93% | 95.88% | Verified |
| **Model B** | Structured + Document Availability Evidence (27 feats) | 90.76% | 90.04% | 95.64% | Verified |
| **Model C** | Structured + SBERT-RF Interview Features | N/A | N/A | N/A | Not Fabricated (`0` matched authentic pairs) |
| **Model D** | Structured + CNN Forensics + SBERT-RF Interview | N/A | N/A | N/A | Not Fabricated (`0` matched authentic triples) |

---

## 5. Preserved & Generated Artifacts
- **Executed Notebook:** `experiments/notebooks/06_two_pipeline_multimodal_fusion_evaluation.ipynb`
- **HTML Report:** `experiments/reports/two_pipeline_fusion/06_two_pipeline_multimodal_fusion_evaluation.html`
- **Metrics JSON & OOF CSV:** `two_pipeline_eligibility_10fold_metrics.json`, `oof_10fold_eligibility_predictions.csv`
- **300-DPI Figures (`experiments/reports/two_pipeline_fusion/figures/`):** `fig01_eligibility_10fold_cm.png`, `fig02_eligibility_roc_pr.png`, `fig03_eligibility_calibration.png`, `fig04_modality_ablation.png`.
