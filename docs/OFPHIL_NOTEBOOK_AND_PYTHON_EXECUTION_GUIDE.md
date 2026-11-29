# OFPHIL — Notebook and Python Execution Guide

**Date:** 2026-11-29  
*(All paths below are verified on disk in `ofphil-classification-v2`.)*

---

## 1. Files You Run Manually (Training, Validation & Testing)

### Model Training Scripts (Run Manually on GPU/CPU)
- **ResNet-50 5-Class Document Classifier:**
  `backend/scripts/train_resnet50_classifier.py` → outputs `models/phase_04/resnet50/best_model.pt`
- **Mask R-CNN (ResNet-50-FPN) Signature & Stamp Localizer:**
  `backend/scripts/train_maskrcnn_sig_stamp.py` → outputs `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`
- **Tabular ML Phase 05 Scripts & Validation:**
  `backend/scripts/validate_phase05_notebooks.py`, `backend/scripts/validate_all_notebooks.py`

### Research Notebooks (Run Manually in Jupyter / VS Code)
- **Active Research & Experimentation:** `experiments/notebooks/` (85 total `.ipynb` files in repo; obsolete YOLO/SBERT/RF/Phase 04 experiments are archived under `experiments/archive/`).

### Automated Test & Verification Commands (Run Manually)
```powershell
# Backend Pipeline 1, API, and Pipeline 3 Regression Suite
$env:PYTHONPATH="backend"; .\venv312\Scripts\python.exe -m pytest backend/tests/test_pipeline1_phase2_validation.py backend/tests/test_documents_authenticity.py backend/tests/test_ml_integration.py -v

# Frontend TypeScript Check
Set-Location frontend; npx tsc --noEmit
```

---

## 2. Files Automatically Used by the Backend (Do Not Run Directly)

- **FastAPI Entrypoint:** `backend/app/main.py`
- **Pipeline 1 Services:**
  - `backend/app/services/document_authenticity_service.py`
  - `backend/app/services/document_screening/classification/resnet_classifier.py`
  - `backend/app/services/document_screening/forgery_detection/forensic_analyzer.py`
  - `backend/app/services/document_screening/forgery_detection/edgedoc_service.py`
  - `backend/app/services/document_screening/signature_screening/signature_verification_service.py`
  - `backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py`
  - `backend/app/services/document_screening/validation/evidence_aggregation.py`
- **Pipeline 2 Services:**
  - `backend/app/services/interview_assistant/llm/qwen_client.py`
  - `backend/app/services/interview_scoring_service.py`
- **Pipeline 3 Services:**
  - `backend/app/services/ml_prediction_service.py`

---

## 3. Startup Commands

```powershell
# Terminal 1 (Backend — from project root)
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload

# Terminal 2 (Frontend)
Set-Location frontend; npm run dev

# Terminal 3 (Ollama / Qwen3 — once Ollama is installed via `winget install Ollama.Ollama`)
ollama serve
ollama pull qwen3:4b-instruct-2507
```
