# OFPHIL Classification V2 — Repository Structure Guide

This document describes the finalized directory layout of `ofphil-classification-v2`, classifying each top-level folder as **Active**, **Historical / Archived**, **Generated**, or **Protected**.

---

## Top-Level Directory Classification

| Directory | Classification | Purpose & Notes |
|---|---|---|
| `backend/` | **Active** | FastAPI Python 3.12 backend (`app/main.py`, Pipeline 1 & 2 services, API endpoints, security middleware). |
| `frontend/` | **Active** | Next.js 15 + TypeScript + Tailwind CSS web portal. |
| `configs/` | **Active** | Training and inference configuration files (e.g., `configs/paddleocr/`). |
| `data/` | **Protected / Active** | Raw, interim, and processed datasets, manifests, and verified element segmentation masks. |
| `models/` | **Active + Archived** | Organized by finalized two-pipeline architecture (`pipeline_1/`, `pipeline_2/`, `pretrained/`, `registry/`, `archive/`). |
| `scripts/` | **Active** | Standalone project scripts grouped by purpose: `training/`, `evaluation/`, `data_preparation/`, `diagnostics/`, `exports/`, `maintenance/`. |
| `reports/` | **Active + Thesis** | Research results, Chapter 4 deliverables, verification reports, and security audits (`pipeline_1/`, `pipeline_2/`, `chapter_4/`, `system_verification/`, `security/`, `implementation/`, `research_limitations/`, `audits/`, `defense/`, `archive/`). |
| `docs/` | **Active** | Architecture docs, policies, setup guides, and this repository structure guide. |
| `security/` | **Protected** | Security audit logs and compliance artifacts. Never reset or commit live audit logs. |
| `storage/` | **Protected** | Persistent SQLite database (`inquiries.db`), patient registries, credentials, assessment stores, and uploaded patient documents (`uploads/`). Never move or reset. |
| `tests/` | **Active** | Pytest regression and integration test suite for Pipeline 1, Pipeline 2, OCR, and security. |
| `tools/` | **Active** | Utility scripts and local `PaddleOCR/` repository used by OCR training/inference workflows. |
| `requirements/` | **Active** | Python dependency specifications (`base.txt`, `backend.txt`, `ml-ocr-gpu.txt`, `notebooks.txt`). |
| `experiments/` | **Active (Retained)** | Retained in place because runtime services (`paddleocr_bridge.py`, `sbert_rf_classifier_service.py`, `checkpoints.py`) and regression tests reference `experiments/scripts/` and `experiments/checkpoints/`. Also contains `experiments/notebooks/` (41 research notebooks). |
| `src/` | **Active (Retained)** | Shared Python source modules (`document_processing/`, `tabular_evaluation.py`). |
| `archive/` | **Historical / Archived** | Preserved non-runtime historical artifacts: `colab_exports/` (Colab notebooks, dataset zips, YOLO11s 1280 runs), `runs/` (Ultralytics validation runs), `previews/` (sample crop previews), `scripts_backup/`. |
| `venv312/` | **Protected** | Primary Python 3.12 virtual environment for FastAPI backend and PyTorch/ML inference. Never relocate. |
| `venv_paddle/` | **Protected** | Isolated PaddleOCR virtual environment used by `backend/app/services/paddleocr_bridge.py`. Never relocate. |

---

## Active Model Architecture (`models/`)

### Pipeline 1 — Document Processing & Authenticity Screening
- **Stage 1 — Document Classification (ResNet-50):**
  - Active: `models/pipeline_1/stage_01_document_classification/resnet50/final_v6_jpeg95_10ep/best_model.pt`
  - Preserved Benchmarks: `final_v3/`, `final_v2/`
- **Stage 2 — OCR (PaddleOCR PP-OCRv5 Mobile):**
  - Active: `models/pipeline_1/stage_02_ocr/` and `models/pipeline_1/stage_02_text_recognition/` (plus `experiments/checkpoints/pipeline_1/paddleocr_printed/` & `paddleocr_handwritten_v1/` via `venv_paddle` bridge)
- **Stage 3 — Element Localization (YOLO11s):**
  - Active: `models/pipeline_1/stage_03_element_localization/yolo11s_v2_highres960/weights/best.pt`
  - Auxiliary Segmentation: `models/pipeline_1/stage_03_element_localization/yolo/yolov8s_seg_v1/weights/best.pt`
- **Stage 4 — Document Manipulation Classification (EfficientNetV2-S):**
  - Active Unified Stage 4: `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt`
  - Stage 4C Element-Level RF: `models/pipeline_1/stage_04_authenticity_assessment/element_level/random_forest/`

### Pipeline 2 — Interview Semantic Analysis & Eligibility Classification
- **Stage 1 — Interview Relevance (SBERT + Random Forest):**
  - Active: `models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v4_contrastive/`
  - Active: `models/pipeline_2/stage_01_interview_semantic_analysis/rf_v4_contrastive/interview_rf_v4_contrastive.joblib`
- **Stage 2 — Eligibility Classification (CatBoost + EBM + Soft-Voting Ensemble):**
  - Active: `models/pipeline_2/eligibility_classification/unified/` (`catboost_unified.cbm`, `ebm_unified.joblib`, `ensemble_config.json`, `preprocessor_unified.joblib`)
  - Preserved 23-predictor artifacts: `models/pipeline_2/eligibility_classification/final_23_predictors/`

### Pretrained & Archived Weights
- `models/pretrained/`: Base pretrained weights (`yolo11n.pt`, `yolo11s.pt`, `yolov8s-seg.pt`).
- `models/archive/`: Confirmed inactive historical checkpoints and diagnostic runs (zero deletion).

---

## Protected Root Files

- `.env` — Local environment secrets and configuration (never committed).
- `.gitignore` — Git exclusion rules protecting secrets, patient data, databases, and large binaries.
- `README.md` — Project overview and architecture summary.
- `RUN.md` — Backend, frontend, JupyterLab, and Ollama startup commands.
- `.vscode/` — IDE workspace configuration.
