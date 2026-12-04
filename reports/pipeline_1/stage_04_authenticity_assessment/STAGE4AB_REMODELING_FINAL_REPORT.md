# OFPHIL — Stage 4A & Stage 4B EfficientNetV2-S Remodeling Final Report

- **Date**: 2026-12-04
- **Architecture**: `EfficientNetV2-S` (ImageNet-1K pretrained, `384 × 384`, FP16 AMP, `AdamW`, progressive unfreezing)
- **Hardware**: NVIDIA RTX 3050 4 GB VRAM (peak memory: **829.0 MB**)
- **Data Integrity**: 128 newly collected physical IDs registered; 33 exact SHA-256 duplicates excluded; 0 cross-split source-group overlap; all locked checkpoints preserved in versioned directories.

## 1. Locked Dataset Partitions (Group-Aware Stratified)

| Stage | Total (Deduped) | Unique Groups | Train (Auth / Manip) | Val (Auth / Manip) | Test (Auth / Manip) | Manifest SHA-256 |
|---|---:|---:|---:|---:|---:|---|
| **Stage 4A (ID Forgery)** | 493 | 493 | 296 (126 / 170) | 99 (42 / 57) | 98 (42 / 56) | `f038a0b38ca17d68...` |
| **Stage 4B (Doc Manipulation)** | 650 | 500 | 390 (182 / 208) | 130 (61 / 69) | 130 (60 / 70) | `b1aaedeb1035832e...` |

## 2. Locked Test Set Evaluation Results (Validation-Tuned Thresholds)

| Metric | Stage 4A (ID Forgery v2) | Stage 4B (Doc Manipulation v2) |
|---|---:|---:|
| **Validation-Tuned Threshold** | 0.58 | 0.24 |
| **Best Epoch (Val PR-AUC)** | 5 (1.0000) | 6 (1.0000) |
| **Accuracy** | **96.94%** | **100.00%** |
| **Precision** | **96.49%** | **100.00%** |
| **Recall (Sensitivity)** | **98.21%** | **100.00%** |
| **Specificity** | **95.24%** | **100.00%** |
| **F1-Score** | **97.35%** | **100.00%** |
| **Macro F1-Score** | **96.87%** | **100.00%** |
| **Weighted F1-Score** | **96.93%** | **100.00%** |
| **Balanced Accuracy** | **96.73%** | **100.00%** |
| **ROC-AUC** | **0.9974** | **1.0000** |
| **PR-AUC** | **0.9981** | **1.0000** |
| **Brier Score** | 0.06726 | 0.03946 |
| **Expected Calibration Error (ECE)** | 0.19499 | 0.16118 |
| **Confusion Matrix (TN / FP / FN / TP)** | `40 / 2 / 1 / 55` | `60 / 0 / 0 / 70` |
| **Inference Latency (ms / image)** | 79.10 ms | 81.25 ms |
| **Peak GPU VRAM** | 829.0 MB | 829.0 MB |

## 3. Versioned Artifacts & 300-DPI Evaluation Figures

- **Stage 4A**: `models/phase_04/stage4a_efficientnetv2s_v2/` (`best_model.pt`, `training_metrics.csv`, `test_predictions.csv`, `evaluation_metrics.json`, `stage4a_evaluation_300dpi.png`)
- **Stage 4B**: `models/phase_04/stage4b_efficientnetv2s_v2/` (`best_model.pt`, `training_metrics.csv`, `test_predictions.csv`, `evaluation_metrics.json`, `stage4b_evaluation_300dpi.png`)
- **Locked Manifests**: `data/processed/authenticity/stage4a_v2/manifest_locked.csv`, `data/processed/authenticity/stage4b_v2/manifest_locked.csv`
