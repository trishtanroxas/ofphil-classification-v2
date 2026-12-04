# OFPHIL Pipeline 1 — PaddleOCR Training Readiness & 1-Epoch GPU Smoke Test Report

**Date:** 2026-11-30  
**Environment:** Python 3.12 (`venv312`), PaddlePaddle GPU `3.3.1` (`CUDA compiled: True`, `GPU count: 1`), NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM)

---

## 1. Stage 2B — OCR Recognition (Actual 1-Epoch GPU Smoke Test)

- **Runner Implemented:** `experiments/scripts/pipeline_1_document_processing/ocr/train_paddleocr_recognition.py`
  - Pure PaddlePaddle 3.3.1 GPU (`PaddleCTCRecognizer`: CNN + BiGRU + `CTCLoss`, `AdamW`, `ClipGradByGlobalNorm(5.0)`).
  - Avoids importing `torch` or `paddlex` in the same process (preventing the Windows cuDNN 9 `WinError 127` DLL collision caused by `paddlex -> modelscope -> torch`).
- **Actual 1-Epoch GPU Smoke-Test Results (`--smoke-test`):**
  - **Status:** **`PASSED`**
  - **Device:** `gpu:0` (RTX 3050 Laptop GPU, Compute Capability 8.6)
  - **Samples Used:** `256` train / `64` val (from `1,773` resolved train / `303` resolved val on disk; held-out `rec_gt_test.txt` **never accessed**)
  - **Vocabulary Size (resolved subset):** `86` characters (+1 CTC blank)
  - **Train CTC Loss:** `12.4681`
  - **Validation CTC Loss:** `5.2037`
  - **Elapsed Time:** `32.14 s`
  - **Peak GPU VRAM:** `53.37 MB`
  - **Checkpoint Saved:** `experiments/checkpoints/pipeline_1/smoke_test/stage2b_paddleocr_recognition/smoke_epoch1.pdparams`
  - **Checkpoint Reload & GPU Inference:** **`VERIFIED`** (`checkpoint_reload_inference_ok = true`)

### Remaining Prerequisites for Full Official PP-OCRv6 Fine-Tuning
1. **Missing Crop Files:** Only `1,773 / 15,043` train and `303 / 3,536` val filenames in `data/interim/document_processing/paddleocr_dataset/rec_gt_*.txt` exist under `data/` (the remaining clinical-form filenames such as `ref_s_020.jpeg` are absent on disk).
2. **Frozen Pretrained Weights:** `C:\Users\ASUS TUF\.paddlex\official_models\PP-OCRv6_medium_rec` contains frozen inference files (`inference.json`, `inference.pdiparams`), not a trainable `.pdparams` checkpoint.
3. **Windows DLL Isolation:** `paddlex` 3.7.2 fails to import on Windows alongside `paddle` (`OSError: [WinError 127]` on `cudnn_cnn64_9.dll` via `modelscope -> torch`), so standalone PaddlePaddle training must remain isolated from PyTorch imports.

---

## 2. Stage 2A — OCR Detection

- **Status:** **`BLOCKED`**
- **Exact Missing Requirements:**
  1. `0` full-page text-detection polygon annotations exist on disk (`rec_gt_*.txt` are line-level recognition manifests, not full-page detection polygons).
  2. No trainable DBNet `.pdparams` checkpoint or official PaddleOCR `tools/train.py` detection pipeline is installed.
- **Policy:** Detection polygon annotations were NOT fabricated.

---

## 3. Readiness Summary

| Stage | Status | Notes |
|---|---|---|
| **Stage 2B — OCR Recognition** | **`READY (Standalone PaddlePaddle CTC)`** / **`BLOCKED (Official PP-OCRv6 15k fine-tuning)`** | Standalone PaddlePaddle 3.3.1 GPU CTC runner verified (`53.37 MB` VRAM, `val_ctc_loss=5.2037`, reload verified). Full 15,043-crop PP-OCRv6 fine-tuning requires missing crop files + trainable `.pdparams`. |
| **Stage 2A — OCR Detection** | **`BLOCKED`** | `0` full-page detection polygons on disk. |
""",Overwrite:true,Path: