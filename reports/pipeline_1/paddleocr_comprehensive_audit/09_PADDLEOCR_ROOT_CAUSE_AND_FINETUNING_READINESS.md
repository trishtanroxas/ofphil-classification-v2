# OFPHIL — PaddleOCR Root-Cause Investigation & Fine-Tuning Readiness Report

**Date**: 2026-12-08  
**Execution Mode**: CPU-only (2 threads; YOLO11s GPU training undisturbed; no training started).

---

## 1. Deployed vs. Evaluated Checkpoint Verification
- **Full-Document Runtime (`paddleocr_bridge.py:FULL_DOC_WORKER_CODE`)**: Uses official pretrained `PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec` in `venv_paddle` (`paddlepaddle==3.0.0`, `paddleocr==3.7.0`, `paddlex==3.7.2`).
- **Single-Crop Bridge (`paddleocr_bridge.py:run_paddleocr_crop`)**: Loads custom finetuned `.pdparams` (`experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_final/best_model.pdparams` and `paddleocr_handwritten_v1/best_model.pdparams`) using `ofphil_printed_dict.txt` (98 chars).
- **Character Dictionary Compatibility**: **VERIFIED — `0` OOV lines** across both Printed Val (`n=1,456`) and Handwritten Val (`n=99`).

## 2. Empirical Root Causes of Previous Low Recognition Performance
1. **Multiline Paragraph Crops Exceeding CTC Time-Step Capacity (Primary Root Cause of `loss ≈ 64` & High CER)**:
   - Printed Val (`n=1,456`): `height_px` up to **`685 px`**, `width_px` up to **`4,230 px`**, `text_len` up to **`251` chars** (`32` tiny crops `<20 px` high; `17` extreme aspect ratio `>15`).
   - Handwritten Val (`n=99`): `height_px` up to **`561 px`**, `width_px` up to **`1,587 px`**, `text_len` up to **`125` chars**.
   - Single-line PP-OCRv5 CTC recognition at `W = 640` produces `T ≈ 80` time steps; any multiline crop with `text_len > T` cannot be aligned by CTC, causing **CTC loss spikes (`loss ≈ 64.15`)** because `train_eval_paddleocr_handwritten_v1.py` has **`zero_infinity=False`**!
2. **Latency Jump (`12.98 ms` → `126.21 ms`)**:
   - Pretrained baseline ran as an optimized static inference model (`12.98 ms`), whereas `hw_v1` evaluated in unexported Python dynamic-graph eager mode (`126.21 ms`).

## 3. Proposed Fine-Tuning Readiness Plan (Before Any Training)
- **Prerequisite Data Fix (No Image Deletion)**: Split or filter multiline paragraph crops (`text_len > 64` or `height_px > 180` multiline blocks) into single-line crops before CTC fine-tuning, preserving all original PNGs.
- **Training Config (`venv_paddle`, RTX 3050 4 GB VRAM)**:
  - Initialize from official pretrained `en_PP-OCRv5_mobile_rec` (compatible 98-char dict).
  - Aspect-ratio-preserving height `48 px` with dynamic/padded width (`W_max = 640`), `CTCLoss(zero_infinity=True)`.
  - Conservative OCR augmentation (mild brightness/contrast/blur; NO flips), AdamW (`lr = 5e-4` with cosine decay), `batch_size = 16`, early stopping on validation CER.
  - Export best checkpoint to static inference model to restore `~13 ms` latency.
- **Verdict**: **HOLD FINE-TUNING** until multiline crops are separated/filtered from single-line CTC training and YOLO11s + EfficientNetV2-S + ResNet-50 GPU runs complete.
