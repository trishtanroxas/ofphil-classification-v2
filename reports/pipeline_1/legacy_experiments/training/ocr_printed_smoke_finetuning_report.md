# OCR Printed Text Recognition — 1-Epoch Smoke Fine-Tuning Report (Updated)

**Date:** 2026-11-30  
**Pretrained Alternative Model Used:** `microsoft/trocr-base-printed` (PyTorch CUDA, ViT encoder frozen for 4 GB VRAM safety)  
**PP-OCRv6 Blocker Documented:** `C:\Users\ASUS TUF\.paddlex\official_models\PP-OCRv6_medium_rec` contains **only frozen inference files** (`inference.json`, `inference.pdiparams`), `0` trainable `.pdparams` checkpoints exist on disk, so scratch CTC collapsed to blank (`0.00%`). Switching to pretrained `microsoft/trocr-base-printed` eliminated blank collapse (`empty_prediction_count = 0`).  
**Dataset:** `8,034` verified printed crops (`615` train docs / `131` val docs / `133` untouched test docs); smoke subset: `32` train / `16` val (`1,235` held-out test crops untouched).  
**Checkpoint:** `experiments/checkpoints/pipeline_1/smoke_test/stage2b_trocr_printed` (saved, reloaded, and verified on CUDA)  
**Elapsed Time:** `38.02 s` | **Peak VRAM:** `5,119.54 MB` (uses ~1.1 GB Windows shared GPU memory) | **Train Loss:** `7.0148`

---

## Baseline vs. After 1-Epoch Fine-Tuning (Printed Validation, `n = 16`, `412` ref chars)

| Metric | Pretrained Baseline | After 1-Epoch Fine-Tuning (`lr=5e-5`, 32 crops) |
|---|---:|---:|
| **Character Accuracy (%)** | **`33.25%`** | `0.00%` |
| **CER** | `0.6675` | `1.4539` |
| **WER** | `0.7846` | `2.0462` |
| **Exact Match Accuracy (%)** | **`25.00%`** | `0.00%` |
| **Empty / Blank Predictions** | **`0 / 16`** | **`0 / 16`** |
| **Correct Characters** | `156` | `130` |
| **Subs / Dels / Ins** | `177 / 79 / 19` | `124 / 158 / 317` |

## Honest Diagnostic Finding
- Pretrained `microsoft/trocr-base-printed` achieves genuine non-blank baseline recognition (**`33.25%` Character Accuracy, `25.00%` Exact Match**) on OFPHIL printed document crops.
- Fine-tuning the decoder for 1 epoch on only `32` crops at `lr = 5e-5` without warmup caused token repetition (`317` insertions), degrading CER from `0.6675` to `1.4539`. **Action before full training:** Use `lr = 5e-6`, linear warmup, and full `8,034`-crop training set.
