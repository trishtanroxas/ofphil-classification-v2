# OFPHIL — ResNet-50 Final V3 Controlled Overfitting & Generalization Ablation Report

## 1. Model Selection Verdict & Stage 1 Lock

**Official Stage 1 Status: `VALID WITH DOCUMENTED LIMITATIONS — FINAL MODEL LOCKED (ResNet-50 Final V3, Epoch 18)`**

- **Researcher Selection Decision**: The researcher explicitly selected **ResNet-50 Final V3** (`models/pipeline_1/stage_01_document_classification/resnet50/final_v3/best_model.pt`, `SHA-256: 93858a9c9b37abae...`, `90.02 MB`, `T=0.5094`) as the active Stage 1 production checkpoint, citing its stronger center-crop interior robustness (`96.10%` vs. `87.80%`) and stable 20-epoch convergence.
- **Transparent Comparison**: **Final V2** (`97.56%` acc, `0.9706` Macro F1, `0.01348` ECE) achieved higher overall validation and evaluation metrics and is preserved untouched as `PRESERVED_BENCHMARK` in `models/registry/active_model_registry.json`.
- **Live Backend Verification**: `ResNet50DocumentClassifier` (`backend/app/services/document_screening/classification/resnet_classifier.py`) updated to load Final V3 (`fc.1.weight` + temperature support) and verified live on CUDA (`status=LOADED`, `ind_a_001.jpeg → certificate_of_indigency`).

---

## 2. Controlled Configuration Delta (V2 vs. V3)

- **Identical**: `manifest_final_v2_balanced_locked.csv` (`719` balanced train, `171` val, `205` eval), clean `ImageNet1K_V2` init, 4-epoch frozen backbone + `layer4` fine-tuning, `AdamW`, `weight_decay=1e-4`, `eff_batch=16`, `clip_grad_norm=1.0`, FP16 AMP train / FP32 eval, Val-only temperature scaling.
- **V3 Changes**: `max_epochs=20`, `patience=5`, `Dropout(p=0.3)`, `label_smoothing=0.1`, plus stronger scan/border training augmentation (`RandomResizedCrop(0.88–1.0)`, `RandomGrayscale(p=0.25)`, `ColorJitter(0.15)`, `RandomPerspective(0.06, p=0.30)`, `GaussianBlur(p=0.25)`, `JPEG Q=60–95 (p=0.40)`).

---

## 3. Side-by-Side Empirical Comparison (FP32, Val-Only Temperature Scaling)

| Metric | **ResNet-50 Final V2 (RETAINED)** | **ResNet-50 Final V3 (Ablation)** | Finding |
| :--- | :---: | :---: | :--- |
| **Best Epoch (Dev Val)** | 19 (of 30) | 18 (of 20) | |
| **Dev Val Macro F1 / Val Loss** | **`0.9354` / `0.1826`** | `0.8939` / `0.3256` | V3 underfit under heavier reg + 20-ep cap |
| **Eval Accuracy (`N=205`)** | **`97.56%`** (`200/205`) | `95.12%` (`195/205`) | **V2 +2.44%** |
| **Eval Macro F1 / Balanced Acc** | **`0.9706` / `96.83%`** | `0.9402` / `93.70%` | **V2 +3.04% Macro F1** |
| **Macro OvR ROC-AUC** | **`0.9992`** | `0.9973` | **V2 higher** |
| **Calibrated ECE / Brier** | **`0.01348` / `0.03300`** (`T=0.5978`) | `0.02757` / `0.06828` (`T=0.5094`) | **V2 2× better calibrated** |
| **Authentic-Only (`n=88`)** | **`94.32%`** (`Macro F1: 0.9374`) | `89.77%` (`Macro F1: 0.8801`) | **V2 +4.55%** |
| **Physical Photo (`n=61`)** | **`96.72%`** | `90.16%` | **V2 +6.56%** |
| **Scan / No EXIF (`n=17`)** | **`88.24%`** (`Macro F1: 0.9381`) | `88.24%` (`Macro F1: 0.9381`) | Tie |
| **Photocopy (`n=10`)** | `90.00%` | `90.00%` | Tie |
| **Synthetic-Only (`n=117`)** | `100.00%` | `99.15%` | |
| **`background_only_70` Macro F1** *(lower = better)* | **`0.5571`** (`64.88%` Acc) | `0.6541` (`72.20%` Acc) | **V2 less background reliance** |
| **`center_crop_70` Accuracy / ROC-AUC** | `87.80%` / `0.9823` | **`96.10%` / `0.9950`** | V3 improved interior crop |
| **`jpeg50_blur` Accuracy / ROC-AUC** | **`98.54%` / `0.9992`** | `94.63%` / `0.9971` | **V2 more robust** |

---

## 4. Saved Final V3 Artifacts (Final V2 Preserved Untouched)
- **Script**: `experiments/scripts/train_resnet50_final_v3.py`
- **Model & Config**: `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/best_model.pt` · `training_config.json`
- **Logs, Metrics & Predictions**: `training_metrics.csv` · `evaluation_metrics.json` · `test_predictions.csv`
- **300-DPI Evaluation Plot (with Reliability Bin Counts)**: `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/resnet50_final_v3_evaluation_300dpi.png`
