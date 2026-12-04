# Stage 4A (`EfficientNetV2-S`) — Frozen BatchNorm + Pure FP32 Smoke Report

**Date:** 2026-11-30  
**Status:** **HOLD (Pending Review)** — Controlled 1-epoch smoke test passed with finite loss and 100% validation accuracy; full training NOT started.  
**Controlled Change:** Disabled FP16 AMP (`mixed_precision: false`, pure FP32) while keeping Frozen BatchNorm (`bn.eval()`), same split (`seed=42`), and all other hyperparameters unchanged.  
**Checkpoint Saved:** `experiments/checkpoints/pipeline_1/smoke_test/stage4a/smoke_epoch1_frozen_bn_fp32.pth` *(both `smoke_epoch1.pth` and `smoke_epoch1_frozen_bn.pth` preserved untouched)*.

---

## 1. Three-Way Controlled Comparison (FP32 Eval, `n_val = 56`)

| Metric | Run 1: Unfrozen BN + AMP | Run 2: Frozen BN + AMP | Run 3: Frozen BN + Pure FP32 |
|---|---:|---:|---:|
| `train_loss_finite` | N/A | `False` (`NaN`) | **`True`** (`0` non-finite steps) |
| `train_loss_mean` / `max` | N/A | `NaN` | `2.732104` / `163.506104` |
| `fp32_val_loss_mean` | `287.291836` | `6.919563` | **`0.003756`** |
| `fp32_val_loss_median` | `0.092938` | `0.001491` | **`0.000054`** |
| `fp32_val_loss_max` | `16,082.440430` | `87.769264` | **`0.188568`** |
| `logit_abs_max` | `16,410.5957` | `197.7085` | `208.0620` |
| `reload_max_abs_diff` | `0.0` | `0.0` | **`0.0`** |
| Accuracy / Macro-F1 | `98.21%` / `96.83%` | `85.71%` / `62.67%` | **`100.0%` / `100.0%`** |
| Confusion Matrix | `[[9, 0], [1, 46]]` | `[[2, 7], [1, 46]]` | **`[[9, 0], [0, 47]]`** |
| Peak GPU VRAM (RTX 3050) | — | — | **`1.182 GB`** |

---

## 2. All 9 `AUTHENTIC` (Class 0) Validation Samples

| idx | File | True | Pred | Logit 0 | Logit 1 | Prob 0 | Prob 1 | CE Loss |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 47 | `phil_p_002.jpg` | 0 | 0 | `0.3632` | `-7.4487` | `0.999595` | `0.000405` | `0.000405` |
| 48 | `id_p_001.jpeg` | 0 | 0 | `9.3516` | `-115.0254` | `1.000000` | `0.000000` | `0.000000` |
| 49 | `id_p_007.jpeg` | 0 | 0 | `15.2250` | `-82.2994` | `1.000000` | `0.000000` | `0.000000` |
| 50 | `id_p_027.jpg` | 0 | 0 | `25.0832` | `-79.6076` | `1.000000` | `0.000000` | `0.000000` |
| 51 | `id_p_034.jpg` | 0 | 0 | `22.0953` | `-62.8695` | `1.000000` | `0.000000` | `0.000000` |
| 52 | `id_p_039.jpg` | 0 | 0 | `71.9951` | `-114.3994` | `1.000000` | `0.000000` | `0.000000` |
| 53 | `id_p_052.jpg` | 0 | 0 | `55.1776` | `-90.8318` | `1.000000` | `0.000000` | `0.000000` |
| 54 | `id_p_057.jpg` | 0 | 0 | `45.0912` | `-208.0620` | `1.000000` | `0.000000` | `0.000000` |
| 55 | `id_p_070.jpg` | 0 | 0 | `20.4616` | `-59.3950` | `1.000000` | `0.000000` | `0.000000` |

---

## 3. Observations & Recommendation

- **FP16 AMP `NaN` is completely resolved** in pure FP32 (`peak_vram_gb = 1.182 GB`, comfortably within 4 GB VRAM).
- **Remaining caution:** Class-0 photocopy IDs still exhibit high logit magnitudes (`max |logit| = 208.06` on `id_p_057.jpg`), and 100% 1-epoch separation reflects the documented **modality confound** (87.8% authentic photocopies vs. 100% digital color synthetic renders).
- **Recommendation:** Optionally test `label_smoothing=0.05` (isolated) to bound logit magnitudes before deciding whether to lift HOLD for full training.
