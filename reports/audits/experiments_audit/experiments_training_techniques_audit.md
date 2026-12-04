# Deep Training Technique & Methodology Audit

**Full Machine-Readable Manifest:** `reports/experiments_audit/experiments_training_techniques_manifest.csv`

## Verified Techniques Actually Implemented & Executed

| Technique | Model(s) | Exact Implementation | Status |
|---|---|---|---|
| **Transfer Learning & Pretrained Init** | ResNet-50, Mask R-CNN | ImageNet (`ResNet50_Weights.DEFAULT`), COCO (`MaskRCNN_ResNet50_FPN_Weights.DEFAULT`) | `VERIFIED` |
| **Full Fine-Tuning** | ResNet-50, Mask R-CNN | All backbone + head parameters unfrozen and updated by AdamW | `VERIFIED` |
| **Data Augmentation (Train Only)** | ResNet-50 | `Resize(256)` → `RandomResizedCrop(224, 0.8-1.0)` → `RandomRotation(8)` → `ColorJitter(0.15)` | `VERIFIED` |
| **Image Resizing & Normalization** | ResNet-50, Mask R-CNN, EdgeDoc | ImageNet mean/std normalization; `max_dim=800` for Mask R-CNN; `256x256` for EdgeDoc | `VERIFIED` |
| **Class-Weighted Loss / Balancing** | ResNet-50, LR, CatBoost | Inverse-frequency weights in `CrossEntropyLoss`; `class_weight='balanced'` (LR); `auto_class_weights='Balanced'` (CatBoost) | `VERIFIED` |
| **Mixed Precision (CUDA AMP)** | ResNet-50 | `torch.amp.autocast("cuda")` + `GradScaler("cuda")` | `VERIFIED` |
| **Best Checkpoint Selection** | ResNet-50, Mask R-CNN | Saves `best_model.pt` / `maskrcnn_sig_stamp_best.pt` on highest `val_macro_f1` | `VERIFIED` |
| **Weak Box-Derived Masks** | Mask R-CNN | Rectangular binary masks `m[y1:y2, x1:x2] = 1` from `text_detection_annotations.csv` | `VERIFIED` |
| **10-Fold StratifiedGroupKFold** | LR, CatBoost, EBM, Ensemble | Patient-level grouped 10-fold CV on 95 train/dev patients (`seed=42`), 24 held-out test | `VERIFIED` |
| **Equal Soft Voting Ensemble** | Pipeline 3 Ensemble | Equal-weight probability averaging across base tabular models | `VERIFIED` |
| **Regularization & Early Stopping** | LR, CatBoost, EBM | L2 (`C=0.5`, `l2_leaf_reg=5`), EBM `smoothing_rounds=75` + `early_stopping_rounds=100` | `VERIFIED` |
| **Explainability (SHAP + EBM)** | Pipeline 3 | Native EBM GAM shape functions + `shap==0.54.1` global/local explanations | `VERIFIED` |
| **Pretrained Quantized Inference** | Qwen3-4B-Instruct-2507 | `qwen3:4b-instruct-2507-q4_K_M` via Ollama `/api/chat` (`temperature=0.2`) | `VERIFIED` |

## Techniques Configured Only or Not Implemented

- **Configured Only (Not Yet Executed):**
  - Frozen NoisePrint++ + trainable EdgeNeXt-XXS (`edgedoc_prep.py`, `training_config_template.yaml`)
  - Gradient accumulation (`grad_accum_steps=4` in EdgeDoc template)
  - Gradient clipping (`grad_clip_norm=5.0`) & early stopping (`patience=4`) in PaddleOCR recognition YAML
- **Not Implemented:**
  - Learning rate scheduler & warmup in `train_resnet50_classifier.py` and `train_maskrcnn_sig_stamp.py`
  - Weighted random sampling (`WeightedRandomSampler`)
  - Post-hoc probability calibration (Platt/isotonic scaling) in Pipeline 3 (Brier/ECE are evaluated, not recalibrated)
  - Document-grouped / SHA-256 duplicate-aware splitting in Pipeline 1 scripts
  - Pixel-level polygon forgery masks for EdgeDoc / Mask R-CNN
