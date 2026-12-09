# Chapter 4 SOP 2 — Manuscript-Ready Tables

## Table 4.x. Pipeline 1 Model Performance Summary (Verified Checkpoints)

| Stage / Task | Selected Model Version | Evaluation Split | Primary Metrics | Latency | Status |
|---|---|---|---|---:|---|
| Stage 1: Document Classification | ResNet-50 Final V3 | Eval ($N=205$) | Acc: 95.12%, Macro F1: 0.9402, ROC-AUC: 0.9973 | — | Locked |
| Stage 2A: Printed OCR | PaddleOCR V4/V3 (`en_PP-OCRv5`) | Test ($N=1,481$) | CER: 0.2799, WER: 0.4430, Char Acc: 72.01% | 43.60 ms | Experimental |
| Stage 2B: Handwritten OCR | PaddleOCR V1 (`en_PP-OCRv5`) | Test ($N=83$) | CER: 0.4661, WER: 0.8211, Char Acc: 53.39% | 126.21 ms | Experimental |
| Stage 3: Element Localization | YOLO11n Final V2 | Test ($N=104$, 276 boxes) | Box P: 70.39%, R: 68.03%, F1: 69.19%, mAP50: 67.82% | 9.83 ms | Locked Baseline |
| Stage 4A: ID Forgery Assessment | EfficientNetV2-S V3 (`T=0.1461`) | Test ($N=98$) | Acc: 97.96%, F1: 0.9821, ROC-AUC: 0.9796, ECE: 0.0367 | 15.75 ms | Locked w/ Limitations |
| Stage 4B: Document Manipulation | EfficientNetV2-S V4 (`T=0.1000`) | Test ($N=101$) | Acc: 100.00%, F1: 1.0000, ROC-AUC: 1.0000, ECE: 0.00004 | 16.49 ms | Locked w/ Limitations |
| Stage 4C: Element Manipulation | Random Forest (Proposed) | Pending | 1,884 unique elements prepared; 87 verified labels | N/A | Pending Verification |

## Table 4.x. Pipeline 2 Interview Semantic Analysis Comparison (Locked Synthetic Test, $N = 108$)

| Model | Accuracy | Precision | Recall | Macro F1 | ROC-AUC | PR-AUC | Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| **SBERT V3** (`paraphrase-multilingual-MiniLM-L12-v2`) | **89.81%** | **86.44%** | **94.44%** | **0.8979** | **0.9691** | **0.9736** | 11.02 ms |
| **Structured Random Forest Baseline** | 67.59% | 66.10% | 72.22% | 0.6752 | 0.7289 | 0.7031 | 1.34 ms |

## Table 4.x. Interview Information Validation Indicators

| Indicator | Operational Definition | Scoring / Mechanism | Implementation Status |
|---|---|---|---|
| 1. Response Relevance | Semantic alignment between interview question and patient reply | SBERT V3 cosine similarity (`threshold = 0.37`) | Experimentally Evaluated (Synthetic) |
| 2. Information Completeness | Presence of required intake fields from extracted responses | Rule-based field-coverage check | Implemented |
| 3. Information Consistency | Agreement across repeated or clarifying patient responses | Pre/post semantic comparison | Implemented (Task C authentic eval pending) |
| 4. Cross-Field Consistency | Logical alignment across document OCR and interview fields | Deterministic cross-field validation rules | Implemented |
| 5. Clarification Resolution | Whether flagged ambiguities are resolved in post-interview follow-up | Follow-up state tracking | Partially Implemented (pending authentic pairs) |
