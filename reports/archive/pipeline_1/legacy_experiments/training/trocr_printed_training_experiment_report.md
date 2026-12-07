# TrOCR Printed Text Recognition — Official Training Experiment Report

**Date:** 2026-11-30  
**Model:** `microsoft/trocr-base-printed` (ViT encoder frozen)  
**Config:** `experiments/configs/pipeline_1_document_processing/trocr_printed.yaml`  
**Script:** `experiments/scripts/pipeline_1_document_processing/ocr/train_trocr_printed.py`  
**Notebook:** `experiments/notebooks/pipeline_1_document_processing/02B_trocr_printed_and_handwritten_ocr.ipynb`  
**Dataset:** `8,034` verified printed crops (`5,584 train / 1,215 val / 1,235 untouched test`, document-level split `seed = 42`)  
**Smoke Checkpoint:** `experiments/checkpoints/pipeline_1/smoke_test/stage2b_trocr_printed_lr5e6`  
**Final Status:** **`CLEAN_WITH_LIMITATIONS`** (VRAM note: `5,104.30 MB` peak PyTorch allocation exceeds `4,095.5 MB` dedicated RTX 3050 VRAM by ~1.0 GB, using Windows shared GPU memory).

---

## Baseline vs. 1-Epoch Smoke Fine-Tuning (`n_val = 16`, `412` ref chars, `lr = 5e-6`, 20% linear warmup)

| Metric | Pretrained Baseline | After 1-Epoch (`lr=5e-6` + warmup) |
|---|---:|---:|
| **Character Accuracy (%)** | `33.25%` | `33.25%` |
| **CER** | `0.6675` | `0.6675` |
| **WER** | `0.7846` | `0.7846` |
| **Exact Match Accuracy (%)** | `25.00%` | `25.00%` |
| **Empty Predictions** | `0` | `0` |
| **Avg Prediction Length** | `22.0` | `22.0` |
| **Subs / Dels / Ins** | `177 / 79 / 19` | `177 / 79 / 19` |
| **Elapsed Time** | — | `31.71 s` |
""",Overwrite:true,Path: