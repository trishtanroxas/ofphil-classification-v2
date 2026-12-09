# OFPHIL Finalized Two-Pipeline Architecture
**Date**: 2026-12-08 | **Reference**: `thesis.pdf`

## Official Pipeline 1 — Document Processing & Authenticity Assessment
1. **Stage 1 — Document Classification**: ResNet-50 (`models/pipeline_1/stage_01_document_classification/resnet50/final_v3/best_model.pt`).
2. **Stage 2 — Text Recognition**: PaddleOCR PP-OCRv5 (printed & handwritten primary; EasyOCR internal fallback; technical engine names hidden in standard UI).
3. **Stage 3 — Element Localization**: YOLO11n (`Signature`, `Logo`, `Seal/Stamp`).
4. **Stage 4 — Authenticity & Manipulation Analysis**:
   - Stage 4A: EfficientNetV2-S Government ID forgery detection (1-logit, threshold `0.55`).
   - Stage 4B: EfficientNetV2-S supporting document manipulation detection (1-logit, threshold `0.15`).
   - Stage 4C: Random Forest element-level assessment (Experimental).
   - Supplementary Digital Forensics: ELA, ORB-RANSAC CMFD, Noise/Laplacian, Metadata.
5. **Stage 5 — Information Validation**: Cross-check OCR text, document category, patient info, missing fields, discrepancies, and consolidated evidence.

## Official Pipeline 2 — Interview Semantic Analysis & Patient Eligibility Classification
- **Part A — Interview Semantic Analysis**: Sentence-BERT (`paraphrase-multilingual-MiniLM-L12-v2`) + Cosine Similarity + Random Forest response relevance classifier across 5 indicators (Response Relevance, Information Completeness, Consistency, Cross-Field Consistency, Clarification Resolution) in English, Filipino, and Taglish. **Not a generative AI/LLM interview assistant** (no Qwen/LLM in official architecture).
- **Part B — Patient Eligibility Classification**: 23 selected patient predictors -> CatBoost + Explainable Boosting Machine (EBM) Soft-Voting Ensemble (`Eligible` / `Ineligible`) with SHAP (CatBoost) and EBM feature contribution explanations.

## Consolidation Layer
Centralized evidence consolidation combining Pipeline 1 and Pipeline 2 outputs into the Patient Assessment Report, Eligibility Recommendation, Model Explanations, and Authorized Institutional Final Decision (Decision Support System).
