# OCR Handwritten Text Recognition — 1-Epoch Smoke Fine-Tuning Report (Updated)

**Date:** 2026-11-30  
**Pretrained Alternative Model Used:** `microsoft/trocr-base-handwritten` (PyTorch CUDA, ViT encoder frozen for 4 GB VRAM safety)  
**PP-OCRv6 Blocker Documented:** `0` trainable `.pdparams` checkpoints exist on disk, and PP-OCRv6 printed weights are not suitable for handwriting. Switching to pretrained `microsoft/trocr-base-handwritten` eliminated blank collapse (`empty_prediction_count = 0`).  
**Dataset:** `314` verified handwritten crops (`35` train docs / `7` val docs / `9` untouched test docs); smoke subset: `32` train / `16` val (`36` held-out test crops untouched).  
**Checkpoint:** `experiments/checkpoints/pipeline_1/smoke_test/stage2b_trocr_handwritten` (saved, reloaded, and verified on CUDA)  
**Elapsed Time:** `36.15 s` | **Peak VRAM:** `5,116.61 MB` | **Train Loss:** `8.7333`

---

## Baseline vs. After 1-Epoch Fine-Tuning (Handwritten Validation, `n = 16`, `430` ref chars)

| Metric | Pretrained Baseline | After 1-Epoch Fine-Tuning (`lr=5e-5`, 32 crops) |
|---|---:|---:|
| **Character Accuracy (%)** | **`28.84%`** | `0.00%` |
| **CER** | `0.7116` | `2.2302` |
| **WER** | `1.0000` | `2.3433` |
| **Exact Match Accuracy (%)** | `0.00%` | `0.00%` |
| **Empty / Blank Predictions** | **`0 / 16`** | **`0 / 16`** |
| **Correct Characters** | `142` | `62` |
| **Subs / Dels / Ins** | `131 / 157 / 18` | `102 / 266 / 591` |

## Honest Diagnostic Finding
- Pretrained `microsoft/trocr-base-handwritten` achieves genuine non-blank baseline recognition (**`28.84%` Character Accuracy**, `142/430` correct chars) on OFPHIL handwritten entries.
- Fine-tuning at `lr = 5e-5` without warmup on `32` crops caused repetition drift (`591` insertions). **Action before full training:** Lower LR to `5e-6` with warmup and use all `231` verified handwritten training crops.
