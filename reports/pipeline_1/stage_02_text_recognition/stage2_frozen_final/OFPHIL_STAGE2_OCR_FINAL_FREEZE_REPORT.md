# OFPHIL Pipeline 1 Stage 2 OCR — Final Freeze, Verification & Chapter 4 Report

**Date:** 2026-12-12  
**Status:** **`FROZEN_READY_FOR_INTEGRATION`**  
**Frozen Config:** `configs/stage2_paddleocr_frozen_production_ready.yaml`  
**Verification Data:** `reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_ocr_frozen_verification.json`

---

## 1. Frozen Stage 2 Architecture & Checkpoint Verification

| Specialist | Retained Model | Frozen Checkpoint Path | SHA-256 |
|---|---|---|---|
| **Stage 2A (Printed)** | PaddleOCR V4 Fine-Tuned (`best_accuracy`) | `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams` | `5c1dfc3933566c12676958cf1d249005e97dde5bb641f85c5db58de19a1ae2b4` |
| **Stage 2B (Handwritten)** | Official Pretrained `en_PP-OCRv5_mobile_rec` | `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams` | `e25c9536f39791dfbd2f005f7e0fbbc2652d35b79bae999740059d93fec8e950` |

### Official Pretrained vs. Handoff V7 Handwritten Equality Audit
- **SHA-256 Comparison:** Distinct container hashes (`e25c9536...` vs. `d2dace34f0e0dccc7d89b478e0f2440fb0133f55488c77c34835454422649fd8`) due to re-serialization during Handoff V7 packaging.
- **Loaded Tensor Audit:** `968 / 968` identical parameter keys; **`max_abs_diff = 0.0`** across all loaded tensors (`2` tensors differed only in signed-zero/serialization representation with `0.0` numerical difference).
- **Prediction Equality:** **`83 / 83` (100.0%)** byte-for-byte identical predictions on the locked handwritten test set (`handwritten_test_locked.txt`), confirming that Handoff V7 Handwritten is functionally identical to the official pretrained `en_PP-OCRv5_mobile_rec` checkpoint.

---

## 2. Audit of Prior Evaluation Discrepancy & Overwritten Morning Checkpoint

1. **Previous Baseline Evaluation Discrepancy:** Earlier handwritten baseline evaluations used differing dataloader/length configurations (`max_text_length` / `drop_last` / batching), which produced inconsistent sample coverage and non-comparable metrics. All final Stage 2B candidate comparisons were re-executed under identical, deterministic CPU conditions (`max_text_length=80`, `batch_size=1`, `drop_last=False`, `shuffle=False`, 100% coverage on `98/98` val and `83/83` locked test).
2. **Overwritten Morning FP32 Checkpoint:** `models/pipeline_1/stage_02_ocr/staging_v4_handwritten_ofphil_only_fp32/best_accuracy.pdparams` was overwritten by the afternoon FP32 run (`2026-12-12 15:10:13`), replacing the morning `09:20:06` checkpoint in the same directory. Because the afternoon FP32 model scored `12.24%` validation Exact Match (and `v4_run3_best` scored `14.29%`) versus `17.35%` for the official pretrained model, retaining the official pretrained checkpoint is strictly superior and unaffected by the overwrite.

---

## 3. Final Locked Test Evaluation Tables (`n = 1,561` Samples)

### Table 3.1 — Exact Aggregated Edit Distances & Counts (Locked Test Set)

| Subset | Samples (`n`) | Raw Char ED / GT Chars | Norm Char ED / GT Chars | Raw Word ED / GT Words | Norm Word ED / GT Words | Raw Exact Matches | Norm Exact Matches | Norm NED Sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Printed V4 (Stage 2A)** | `1,478` | `1,995 / 17,252` | `1,844 / 17,252` | `627 / 2,716` | `569 / 2,716` | `1,098` | `1,117` | `1,336.9074` |
| **Handwritten Official (Stage 2B)** | `83` | `579 / 1,135` | `571 / 1,135` | `150 / 190` | `148 / 190` | `26` | `27` | `52.7293` |
| **Combined Stage 2 (Locked Test)** | **`1,561`** | **`2,574 / 18,387`** | **`2,415 / 18,387`** | **`777 / 2,906`** | **`717 / 2,906`** | **`1,124`** | **`1,144`** | **`1,389.6367`** |

