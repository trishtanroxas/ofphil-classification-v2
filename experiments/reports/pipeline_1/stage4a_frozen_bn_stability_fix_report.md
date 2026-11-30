# Stage 4A (`EfficientNetV2-S`) — Frozen BatchNorm Stability-Fix Smoke Report

**Date:** 2026-11-30  
**Status:** **HOLD** (controlled 1-epoch smoke test completed; full training NOT started)  
**Controlled Change:** Frozen BatchNorm (`bn.eval()`, `requires_grad=False`) **only** — no label smoothing, no other hyperparameter changes.  
**New Checkpoint (non-destructive):** `experiments/checkpoints/pipeline_1/smoke_test/stage4a/smoke_epoch1_frozen_bn.pth` *(original `smoke_epoch1.pth` preserved untouched)*.

---

## 1. Before vs. After Comparison (FP32 Evaluation, `n_val = 56`)

| Metric | Original (`smoke_epoch1.pth`) | Frozen BN (`smoke_epoch1_frozen_bn.pth`) |
|---|---:|---:|
| `class_map` | `{0: AUTHENTIC, 1: SYNTHETIC_MANIPULATED}` | `{0: AUTHENTIC, 1: SYNTHETIC_MANIPULATED}` |
| `train_loss_mean` | N/A | **`NaN` (FP16 AMP overflow)** |
| `fp32_val_loss_mean` | `287.291836` | **`6.919563`** (41× reduction) |
| `fp32_val_loss_median` | `0.092938` | `0.001491` |
| `fp32_val_loss_max` | `16,082.440430` (`lic_f_021.png`) | `87.769264` (`id_p_070.jpg`) |
| `logit_abs_max` | `16,410.5957` | **`197.7085`** (83× reduction) |
| `lic_f_021.png` CE Loss | `16,082.440430` (wrong) | **`0.009434`** (correct, logits `[-2.47, +2.19]`) |
| `reload_max_abs_diff` | `0.0` | **`0.0`** (deterministic) |
| Accuracy | `98.21%` | `85.71%` |
| Macro Precision / Recall / F1 | `96.83%` Macro-F1 | `76.73%` / `60.05%` / `62.67%` |
| Confusion Matrix `[[TN, FP], [FN, TP]]` | `[[9, 0], [1, 46]]` | `[[2, 7], [1, 46]]` |
| Elapsed Time (1 epoch, RTX 3050) | — | `66.45 s` |

---

## 2. Key Findings & Root-Cause Diagnosis

1. **Frozen BN eliminated the `lic_f_021.png` `-16,410.6` explosion** (`CE: 16,082.44 → 0.0094`), confirming BatchNorm running-stat instability was the direct cause of the original outlier explosion.
2. **New Blocker Exposed — FP16 AMP `NaN` in Training:** `train_loss_mean` became `NaN` during 1-epoch FP16 `autocast('cuda')` training on RTX 3050, which caused skipped optimizer steps and degraded Class-0 (`AUTHENTIC`) recall (`2/9` correct, `7/9` misclassified with logits up to `[-60.79, +26.98]`, CE up to `87.77`).
3. **Domain Shift Under Frozen ImageNet BN:** Completely freezing ImageNet BN statistics under-adapts to monochrome/photocopy authentic IDs (`87.8%` of Class 0).

---

## 3. Recommended Next Controlled Experiment (Before Lifting HOLD)

1. **Disable FP16 AMP (`mixed_precision: false`, pure FP32)** in a 1-epoch smoke test to eliminate the `train_loss_mean: NaN` overflow on RTX 3050 (at `batch_size=2`, FP32 fits within 4 GB VRAM).
2. Test **pure FP32 + lower `lr=3e-5`** (or `CrossEntropyLoss(label_smoothing=0.05)` as a separate isolated run) and verify `train_loss_mean` is finite, `logit_abs_max < 15`, and both classes achieve balanced recall before considering full training.
