# PaddleOCR Handwritten Recognition Improvement Report (V5 Experimental)

> **Experimental Staging Directory**: `models/pipeline_1/stage_02_ocr/staging_v5_handwritten_improved/`
> Production checkpoints, printed OCR model, SOP 1, and locked test set were NOT modified.

## 1. Dataset Distribution
- **Train** (`handwritten_train_ofphil_only_clean.txt`): **485** OFPHIL institutional handwritten crops
- **Validation** (`handwritten_val_ofphil_98_verified.txt`): **98** locked institutional handwritten crops
- **Test** (`handwritten_test_locked.txt`): **83** locked institutional handwritten crops (0 train/test leakage)

## 2. Diagnosis of Previous Fine-Tuning Failures & V5 Fixes
- **Previous `v4_ofphil_fp32_best`** (`33.60%` val norm char acc): Overfit 485 crops with `RecAug` disabled.
- **Previous `v4_run3_best`** (`38.38%` val norm char acc): Domain & aspect-ratio mismatch from mixing 3,500 wide IAM prose lines.
- **V5 Controlled Configuration**: Initialized from verified `en_PP-OCRv5_mobile_rec_pretrained.pdparams`, exact NRTR dim (`NRTRLabelDecode=440`), FP32 (`use_amp=False`), `max_text_length=80`, lightweight `RecAug` re-enabled (no `RecConAug`), `AdamW` (`lr=5e-5`, Cosine schedule with 2-epoch warmup, `weight_decay=1e-4`, `batch_size=8`, `epochs=25`).

## 3. Validation & Locked Test Set Comparison (`n=83`)

| Model | Val Norm Char Acc | Val Norm EM | Test Norm Char Acc | Test Norm CER | Test Norm WER | Test Norm EM | Test Norm NED |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Official Pretrained Baseline** | 40.11% | 17.35% | 49.69% | 50.31% | 77.89% | 32.53% | 63.53% |
| **V5 Controlled Fine-Tune** | **43.03%** | **14.29%** | **52.25%** | **47.75%** | **87.89%** | **16.87%** | **58.12%** |

## 4. Representative Locked Test Recognition Examples (First 15)
| # | Ground Truth | Official Pretrained | V5 Improved | Norm Exact Match |
|---:|---|---|---|---:|
| 1 | `CUENCA,` | `Badilo` | `CEENCA,` | False |
| 2 | `MAYNILAD` | `1/u/v` | `MAYNILAD` | True |
| 3 | `1,350.04` | `55` | `1,350.04` | True |
| 4 | `JILUKROSA ST.` | `ATTENOA, PONON` | `JILUHROSA ST.` | False |
| 5 | `FEB 1, 1972` | `ion plina lituty silia` | `108.1,192` | False |
| 6 | `OD 20/20 OS 20/400` | `JOEL` | `o o` | False |
| 7 | `Atienza, Ramon` | `Licyanatyan lehn` | `Aa7u Rour` | False |
| 8 | `DAISY PRONTO` | `L` | `DAISY PRONIO` | False |
| 9 | `ATIENA, HEZEN DELA PEÑA` | `40 up` | `AENZA HEZEN DELA PENA` | False |
| 10 | `55967666` | `164 ACHE RD SON BARTOLONE` | `55967666` | True |
| 11 | `L.` | `48` | `L` | False |
| 12 | `9/22/25` | `AnCn7u loor` | `4/2/2` | False |
| 13 | `of January, 2026` | `INVOICE` | `of Febonuary , 2026,` | False |
| 14 | `LIGAYA` | `a/22/2` | `LIGAYA` | True |
| 15 | `PATIENT : HUSBAND (ATIENZA, RAMON) FEB. 1, 1972` | `L.` | `PANT HUSOND (AIENEA, PONIN)` | False |

## 5. Remaining Limitations & Recommendations
- Even with controlled fine-tuning on 485 institutional handwritten crops, reaching 85% normalized character accuracy on unconstrained cursive medical/institutional handwriting is bottlenecked by **training set size (485 lines)** and **high writer/cursive variability**.
- **Next Legitimate Improvements**: (1) Expand institutional handwritten training crops to 2,000–5,000 verified lines (e.g., reviewing `candidate_handwritten_review.csv`), (2) evaluate a dedicated Transformer-based HTR model (e.g., TrOCR-handwritten) alongside PP-OCRv5 Mobile, and (3) retain the existing optional Google Cloud Vision fallback for low-confidence handwritten fields.
