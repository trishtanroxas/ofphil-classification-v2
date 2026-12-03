# Project Cleanup Report — `ofphil-classification-v2`

**Final Status:** `CLEANUP COMPLETE`  
**Date:** 2026-12-02

---

## 1. Storage Summary

*(Measured across the workspace excluding `venv312/`, `venv_paddle/`, `.git/`, `node_modules/`, and `.next/`.)*

| Metric | Value |
| :--- | :---: |
| **Storage Usage Before Cleanup** | `15,325.41 MB` |
| **Storage Usage After Cleanup** | `11,665.10 MB` |
| **Total Storage Recovered** | **`3,660.31 MB` (~3.57 GiB)** |
| **Obsolete Weight Files Permanently Deleted** | `53` files (`3,655.38 MB`) |
| **Cache Directories Permanently Deleted** | `68` directories (`__pycache__`, `.pytest_cache`; `4.96 MB`) |

---

## 2. Deleted Folders and Files (Confirmed Obsolete / Redundant)

### Pipeline 1 — Document Processing
- `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5/best_model.pth` (`90.02 MB`) — Superseded by ResNet-50 Candidate 7.
- `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5/last_model.pth` (`90.02 MB`) — Superseded by ResNet-50 Candidate 7.
- `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate7/last_model.pth` (`269.58 MB`) — Redundant optimizer/last checkpoint (`best_model.pth` preserved).
- `experiments/checkpoints/pipeline_1/stage3_maskrcnn/best_model.pth` (`168.10 MB`) — Obsolete Mask R-CNN superseded by YOLO11n.
- `experiments/checkpoints/pipeline_1/stage3_maskrcnn/last_model.pth` (`168.10 MB`) — Obsolete Mask R-CNN superseded by YOLO11n.
- `experiments/checkpoints/pipeline_1/stage3_maskrcnn_3class/best_model.pth` (`168.10 MB`) — Obsolete Mask R-CNN 3-class superseded by YOLO11n.
- `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` (`168.09 MB`) — Obsolete Mask R-CNN superseded by YOLO11n.
- `experiments/checkpoints/pipeline_1/stage4a_efficientnetv2s_id/best_model.pth` (`77.85 MB`) & `last_model.pth` (`77.85 MB`) — Superseded by Stage 4 V3 final `stage4a/best_model.pth`.
- `experiments/checkpoints/pipeline_1/stage4a_efficientnetv2s_id_minority_exp/best_model.pth` (`77.85 MB`) & `last_model.pth` (`77.85 MB`) — Superseded minority experiment.
- `experiments/checkpoints/pipeline_1/stage4b_efficientnetv2s_documents/best_model.pth` (`77.85 MB`) & `best_model_pre_run_20261130_231513.pth` (`77.85 MB`) — Superseded by Stage 4 V3 final `stage4b/best_model.pth`.
- `experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4a/latest_checkpoint.pth` (`218.18 MB`) & `stage4b/latest_checkpoint.pth` (`218.18 MB`) — Redundant training resume checkpoints (`best_model.pth` preserved).
- `experiments/reports/pipeline_1_document_processing/stage4_v2_optimization/checkpoints/stage4{a,b}_exp{B,C}_head.pt` (4 files) — Superseded Stage 4 V2 experiment heads.
- `experiments/stage3_yolo11n/runs/yolo11n_stage3_30ep/weights/epoch0.pt`–`epoch21.pt` + `last.pt` (23 files, `583.0 MB`) — Intermediate YOLO11n epoch checkpoints (`best.pt` preserved).
- `experiments/stage3_yolo11n/runs/smoke_test/weights/{best,epoch0,last}.pt` (3 files, `76.0 MB`) — YOLO11n smoke-test weights.
- `experiments/archive/phase_04_obsolete/yolov8n.pt` (`6.25 MB`) — Obsolete YOLOv8n superseded by YOLO11n.
- `experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_v2/last_model.pdparams` (`66.82 MB`) — Redundant `last_model` checkpoint (`best_model.pdparams` and `pretrained/` preserved).

