# TrOCR Learning-Rate Scheduler Order Audit

**Date:** 2026-11-30  
**File Audited:** `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py` (`run_trocr_training`)

## Exact Root Cause
- Under FP16 CUDA AMP, `GradScaler.step(opt)` **skips** calling `optimizer.step()` whenever an `inf`/`NaN` gradient overflow occurs (common in early Transformer decoder steps), and reduces its scale factor (`new_scale < old_scale`).
- Previously, `sched.step()` was called unconditionally immediately after `scaler.update()`, causing PyTorch to emit `UserWarning: Detected call of lr_scheduler.step() before optimizer.step()` and prematurely advancing the warmup schedule.

## Fix Implemented
- Record `old_scale = scaler.get_scale()` before `scaler.step(opt)` and `scaler.update()`.
- Call `sched.step()` **only** when `(not use_amp) or (scaler.get_scale() >= old_scale)`.
- Replaced `(len(tr_loader) // accum + 1)` with `math.ceil(len(tr_loader) / accum)` for exact step counting (`231` samples, `BS=1`, `accum=8` → `29` steps/epoch, `580` total steps, `116` warmup steps reaching exact `5e-6` peak).
