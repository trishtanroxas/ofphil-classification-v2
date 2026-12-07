# Pipeline 1 — Validation Results Report

**Date:** 2026-11-30 *(Held-out test splits were strictly untouched.)*

## 1. ResNet-50 (8 Epochs, Best = Epoch 5)
- **Best Validation Accuracy:** `0.9919` (`99.19%`)
- **Best Validation Macro-F1:** `0.9724`
- **History:** `experiments/checkpoints/pipeline_1/test_training/resnet50/training_history.csv`

## 2. Mask R-CNN + ResNet-50-FPN (5-Epoch Short Experimental Detection Run, Best = Epoch 3)
- **Best Validation Macro-F1 (IoU >= 0.50):** `0.5209`
  - `SIGNATURE`: `F1=0.6667`, `P=0.7313`, `R=0.6125`, `mIoU=0.7751`
  - `STAMP_OR_SEAL`: `F1=0.375`, `P=0.3529`, `R=0.4`, `mIoU=0.7946`
- **Mask AP:** `N/A` (weak rectangular box-derived masks only)
- **History:** `experiments/checkpoints/pipeline_1/test_training/maskrcnn/training_history.csv`
