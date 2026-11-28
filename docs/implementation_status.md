# OFPHIL Machine Learning Pipeline Implementation Status

**Official Thesis Title:**  
*A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

---

## 1. Status Definitions

- **`IMPLEMENTED`**: Operational in the active codebase and/or trained pipeline.
- **`PARTIALLY_IMPLEMENTED`**: Core interfaces, modular services, or prototype workflows exist, with full production weight integration or end-to-end calibration pending.
- **`PROPOSED`**: Approved in the finalized thesis architecture and documented for full integration, not yet wired end-to-end in production inference.
- **`NOT_IMPLEMENTED`**: Not implemented in the codebase (including explicitly excluded architectures).

---

## 2. Component Implementation Matrix

| Component | Pipeline | Model / Architecture Type | Status | Code Location | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Document Upload & Preprocessing** | Pipeline 1 | OpenCV / Image Processing | `IMPLEMENTED` | `backend/app/services/document_screening/image_processing/` | Deskewing, denoising, normalization, and validation. |
| **Document Classification (ResNet-50)** | Pipeline 1 | **CNN Architecture** | `PARTIALLY_IMPLEMENTED` | `backend/app/services/document_screening/classification/resnet_classifier.py` | Service interface and prototype workflow implemented; full fine-tuned weight deployment depends on local checkpoint availability. |
| **OCR & Text Extraction (PaddleOCR PP-OCRv6)** | Pipeline 1 | OCR Engine | `IMPLEMENTED` | `backend/app/services/document_screening/ocr/` | Text extraction and field parsing integrated in document screening pipeline. |
| **ID Forgery Detection & Localization (EdgeDoc)** | Pipeline 1 | Document Forgery Detection | `PROPOSED` | `docs/system_architecture.md` | Approved in Pipeline 1 architecture; dedicated EdgeDoc inference module is pending full runtime integration. |
| **Signature & Stamp Screening** | Pipeline 1 | Computer Vision Screening | `PARTIALLY_IMPLEMENTED` | `backend/app/services/document_screening/signature_screening/`, `stamp_seal_screening/` | Modular screening services implemented; advisory presence screening only. |
| **Digital Image Forensics (ELA, Laplacian, ORB Copy-Move, Edge Gradient, Metadata, Heatmap)** | Pipeline 1 | Forensic Signal Analysis | `IMPLEMENTED` | `backend/app/services/document_screening/forgery_detection/` | Forensic analyzers and anomaly heatmap generation implemented. |
| **Evidence Aggregation (Deterministic Rule-Based)** | Pipeline 1 | Rule-Based Engine | `IMPLEMENTED` | `backend/app/services/document_screening/validation/evidence_aggregation.py`, `backend/app/services/evidence_aggregation_engine.py` | Deterministic rule-based aggregation without black-box fusion. |
| **LLM-Assisted Patient Interview (Qwen3-4B-Instruct-2507)** | Pipeline 2 | **Transformer Architecture** | `PARTIALLY_IMPLEMENTED` | `backend/app/services/interview_assistant/` | Client, structured extraction, and validation modules implemented; live inference requires local Ollama / llama.cpp runtime. |
| **Interview Consistency Score (35% / 25% / 25% / 15%)** | Pipeline 2 | Weighted Scoring Service | `IMPLEMENTED` | `backend/app/services/interview_scoring_service.py` | Implements approved provisional weights: Information Consistency (35%), Response Completeness (25%), Cross-Field Consistency (25%), Clarification Resolution (15%). |
| **Eligibility Classification (LR, CatBoost, EBM, Soft Voting Ensemble)** | Pipeline 3 | **Conventional / Tabular ML Classifiers** | `IMPLEMENTED` | `backend/app/services/eligibility_classification/`, `backend/app/services/ml_prediction_service.py`, `backend/app/services/prototype_system_service.py` | Operates on the 27 approved tabular predictors under Stratified 5-Fold Cross-Validation. |
| **SHAP Explainability** | Pipeline 3 | Post-hoc Explainability | `IMPLEMENTED` | `backend/app/services/ml_prediction_service.py`, `backend/app/services/prototype_system_service.py` | Provides feature-level attribution for MSW review. |
| **Centralized Patient Data Consolidation & Verification** | Cross-Pipeline | Structured Consolidation Layer | `IMPLEMENTED` | `backend/app/services/prototype_system_service.py`, `frontend/src/app/(caseworker)/prototype-demo/page.tsx` | Consolidates independent pipeline outputs for MSW verification without Multimodal Late Fusion. |

---

## 3. Explicitly Excluded Components (`NOT_IMPLEMENTED`)

- **Multimodal Late Fusion / Cross-Pipeline Meta-Classifier:** `NOT_IMPLEMENTED` (explicitly excluded; pipelines remain independent).
- **Jointly Trained CNN–Transformer Network:** `NOT_IMPLEMENTED` (CNN and Transformer operate independently on their respective modalities).
- **XGBoost / LightGBM / Additional Eligibility Classifiers:** `NOT_IMPLEMENTED` (excluded from the approved Pipeline 3 model set).
- **Siamese Signature Comparison Network:** `NOT_IMPLEMENTED` (removed from Pipeline 1).
- **Automated Eligibility Decision / Auto-Rejection:** `NOT_IMPLEMENTED` (licensed MSW retains sole decision authority).
