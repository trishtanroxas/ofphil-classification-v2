# TrOCR Training Execution Audit

- **Files Audited:** `run_training.py`, `train_trocr_printed.py`, `train_trocr_handwritten.py`, `trocr_common.py`.
- **Actual Optimizer Execution:** Confirmed — `run_trocr_training()` executes real `AdamW(lr=5e-6)` + linear warmup scheduler (`get_linear_schedule_with_warmup`) + gradient clipping (`1.0`) + gradient accumulation (`accum=8`) + CUDA AMP when invoked without `--dry-run`.
- **Why No Epoch Progress Was Visible Previously:**
  1. Running `--dry-run` returns immediately after printing the config summary.
  2. During full `trocr_printed` training (`5,584` train crops at `batch_size=1`), no intra-epoch step progress was printed before Epoch 1 completed, making the terminal appear stalled.
  3. `val_loss`, current `learning_rate`, `val_wer` (in stdout), `pytorch_peak_reserved_mb`, `oom_events`, and checkpoint `SHA-256` were not logged per epoch.
- **Dataset Protection Confirmed:** Document-level split (`split_by_document`, `seed=42`) keeps held-out test (`1,235` printed / `36` handwritten) completely untouched during training, validation, and checkpoint selection.
