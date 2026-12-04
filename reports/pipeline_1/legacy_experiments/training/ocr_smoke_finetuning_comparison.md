# OCR Smoke Fine-Tuning Comparison — Printed vs. Handwritten (Updated)

**Date:** 2026-11-30  
**Models:** `microsoft/trocr-base-printed` (Printed) & `microsoft/trocr-base-handwritten` (Handwritten) — separate pretrained PyTorch models replacing blocked PP-OCRv6 (which lacks trainable `.pdparams` weights).

---

## 1. Printed Text Recognition (`microsoft/trocr-base-printed`, `n_val = 16`)

| Metric | Pretrained Baseline | After 1-Epoch Fine-Tuning |
|---|---:|---:|
| **Character Accuracy** | **`33.25%`** | `0.00%` (LR repetition drift) |
| **CER** | `0.6675` | `1.4539` |
| **WER** | `0.7846` | `2.0462` |
| **Exact Match Accuracy** | **`25.00%`** | `0.00%` |

## 2. Handwritten Text Recognition (`microsoft/trocr-base-handwritten`, `n_val = 16`)

| Metric | Pretrained Baseline | After 1-Epoch Fine-Tuning |
|---|---:|---:|
| **Character Accuracy** | **`28.84%`** | `0.00%` (LR repetition drift) |
| **CER** | `0.7116` | `2.2302` |
| **WER** | `1.0000` | `2.3433` |
| **Exact Match Accuracy** | `0.00%` | `0.00%` |

## 3. Summary & Next Steps
- **Blank Collapse Resolved:** `0/16` empty predictions in both Printed and Handwritten pipelines.
- **Pretrained Baseline Verified:** `33.25%` Character Accuracy (`25.00%` Exact Match) on Printed; `28.84%` Character Accuracy on Handwritten.
- **Fine-Tuning Hyperparameter Adjustment Needed:** `lr = 5e-5` without warmup caused decoder repetition (`317` / `591` insertions) in 1 epoch; lower to `lr = 5e-6` with linear warmup before full training.
