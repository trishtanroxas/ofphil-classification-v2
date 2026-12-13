# Stage 4B V3 — EfficientNetV2-S Unified Element Manipulation Screening (Experimental)

**Thesis-Ready Description:** An isolated experimental EfficientNetV2-S classifier trained on localized `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO` crops (`UNALTERED` vs. `MANIPULATED`). Deployed strictly as an **advisory, feature-flagged** screening component; known V3 dataset semantic contamination (`20.15%` non-element crops) is explicitly disclosed.

## Technical Configuration Table (Verified Against `results.json` & `stage4b_element_manipulation_service.py`)
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Pretrained | `efficientnet_v2_s` / `EfficientNet_V2_S_Weights.DEFAULT` | **VERIFIED** | `train_stage4b_v3.py` L77 |
| Selected Checkpoint | `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/best.pt` | **VERIFIED** | `results.json` |
| Input Size / Normalization | `288 × 288` / ImageNet `[0.485,0.456,0.406]`, `[0.229,0.224,0.225]` | **VERIFIED** | `train_stage4b_v3.py` L80, L183 |
| Categories / Labels | `SIGNATURE`, `SEAL_OR_STAMP`, `LOGO` / `0: UNALTERED`, `1: MANIPULATED` | **VERIFIED** | `train_stage4b_v3.py` |
| Batch Size / Epochs / Completed / Best Ep | `12` / `30` / `30` / `14` | **VERIFIED** | `results.json` |
| Optimizer / LR / Weight Decay / Schedule | `AdamW` / `0.00015` / `0.0001` / Linear Warmup (`2` ep) + Cosine Annealing | **VERIFIED** | `train_stage4b_v3.py` L195, L221 |
| Training Strategy / Patience | Progressive unfreezing (`freeze_epochs=2`) / `patience=30` | **VERIFIED** | `results.json` |
| Loss Function | Class-weighted `CrossEntropyLoss(label_smoothing=0.05)` | **VERIFIED** | `train_stage4b_v3.py` L194 |
| Augmentations | `RandomResizedCrop(288, scale=(0.94, 1.0))`, `RandomRotation(3)` | **VERIFIED** | `train_stage4b_v3.py` L174 |
| Decision Threshold (Val-Selected) | `0.31` (uncertainty band `±0.05`) | **VERIFIED** | `results.json` & `stage4b_element_manipulation_service.py` L28 |
| Precision / Seed | `AMP=True` / `42` | **VERIFIED** | `train_stage4b_v3.py` |
| Runtime Service Optimizations | CPU `threads=2`, `torch.inference_mode()`, batched inference, IoU `>0.85` dedup, OpenCV pre-checks | **VERIFIED** | `stage4b_element_manipulation_service.py` |
