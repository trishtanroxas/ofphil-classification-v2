# OFPHIL — Deployment and Installation Guide

**Date:** 2026-11-29  
**Target Environment:** Windows / Linux · Python 3.12 · Node.js 18+ · NVIDIA GPU (4 GB+ VRAM recommended)

---

## 1. Environment Variables
Configure in `.env` (backend) and `frontend/.env.local` (frontend):
- `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1`
- `OLLAMA_BASE_URL=http://localhost:11434`
- `QWEN_MODEL_TAG=qwen3:4b-instruct-2507`
- `RESNET50_WEIGHTS_PATH=models/phase_04/resnet50/best_model.pt`
- `EDGEDOC_WEIGHTS_PATH=models/phase_04/edgedoc/edgedoc_weights.pth` *(optional; requires official EdgeDoc weights)*

### Vercel deployment

Deploy FastAPI to a host reachable from Vercel over HTTPS. In the Vercel frontend
project, set `BACKEND_INTERNAL_URL` to the FastAPI origin (for example,
`https://backend.example.com`, without `/api/v1`) for Production and any Preview
environment that uses a backend. Redeploy the frontend after saving the variable.
The browser sends requests to the frontend's own `/api/v1` path, and Next.js
forwards them to FastAPI.

## 2. Required Services Startup Procedure

### Terminal 1 — Backend (FastAPI)
Run from the **project root** (`ofphil-classification-v2`):
```powershell
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### Terminal 2 — Frontend (Next.js)
```powershell
Set-Location frontend
npm run dev
```

### Terminal 3 — Local Ollama / Qwen3 (for Pipeline 2)
```powershell
ollama serve
ollama pull qwen3:4b-instruct-2507
```

## 3. Reproducible Model Training Commands
- **ResNet-50 (5-Class Document Classifier):**
  ```powershell
  .\venv312\Scripts\python.exe backend/scripts/train_resnet50_classifier.py
  ```
- **Mask R-CNN (ResNet-50-FPN Signature & Stamp Localizer):**
  ```powershell
  .\venv312\Scripts\python.exe backend/scripts/train_maskrcnn_sig_stamp.py
  ```

## 4. Hardware & VRAM Optimization Notes (RTX 3050 4 GB VRAM)
- Never train ResNet-50 and Mask R-CNN simultaneously on 4 GB VRAM.
- ResNet-50 uses AMP mixed precision (`batch_size=16`); Mask R-CNN uses `max_dim=800, batch_size=2` with `torch.cuda.empty_cache()` per epoch.
- Inference services lazy-load weights on demand and support graceful CPU fallback.

## 5. Verification & Regression Command
```powershell
$env:PYTHONPATH="backend"; .\venv312\Scripts\python.exe -m pytest backend/tests/test_pipeline1_phase2_validation.py backend/tests/test_documents_authenticity.py backend/tests/test_ml_integration.py -v
Set-Location frontend; npx tsc --noEmit
```
