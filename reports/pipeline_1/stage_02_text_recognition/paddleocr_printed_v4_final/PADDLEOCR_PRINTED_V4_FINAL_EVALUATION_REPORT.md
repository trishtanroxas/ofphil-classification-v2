# OFPHIL Pipeline 1 Stage 2 — PaddleOCR Printed V4 Final Evaluation Report

**Date:** 2026-12-12  
**Mode:** CPU-Only Identical-Condition Evaluation (Zero GPU usage, zero training, all checkpoints preserved)  
**GPU Status Verified:** `NVIDIA GeForce RTX 3050 Laptop GPU — 0 MiB / 4096 MiB (0%)` (100% released)

---

## 1. Checkpoint Provenance & Early-Stopping Investigation

- **Initialized From:** `models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/best_model.pdparams` (`ppocrv5_en_dict.txt`, `436` chars + `use_space_char=True` + CTC blank = `438` classes)
- **Training Dataset:** `data/processed/paddleocr_supplementary/printed_train_expanded_v4.txt` (`13,011` lines = `7,011` institutional + `6,000` fictional OFPHIL synthetic)
- **Preserved Checkpoints (`33.75 MB` each):** `best_accuracy.pdparams` (Epoch 4), `iter_epoch_18.pdparams`, `iter_epoch_19.pdparams`, `iter_epoch_30.pdparams`
- **Why `patience=5` Did Not Trigger Early Stopping:** Verified in `config.yml` (`epoch_num: 30`, `main_indicator: acc`): upstream PaddleOCR `tools/train.py` does not implement an early-stopping patience hook, so it ran all 30 epochs while saving `best_accuracy.pdparams` at Epoch 4.

---

## 2. Institutional Validation Comparison (`printed_val_ofphil_v4_verified.txt`, `n = 1,475`)

| Checkpoint | Raw Char Acc | Norm Char Acc | Raw CER | Norm CER | Raw WER | Norm WER | Raw Exact Match | Norm Exact Match | Norm Edit Sim |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `handoff_v7_baseline` | 85.29% | 86.35% | 0.1471 | 0.1365 | 0.3278 | 0.3135 | 63.19% | 64.20% | 89.10% |
| **`v4_ep04_best_acc` (★ Selected)** | **89.68%** | **90.39%** | **0.1032** | **0.0961** | **0.1990** | **0.1868** | **75.66%** | **76.81%** | **90.96%** |
| `v4_ep18_best_ned` | 90.11% | 91.09% | 0.0989 | 0.0891 | 0.2042 | 0.1914 | 73.76% | 75.59% | 91.44% |
| `v4_ep30_final` | 90.15% | 91.15% | 0.0985 | 0.0885 | 0.2032 | 0.1910 | 74.58% | 76.20% | 91.30% |

- **Selected Strictly on Validation (`main_indicator: acc`):** **`v4_ep04_best_acc`** (`models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams`) — highest validation Exact Match (`75.66%` raw / `76.81%` normalized) and lowest validation WER (`0.1990` raw / `0.1868` normalized).

---

## 3. Locked Printed Test Set Evaluation (`printed_test_locked.txt`, `n = 1,478` Verified)

| Metric | `handoff_v7_baseline` | **`v4_ep04_best_acc` (Selected)** | Absolute Gain |
| :--- | :---: | :---: | :---: |
| **Raw Character Accuracy** | 84.20% | **88.44%** | **+4.24%** |
| **Normalized Character Accuracy** | 85.38% | **89.31%** | **+3.93%** |
| **Raw CER** | 0.1580 | **0.1156** | **-0.0424** |
| **Normalized CER** | 0.1462 | **0.1069** | **-0.0393** |
| **Raw WER** | 0.3571 | **0.2309** | **-0.1262** |
| **Normalized WER** | 0.3351 | **0.2095** | **-0.1256** |
| **Raw Exact Match** | 58.59% | **74.29%** | **+15.70%** |
| **Normalized Exact Match** | 59.47% | **75.58%** | **+16.11%** |
| **Raw Norm Edit Similarity** | 87.22% | **89.93%** | **+2.71%** |
| **Normalized Edit Similarity** | 87.88% | **90.45%** | **+2.57%** |

---

## 4. Deliverables & Limitations

- **Metrics JSON:** `reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final/paddleocr_printed_v4_final_metrics.json`
- **Per-Sample Predictions (`1,478` rows):** `reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final/locked_test_predictions.csv`
- **Top-50 Error Analysis:** `reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final/locked_test_error_analysis_top50.csv`
- **300-DPI Learning Curves:** `reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final/paddleocr_printed_v4_learning_curves_300dpi.png`
- **300-DPI Test Comparison Chart:** `reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final/paddleocr_printed_v4_test_comparison_300dpi.png`
- **Limitations:** `printed_test_locked.txt` (`1,478` crops) is the existing institutional locked test split; CPU evaluation latency (`~568 ms/crop`) is much slower than GPU inference (`~13 ms/crop`).

---

## 5. Final Checkpoint Recommendation

**PROMOTE / USE `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams` (Epoch 4)** as the final OFPHIL Stage 2 Printed OCR specialist checkpoint (`+15.70%` raw exact match, `+4.24%` raw char accuracy, `-35.3%` relative WER reduction on the locked 1,478-crop test set).
