# OFPHIL Pipeline 1 Stage 2 — DBNet-Based Dual-Branch PaddleOCR Integration & Evaluation Report

**Date:** 2026-12-12  
**Status:** **`DUAL_BRANCH_INTEGRATED_IN_BRIDGE`** *(Frozen checkpoints preserved untouched; Google Cloud Vision disabled; no additional training)*

---

## 1. Integrated Stage 2 Architecture

1. **Text Detection (`PP-OCRv5_mobile_det`, Official Pretrained DBNet):**
   - Preserves `PPLCNetV3` (`scale=0.75`), `RSEFPN` (`out_channels=96`), `DBHead` (`k=50`), and `DBPostProcess`.
   - Executed in [paddleocr_bridge.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/paddleocr_bridge.py) inside isolated `venv_paddle`.
2. **Per-Crop Non-Training Script Router ([ocr_script_router.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/ocr_script_router.py)):**
   - Evaluates each detected text-box crop independently, supporting **mixed printed and handwritten fields within a single document** (never assumes all medical fields are handwritten or all ID fields are printed).
   - Uses interpretable stroke-geometry features (`diag_grad_ratio`, `cc_height_cv`, `baseline_std_norm`) with an explicit **`uncertain`** deadband (`0.42–0.58`).
3. **Frozen Dual-Branch Recognition ([paddleocr_bridge.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/paddleocr_bridge.py)):**
   - **Stage 2A (Printed):** `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams`
   - **Stage 2B (Handwritten):** `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`
   - Preserves `PP-OCRv5_mobile_rec` architecture, character dictionary, CTC decoding, and downstream spatial reading-order sorting (`ocr_reading_order.py`).

---

## 2. Independent Non-Training Script Router Evaluation (Zero Test-Set Tuning)

Evaluated via `scripts/evaluation/evaluate_stage2_script_router.py` (`stage2_script_router_eval.json`):

| Split | `n` (`Printed / HW`) | Overall Acc | Decided-Only Acc | Uncertain Rate | Printed Prec / Rec / F1 | Handwritten Prec / Rec / F1 | Macro F1 | Confusion Matrix (`TN / FP / FN / TP`) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Validation** | `1,554` (`1,456 / 98`) | `83.78%` | `89.38%` | `16.99%` | `94.86% / 87.43% / 90.99%` | `13.68% / 29.59% / 18.71%` | `54.85%` | `1,273 / 183 / 69 / 29` |
| **Locked Test** | `1,564` (`1,481 / 83`) | `83.25%` | `88.66%` | `17.14%` | `95.05% / 86.83% / 90.76%` | `7.58% / 19.28% / 10.88%` | `50.82%` | `1,286 / 195 / 67 / 16` |

- **Honest Limitation:** While the zero-training visual router preserves high printed precision (`95.05%`) and flags `17.14%` of ambiguous crops as `uncertain`, its handwritten recall is low (`19.28%`) under severe class imbalance (`1,481:83`). Achieving high handwritten recall without false-routing printed text would require a lightweight trained binary crop classifier (deferred pending researcher approval).

---

## 3. Six-Part End-to-End Evaluation Coverage & Missing Requirements

| # | Evaluation Dimension | Status | Verified Result / Missing Requirement |
|---|---|---|---|
| **1** | **DBNet Text Detection** (`PP-OCRv5_mobile_det`) | **`NOT AVAILABLE (GT Missing)`** | Zero independent full-document human-annotated text polygon GT files exist in `data/`. Standalone script ready at `scripts/evaluation/evaluate_stage2_dbnet_detection.py`. |
| **2** | **Printed vs. Handwritten Routing** | **`EVALUATED`** | Locked test (`n=1,564`): `83.25%` Acc (`88.66%` decided-only), `90.76%` Printed F1, `10.88%` HW F1, `17.14%` uncertain. |
| **3** | **Printed Text Recognition** (Stage 2A V4) | **`EVALUATED (Cropped)`** | Locked test (`n=1,478`): `89.31%` Norm Char Acc, `75.58%` Norm EM, `90.45%` Norm NED. |
| **4** | **Handwritten Text Recognition** (Stage 2B Official) | **`EVALUATED (Cropped)`** | Locked test (`n=83`): `49.69%` Norm Char Acc, `32.53%` Norm EM, `63.53%` Norm NED. |
| **5** | **Complete Detection-to-Recognition OCR** | **`PENDING FULL-DOC GT`** | **Important:** The `86.87%` combined cropped-text accuracy (`n=1,561`) is **recognition-only** and must **not** be reported as end-to-end OCR accuracy. |
| **6** | **Downstream Document Field Extraction** | **`PENDING FULL-DOC GT`** | Requires paired full-document GT fields to separate missing detections, routing errors, transcription errors, and regex/field association errors. |

### Full-Document Text Polygon Annotation Plan (To Unlock Evaluations #1, #5, #6)
1. **Sample Size:** Annotate `60` locked full-page institutional documents (`10` per document class: Medical Abstract, Certificate of Indigency, Hospital Bill/SOA, Barangay Clearance, Government ID, Prescription/Lab).
2. **Annotation Schema:** Human-drawn 4-point text polygons + ground-truth transcription + `script_type` (`printed` | `handwritten`) + `field_key` (e.g., `patient_name`, `date_issued`, `diagnosis`, `amount_due`). Never bootstrap GT from `PP-OCRv5_mobile_det` outputs.
3. **Evaluation Execution:** Run `scripts/evaluation/evaluate_stage2_dbnet_detection.py --gt-json <annotated.json>` to measure Precision, Recall, Hmean @ IoU 0.50, mean polygon IoU, and latency, followed by end-to-end field extraction error attribution.

---

## 4. Safeguards & Integration Readiness
- **Frozen Checkpoints Preserved:** Zero modification to `staging_v4_printed_final/best_accuracy.pdparams` or `pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`.
- **Privacy:** `google_cloud_vision_enabled: False` enforced; zero external document transmission.
- **Clinical Safety:** OCR failures or `uncertain` script flags route to MSW verification and never indicate forgery or patient ineligibility.
