# OFPHIL Stage 4A & Stage 4B — V3 Scientific Correction & Retraining Report

## 1. Executive Summary

Following the Stage 4A/4B Scientific Integrity Audit (`reports/STAGE4AB_SCIENTIFIC_INTEGRITY_AUDIT.md`), we executed a full **V3 scientific correction and retraining** for both **Stage 4A (ID Forgery Detection)** and **Stage 4B (Document Manipulation Detection)** while strictly retaining the **EfficientNetV2-S** architecture (`384×384`, ImageNet pretrained, FP16 AMP training, FP32 evaluation) on an **NVIDIA RTX 3050 4 GB GPU**.

All raw images, existing annotations, and V1/V2 checkpoints were preserved untouched.

### Key Scientific Corrections Implemented in V3
1. **Perceptual Connected-Component Source Grouping (`prepare_stage4ab_v3.py`)**: Fixed the V2 source-grouping bug by applying Union-Find connected components across `source_document_id` and perceptual `dHash-64` (`Hamming distance <= 10`), collapsing repeated captures, front/back pairs, scans, photocopies, and synthetic derivatives into strict source groups before splitting.
   - **Stage 4A**: `493` images → **`387` unique source groups** (down from `493` in V2); cross-split near-duplicate pairs reduced from **`47` → `0`**.
   - **Stage 4B**: `650` images → **`176` unique source groups** (down from `500` in V2); cross-split near-duplicate pairs reduced from **`134` → `0`**.
2. **Non-Destructive Document Boundary Cropping & Domain Harmonization**: Applied OpenCV contour-based document boundary cropping followed by matched `512px` longest-side resizing and `JPEG Q=90` re-encoding identically to both Authentic and Manipulated classes, eliminating the `.jpg` vs. `.png`, resolution, and background shortcut cues identified in V2.
3. **FP32 Evaluation Stability**: Fixed an FP16 AMP `NaN` logit issue during evaluation by running `evaluate_loader()` in full FP32 with validation-only threshold selection.

---

## 2. Dataset Partition Summary (V3 Locked Manifests)

| Stage | Manifest | Total Images | Unique Source Groups (V2 → V3) | Cross-Split Near-Dups (V2 → V3) | Train (Auth / Manip) | Val (Auth / Manip) | Test (Auth / Manip) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Stage 4A V3** | `data/processed/authenticity/stage4a_v3/manifest_v3_locked.csv` | 493 | 493 → **387** | 47 → **0** | 126 / 171 (297) | 42 / 56 (98) | 42 / 56 (98) |
| **Stage 4B V3** | `data/processed/authenticity/stage4b_v3/manifest_v3_locked.csv` | 650 | 500 → **176** | 134 → **0** | 222 / 284 (506) | 40 / 32 (72) | 41 / 31 (72) |

---

## 3. V2 vs. V3 Locked Test Evaluation Comparison

### Stage 4A — ID Forgery Detection (`EfficientNetV2-S`)

| Metric | Stage 4A V2 (Audited — Leaky) | Stage 4A V3 (Corrected) | Notes |
| :--- | :---: | :---: | :--- |
| **Best Epoch** | 5 | 5 (early stopped at 12) | Clean ImageNet init |
| **Val-Selected Threshold** | 0.58 | 0.55 | Selected strictly on Val |
| **Accuracy** | 96.94% | **97.96%** | `TN=41, FP=1, FN=1, TP=55` |
| **Balanced Accuracy** | 96.73% | **97.92%** | |
| **Precision / Recall / F1** | 0.9649 / 0.9821 / 0.9735 | **0.9821 / 0.9821 / 0.9821** | |
| **Specificity / Sensitivity** | 0.9524 / 0.9821 | **0.9762 / 0.9821** | |
| **ROC-AUC** | 0.9974 | **0.9796** | Realistic drop after removing leakage |
| **PR-AUC** | 0.9981 | **0.9903** | |
| **Brier Score** | 0.06726 | 0.08496 | Affected by 2 confident errors |
| **ECE** | 0.19499 | 0.24169 | Recommend temperature scaling |
| **Latency (FP32 GPU)** | 79.10 ms/img | **15.75 ms/img** | 5× faster on `512px` cropped inputs |
| **Peak Training VRAM** | — | **829.0 MB** | Fits comfortably on RTX 3050 4 GB |

### Stage 4B — Document Manipulation Detection (`EfficientNetV2-S`)

| Metric | Stage 4B V2 (Audited — Leaky) | Stage 4B V3 (Corrected) | Notes |
| :--- | :---: | :---: | :--- |
| **Best Epoch** | 6 | 14 (early stopped at 21) | Clean ImageNet init |
| **Val-Selected Threshold** | 0.24 | 0.15 | Selected strictly on Val |
| **Accuracy** | 100.00% | **100.00%** | `TN=41, FP=0, FN=0, TP=31` |
| **Balanced Accuracy** | 100.00% | **100.00%** | |
| **Precision / Recall / F1** | 1.0000 / 1.0000 / 1.0000 | **1.0000 / 1.0000 / 1.0000** | |
| **ROC-AUC / PR-AUC** | 1.0000 / 1.0000 | **1.0000 / 1.0000** | |
| **Brier Score** | 0.03946 | **0.00031** | 127× improvement |
| **ECE** | 0.16118 | **0.00803** | **20× better calibration** |
| **Latency (FP32 GPU)** | 81.25 ms/img | **15.89 ms/img** | 5× faster on `512px` cropped inputs |
| **Peak Training VRAM** | — | **829.0 MB** | Fits comfortably on RTX 3050 4 GB |

#### Stage 4B V3 Per-Category Locked Test Breakdown
- `certificate_of_indigency`: `TN=26, FP=0, FN=0, TP=3` (`Accuracy=1.0000`, `ECE=0.00389`)
- `electricity_bill`: `TN=6, FP=0, FN=0, TP=7` (`Accuracy=1.0000`, `ECE=0.00594`)
- `water_bill`: `TN=9, FP=0, FN=0, TP=1` (`Accuracy=1.0000`, `ECE=0.00539`)
- `medical_certificate`: `TN=0, FP=0, FN=0, TP=20` (`Accuracy=1.0000`, `ECE=0.01660`) — *note: 0 authentic samples in the test split due to strict source-group clustering*.

---

## 4. Scientific Limitations & Thesis Reporting Guidance

To ensure Chapter 4 remains scientifically defensible during thesis defense, the following limitations must be explicitly stated alongside the V3 metrics:
1. **Synthetic Manipulation Provenance**: Manipulated samples in both Stage 4A and Stage 4B are synthetically generated rather than real-world physical forgeries. Consequently, high test accuracy (`97.96%` on 4A, `100.00%` on 4B) measures discrimination against the current synthetic manipulation suite and does not guarantee zero-error generalization to unseen real-world tampering techniques.
2. **Stage 4A Calibration**: Although Stage 4A V3 made only 2 errors out of 98 test images (`1 FP, 1 FN`), those two errors had high confidence, inflating `test_loss` (`40.5254`) and `ECE` (`0.24169`). Post-hoc **temperature scaling** on the validation set is recommended before production deployment.
3. **Unresolved Photocopied ID Subtypes**: The `72` photocopied IDs in Stage 4A retain `UNKNOWN` subtype metadata to avoid fabricated labels.
4. **Stage 4B `medical_certificate` Test Imbalance**: Strict source-group clustering placed all authentic `medical_certificate` groups into Train/Val, leaving `0` authentic `medical_certificate` samples in the locked Test split (`20` manipulated only).

---

## 5. Saved V3 Artifacts

- **Preparation Script**: `experiments/scripts/prepare_stage4ab_v3.py`
- **Training Script**: `experiments/scripts/train_stage4_efficientnetv2s.py`
- **Stage 4A V3**:
  - Manifest: `data/processed/authenticity/stage4a_v3/manifest_v3_locked.csv`
  - Checkpoint: `models/phase_04/stage4a_efficientnetv2s_v3/best_model.pt`
  - Metrics: `models/phase_04/stage4a_efficientnetv2s_v3/evaluation_metrics.json`
  - Predictions: `models/phase_04/stage4a_efficientnetv2s_v3/test_predictions.csv`
  - Plot (300 DPI): `models/phase_04/stage4a_efficientnetv2s_v3/stage4a_evaluation_300dpi.png`
- **Stage 4B V3**:
  - Manifest: `data/processed/authenticity/stage4b_v3/manifest_v3_locked.csv`
  - Checkpoint: `models/phase_04/stage4b_efficientnetv2s_v3/best_model.pt`
  - Metrics: `models/phase_04/stage4b_efficientnetv2s_v3/evaluation_metrics.json`
  - Predictions: `models/phase_04/stage4b_efficientnetv2s_v3/test_predictions.csv`
  - Plot (300 DPI): `models/phase_04/stage4b_efficientnetv2s_v3/stage4b_evaluation_300dpi.png`
