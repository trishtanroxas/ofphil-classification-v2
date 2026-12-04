# OFPHIL — Final ResNet-50 Remodeling (Pipeline 1 V2 Balanced Dataset) Verification Report

## 1. Executive Summary & Final Verdict

**Final Verdict: `VALID WITH DOCUMENTED LIMITATIONS — LOCKED FOR CHAPTER 4`**

We trained **ResNet-50 Final V2** (`models/phase_01/resnet50_final_v2/best_model.pt`) from clean ImageNet-V2 weights using the corrected, source-aware balanced **Pipeline 1 V2** manifest (`data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv`), strictly enforcing `s1_balanced_train_keep == True` (**`719` balanced training images**, **`171` validation**, **`205` locked test**, **`0` cross-split source/SHA-256 overlap**, exact backend 5-class mapping). Candidate 8 and all previous checkpoints were preserved untouched.

---

## 2. Candidate 8 vs. Final V2 Comparison (FP32 Evaluation, Val-Only Temperature Scaling)

| Metric | ResNet-50 Candidate 8 (`N_test=161`) | ResNet-50 Final V2 (`N_test=205`, Balanced Train) | Notes |
| :--- | :---: | :---: | :--- |
| **Train / Val / Test N** | 854 / 161 / 161 | **719 (balanced) / 171 / 205** | V2 caps GovID train dominance (`358 → 199`) & adds new MedCert/Bills |
| **Best Epoch (Early Stop)** | 22 (stopped Ep 29) | **19 (stopped Ep 26)** | Primary `val_macro_f1` + `val_loss` tie-breaker |
| **Accuracy** | 97.52% | **97.56%** | `200 / 205` on larger, harder test cohort |
| **Macro F1 / Weighted F1** | 0.9607 / 0.9750 | **0.9706 / 0.9757** | +1.0% Macro F1 improvement on larger cohort |
| **Balanced Accuracy** | 95.65% | **96.83%** | +1.18% balanced accuracy improvement |
| **Macro OvR ROC-AUC** | 0.9866 | **0.9992** | Near-perfect multiclass ranking |
| **Calibrated ECE** | 0.01702 (`T=0.4333`) | **0.01348 (`T=0.5978`)** | Better calibration on Val only |
| **Multiclass Brier Score** | 0.04516 | **0.03300** | 27% lower Brier error |
| **Authentic-Only Accuracy** | 95.00% (`n=80`) | **94.32% (`n=88`)** | Physical photo: `96.72%`; Scan: `88.24%`; Photocopy: `90.00%` |
| **Synthetic-Only Accuracy** | 100.00% (`n=81`) | **100.00% (`n=117`)** | |
| **`center_crop_70` ROC-AUC** | 0.9771 | **0.9823** | Strong interior-document reliance |
| **`jpeg50_blur` ROC-AUC** | 0.9962 | **0.9992** | `98.54%` Acc under heavy JPEG compression & blur |
| **`background_only_70` Macro F1** | 0.4837 | **0.5571** | Sharp drop when center 70% is masked |
| **Peak Training VRAM** | 344.7 MB | **344.7 MB** | RTX 3050 4 GB compatible |

---

## 3. Saved Final V2 Deliverables
- **Training Script**: `experiments/scripts/train_resnet50_final_v2.py`
- **Model & Config**: `models/phase_01/resnet50_final_v2/best_model.pt` · `models/phase_01/resnet50_final_v2/training_config.json`
- **Logs, Metrics & Predictions**: `models/phase_01/resnet50_final_v2/training_metrics.csv` · `models/phase_01/resnet50_final_v2/evaluation_metrics.json` · `models/phase_01/resnet50_final_v2/test_predictions.csv`
- **300-DPI Evaluation Plot**: `models/phase_01/resnet50_final_v2/resnet50_final_v2_evaluation_300dpi.png`
