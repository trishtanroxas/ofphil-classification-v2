# Stage 3 — YOLO11s-Seg V5 Element Detection and Segmentation Configuration

**Thesis-Ready Description:** YOLO11s-Seg V5 performs instance segmentation on supporting documents to localize three target document elements (`SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`).

## Technical Configuration Table
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Task | `YOLO11s-Seg` / Instance Segmentation | **VERIFIED** | `production_models_manifest.json` |
| Selected Checkpoint | `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt` | **VERIFIED** | `production_models_manifest.json` |
| Pretrained Initialization | `yolo11s_seg_v4_best.pt` (30 prior epochs) | **VERIFIED** | V5 Colab training package |
| Classes (`3`) | `0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO` | **VERIFIED** | `yolo11s_seg_stage3_v5_combined` |
| Input Size / Batch / Mask Ratio | `960 × 960` / `8` / `mask_ratio=2` | **VERIFIED** | V5 training config |
| Max Additional Epochs / Best Epoch / Patience | `120` (cumulative max `150`) / `26` / `20` | **VERIFIED** | V5 audit & Colab config |
| Optimizer / LR0 / Weight Decay / Scheduler | `AdamW` / `0.0003` / `0.0005` / `cos_lr=True` (`warmup=2`) | **VERIFIED** | V5 training config |
| Augmentations | `mosaic=0`, `fliplr=0`, `flipud=0`, `degrees=3`, `scale=0.5`, `translate=0.1`, `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4` | **VERIFIED** | V5 training config |
| Dataset Splits & Instances | `train=1,497`, `val=113`, `test=104`; `1,858` Sig, `805` Seal/Stamp, `850` Logo | **VERIFIED** | `yolo11s_seg_stage3_v5_combined` |
| Precision / Seed | `AMP=True` / `42` | **VERIFIED** | V5 training config |
