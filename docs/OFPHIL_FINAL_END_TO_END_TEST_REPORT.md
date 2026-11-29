# OFPHIL — Final End-to-End Test Report

**Date:** 2026-11-29  
**Execution Method:** Live FastAPI `TestClient` + Pytest Suite (`venv312`, CUDA RTX 3050)

---

## 1. Live End-to-End 3-Pipeline Integration Results

| Step | Endpoint / Service | Actual Result | Status |
| :--- | :--- | :--- | :---: |
| **1. Document Upload (Real Sample)** | `POST /api/v1/documents/upload` (`ind_p_001.jpeg`) | HTTP `201`, SHA-256 computed, stored in originals | `PASSED` |
| **2. Pipeline 1 Processing** | `POST /api/v1/documents/{id}/process` | HTTP `200`, ResNet-50 weights loaded on CUDA | `PASSED` |
| **3. Pipeline 1 Verification & Progress** | `GET /verification`, `GET /progress` | HTTP `200`, `NO_SUSPICIOUS_INDICATORS`, progress persisted | `PASSED` |
| **4. Pipeline 2 Qwen3 Availability** | `QwenInterviewClient.check_availability()` | `OLLAMA_UNREACHABLE` (Ollama CLI not installed on host) | `UNCONFIGURED` |
| **5. Pipeline 3 ML Ensemble + SHAP** | `POST /api/v1/ml/predict` (`ensemble`, 27 predictors) | HTTP `200`, `class_1_indigent = 0.9371`, 6 explanations | `PASSED` |
| **6. MSW Review Persistence & Cleanup** | `POST /review` + `DELETE /{id}` | HTTP `200`, `review_decision = ACCEPTED` | `PASSED` |

## 2. Automated Pytest & TypeScript Regression Summary
- `pytest backend/tests/test_pipeline1_phase2_validation.py backend/tests/test_documents_authenticity.py backend/tests/test_ml_integration.py` → **`10 passed, 0 failed`**.
- `Set-Location frontend; npx tsc --noEmit` → **`0 errors`**.
- **Interactive Browser QA:** Not yet executed in a live browser session (screenshots omitted rather than fabricated).
