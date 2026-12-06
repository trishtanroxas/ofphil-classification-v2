# PaddleOCR Printed Text Recognition — Read-Only Diagnostic Audit

## Executive Summary (Root Causes)
1. **Dataset Discrepancy (9,732 vs 9,885 crops):** The final training script read from the legacy pre-extracted crop directory (`data/processed/pipeline_1_paddleocr_printed/`, **9,885 crops: 6,948 train / 1,456 val / 1,481 test**) rather than the newer cleaned manifest (`data/processed/pipeline1_final_v2/stage2a_paddleocr_printed/manifest_printed_v2_clean.csv`, **9,732 rows: 6,749 train / 1,316 val / 1,667 test**), because `manifest_printed_v2_clean.csv` references full-page raw images rather than pre-extracted text crops.
2. **Why V3, V4, and Final_Best Produced Identical Metrics (`CER=0.2799`, `CharAcc=0.7201`, `Exact=0.6347`):**
   - `Retained_V4` was initialized from `Retained_V3` and did not improve validation CER over `V3` (see parameter diff table below).
   - `Final_Best` was initialized from `Retained_V4` and selected at **Epoch 1** (`phase1_head_only`, `head_lr=1e-5`, `weight_decay=1e-4`), where parameter updates were too small to alter greedy CTC argmax decoding (`1478/1481` = **99.80%** identical predictions to V4).
   - Meanwhile, `Final_Last` (Epoch 11) *did* update parameters across unfrozen blocks, confirming gradients and optimizer steps were active, but `head_lr=1e-5` / `backbone_lr=2e-6` with `min_delta=0.0003` could not escape the V3/V4 local plateau before early stopping triggered at Epoch 11.
3. **Checkpoint Loading Verified:** Every model loaded its own distinct checkpoint file (verified via SHA-256 hashes and raw prediction diffs: `Pretrained` vs `Final_Best` differed on `463/1481` test samples).

## Checkpoint Parameter-Level Differences
| Comparison | Changed Tensors | Total Common | Max Abs Diff | Mean Abs Diff (Changed) |
|---|---:|---:|---:|---:|
| Retained_V3 vs Retained_V4 | 0 | 968 | 0.000000e+00 | 0.000000e+00 |
| Retained_V4 vs Final_Best | 28 | 968 | 1.011649e-07 | 2.340105e-09 |
| Retained_V4 vs Final_Last | 29 | 968 | 1.112698e-06 | 2.300417e-08 |
| Final_Best vs Final_Last | 29 | 968 | 1.011533e-06 | 2.074704e-08 |
| Pretrained_en_PP-OCRv5 vs Retained_V3 | 53 | 968 | 3.325751e+03 | 1.257623e+01 |


## Raw Prediction Agreement on Held-Out Test Set (`n = 1481`)
- `Retained_V3` vs `Retained_V4`: **1481/1481** (100.00%) identical predictions
- `Retained_V4` vs `Final_Best`: **1478/1481** (99.80%) identical predictions
- `Pretrained` vs `Final_Best`: **1018/1481** (68.74%) identical predictions

## OCR Error Breakdown on Held-Out Test Set (`n = 1481`)
```json
{
  "exact_match": 940,
  "substitution_or_deletion": 388,
  "long_sequence_gt40": 142,
  "low_resolution_crop": 10,
  "empty_prediction": 1
}
```

## Leakage & Historical Exposure Disclosure
- `data/processed/pipeline_1_paddleocr_printed/` has **0 cross-split source_doc overlap** (`leakage_free_verified = True`).
- However, the `1,481` test crops in `pipeline_1_paddleocr_printed/` were previously evaluated during V2, V3, and V4 runs (historical test-set exposure). Future optimization should be benchmarked on a freshly extracted, leak-free split from `manifest_printed_v2_clean.csv` (`9,732` rows, after resolving its 14 cross-split source overlaps and 46 unverified rows).
