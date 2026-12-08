# TrOCR Experiment Comparison — Printed vs. Handwritten

**Date:** 2026-11-30  
**Hardware:** RTX 3050 Laptop GPU (`4,095.5 MB` dedicated VRAM; `trocr-base` peaked at `5,104.30 MB`, utilizing ~1.0 GB Windows shared GPU memory).

| Category | Model | Dataset (Train / Val / Test) | Baseline Char Acc | After 1-Ep (`lr=5e-6`) Char Acc | Empty Preds | Status |
|---|---|---|---:|---:|---:|---|
| **Printed** | `microsoft/trocr-base-printed` | `5,584 / 1,215 / 1,235` | `33.25%` | `33.25%` | `0` | **`CLEAN_WITH_LIMITATIONS`** |
| **Handwritten** | `microsoft/trocr-base-handwritten` | `231 / 47 / 36` | `28.84%` | `26.05%` | `0` | **`CLEAN_WITH_LIMITATIONS`** |

Both pipelines are completely independent (separate datasets, configs, scripts, checkpoints, and metrics) and integrated into `run_training.py` (`--stage trocr_printed`, `--stage trocr_handwritten`).
""",Overwrite:true,Path: