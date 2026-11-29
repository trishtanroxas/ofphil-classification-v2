# Pipeline 1 Updated 6-Stage Architecture — Implementation & Training Report

**Date:** 2026-11-29  
**Project:** `ofphil-classification-v2`  
**Environment:** `venv312` (Python 3.12.10, PyTorch 2.5.1+cu121, NVIDIA RTX 3050 Laptop GPU 4 GB VRAM)

---

## 1. Final Six-Stage Pipeline 1 Architecture & Verified Status

| Stage | Component | Model / Method | Verified Status | Evidence / Blocker |
|---|---|---|---|---|
| **Stage 1** | Document Classification | **ResNet-50** (5 classes) | `TRAINED_AND_EVALUATED` / `INFERENCE_VERIFIED` | `models/phase_04/resnet50/best_model.pt` verified on CUDA (`ind_p_001.jpeg` → `certificate_of_indigency`, `0.9688`); historical split (324 imgs) — re-split pending canonical grouped manifest |
| **Stage 2A** | OCR Detection | **PaddleOCR `PP-OCRv6_medium_det`** (DBNet) | `IMPLEMENTED` / `CONFIGURED` | Pretrained inference-only; no standalone detection fine-tune script in repo |
| **Stage 2B** | OCR Recognition | **PaddleOCR `PP-OCRv6_medium_rec`** (SVTR) | `CONFIGURED` / `BLOCKED` (fine-tuning) | `config.yaml` + `rec_gt_{train,val,test}.txt` verified; 78 pending OCR rows; no standalone PaddleOCR training script in repo |
| **Stage 3** | Signature & Stamp Localization | **Mask R-CNN + ResNet-50-FPN** | `TRAINED_AND_EVALUATED` / `INFERENCE_VERIFIED` | `maskrcnn_sig_stamp_best.pt` verified on CUDA (detected 3 `SIGNATURE` + 1 `STAMP_OR_SEAL` on `ind_p_001.jpeg`); weak rectangular box masks |
| **Stage 4A** | ID Forgery Detection | **EdgeNeXt-XXS** | `CONFIGURED` / `BLOCKED` (training) | `image_quality_authenticity_annotations.csv` has 349 rows (**22 verified `AUTHENTIC`, 0 verified `COUNTERFEIT`**, 0 pixel masks); UNVERIFIED excluded; no authorized training loop |
| **Stage 4B** | Document Forgery Detection | **TruFor** (integrated **NoisePrint++**) | `CONFIGURED` (integrated `NoisePrint++`: `INFERENCE_VERIFIED`) / `BLOCKED` (full decoder & fine-tuning) | Official `trufor.pth.tar` (268.46 MB, 952 keys) verified; CUDA `NoisePrint++` residual (`512x384`) & heatmap generated; full SegFormer/CMX decoder requires vendoring GRIP-UNINA source; 0 pixel masks for fine-tuning |
| **Stage 5** | Supporting Forensic Evidence | **ORB Copy-Move**, **Metadata Analysis**, **ELA** (optional diagnostic) | `IMPLEMENTED` / `INFERENCE_VERIFIED` | Deterministic OpenCV/PIL screening verified on `ind_p_001.jpeg` |
| **Stage 6** | Weighted Evidence Aggregation & Human Verification | **Dynamic Weight Re-normalization** + Document Gates + Human Review | `IMPLEMENTED` / `INFERENCE_VERIFIED` | `weighted_aggregator.py` verified via CLI demo & pytest (`R = 9.53` → `AUTHENTIC`, `edgenext_xxs` excluded as `NOT_APPLICABLE`, active weights sum to `1.0`) |

---

## 2. Files Created & Modified

- **Created:**
  - `experiments/scripts/pipeline_1_document_processing/evidence_aggregation/weighted_aggregator.py` — Stage 6 weighted aggregator (`R = sum(w_i * s_i) / sum(w_i for i in A)`), document-specific validation gates, provisional decision rules, and separate human verification record.
  - `backend/tests/test_pipeline1_stage6_and_integration.py` — Unit tests for Stage 6 weight re-normalization, all 4 automated statuses, document gates, and Data Integration conflict validation.
  - `experiments/reports/pipeline_1_updated_implementation_and_training_report.md` — This report.
- **Modified:**
  - `experiments/configs/pipeline_1/pipeline_1_config.yaml` — Updated Stage 5 (ORB, Metadata, ELA) and Stage 6 weights, provisional thresholds, and human verification outcomes.
  - `experiments/scripts/data_integration/consolidate_patient_record.py` — Added `validate_consolidated_record()` for incomplete & conflicting field checks while preserving exact 27-predictor mapping.

---

## 3. Test Results

- **Stage 6 CLI Demo (`weighted_aggregator.py --demo`):** **PASSED** (`normalized_risk_score_R: 9.53`, `automated_result: "AUTHENTIC"`, `human_verification.decision: "PENDING_HUMAN_REVIEW"`).
- **Pytest Suite (`test_pipeline1_stage6_and_integration.py` + `test_annotator_port.py`):** **14 passed, 0 failed**.

---

## 4. Exact Verified Execution Commands

```powershell
# 1. Pre-run validation
.\venv312\Scripts\python.exe experiments\validation\pre_run\validate_experiment.py --pipeline all

# 2. Stage 1 — ResNet-50 Inference
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\classification\infer_resnet50.py --image "data/raw/supporting document/supporting_docu/authentic/certificate_of_indigency/ind_p_001.jpeg"

# 3. Stage 2 — PaddleOCR Check
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\ocr\run_paddleocr.py --check-only

# 4. Stage 3 — Mask R-CNN Inference
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\localization\infer_maskrcnn.py --image "data/raw/supporting document/supporting_docu/authentic/certificate_of_indigency/ind_p_001.jpeg"

# 5. Stage 4A & 4B — EdgeNeXt-XXS Readiness & TruFor (NoisePrint++) Inference
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\forgery_detection\check_edgenext_readiness.py
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\forgery_detection\trufor\run_trufor.py --image "data/raw/supporting document/supporting_docu/authentic/certificate_of_indigency/ind_p_001.jpeg" --save-heatmap

# 6. Stage 5 — Supporting Forensics
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\digital_forensics\run_forensics.py --image "data/raw/supporting document/supporting_docu/authentic/certificate_of_indigency/ind_p_001.jpeg"

# 7. Stage 6 — Weighted Evidence Aggregation
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\evidence_aggregation\weighted_aggregator.py --demo

# 8. Centralized Data Integration (P1 + P2 -> P3 27 Predictors)
.\venv312\Scripts\python.exe experiments\scripts\data_integration\consolidate_patient_record.py --demo

# 9. Pipeline 2 (Qwen3-4B) & Pipeline 3 (CatBoost + EBM Equal Soft Voting)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\interview_inference\run_qwen_interview.py --check-only
.\venv312\Scripts\python.exe experiments\scripts\pipeline_3_ml_eligibility\ensemble\run_eligibility_inference.py --row-index 0
.\venv312\Scripts\python.exe experiments\scripts\pipeline_3_ml_eligibility\ensemble\evaluate_brier_and_calibration.py

# 10. Complete Test Suite
$env:PYTHONPATH="backend"; .\venv312\Scripts\pytest.exe backend\tests\test_pipeline1_stage6_and_integration.py backend\tests\test_annotator_port.py -v
```
