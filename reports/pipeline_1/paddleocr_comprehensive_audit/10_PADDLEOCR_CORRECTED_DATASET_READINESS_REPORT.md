# OFPHIL — PaddleOCR Corrected Line-Level Dataset Readiness Report

**Date**: 2026-12-08  
**Execution Mode**: CPU-only (2 threads; YOLO11s GPU training undisturbed; no training started).  
**Original Lossless PNGs**: 100% preserved untouched (no JPEG conversion, no deletion, no fabricated transcriptions).

---

## 1. Versioned Line-Level Datasets Created
1. **Printed**: `data/processed/pipeline_1_paddleocr_printed_line_v2/` (`train_list.txt`, `val_list.txt`, `test_list.txt`, `flagged_multiline_or_ctc_invalid.csv`, `line_v2_audit.json`)
2. **Handwritten**: `data/processed/pipeline_1_paddleocr_handwritten_line_v2/` (`train_list.txt`, `val_list.txt`, `test_list.txt`, `flagged_multiline_or_ctc_invalid.csv`, `line_v2_audit.json`)

## 2. Exact CTC Alignment Audit & Corrected Distributions (`H=48`, `W_max=640`, `stride=8`, `T_max=80`)
Minimum required CTC time steps computed as `len(text) + consecutive_repeated_chars` vs aspect-ratio-preserving `avail_steps = min(640, scaled_w) // 8`:

| Dataset | Partition | Original | Valid Single-Line (`line_v2`) | CTC-Invalid Flagged | Suspected Multiline | Invalid CTC After Correction |
|---|---|---:|---:|---:|---:|---:|
| **Printed** | Train | 6,948 | **6,253** | 695 | 12 | **0** |
| **Printed** | Val | 1,456 | **1,334** | 122 | 3 | **0** |
| **Printed** | Test | 1,481 | **1,346** | 135 | 1 | **0** |
| **Printed Total** | — | **9,885** | **8,933** | **952** (`9.6%`) | **16** | **0** |
| **Handwritten** | Train | 498 | **395** | 103 (`20.7%`) | 22 | **0** |
| **Handwritten** | Val | 99 | **85** | 14 | 2 | **0** |
| **Handwritten** | Test | 83 | **77** | 6 | 0 | **0** |
| **Handwritten Total** | — | **680** | **557** | **123** (`18.1%`) | **24** | **0** |

- **Root Cause Confirmed**: **`20.7%` of handwritten training samples (`103/498`)** and **`10.0%` of printed training samples (`695/6,948`)** exceeded available CTC time steps at `H=48, W_max=640, stride=8`, directly causing the `loss ≈ 64.15` plateau under native PaddlePaddle `CTCLoss` without `zero_infinity=True`.
- **Dataset Independence**: All valid single-line samples retain their exact original parent-document partition (`0` cross-split SHA-256 overlaps, `0` cross-split parent-document overlaps, `100%` original holdout preserved).

## 3. Proposed Fine-Tuning Configuration (`venv_paddle`, RTX 3050 4 GB VRAM)
- **Architecture**: Existing PP-OCRv5 English Mobile Recognition (`en_PP-OCRv5_mobile_rec`), 98-char `ofphil_printed_dict.txt` (`0` OOV).
- **Preprocessing**: Aspect-ratio-preserving height `48 px` with right-padding up to `W_max = 640`, lossless PNG input.
- **Loss & Optimization**: Native PaddlePaddle `CTCLoss` on `line_v2` (`0` invalid CTC alignments), `AdamW` (`lr = 5e-4`, cosine decay), `batch_size = 16`, conservative OCR augmentation (no flips), early stopping on **Validation CER** (with WER & Exact Match supplementary).
- **Deployment**: Export best checkpoint to static inference model for `venv_paddle` bridge (`~13 ms` latency).
- **Verdict**: **READY FOR FINE-TUNING** once YOLO11s, EfficientNetV2-S Option C2, and ResNet-50 JPEG Q95 GPU runs complete.


---

## 4. Actual PP-OCRv5 Tensor Stride & Flagged Sample Recovery Verification (CPU-Only)
- **Actual Forward Pass (`venv_paddle`, CPU)**:
  - `[1, 3, 48, 320]` → `[1, 40, 438]` (`stride = 8.00`)
  - `[1, 3, 48, 640]` → `[1, 80, 438]` (`stride = 8.00`)
  - `[1, 3, 48, 960]` → `[1, 120, 438]` (`stride = 8.00`)
- **Why `952` Printed & `123` Handwritten Were Previously Flagged**: Narrow/tightly-cropped single words had `scaled_w // 8 < min_ctc_steps`, whereas right-padding to `W_max = 640` provides a full **`T = 80` CTC time steps** (and `T = 120` at `W_max = 960`).
- **Verified Recovery Counts (Zero Fabricated Labels, Zero Deletions)**:
  - **Printed (`952` flagged)**: **`834` recovered** at padded `W=640` (`9,767 / 9,885 = 98.8%` valid) + **`85` extra recovered** at padded `W=960` (`9,852 / 9,885 = 99.7%` valid); only **`33`** true multiline/`>120`-step samples remain excluded for review.
  - **Handwritten (`123` flagged)**: **`84` recovered** at padded `W=640` (`641 / 680 = 94.3%` valid) + **`12` extra recovered** at padded `W=960` (`653 / 680 = 96.0%` valid); only **`27`** true multiline/`>120`-step samples remain excluded for review.
- **Final Fine-Tuning Readiness Verdict**: **READY** — right-padded `W_max = 640` (`T = 80`) or `W_max = 960` (`T = 120`) with `CTCLoss` recovers **94.3%–99.7%** of all samples with guaranteed finite CTC alignment, queued after YOLO11s, EfficientNetV2-S Option C2, and ResNet-50 JPEG Q95 complete.
