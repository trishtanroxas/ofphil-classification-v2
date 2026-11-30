# OFPHIL Pipeline 1 — Performance Improvement & Diagnostic Readiness Report

**Date:** 2026-11-30  
**Mode:** Controlled diagnostic experiments only (no full training launched; production checkpoints, datasets, held-out tests, and `backend/security/` preserved untouched).

---

## Final Readiness & Diagnostic Improvement Table

| Stage / Model | Current Status | Main Limitation | Experiment Performed | Measured Improvement / Result | Remaining Requirements | Full-Training Review Recommendation |
|---|---|---|---|---|---|---|
| **Stage 1 — ResNet-50** | `READY_FOR_FULL_TRAINING_REVIEW` | None | Verified 1-ep GPU smoke test | `val_loss=0.3473`, `val_acc=90.24%`, `1,040.22 MB` | Approve 20-ep run | **APPROVE** |
| **Stage 2A — Text Detection** | `BLOCKED` | `0` full-page detection polygons | Annotation audit | Confirmed `0` polygons | Annotate full-page polygons + install `tools/train.py` | **KEEP BLOCKED** |
| **Stage 2B — TrOCR Printed & Handwritten** | `CLEAN_WITH_LIMITATIONS` | `BS=2` training (`5.1 GB`) spills into shared RAM; `16`-sample smoke was preliminary | Full `47/47` handwritten val + `BS=1` `nvidia-smi` VRAM audit | Full handwritten val: `25.93%` Char Acc, `6.38%` Exact Match, `0` empty/loops; `BS=1` inference fits in **`1,328.64 MB`** (`1,489 MB` `nvidia-smi`) | Use `BS=1` + grad accum + grad checkpointing for training | **APPROVE WITH `BS=1` VRAM GUARD** |
| **Stage 3 — Mask R-CNN** | `READY_FOR_FULL_TRAINING_REVIEW` | BBox-only supervision (weak masks) | Verified 5-ep GPU run | `val_macro_f1@0.50=0.5209`, `1,663.61 MB` | Keep bbox-only reporting | **APPROVE** |
| **Stage 4A — EfficientNetV2-S ID** | `CLEAN_WITH_LIMITATIONS` | `87.8%` authentic photocopy vs. color render confound; minority-class imbalance | Frozen-BN FP32 + domain aug + class-weighted loss | `train_loss 8.36→0.52`, `val_loss 0.4014→0.3632`, **`AUTHENTIC` Recall `0.6667→1.0000`** (`1,210.63 MB`) | Keep synthetic-manipulation scope explicit | **APPROVE (WITH CAVEAT)** |
| **Stage 4B — EfficientNetV2-S Docs** | `CLEAN_WITH_LIMITATIONS` | Acquisition/framing sensitivity | 5-variant preprocessing robustness test (`n=70`) | Proved `32.86%` was letterbox train/eval mismatch; `center_square_crop` retained **`74.29%` (`Macro-F1 0.7410`)** | Add framing aug during training; keep train/eval transforms matched | **APPROVE (WITH CAVEAT)** |
""",Overwrite:true,Path: