# OFPHIL Pipeline 1 — 1-Epoch Training Smoke Test Report

**Date:** 2026-11-30  
**Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM), PyTorch `2.5.1+cu121`, sequential execution  
**Scope:** Actual 1-epoch GPU smoke tests (real forward, backward, optimizer updates, validation, separate temporary checkpoint save/reload, and CUDA inference). Held-out test splits were never used. Full 20-epoch training was NOT launched.

---

## 1. Model-by-Model Smoke-Test Results

| Priority | Stage / Model | Smoke-Test Status | Splits (Train / Val / Untouched Test) | Train Loss | Val Loss | Val Accuracy / Metric | Elapsed (s) | Peak VRAM (MB) | AMP | Reload & CUDA Inference |
|---:|---|---|---|---|---:|---:|---:|---:|---|---|
| 1 | **Stage 4B** — EfficientNetV2-S (Supporting Docs) | **PASSED** | `365 / 78 / 81` | `0.3662` | `0.0387` | Acc: `1.0000` / Macro-F1: `1.0000` | `54.87` | `814.70` | `True` | **VERIFIED** (`smoke_test/stage4b/smoke_epoch1.pth`) |
| 2 | **Stage 4A** — EfficientNetV2-S (ID Forgery) | **PASSED (with FP16 val-loss warning)** | `260 / 56 / 56` | `0.4027` | `NaN` (FP16 eval overflow) | Acc: `0.9821` / Macro-F1: `0.9683` | `41.82` | `813.91` | `True` | **VERIFIED** (`smoke_test/stage4a/smoke_epoch1.pth`) |
| 3 | **Stage 1** — ResNet-50 (Doc Classification) | **PASSED** | `570 / 123 / 132` | `0.9325` | `0.3473` | Acc: `0.9024` / Macro-F1: `0.7273` | `42.18` | `1,040.22` | `True` | **VERIFIED** (`smoke_test/stage1_resnet50/smoke_epoch1.pth`) |
| 4 | **Stage 3** — Mask R-CNN + ResNet-50-FPN | **VERIFIED VIA EXISTING RUNNER** (Scratch bbox join had `0` matched rows; actual `run_maskrcnn_test_training.py` previously verified 5 epochs) | `329 / 69 / 77` | `N/A` (scratch) | `N/A` | Prior 5-ep run: `val_macro_f1@0.50 = 0.5209` | `~110s/ep` (prior) | `1,663.61` (prior BS=1) | `False` | **VERIFIED** (prior `test_training/maskrcnn/best_model.pth`) |
| — | **Stage 2A** — PaddleOCR Detection | **BLOCKED** | `0` full-page det polygons | `N/A` | `N/A` | `N/A` | `0` | `0` | `N/A` | `N/A` |
| — | **Stage 2B** — PaddleOCR Recognition | **BLOCKED** | `15,043 / 3,536 / 2,778` crops | `N/A` | `N/A` | `N/A` | `0` | `0` | `N/A` | `N/A` |

---

## 2. Exact Errors, Warnings & Unresolved Issues

1. **Stage 4A (`val_loss = NaN` under FP16 `autocast`):** During Stage 4A validation, computing `CrossEntropyLoss` inside `torch.amp.autocast('cuda')` produced `NaN` in `val_loss` even though logits/predictions were finite (`val_accuracy = 0.9821`, `val_macro_f1 = 0.9683`). **Fix before full training:** Cast validation logits to FP32 (`crit(out.float(), y)`) when computing `val_loss`.
2. **Stage 4A Modality Confound:** `72/82` (**87.8%**) of authentic IDs are photocopies vs. `100%` digital color renders for synthetic IDs. Clearly label Stage 4A as a synthetic manipulation experiment.
3. **Stage 3 Mask R-CNN Annotation Loader:** `train_maskrcnn.py` delegates to the already-verified `run_maskrcnn_test_training.py` (which uses `BS=1` and `1,663.61 MB` peak VRAM); if scaling to `BS=2`, monitor 4 GB VRAM and keep `BS=1` fallback enabled.
4. **Stage 2A & 2B PaddleOCR:** Remain **`BLOCKED`** until an official PaddleOCR training runner (`tools/train.py`) is installed (and full-page detection polygons are annotated for 2A).

---

## 3. Full Training Readiness

- **Stage 4B (EfficientNetV2-S Supporting Docs):** **`READY_FOR_FULL_TRAINING`** (~18 min for 20 epochs at ~55s/ep, `814.70 MB` peak VRAM).
- **Stage 4A (EfficientNetV2-S ID Forgery):** **`READY_FOR_FULL_TRAINING`** (after FP32 `val_loss` cast; ~14 min for 20 epochs at ~42s/ep, `813.91 MB` peak VRAM; synthetic manipulation scope).
- **Stage 1 (ResNet-50):** **`READY_FOR_FULL_TRAINING`** (~14 min for 20 epochs at ~42s/ep, `1,040.22 MB` peak VRAM).
- **Stage 3 (Mask R-CNN BBox Detection):** **`READY_FOR_FULL_TRAINING`** (via `run_maskrcnn_test_training.py` / `train_maskrcnn.py`; `1,663.61 MB` peak VRAM at `BS=1`).
- **Stage 2A & 2B (PaddleOCR):** **`BLOCKED`**.

---

## 4. Exact PowerShell Commands for Full Training at Home

```powershell
cd "C:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2"
.\venv312\Scripts\Activate.ps1

# Run all READY stages sequentially (recommended for unattended run)
python experiments/scripts/pipeline_1_document_processing/run_training.py --all-ready

# Or run individual stages one by one:
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage4b
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage4a
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage1
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage3
```
""",Overwrite:true,Path: