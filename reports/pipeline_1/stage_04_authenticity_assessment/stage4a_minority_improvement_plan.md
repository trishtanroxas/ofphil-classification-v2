# Stage 4A — Minority-Class (`AUTHENTIC`) Improvement Implementation & Comparison Plan

**Date:** 2026-11-30  
**Status:** **PREPARED — NOT LAUNCHED (Current baseline training run untouched)**

---

## 1. Existing Verified Dataset & Split (`group_split_manifest_stage4a_id_forgery.csv`)
- **Total:** `443` readable images (`355` atomic groups, `0` cross-split leakage)
- **Train (`310`):** `107` `AUTHENTIC` (`34.5%`) vs. `203` `SYNTHETIC_MANIPULATED` (`65.5%`) — `1.90 : 1` imbalance
- **Validation (`67`):** `23` `AUTHENTIC` / `44` `SYNTHETIC_MANIPULATED` (never augmented or oversampled)
- **Held-Out Test (`66`):** `23` `AUTHENTIC` / `43` `SYNTHETIC_MANIPULATED` (strictly locked until final evaluation)

---

## 2. Implemented Experimental Techniques

### A. Conservative Training-Only Augmentation (`stage4a_efficientnetv2s_id_minority_exp.yaml`)
Applied **exclusively on-the-fly to `train` images** (zero duplicate files saved on disk; validation & test receive deterministic `Resize((384, 384))` + ImageNet normalization only):
- `RandomRotation(±4°)`
- `RandomPerspective(distortion_scale=0.06, p=0.25)`
- `ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10, hue=0.01)`
- `GaussianBlur(kernel_size=3, sigma=[0.1, 0.8], p=0.20)`
- `RandomJpegCompression(quality=70..95, p=0.25)`
- **No flips** (preserves ID text and layout authenticity).

### B. Class-Weighted Loss + Balanced Sampling (Without Double-Balancing)
- Exact class mapping verified: `0 = AUTHENTIC` (`n = 107`), `1 = SYNTHETIC_MANIPULATED` (`n = 203`).
- Full inverse-frequency weights would be `w_0 = 1.4486`, `w_1 = 0.7635`.
- To avoid excessive double-balancing when combining `WeightedRandomSampler` + weighted `CrossEntropyLoss`, both use **`power = 0.5` (`sqrt` inverse-frequency)**:
  - **Loss weights:** `w_0 (AUTHENTIC) = 1.2036`, `w_1 (SYNTHETIC_MANIPULATED) = 0.8738` (with `label_smoothing = 0.03`).
  - **Sampler weights:** `s_0 = 1.2036`, `s_1 = 0.8738` (draws `310` on-the-fly augmented samples/epoch; never counts augmented copies as independent documents).
  - **Combined effective balance:** `1.2036 × 1.2036 = 1.4486` (`AUTHENTIC`) vs. `0.8738 × 0.8738 = 0.7635` (`SYNTHETIC_MANIPULATED`) → exact `1:1` effective class balance without gradient instability.

---

## 3. Baseline vs. Experiment Comparison Plan

| Dimension | Baseline (`stage4a_efficientnetv2s_id/`) | Minority-Class Experiment (`stage4a_efficientnetv2s_id_minority_exp/`) |
|---|---|---|
| **Dataset & Split** | `group_split_manifest_stage4a_id_forgery.csv` (`310/67/66`) | **Identical** (`310/67/66`, `seed=42`) |
| **Augmentation** | None | Conservative training-only (rot/persp/jitter/blur/JPEG) |
| **Imbalance Control** | Unweighted CE + standard shuffle | `sqrt` WeightedRandomSampler + `sqrt` weighted CE (`label_smoothing=0.03`) |
| **Primary Comparison Metrics (Val)** | `val_macro_f1`, `val_balanced_acc`, `AUTHENTIC` Recall/F1, `SYNTHETIC_MANIPULATED` Recall/F1, Confusion Matrix | Same metrics on identical `n=67` val split |
| **Final Held-Out Test (`n=66`)** | Evaluated **once** on the winning configuration only | Evaluated **once** on the winning configuration only |

---

## 4. Isolated Deliverables Ready
1. [stage4a_efficientnetv2s_id_minority_exp.yaml](file:///C:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/experiments/configs/pipeline_1_document_processing/stage4a_efficientnetv2s_id_minority_exp.yaml)
2. [train_efficientnetv2s_id_minority_exp.py](file:///C:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/experiments/scripts/pipeline_1_document_processing/forgery_detection/train_efficientnetv2s_id_minority_exp.py)
3. [stage4a_minority_improvement_plan.md](file:///C:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/experiments/reports/pipeline_1_document_processing/stage4a_minority_improvement_plan.md)

**Awaiting your approval (and completion of the current baseline run) before launching the experiment.**
