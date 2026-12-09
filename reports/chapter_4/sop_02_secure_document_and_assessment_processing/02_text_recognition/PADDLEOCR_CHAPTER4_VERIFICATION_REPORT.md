# PaddleOCR Chapter 4 SOP 2 — Verified Figures, Metrics, and Dataset Reconciliation

## 1. Discrepancy Resolution: `9,885` vs. `9,732` Printed Text Crops
- **`9,885` crops** (`data/processed/pipeline_1_paddleocr_printed/`: `6,948` train / `1,456` val / `1,481` test): Legacy V1–V4 printed OCR dataset used to train and evaluate **PaddleOCR Printed V3/V4** (`en_PP-OCRv5_mobile_rec`).
- **`9,732` crops** (`reports/pipeline_1/dataset_prep_v2/PIPELINE1_OCR_ELIGIBILITY_REPORT.md`, `755` independent source groups): Newly cleaned **Pipeline 1 V2 eligible printed OCR corpus**, created by strictly excluding `1,407` non-text elements (`SIGNATURE`, `SEAL`, `LOGO`, `STAMP`, `THUMBMARK`, `CHECKBOX`), `204` empty/null text regions, and `2` unreadable markers from the `12,362` registry-matched OCR rows (`-153` net difference relative to `9,885` due to removing non-text/empty/duplicate crops).
- **Important Disclosure:** Existing Printed V4/V3 evaluation metrics were measured on the `9,885`-crop split (`n=1,481` test), **not** on the newly cleaned `9,732`-crop V2 corpus.

## 2. Verified Dataset Counts & Evaluation Metrics
| Model | Dataset Split | CER | WER | Char Acc | Norm Char Acc | Exact Match | Latency |
|---|---|---:|---:|---:|---:|---:|---:|
| **Printed V4 (=V3 Best, Ep 0/14)** | Full Test ($n=1,481$; Train `6,948` / Val `1,456`) | 0.2799 | 0.4430 | 72.01% | 73.95% | 63.47% | 43.60 ms |
| **Printed V4 (=V3 Best)** | 200-Sample Benchmark ($n=200$) | 0.1695 | 0.3139 | 83.05% | 83.34% | 84.50% | 44.34 ms |
| **Handwritten V1 (Best Ep 10/20)** | Test ($n=83$; Train `498` / Val `99`) | 0.4661 | 0.8211 | 53.39% | 56.19% | 28.92% | 126.21 ms |
| **Handwritten Pretrained Baseline** | Test ($n=83$) | 0.4863 | 0.8158 | 51.37% | 53.45% | 30.12% | 12.98 ms |

## 3. Latest Printed Fine-Tuning Diagnostic Audit
- **Printed V4 (`paddleocr_printed_rec_v4_config.yaml`):** Initialized from V3 best (`val_cer = 0.2247`), unfroze `blocks6` (`lr=2e-6`) + head (`lr=1e-5`), locked all BatchNorm layers in `eval()`. Training ran `7` epochs (`patience=7`), but `val_cer` degraded (`0.2504–0.2709`), so `best_epoch = 0` retained V3 weights.
- **Printed V5 (`paddleocr_v5_printed_ofphil.yml`):** Native PaddleOCR `SVTR_LCNet` (`MultiHead`: CTC+NRTR) terminated during Epoch 1 (step 400); no checkpoint saved.
- **Status:** Both printed and handwritten PaddleOCR models remain **EXPERIMENTAL** pending clean V2-corpus retraining.
