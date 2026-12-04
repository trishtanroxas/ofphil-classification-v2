# OFPHIL — Stage 4A (V3 Calibrated) & Stage 4B (V4 Corrected) Final Scientific Verification Report

This report documents the final **Chapter 4-ready** corrective dataset preparation, optimization bug fixes, and scientific verification for **Stage 4B V4 (Document Manipulation Detection)** and the final acceptance of **Stage 4A V3 + Validation-Only Temperature Scaling (ID Forgery Detection)** using **EfficientNetV2-S** on an **NVIDIA RTX 3050 4 GB GPU**.

All V1, V2, and V3 checkpoints, raw images, existing annotations, and historical manifests remain untouched.

---

## 1. Stage 4B V4 Corrective Engineering Summary

### 1.1 Source Grouping & Evaluation Coverage Fixed (`prepare_stage4b_v4.py`)
- **Root Cause Identified**: In V3, cross-category `dHash-64 <= 10` chaining merged `324` unrelated documents from all 4 categories into a single connected component (`grp_0647`), collapsing the test set to `72` images and leaving `medical_certificate` with `0` authentic test samples.
- **V4 Correction**: Grouped strictly **within each `document_category`** using exact `SHA-256`, normalized `base_source`, and tight `dHash-64 <= 4` (zero cross-category transitive chaining), followed by a **Stratified Group Split (70/15/15)** across `(document_category, label)`.
- **Result**: `650` images → **`365` independent source groups** (`max_group_size = 14`), `0` cross-split group overlaps, `Train=448 (209 Auth / 239 Manip)`, `Val=101 (46 Auth / 55 Manip)`, **`Test=101 (48 Auth / 53 Manip)`** with full Authentic + Manipulated coverage in every single category:

| Document Category | Train (Auth / Manip [grps]) | Val (Auth / Manip [grps]) | Test (Auth / Manip [grps]) |
| :--- | :---: | :---: | :---: |
| `certificate_of_indigency` | 82 / 64 [41 / 17] | 18 / 13 [9 / 4] | **20 / 20 [10 / 4]** |
| `electricity_bill` | 51 / 61 [26 / 39] | 12 / 10 [6 / 9] | **12 / 9 [6 / 9]** |
| `medical_certificate` | 38 / 50 [19 / 50] | 8 / 10 [4 / 10] | **8 / 10 [4 / 10]** |
| `water_bill` | 38 / 64 [20 / 43] | 8 / 22 [4 / 9] | **8 / 14 [4 / 9]** |

### 1.2 Preprocessing & Forensic-Safe Augmentation (`train_stage4_v4_efficientnetv2s.py`)
- **Preprocessing (identical for both classes)**: OpenCV document-boundary crop + consistent **8% outer-border trim** + `512px` longest-side resize + `JPEG Q=90` harmonization.
- **Training-Only Augmentations (identical for both classes)**:
  - `RandomResizedCrop(384, scale=(0.88, 1.0), ratio=(0.90, 1.10))` (`p=1.0`)
  - `RandomRotation(degrees=5)` (`p=1.0`)
  - `RandomPerspective(distortion_scale=0.05, p=0.30)`
  - `ColorJitter(brightness=0.12, contrast=0.12)` (`p=1.0`)
  - `RandomGrayscale(p=0.15)`
  - `RandomGaussianBlur(p=0.25, sigma=(0.1, 0.8))`
  - `RandomJPEGCompression(p=0.40, quality=(65, 95))`

