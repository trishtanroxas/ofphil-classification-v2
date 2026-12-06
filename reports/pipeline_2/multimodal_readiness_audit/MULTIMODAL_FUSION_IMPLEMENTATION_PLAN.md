# Lightweight Leakage-Controlled Multimodal Feature Fusion Plan (Future Work — Once Linked Cohort Is Collected)

1. **Patient-Level Aggregation (Per Encounter):**
   - **Visual Summary (`10–16` features):** Document-type counts (5 classes from ResNet-50), YOLO11n element presence counts (3 classes), OCR field-match flags, and fold-fitted PCA (`8` dims) of mean-pooled ResNet-50 embeddings.
   - **Textual Summary (`10–12` features):** Mean/min SBERT relevance cosine similarity, completeness/consistency flags, and fold-fitted PCA (`8` dims) of mean-pooled SBERT embeddings.
   - **Structured Core (`23` features):** Existing verified 23-predictor schema (preserved as structured-only baseline).
2. **Missing Modality Handling:** Explicit binary modality-availability indicators (`has_visual_docs`, `has_interview_transcript`) + fold-fitted median imputation for missing continuous embeddings so CatBoost and EBM handle partial-modality encounters cleanly.
3. **Ablation Protocol:** Evaluate 6 cohorts on identical `StratifiedGroupKFold` patient-group splits: (1) Structured-only, (2) Visual-only, (3) Textual-only, (4) Visual+Structured, (5) Textual+Structured, (6) Visual+Textual+Structured.
