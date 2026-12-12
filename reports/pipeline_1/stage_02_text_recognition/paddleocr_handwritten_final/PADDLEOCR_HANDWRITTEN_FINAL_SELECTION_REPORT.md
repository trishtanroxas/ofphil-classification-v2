# OFPHIL Pipeline 1 Stage 2B — PaddleOCR Handwritten Final Selection & Evaluation Report

**Date:** 2026-12-12  
**Mode:** CPU-Only Identical-Condition Final Selection (Zero additional training; all checkpoints preserved)

---

## 1. Overwrite Check & Checkpoint Inventory

- **Afternoon Overwrite Confirmed:** `staging_v4_handwritten_ofphil_only_fp32/best_accuracy.pdparams` has timestamp `2026-12-12 15:10:13`, confirming the afternoon FP32 run overwrote the `09:20:06` morning checkpoint in the same directory.
- **Valid Checkpoints Inventoried (`70.07 MB` each):**
  1. `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams` (`2026-12-08 20:56:11`)
  2. `models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model.pdparams` (`2026-12-11 21:19:32`)
  3. `models/pipeline_1/stage_02_ocr/staging_v4_handwritten_optimized_run3/best_accuracy.pdparams` (`2026-12-12 08:56:24`)
  4. `models/pipeline_1/stage_02_ocr/staging_v4_handwritten_ofphil_only_fp32/best_accuracy.pdparams` (`2026-12-12 15:10:13`)

---

## 2. Institutional Validation Comparison (`handwritten_val_ofphil_98_verified.txt`, `n = 98/98`, 100% Coverage)

| Checkpoint | Raw Char Acc | Norm Char Acc | Raw CER | Norm CER | Raw WER | Raw Exact Match | Norm Exact Match | Raw NED | Norm NED |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`official_pretrained` (★ Selected)** | **39.44%** | **40.11%** | **0.6056** | **0.5989** | **0.8123** | **17.35%** | **17.35%** | **45.34%** | **45.81%** |
| `handoff_v7_baseline` *(identical)* | 39.44% | 40.11% | 0.6056 | 0.5989 | 0.8123 | 17.35% | 17.35% | 45.34% | 45.81% |
| `v4_run3_best` | 35.59% | 38.38% | 0.6441 | 0.6162 | 0.8697 | 14.29% | 14.29% | 43.33% | 45.27% |
| `v4_ofphil_fp32_best` | 32.74% | 33.60% | 0.6726 | 0.6640 | 0.9004 | 12.24% | 12.24% | 37.37% | 38.02% |

- **Selected Strictly on Validation Exact Match:** **`official_pretrained`** (`models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`, tied identically with `handoff_v7_baseline` at `17.35%` EM / `45.81%` norm NED).

---

## 3. Locked Handwritten Test Set Evaluation (`handwritten_test_locked.txt`, `n = 83/83`, 100% Coverage)

| Metric | Raw | Normalized |
| :--- | :---: | :---: |
| **Sample Coverage** | `83 / 83` (100%) | `83 / 83` (100%) |
| **Character Accuracy (`1 - CER`)** | **48.99%** | **49.69%** |
| **CER** | **0.5101** | **0.5031** |
| **WER** | **0.7895** | **0.7789** |
| **Exact Match (`acc`)** | **31.33%** | **32.53%** |
| **Normalized Edit Similarity (NED)** | **61.78%** | **63.53%** |

---

## 4. Final Stage 2 Production Configuration

- **Stage 2A (Printed Specialist):** `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams` (Epoch 4 — **`89.31%`** Norm Char Acc, **`75.58%`** Norm Exact Match on `1,478` locked test crops; beats official pretrained across all metrics).
- **Stage 2B (Handwritten Specialist):** `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams` (**`49.69%`** Norm Char Acc, **`32.53%`** Norm Exact Match, **`63.53%`** Norm NED on `83` locked test crops), paired with the existing optional Google Cloud Vision fallback for difficult handwritten medical fields.
- **Scientific Justification:** Fine-tuning on limited handwritten samples (`485` institutional crops) or domain-shifted IAM prose (`3,500` lines) degraded validation exact match (`12.24%–14.29%` vs. `17.35%`). Retaining the official pretrained PP-OCRv5 Mobile model for handwriting while deploying the fine-tuned V4 model for printed text is empirically justified by validation selection.
