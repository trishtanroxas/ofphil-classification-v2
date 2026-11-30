# OFPHIL Pipeline 1 — Hold Resolution & Final Model Readiness Report

**Date:** 2026-11-30  
**Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM), Python 3.12 (`venv312`), sequential GPU execution  
**Policy:** No full training launched; production checkpoints, original datasets, annotations, held-out test sets, and `backend/security/` preserved untouched.

---

## 1. Final Model Readiness Matrix

| Stage / Model | Final Status | Original Issue | Root Cause | Implemented Correction | Before → After Key Metrics | Checkpoint Path |
|---|---|---|---|---|---|---|
| **Stage 1 — ResNet-50** | **`READY_FOR_FULL_TRAINING_REVIEW`** | None | N/A | Verified 1-epoch GPU smoke test | `val_loss=0.3473`, `val_acc=90.24%`, `val_macro_f1=0.7273`, `1,040.22 MB` | `smoke_test/stage1_resnet50/smoke_epoch1.pth` |
| **Stage 2A — Text Detection** | **`BLOCKED`** | `0` full-page detection polygons | `rec_gt_*.txt` are line crops, not full-page polygons | Kept `BLOCKED`; documented annotation plan | N/A | N/A |
| **Stage 2B — PaddleOCR Rec** | **`HOLD` / `BLOCKED` (Pretrained PP-OCRv6)** | `0.00%` Character Accuracy | Only frozen inference files (`inference.pdiparams`), `0` trainable `.pdparams` | Retained standalone PaddlePaddle CTC smoke test; kept TrOCR as pretrained alternative | `val_ctc_loss: 25.09→4.31` (scratch CTC blank collapse) | `smoke_test/stage2b_paddleocr_recognition/smoke_epoch1.pdparams` |
| **Stage 2B Alt — TrOCR Printed** (`microsoft/trocr-base-printed`) | **`READY_FOR_FULL_TRAINING_REVIEW`** | `0.00%` Char Acc after 1 ep (`317` ins) | `lr=5e-5` without warmup caused decoder repetition | Lowered LR to `5e-6` + 20% linear warmup + grad clip `1.0` + frozen ViT encoder | Baseline `33.25%` → After 1 ep **`33.25%`** (`Exact Match 25.00%`, `avg_len 22.0→22.0`, `5,104.3 MB`) | `smoke_test/stage2b_trocr_printed_lr5e6` |
| **Stage 2B Alt — TrOCR Handwritten** (`microsoft/trocr-base-handwritten`) | **`READY_FOR_FULL_TRAINING_REVIEW`** | `0.00%` Char Acc after 1 ep (`591` ins) | `lr=5e-5` without warmup caused decoder repetition | Lowered LR to `5e-6` + 20% linear warmup + grad clip `1.0` + frozen ViT encoder | Baseline `28.84%` → After 1 ep **`26.05%`** (ins `591→24`, `avg_len 18.19→19.19`, `5,104.3 MB`) | `smoke_test/stage2b_trocr_handwritten_lr5e6` |
| **Stage 3 — Mask R-CNN** | **`READY_FOR_FULL_TRAINING_REVIEW`** | Weak rectangular box masks | BBox-only annotations | Verified via `run_maskrcnn_test_training.py` (5-ep run, bbox detection only) | `val_sig_f1@0.50=0.6667`, `val_stamp_f1@0.50=0.3750`, `val_macro_f1@0.50=0.5209`, `1,663.61 MB` | `test_training/maskrcnn/best_model.pth` |
| **Stage 4A — EfficientNetV2-S ID** | **`CLEAN_WITH_LIMITATIONS`** | `val_loss=NaN` under FP16 AMP | Small-batch BN + FP16 logit overflow | Frozen BatchNorm + Pure FP32 (`AMP=False`) | `val_loss: NaN → 0.4014`, `val_acc=94.64%`, `val_macro_f1=0.8845`, `max_abs_logit=9.85`, `1,210.63 MB` | `smoke_test/stage4a/smoke_epoch1_frozen_bn_fp32.pth` |
| **Stage 4B — EfficientNetV2-S Docs** | **`CLEAN_WITH_LIMITATIONS`** | `2` dHash near-duplicate pairs crossed train/val | `SHA-256`-only grouping missed near-duplicates | Connected-component grouping (`SHA-256` + `dHash<=4`), `0` leakage across all splits | `val_loss=0.0291`, `val_acc=100%`, `val_macro_f1=1.0000` across all 4 doc types (`814.70 MB`) | `smoke_test/stage4b_corrected/smoke_epoch1.pth` |

---

## 2. Dataset Counts, Test Results & Remaining Limitations

- **Unit Tests (`tests/test_pipeline1_final_architecture.py`):** **`16 passed` in `9.69s`** (covering EfficientNetV2-S 4A/4B, CUDA/CPU/AMP, checkpoint save/load, Grad-CAM, EXIF, forensic preprocessing, Stage 2/3 crops, Stage 5 schema, Stage 6 dynamic normalization, PII redaction, and OCR CTC decoding).
- **Dataset Counts (Held-Out Tests Strictly Untouched):**
  - Stage 1 ResNet-50: `570 train / 123 val / 132 test`
  - Stage 3 Mask R-CNN: `329 train / 69 val / 77 test`
  - Stage 4A IDs: `260 train / 56 val / 56 test` (`87.8%` authentic photocopies vs. `100%` synthetic color renders)
  - Stage 4B Supporting Docs: `377 train / 70 val / 77 test` (`354` connected components; camera JPEGs `2296×4032` vs. synthetic renders `864×1333`)
  - Stage 2B OCR: `8,034` verified printed crops (`1,235` test untouched) and `314` verified handwritten crops (`36` test untouched)
- **Stage 2A Detection Annotation Plan:** Annotate full-page word/line 4-point polygons in PaddleOCR `det_gt_*.txt` JSON-line format (`img_path\t[{"transcription": "...", "points": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]}]`) before unblocking Stage 2A.
- **Full-Training Recommendation:** All 4 core vision stages (**Stage 1, Stage 3, Stage 4A, Stage 4B**) and both **TrOCR** recognition alternatives (**Printed, Handwritten**) are technically verified and ready for reviewed full training sequentially on the RTX 3050. Stage 2A (Detection) and pretrained PP-OCRv6 fine-tuning remain **BLOCKED** pending full-page polygons and trainable `.pdparams` weights.
""",Overwrite:true,Path: