# ResNet-50 Overfitting Analysis

- **Observed Trend (8-Epoch Run):**
  - Epochs 1→5: Train loss `0.9494 → 0.0500`, Val loss `0.2835 → 0.0273`, Val Macro-F1 `0.8536 → 0.9724` (healthy convergence).
  - Epochs 5→8: Train loss continues falling `0.0500 → 0.0325`, while Val loss **rebounds +80%** (`0.0273 → 0.0491`) and Val Macro-F1 **declines -4.23 pts** (`0.9724 → 0.9301`).
- **Root Causes Confirmed in `train_resnet50_classifier.py`:**
  1. **Full 23,518,277-parameter fine-tuning** (`0` frozen layers) on only `569–570` training images.
  2. **Constant learning rate** (`AdamW(lr=2e-4, wd=1e-4)`) with **no LR scheduler** (no `CosineAnnealingLR` or `ReduceLROnPlateau`).
  3. **No early stopping** — runs all 8 epochs unconditionally.
  4. **No dropout** before the 5-class linear `fc` head.
- **Conclusion:** **Yes — mild late-epoch overfitting occurs after Epoch 5**, compounded by constant LR and high model capacity relative to dataset size. Epoch 5 checkpoint selection correctly captured the pre-overfitting optimum.