### Table 3.2 — Final Raw & Normalized OCR Metrics (Locked Test Set)

| Subset | `n` | Raw Char Acc | Norm Char Acc | Raw CER | Norm CER | Raw WER | Norm WER | Raw Exact Match | Norm Exact Match | Raw NED | Norm NED |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Printed V4 (Stage 2A)** | `1,478` | `88.44%` | **`89.31%`** | `0.1156` | **`0.1069`** | `0.2309` | **`0.2095`** | `74.29%` | **`75.58%`** | `89.93%` | **`90.45%`** |
| **Handwritten Official (Stage 2B)** | `83` | `48.99%` | **`49.69%`** | `0.5101` | **`0.5031`** | `0.7895` | **`0.7789`** | `31.33%` | **`32.53%`** | `61.78%` | **`63.53%`** |
| **Combined Stage 2 (All Locked)** | **`1,561`** | **`86.00%`** | **`86.87%`** | **`0.1400`** | **`0.1313`** | **`0.2674`** | **`0.2467`** | **`72.01%`** | **`73.29%`** | **`88.43%`** | **`89.02%`** |

### 300-DPI Evaluation Figures
- `reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_ocr_final_metrics_comparison_300dpi.png`
- `reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_ocr_selection_justification_300dpi.png`

---

## 4. Privacy & Clinical Safety Guardrails

- **No External Transmission:** Google Cloud Vision fallback is **strictly disabled** (`google_cloud_vision_enabled: false`, `external_document_transmission_allowed: false`). Patient documents remain 100% local unless a separate institutional authorization and privacy evaluation is formally approved.
- **Non-Punitive OCR Failure Handling:** OCR recognition failures or low-confidence extractions **never** automatically indicate document forgery (Stage 4) or patient ineligibility (Pipeline 2). Unrecognized or low-confidence fields are surfaced for Medical Social Worker (MSW) review.

---

## 5. Chapter 4 Interpretation (Ready for Thesis Inclusion)

Across all `1,561` locked institutional test crops (`1,478` printed and `83` handwritten), the frozen hybrid Stage 2 OCR configuration achieved an aggregated **Normalized Character Accuracy of `86.87%`** (`CER = 0.1313`, `2,415` character edits over `18,387` ground-truth characters), **Normalized Word Error Rate of `0.2467`** (`717` word edits over `2,906` ground-truth words), **Normalized Exact Match of `73.29%`** (`1,144 / 1,561`), and **Normalized Edit Distance Similarity (NED) of `89.02%`**.

Disaggregating by script modality demonstrates the empirical necessity of a hybrid specialist design. For printed institutional documents (`n = 1,478`), domain-specific fine-tuning of `PP-OCRv5_mobile_rec` (Stage 2A V4) substantially outperformed both the Handoff V7 baseline (`59.47%` Norm EM) and the official pretrained model (`70.37%` Norm EM), reaching **`89.31%` Normalized Character Accuracy**, **`75.58%` Normalized Exact Match**, and **`90.45%` Normalized NED**. Conversely, for handwritten medical fields (`n = 83`), fine-tuning on limited institutional handwriting (`485` crops) or domain-shifted prose (`IAM`) degraded validation exact match (`12.24%–14.29%`) relative to the official pretrained `en_PP-OCRv5_mobile_rec` model (`17.35%` validation EM; **`49.69%` Normalized Character Accuracy**, **`32.53%` Normalized Exact Match**, and **`63.53%` Normalized NED** on the locked test set). Retaining the fine-tuned V4 checkpoint for printed text and the official pretrained checkpoint for handwriting maximizes end-to-end recognition fidelity while preserving strict local-only privacy (Google Cloud Vision disabled) and ensuring that illegible handwriting triggers human MSW review rather than false forgery or ineligibility flags.
