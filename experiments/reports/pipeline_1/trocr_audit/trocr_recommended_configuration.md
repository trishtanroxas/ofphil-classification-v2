# Recommended TrOCR Printed & Handwritten Training Configuration

Preserves existing verified hyperparameters (no full training launched):

| Parameter | Printed (`microsoft/trocr-base-printed`) | Handwritten (`microsoft/trocr-base-handwritten`) |
|---|---|---|
| Dataset Splits (Train / Val / Test) | `5,584 / 1,215 / 1,235` | `231 / 47 / 36` |
| Learning Rate | `5e-6` (preserved) | `5e-6` (preserved) |
| Encoder Freezing | `freeze_encoder: true` (preserved) | `freeze_encoder: true` (preserved) |
| Batch Size / Grad Accum | `1` / `8` (effective `8`, 4 GB VRAM safe) | `1` / `8` (effective `8`, 4 GB VRAM safe) |
| Precision | CUDA AMP + Decoder Gradient Checkpointing | CUDA AMP + Decoder Gradient Checkpointing |
| Best Checkpoint Metric | Validation `character_accuracy_pct` (+ `val_loss`, `CER`, `WER`, `Exact Match`) | Validation `character_accuracy_pct` (+ `val_loss`, `CER`, `WER`, `Exact Match`) |
| Output Directory | `experiments/checkpoints/pipeline_1/stage2_trocr_printed/` | `experiments/checkpoints/pipeline_1/stage2_trocr_handwritten/` |

**Awaiting your explicit approval before launching any new TrOCR training run.**
