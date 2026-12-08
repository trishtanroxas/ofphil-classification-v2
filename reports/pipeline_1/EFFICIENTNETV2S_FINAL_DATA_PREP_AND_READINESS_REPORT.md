# OFPHIL — EfficientNetV2-S & ResNet-50 Final Data Preparation & Training Readiness Report

**Status:** **GO — Ready for Terminal Execution** (no official training launched automatically; locked test sets preserved; YOLO11s postponed).

---

## 1. Approved Locked Dataset Manifests (Zero Locked Test Samples Moved)

| Model | Approved Manifest | Train | Val (Conservative) | Locked Test (Conservative) | Max Epochs |
|---|---|---:|---:|---:|---:|
| **ResNet-50 (Stage 1 V2)** | `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv` | `838` | `211` | `205` (locked) | **10** |
| **EfficientNetV2-S (Stage 4A Option C2)** | `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v4_optionC2/manifest_optionC2_locked.csv` | `758` | `184` (`158`) | `380` (`262` locked) | **20** |

---

## 2. EfficientNetV2-S Option C2 Verification Summary (`1,322` Images)

- **Direct Raw-to-JPEG Q95 Standardization:** `1,322 / 1,322` files verified present (`0` missing, `0` non-JPEG).
- **Complete Leakage Verification:**
  - `verified_group_id` cross-split overlap (`train/val`, `train/test`, `val/test`): **`0 / 0 / 0`**
  - `sha256_jpeg95` cross-split overlap: **`0 / 0 / 0`**
  - `dhash64_jpeg95` cross-split overlap: **`0 / 0 / 0`**
- **Authentic (`0`) vs. Manipulated (`1`) Distribution:**
  - `train`: `416` authentic / `342` manipulated (`pos_weight = 1.2164`)
  - `val`: `99` authentic / `85` manipulated
  - `test` (locked): `148` authentic / `232` manipulated
- **Acquisition-Modality (`capture_type`) Distribution & Bias Note:**
  - `physical_camera`: `720` train / `175` val / `356` test (`592` authentic, `659` manipulated — balanced).
  - `photocopy`: `38` train / `9` val / `24` test (`71` authentic, `0` manipulated — all photocopies are authentic; track `photocopy` subgroup FPR during post-training evaluation).
- **Training Script Verification (`scripts/train_efficientnetv2s_optionC2_20ep.py`):**
  - Real-time `tqdm` progress bars, readable epoch metrics, `torch.isfinite(logits/loss)` numerical stability guards, BF16 AMP + FP32 loss/val, continuous `training_metrics.csv` logging, `MAX_EPOCHS = 20`, `PATIENCE = 10`.

---

## 3. Exact PowerShell Commands (Run Sequentially — Never Simultaneously on GPU)

### EfficientNetV2-S (Stage 4A Option C2 — 20 Max Epochs)
```powershell
.\venv312\Scripts\python.exe -u scripts\train_efficientnetv2s_optionC2_20ep.py
```

### ResNet-50 (Stage 1 V2 — 10 Max Epochs)
```powershell
.\venv312\Scripts\python.exe -u scripts\train_resnet50_final_10ep.py
```
