# TrOCR Epoch Logging Implementation Report

Updated `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py` (`run_trocr_training`):

- **Intra-Epoch Progress:** Prints `running_train_loss` and `lr` every 25% of steps (`flush=True`).
- **Epoch-Level Summary:** Logs `epoch / total_epochs`, `train_loss`, `val_loss`, `learning_rate`, `Character Accuracy (%)`, `CER`, `WER`, `Exact Match (%)`, `elapsed_s`, `batch_size`, `oom_events`, and full GPU VRAM snapshot (`dedicated_vram_total_mb`, `dedicated_vram_free_mb`, `pytorch_peak_allocated_mb`, `pytorch_peak_reserved_mb`) to both stdout and `training_history.json`.
- **Text Normalization:** Consistent `normalize_ocr_text()` (case-sensitive, punctuation-preserving, whitespace-collapsed).
- **Checkpoint Integrity:** Saves best checkpoint by validation `character_accuracy_pct` into separate `stage2_trocr_printed/best_model` and `stage2_trocr_handwritten/best_model` directories and records `best_checkpoint_sha256`.
