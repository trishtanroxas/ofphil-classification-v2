# OFPHIL — Final Model Validation Report

**Date:** 2026-11-29  
**Hardware Tested:** NVIDIA GeForce RTX 3050 Laptop GPU (4.29 GB VRAM) · Python 3.12 · PyTorch CUDA  

---

## 1. ResNet-50 — 5-Class Document Classification (`IMPLEMENTED_AND_TESTED`)
- **Dataset:** 324 real institutional documents (`certificate_of_indigency: 157`, `government_id: 74`, `electricity_bill: 38`, `water_bill: 28`, `medical_certificate: 27`).
- **Split (seed=42, stratified):** Train = 223 | Val = 47 | Held-Out Test = 54.
- **Training:** 8 epochs, AdamW (`lr=2e-4`), class-weighted CrossEntropyLoss, AMP mixed precision, batch size 16.
- **Best Validation (Epoch 4):** Accuracy = `91.49%`, Macro-F1 = `0.8580`.
- **Held-Out Test Results (n=54):** **Accuracy = `88.89%`**, **Macro-F1 = `0.8213`**.
- **Checkpoint:** `models/phase_04/resnet50/best_model.pt` (verified loading & live CUDA inference in `ResNet50DocumentClassifier`).

## 2. Mask R-CNN (ResNet-50-FPN) — Signature & Stamp Localization (`PARTIALLY_IMPLEMENTED`)
- **Dataset:** 224 institutional documents from `text_detection_annotations.csv` (392 `SIGNATURE`, 59 `STAMP_OR_SEAL`).
- **Supervision Disclosure:** Weak rectangular masks derived from ground-truth bounding boxes (pixel-level polygon masks are not yet annotated).
- **Document-Level Split (seed=42):** Train (annotated) = 112 | Val = 33 | Held-Out Test = 35.
- **Held-Out Test Comparison (n=35):**

| Class | Heuristic Baseline F1 (mIoU) | Mask R-CNN Precision | Mask R-CNN Recall | Mask R-CNN F1 | Mask R-CNN mIoU |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **SIGNATURE** | 0.0652 (0.5056) | 0.3684 | 0.6604 | **0.4730** | **0.6400** |
| **STAMP_OR_SEAL** | 0.0149 (0.7302) | **1.0000** (0 FPs) | 0.1111 | **0.2000** | **0.8017** |

- **Checkpoint:** `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`.

## 3. Pipeline 3 — ML Eligibility Classification (`IMPLEMENTED_AND_TESTED`)
- **Predictors:** Exact 27 approved features (7 numeric, 20 categorical), zero leakage.
- **Live Inference Regression (`test_pipeline3_ml_regression` + `test_ml_integration.py`):**
  - Logistic Regression: `0.9607` (6 explanations)
  - CatBoost: `0.8992` (6 `ShapValues` explanations)
  - EBM: `0.9513` (6 local explanations)
  - Soft Voting Ensemble: `0.9371` (`mean(0.9607, 0.8992, 0.9513)`)

## 4. Digital Forensics & Stage 6 Rules (`IMPLEMENTED_AND_TESTED`)
- All 6 spatial PNG artifacts (`ela`, `laplacian`, `edge_gradient`, `orb_copy_move`, `anomaly_heatmap`, `anomaly_overlay`) verified valid PNGs with identical dimensions; EXIF metadata strictly excluded from spatial heatmaps.
- All 10 Stage 6 rule cases (A–J) passed (`10/10` pytest pass).
