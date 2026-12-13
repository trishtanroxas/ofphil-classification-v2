# Master Model Configuration Verification Report (Chapter 3)

**Date:** 2026-12-13 | **Mode:** Strict Read-Only Artifact Verification (zero invented hyperparameters; unrecovered values marked `NOT FOUND`).

## Executive Verification Summary
| Model / Stage | Selected Research Checkpoint | Manuscript Alignment Status | Key Discrepancies Found |
|---|---|---|---|
| **Stage 1: ResNet-50** | `final_v6_jpeg95_10ep` | **OUTDATED (Minor)** | Manuscript says `max_epochs=20` (from `final_v3`); `final_v6_jpeg95_10ep` uses `10` epochs (`IMAGENET1K_V2`, `224x224`, eff batch `16`, `AdamW`, `patience=5` **VERIFIED**). |
| **Stage 4A: EfficientNetV2-S** | `efficientnetv2_s_optionC2_v6_rrc_crop_20ep` (Frozen Official) / `staging_v8_clean_imagenet` (Staging) | **INCORRECT / OUTDATED** | `optionC2_v6` is explicitly tagged `FROZEN_OFFICIAL_STAGE4A` (`max_epochs=20`, `best_ep=2`, `temp=1.35`, `thr=0.28`, `dropout=0.4`, `384x384`), whereas `v8_clean_imagenet` (`thr=0.66`) is staging. Manuscript `max_epochs=30` is **OUTDATED**. |
| **Stage 3: YOLO11s-Seg V5** | `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt` | **VERIFIED** | 3 classes (`0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO`), `imgsz=960`, `batch=8`, `AdamW`, `lr0=0.0003`, `mask_ratio=2`, `mosaic=0`, `fliplr=0`, `flipud=0`, `best_ep=26`. |
| **Stage 2: PaddleOCR** | Det: `PP-OCRv5_mobile_det`; Printed: `staging_v4_printed_final/best_accuracy.pdparams`; HW: Official `en_PP-OCRv5_mobile_rec` | **VERIFIED** | Printed V4 fine-tuned (`13,011` train, `30` ep, `best_ep=4`); Handwritten uses **official pretrained** weights (fine-tuned HW runs discontinued). |
| **Stage 4B: EfficientNetV2-S V3** | `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/best.pt` | **VERIFIED (Experimental / Advisory)** | `288x288`, `30` epochs completed (`best_ep=14`), `batch=12`, `lr=1.5e-4`, `thr=0.31`, CPU `threads=2`, IoU `>0.85` dedup. **Known V3 semantic contamination caveat preserved.** |
