# Chapter 4 Verified Results — Element-Level Manipulation Detection (EfficientNetV2-S)

## 1. Dataset Distribution (Resolved vs. Previously Reported 1,000 Crops)
- **Actual Total Validated Crops:** **`2,129`** (from `STAGE_4B_V3_*_SPLIT_MANIFEST.csv`). The previously cited `1,000` figure referred to the early pilot/unfiltered crop pool before v3 semantic validation & provenance filtering.
- **Excluded / Invalid Crops:** `429` records logged in `STAGE_4B_V3_INVALID_SAMPLES.csv`.

| Partition | Total | % | Unaltered | Manipulated | Signature | Seal or Stamp | Logo |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 1475 | 69.28% | 723 | 752 | 626 | 333 | 516 |
| Val | 339 | 15.92% | 167 | 172 | 150 | 76 | 113 |
| Test | 315 | 14.80% | 155 | 160 | 129 | 78 | 108 |

## 2. Model Configuration
- **Architecture:** `efficientnet_v2_s` | **Epochs:** `30` | **Best Epoch (by Val ROC-AUC):** **`Epoch 14`**
- **Batch Size:** `12` | **LR:** `0.00015` | **Loss:** `ce` | **Freeze/Warmup Epochs:** `2/2` | **Seed:** `42` | **Threshold:** `0.50`

## 3. Overall Locked Test Performance (`n = 288`)
- **Accuracy:** **`90.97%`** | **Precision:** **`94.78%`** | **Recall:** **`86.99%`** | **F1-Score:** **`90.71%`** | **ROC-AUC:** **`0.9620`**
- **Confusion Matrix:** `TN = 135, FP = 7, FN = 19, TP = 127`

## 4. Per-Element Locked Test Performance (`n = 288`)

| Element Category | Test `n` | Accuracy (%) | Precision (%) | Recall (%) | F1-Score (%) | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| SIGNATURE | 99 | 85.86 | 90.91 | 80.00 | 85.11 | 0.9180 |
| SEAL_OR_STAMP | 75 | 90.67 | 91.89 | 89.47 | 90.67 | 0.9694 |
| LOGO | 114 | 95.61 | 100.00 | 91.38 | 95.50 | 0.9863 |

## 5. Research Limitations & Deployment Status
- **Crop Contamination:** `429` invalid/contaminated crops were flagged during v3 audit (`~20.15%` contamination rate documented in `STAGE_4B_V3_FINAL_VALIDATION_AUDIT_REPORT.md`).
- **Missing Log Curves:** `val_loss` and `train_acc` were not recorded in `results.json` and are reported as unavailable rather than reconstructed.
- **Integration Status:** Advisory/feature-flagged component (`ENABLE_STAGE4B_EXPERIMENTAL`); not a replacement for reference signature authentication or human MSW review.