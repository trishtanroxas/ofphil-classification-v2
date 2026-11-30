# Stage 4A — Controlled Experiment Comparison (EfficientNetV2-S ID Forgery)

**Date:** 2026-11-30  
**Scope:** `AUTHENTIC` vs. `SYNTHETIC_MANIPULATED` (`260 train / 56 val / 56 untouched test`, `seed = 42`, Frozen BatchNorm + Pure FP32).  
> **Provenance Note:** Synthetic manipulated IDs are NOT verified real-world counterfeit IDs.

| Metric | Baseline (Frozen-BN FP32, No Aug, Unweighted) | Controlled Exp (Domain Aug + Class-Weighted Loss) | Delta |
|---|---:|---:|---:|
| **Train Loss** | `8.3584` | **`0.5220`** | `-7.8364` (much smoother) |
| **Val Loss (FP32)** | `0.4014` | **`0.3632`** | `-0.0382` |
| **Val Accuracy** | `94.64%` | `89.29%` | `-5.35%` |
| **Val Macro-F1** | `0.8845` | `0.8409` | `-0.0436` |
| **AUTHENTIC Recall (`n=9`)** | `0.6667` (`6/9`) | **`1.0000` (`9/9`)** | **`+0.3333`** |
| **SYNTHETIC Precision** | `0.9400` | **`1.0000`** | `+0.0600` |
| **Confusion Matrix** | `[[6, 3], [0, 47]]` | `[[9, 0], [6, 41]]` | Eliminated minority FN |
| **Peak VRAM / Elapsed** | `1,210.63 MB` / `34.65s` | `1,210.63 MB` / `38.61s` | Identical VRAM |

- **Checkpoint:** `experiments/checkpoints/pipeline_1/diagnostic_improvements/stage4a_aug/epoch1_frozen_bn_fp32_aug.pth`
- **Recommendation:** Retain Frozen-BN + FP32 + domain augmentation + class weighting for full 20-epoch training review; keep photocopy-vs-color confound documented.