### Pipeline 2 — Semantic Analysis
- `experiments/archive/pipeline_2_sbert_previous_versions/sbert_multilingual_minilm_v1/best_model/model.safetensors` (`448.83 MB`) — Superseded SBERT V1 weight (SBERT V3 locked).
- `experiments/archive/pipeline_2_sbert_previous_versions/sbert_multilingual_minilm_v2_optimized/best_model/model.safetensors` (`448.83 MB`) — Superseded SBERT V2 weight (SBERT V3 locked).

### Pipeline 3 — Eligibility Classification
- `experiments/archive/logistic_regression_baseline/logistic_regression_baseline.joblib` (`0.01 MB`) — Obsolete Logistic Regression weight.
- `experiments/archive/logistic_regression_baseline/logistic_regression_trackB.joblib` (`0.01 MB`) — Obsolete Logistic Regression Track B weight.
- `models/trained/gradient_boosting/catboost_model_trackB.joblib` (`0.10 MB`) — Superseded Track B CatBoost checkpoint.
- `models/trained/interpretable/ebm_model_trackB.joblib` (`0.07 MB`) — Superseded Track B EBM checkpoint.

### Caches
- `68` `__pycache__` and `.pytest_cache` directories across the workspace (`4.96 MB`).

---

## 3. Active Model Inventory (Strictly Preserved & Verified)

| Pipeline | Component | Active Path | Size | Status |
| :--- | :--- | :--- | :---: | :---: |
| **Pipeline 1** | ResNet-50 (Candidate 7) | `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate7/best_model.pth` | `90.02 MB` | Verified |
| **Pipeline 1** | YOLO11n (Stage 3) | `experiments/stage3_yolo11n/runs/yolo11n_stage3_30ep/weights/best.pt` | `25.35 MB` | Verified |
| **Pipeline 1** | EfficientNetV2-S Stage 4A V3 | `experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4a/best_model.pth` | `77.84 MB` | Verified |
| **Pipeline 1** | EfficientNetV2-S Stage 4B V3 | `experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4b/best_model.pth` | `77.84 MB` | Verified |
| **Pipeline 1** | PaddleOCR Pretrained | `experiments/checkpoints/pipeline_1/paddleocr_printed/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams` | `66.82 MB` | Verified |
| **Pipeline 1** | TrOCR Handwritten | `experiments/checkpoints/pipeline_1/stage2_trocr_handwritten/best_model/model.safetensors` | `1,273.87 MB` | Verified |
| **Pipeline 2** | SBERT V3 (Locked) | `experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model/model.safetensors` | `448.83 MB` | Verified |
| **Pipeline 3** | CatBoost (Unified) | `models/pipeline_3_unified/catboost_unified.cbm` | `0.41 MB` | Loaded & Verified |
| **Pipeline 3** | EBM (Unified) | `models/pipeline_3_unified/ebm_unified.joblib` | `0.11 MB` | Loaded & Verified |
| **Pipeline 3** | Preprocessor & Config | `models/pipeline_3_unified/{preprocessor_unified.joblib,ensemble_config.json}` | `0.01 MB` | Verified |

All datasets (`data/`), split manifests, leakage audit reports, Chapter 4 Jupyter notebooks (`SOP1`, `SOP3`, `SOP4`), HTML reports, 300-DPI figures, backend/frontend source code, tests, virtual environments (`venv312/`, `venv_paddle/`), and Git metadata were strictly preserved.

---

## 4. Files Classified as `REVIEW REQUIRED` (Retained Safely)

- `models/phase_04/resnet50/best_model.pt` (`90.02 MB`) — Retained pending confirmation of legacy `resnet_classifier.py` references.
- `backend/models/pretrained/multimodal/ebm_multimodal.joblib` (`7.62 MB`) & `catboost_multimodal.cbm` (`0.03 MB`) — Retained pending confirmation of legacy multimodal backend service references.
- `experiments/yolo11n.pt` (`5.35 MB`) — Base pretrained YOLO11n weights retained as reference base.
- `experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned/best_model.pdparams` & `finetuned_v2/best_model.pdparams` (`66.82 MB` each) — Preserved for historical OCR model comparison.

---

## 5. Post-Cleanup Verification Results

- **Active Model Existence & Load Check**: All 11 active locked model files verified present; Pipeline 3 CatBoost + EBM loaded cleanly.
- **No Locked Models Modified or Retrained**: Confirmed.
- **Ongoing PaddleOCR V3 & Handwritten OCR Resources**: Unaffected and preserved.
