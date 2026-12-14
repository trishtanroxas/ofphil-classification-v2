# Revised EfficientNetV2-S Training & Evaluation Report

**Scope:** Authentic-versus-Synthetic Document Classification (isolated experiment; production checkpoints unchanged).
- **Dataset:** `993` eligible images (`train=675`, `val=158`, `test=160`), `0` cross-split group/SHA-256 overlap.
- **Uniform 384×384 3-Feature Shortcut CV AUC (Dev Only):** `0.9095`
- **Training:** `EfficientNetV2-S` (`IMAGENET1K_V1`), `384×384`, `batch=8`, `AdamW(lr=1e-4, wd=1e-4)`, `dropout=0.4`, `best_epoch=12/15`, `2860.1s` on `cuda`.

## Test Set Performance (`n = 160`)
- **Accuracy:** `100.00%` | **Balanced Accuracy:** `100.00%`
- **Precision:** `100.00%` | **Recall:** `100.00%` | **F1-Score:** `100.00%` | **ROC-AUC:** `1.0000`
- **Confusion Matrix:** `TN=66, FP=0, FN=0, TP=94`
