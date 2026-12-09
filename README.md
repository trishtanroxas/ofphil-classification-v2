# OFPHIL Classification V2

**Official Thesis Title:**  
*A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

**Version:** 2.0.0  
**Target:** `ofphil-classification-v2`  
**System Stack:** Decoupled Next.js Frontend + FastAPI Python 3.12 Backend

## Research & Architecture Overview

This project implements a multimodal clinical decision-support framework for Ophthalmological Foundation of the Philippines (OFPHIL) charity patient eligibility assessment. In this framework, **multimodal** refers to the processing of distinct information modalities across three **independently operated pipelines**, followed by structured consolidation through a centralized **Patient Data Consolidation and Verification** layer (with **no Multimodal Late Fusion** and **no cross-pipeline meta-classifier**):

1. **Pipeline 1 — Document Processing and Authenticity Screening (Image Modality):**
   - Document Upload and Preprocessing
   - Document Classification — **ResNet-50 (CNN Architecture)** (`government_id`, `certificate_of_indigency`, `electricity_bill`, `water_bill`, `medical_certificate`)
   - OCR Detection and Recognition — **PaddleOCR** (`PP-OCRv6_medium_det` DBNet + `PP-OCRv6_medium_rec` SVTR)
   - Signature and Stamp Localization — **Mask R-CNN (ResNet-50-FPN)**
   - ID Forgery Detection — **EdgeNeXt-XXS** (government-issued IDs)
   - Document Forgery Detection — **TruFor** (with integrated **NoisePrint++**; Certificates of Indigency, Electricity Bills, Water Bills, Medical Certificates)
   - Supporting Digital Image Forensics (ELA, Laplacian Noise Analysis, ORB Copy-Move Detection, Edge Gradient Analysis, Metadata Analysis, Anomaly Heatmap/Overlay)
   - Evidence Aggregation and Verification — Deterministic Rule-Based (`AUTHENTIC`, `COUNTERFEIT`, `INCONCLUSIVE`, `NEEDS_VERIFICATION`; human review final authority)
2. **Pipeline 2 — LLM-Assisted Patient Interview (Text/Conversational Modality):**
   - **Qwen3-4B-Instruct-2507 (Transformer Architecture)** via Ollama (`qwen3:4b-instruct-2507-q4_K_M`)
   - Structured patient interview, structured information extraction, response completeness assessment, information consistency assessment, cross-field consistency assessment, and clarification/follow-up
   - Interview Consistency Score (Provisional Weights: Information Consistency 35%, Response Completeness 25%, Cross-Field Consistency 25%, Clarification Resolution 15%)
3. **Pipeline 3 — Machine Learning Eligibility Classification (Structured Tabular Modality):**
   - Active Tabular ML Classifiers: **CatBoost**, **Explainable Boosting Machine (EBM)**, and **Equal Soft Voting Ensemble (CatBoost + EBM)** *(historical Logistic Regression baseline artifacts preserved for research traceability only)*
   - **SHAP** for model explainability
   - Exactly **27 approved tabular predictors** evaluated under **10-Fold StratifiedGroupKFold Cross-Validation**

See [docs/system_architecture.md](docs/system_architecture.md) and [docs/overall_pipeline.md](docs/overall_pipeline.md) for detailed architecture diagrams and component implementation statuses.

---

## Package Contents

```
OFPHIL_V2_STARTER_PACKAGE/
├── frontend/                   # Modern Next.js 15 UI with Tailwind CSS v4 & Lucide React
│   ├── src/                    # Pages, application shell, and API clients
│   ├── public/                 # Icons, branding assets, and static files
│   ├── package.json            # Node.js dependencies
│   ├── tsconfig.json           # TypeScript configuration
│   ├── next.config.js          # Next.js build configuration
│   ├── vercel.json             # Vercel deployment specification
│   └── .env.example            # Frontend environment variables template
│
├── backend_setup/              # Clean backend environment & database configuration
│   ├── requirements.txt        # Streamlined Python 3.12 dependencies (~400 MB vs 7.5 GB)
│   ├── python-version.txt      # Canonical Python runtime specification (3.12.10)
│   ├── DATABASE_SETUP.md       # Comprehensive database connectivity guide
│   └── .env.example            # Safe database connection string template
│
└── README.md                   # This instruction file
```

---

## Quick Setup Instructions

### 1. Extract to V2 Workspace
Extract the contents of this archive directly into the `ofphil-classification-v2` project root:
- Copy `frontend/` into `ofphil-classification-v2/frontend/`
- Copy `backend_setup/requirements.txt` and `backend_setup/.env.example` into `ofphil-classification-v2/backend/`

### 2. Configure Frontend
```bash
cd ofphil-classification-v2/frontend
npm install
cp .env.example .env.local
npm run dev
```
Frontend will be accessible at: `http://localhost:3000`

### 3. Start Backend (from project root)
```powershell
# Development (reload restricted strictly to backend/)
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload --reload-dir backend

# Stable / Demo mode (no auto-reload)
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Backend API will be accessible at: `http://127.0.0.1:8000/docs`


---

## Final Canonical Two-Pipeline Repository Structure

- **Pipeline 1 — Document Processing & Authenticity Assessment:**
  - Scripts: `experiments/scripts/pipeline_1_document_processing/stage_01_document_classification/` through `stage_05_information_validation/`
  - Models: `models/pipeline_1/` (ResNet-50 `final_v3`, PaddleOCR Printed/Handwritten, YOLO11n `final_v3`, EfficientNetV2-S 4A `v3` & 4B `v4`, experimental Stage 4C Element-Level RF)
  - Reports: `reports/pipeline_1/`
- **Pipeline 2 — Interview Semantic Analysis & Patient Eligibility Classification:**
  - Scripts: `experiments/scripts/pipeline_2_interview_and_eligibility/stage_01_interview_semantic_analysis/` through `stage_05_model_explainability/`
  - Models: `models/pipeline_2/` (Selected SBERT `v2_generalized` & Interview RF, 23-predictor CatBoost, EBM, Soft-Voting Ensemble)
  - Reports: `reports/pipeline_2/`
- **Authoritative Model Registry & Cleanup Audit:**
  - `reports/audits/repository_cleanup/CURRENT_MODEL_REGISTRY.csv`
  - `reports/audits/repository_cleanup/REPOSITORY_CLEANUP_REPORT.md`
- **Historical Archives (Preserved, Zero Deletion):**
  - `experiments/archive/`, `models/archive/`, `reports/archive/`