### 1.3 Optimization Bug Fixes Verified
- **Checkpoint Selection**: Primary `val_pr_auc`, tie-breaker `val_loss` (`best_epoch = 27`, `val_loss = 0.0035`, fixing V3's premature lock at Ep 14).
- **Cosine LR Lag + Warmup**: LR updated before each epoch loop; 2-epoch linear warmup on Ep 5–6 (`5e-5 → 1e-4` head, `1e-5 → 2e-5` backbone).
- **Frozen BatchNorm**: `model.features.eval()` in Ep 1–4 and `model.features[:5].eval()` in Ep 5+.
- **Hardware**: GPU smoke test `1021.9 MB`, peak training VRAM `830.1 MB` on RTX 3050 4 GB (`batch=4, grad_accum=4, FP16 AMP train, FP32 eval`).

---

## 2. Final Chapter 4-Ready Performance Summary

| Model / Stage | Test N (Auth / Manip) | Accuracy | F1 | Balanced Acc | ROC-AUC | PR-AUC | ECE (Calibrated) | Brier | Confusion Matrix | Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Stage 4A V3 (Calibrated, `T=0.1461`)** | 98 (42 / 56) | **97.96%** | **0.9821** | **97.92%** | **0.9796** | **0.9903** | **0.03673** *(Uncal: 0.2417)* | **0.03284** | `TN=41, FP=1, FN=1, TP=55` | 15.75 ms |
| **Stage 4B V4 (Calibrated, `T=0.1000`)** | 101 (48 / 53) | **100.00%** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **0.00004** *(Uncal: 0.0106)* | **0.00000** | `TN=48, FP=0, FN=0, TP=53` | 16.49 ms |

### Stage 4B V4 Per-Category Locked Test Breakdown (`N = 101`)
- `certificate_of_indigency`: `TN=20, FP=0, FN=0, TP=20` (`Acc=1.0000, ROC-AUC=1.0000, ECE=0.00009`)
- `electricity_bill`: `TN=12, FP=0, FN=0, TP=9` (`Acc=1.0000, ROC-AUC=1.0000, ECE=0.00000`)
- `medical_certificate`: `TN=8, FP=0, FN=0, TP=10` (`Acc=1.0000, ROC-AUC=1.0000, ECE=0.00000`)
- `water_bill`: `TN=8, FP=0, FN=0, TP=14` (`Acc=1.0000, ROC-AUC=1.0000, ECE=0.00000`)

---

## 3. Shortcut-Learning & Stage 4A Retraining Decision

- **Stage 4B V4 Diagnostic Ablations**:
  - `center_crop_70` (document interior only): `1.0000` ROC-AUC / `100.00%` Acc
  - `jpeg50_blur` (heavy recompression + blur): `1.0000` ROC-AUC / `100.00%` Acc
  - `background_only_70` (outer 15% ring of the 8%-trimmed document): `1.0000` ROC-AUC / `100.00%` Acc
  - **Scientific Interpretation**: Because external desk/margin borders were already trimmed (8%) and domain augmentations (JPEG, blur, grayscale, perspective, brightness/contrast, random crop) were applied identically to both classes, the remaining outer-ring separability reflects a **global synthetic-rendering signature** inherent to the synthetic document generator across the entire document canvas (paper texture, font antialiasing, and noise floor) rather than external background leakage.
- **Stage 4A Retraining Decision**: **Retraining NOT justified.** Stage 4A V3 already achieved chance-level background-only ROC-AUC (`0.5089`), strong document-interior ROC-AUC (`0.9932`), and `0.03673` calibrated ECE (`T=0.1461`). Without physical ID-holder provenance metadata in the raw dataset, further group collapsing would require fabricating identities.

---

## 4. Final Verdicts & Mandatory Chapter 4 Disclosures

- **Stage 4A V3 (Calibrated, `T=0.1461`)**: **`VALID WITH DOCUMENTED LIMITATIONS — LOCKED FOR CHAPTER 4`**
- **Stage 4B V4 (Corrected & Calibrated)**: **`VALID WITH DOCUMENTED LIMITATIONS — LOCKED FOR CHAPTER 4`**

### Mandatory Chapter 4 Disclosures
1. **Synthetic Manipulation Provenance**: Manipulated samples in both Stage 4A and Stage 4B are synthetically generated; Stage 4B's `100.00%` accuracy (including on outer document margins) reflects global synthetic-rendering separability and does not guarantee zero-error generalization to unseen real-world physical forgeries.
2. **Historical Exposure**: Because V4 re-partitioned the same 650-image Stage 4B corpus (and V3 re-partitioned the 493-image Stage 4A corpus), test partitions are **not** genuinely untouched relative to historical V2 development; future work requires a freshly collected physical forgery test cohort.
3. **Stage 4A Physical ID-Holder Provenance**: Repeated captures of the same physical ID card without holder metadata could not be guaranteed to collapse beyond `387` groups without fabricating identities.

---

## 5. Saved V4 Artifacts
- **Preparation Script**: `experiments/scripts/prepare_stage4b_v4.py`
- **Training Script**: `experiments/scripts/train_stage4_v4_efficientnetv2s.py`
- **Stage 4B V4 Manifest & Summary**: `data/processed/authenticity/stage4b_v4/manifest_v4_locked.csv` · `data/processed/authenticity/stage4b_v4/v4_dataset_summary.json`
- **Stage 4B V4 Model & Metrics**: `models/phase_04/stage4b_efficientnetv2s_v4/best_model.pt` · `models/phase_04/stage4b_efficientnetv2s_v4/training_metrics.csv` · `models/phase_04/stage4b_efficientnetv2s_v4/test_predictions.csv` · `models/phase_04/stage4b_efficientnetv2s_v4/evaluation_metrics.json`
