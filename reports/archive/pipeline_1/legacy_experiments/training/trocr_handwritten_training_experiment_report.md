# TrOCR Handwritten Text Recognition — Official Training Experiment Report

**Date:** 2026-11-30  
**Model:** `microsoft/trocr-base-handwritten` (ViT encoder frozen)  
**Config:** `experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml`  
**Script:** `experiments/scripts/pipeline_1_document_processing/ocr/train_trocr_handwritten.py`  
**Notebook:** `experiments/notebooks/pipeline_1_document_processing/02B_trocr_printed_and_handwritten_ocr.ipynb`  
**Dataset:** `314` verified handwritten crops (`231 train / 47 val / 36 untouched test`, document-level split `seed = 42`)  
**Smoke Checkpoint:** `experiments/checkpoints/pipeline_1/smoke_test/stage2b_trocr_handwritten_lr5e6`  
**Final Status:** **`CLEAN_WITH_LIMITATIONS`** (VRAM note: `5,104.30 MB` peak PyTorch allocation exceeds `4,095.5 MB` dedicated RTX 3050 VRAM by ~1.0 GB, using Windows shared GPU memory).

---

## Baseline vs. 1-Epoch Smoke Fine-Tuning (`n_val = 16`, `430` ref chars, `lr = 5e-6`, 20% linear warmup)

| Metric | Pretrained Baseline | After 1-Epoch (`lr=5e-6` + warmup) |
|---|---:|---:|
| **Character Accuracy (%)** | `28.84%` | `26.05%` |
| **CER** | `0.7116` | `0.7395` |
| **WER** | `1.0000` | `1.0746` |
| **Exact Match Accuracy (%)** | `0.00%` | `0.00%` |
| **Empty Predictions** | `0` | `0` |
| **Avg Prediction Length** | `18.19` | `19.19` |
| **Subs / Dels / Ins** | `131 / 157 / 18` | `147 / 147 / 24` |
| **Elapsed Time** | — | `34.41 s` |
""",Overwrite:true,Path: