# TrOCR Handwritten Dataset Synchronization & Filtering Audit

**Date:** 2026-11-30  
**Scope:** Strictly read-only audit of why `run_training.py --stage trocr_handwritten` currently loads only `247` training crops and `30` validation crops (`312` total across `52` documents).  
**Restrictions Honored:** Zero files, manifests, annotations, configs, or checkpoints modified; no training launched.

---

## 1. Executive Answer: Are the 247 Training Crops an Outdated Snapshot?

**No — the training script is NOT reading an outdated static export.**  
`experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml` reads the **live, latest** annotation CSVs directly on every run:
- `data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv` (`2,589,022` bytes, last modified **`2026-11-30 16:39:07`**)
- `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv` (`2,463,423` bytes, last modified **`2026-11-30 16:39:07`**)
- *(Note: `standardized/ocr_transcription_annotations.csv` is an older `2026-10-25` export and is **not** used by `trocr_handwritten.yaml`.)*

**Why only `247` train / `30` val (`312` total) crops are loaded:**  
The bottleneck is **strict multi-condition filtering in `load_verified_ocr_crops("handwritten", ...)`** (`experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py:137-171`), which requires **all** of the following simultaneously:
1. `is_ground_truth_verified == "True"`
2. `annotation_status == "completed"`
3. `box_type == "HANDWRITTEN_ENTRY"`
4. `text_modality == "handwritten"`
5. Non-empty `ground_truth_transcription` not starting with `[`
6. Valid `(file_name, box_id)` match in `text_detection_annotations.csv` (`w > 2, h > 2`) and image file present in `data/`

Because of these strict AND-conditions, **`1,031` out of `1,343` handwritten-tagged rows** in the live CSV are excluded!

---

## 2. Dataset Reconciliation Table

| Stage / Category | Rows (Regions) | Unique Documents | Notes |
|---|---:|---:|---|
| **Total `HANDWRITTEN_ENTRY` in `text_detection_annotations.csv`** | `327` | `59` | Latest live detection CSV (`2026-11-30 16:39:07`) |
| **Total `HANDWRITTEN_ENTRY` in `ocr_transcription_annotations.csv`** | `324` | `59` | `3` detection rows absent from OCR CSV |
| **Total `text_modality == "handwritten"` in OCR CSV** | `1,338` | `363` | Includes `pending`, `FORM_SECTION`, `SIGNATURE`, and empty rows |
| **Total Union (either `HANDWRITTEN_ENTRY` or `text_modality=="handwritten"`)** | **`1,343`** | **`363`** | Complete handwritten-tagged pool in live OCR CSV |
| **Total Valid Image Crops Loaded by TrOCR (`load_verified_ocr_crops`)** | **`312`** | **`52`** | Dynamic on-the-fly crops (no pre-exported static crop folder) |
| ↳ **Training Split (`70%` by document, `seed=42`)** | **`247`** | **`36`** | Used for optimizer updates |
| ↳ **Validation Split (`15%` by document, `seed=42`)** | **`30`** | **`7`** | Used for validation loss & CharAcc/CER/WER |
| ↳ **Held-Out Test Split (`15%` by document, `seed=42`)** | **`35`** | **`9`** | Untouched during training |
| **Total Excluded from Handwritten Pool (`1,343 - 312`)** | **`1,031`** | — | Breakdown below |

---

## 3. Exact Exclusion Breakdown (`1,031` Excluded Rows)

| Exclusion Reason (`trocr_common.py:151-170`) | Count | Assessment |
|---|---:|---|
| `annotation_status == "pending"` (not `"completed"`) | **`588`** | **Major bottleneck:** Newly annotated or unfinalized handwritten rows sitting in `pending` status |
| `ground_truth_transcription == ""` (empty) | `175` | Correctly excluded (no ground-truth text to train on) |
| `text_modality == "handwritten"` BUT `box_type == "FORM_SECTION"` | **`134`** | **Recoverable:** Verified, completed, non-empty handwritten text whose `box_type` was left as `FORM_SECTION` |
| Bracketed placeholder (`[signature]`, `[stamp]`, etc.) | `94` | Correctly excluded (non-text visual objects) |
| `box_type == "SIGNATURE"` (with `text_modality == "handwritten"`) | `35` | Correctly excluded (signatures are not OCR text) |
| `box_type == "HANDWRITTEN_ENTRY"` BUT `text_modality == "printed"` | **`5`** | **Recoverable:** Verified `HANDWRITTEN_ENTRY` rows whose `text_modality` column still says `printed` |
| Missing image file / missing in `det_csv` / tiny bbox (`<=2px`) | `0` | Clean — zero broken image paths or missing boxes among verified rows |

---

## 4. Key Findings & Recommendations (Before TrOCR Retraining)

1. **No stale export file exists:** `trocr_common.py` crops directly from the live `ground_truth_annotations/*.csv` files (`2026-11-30 16:39:07`).
2. **Up to `139` verified, completed handwritten crops are immediately recoverable** without re-annotating a single image:
   - `134` rows with `text_modality == "handwritten"`, `is_ground_truth_verified == "True"`, `annotation_status == "completed"`, and valid text, excluded solely because `box_type == "FORM_SECTION"`.
   - `5` rows with `box_type == "HANDWRITTEN_ENTRY"` excluded solely because `text_modality == "printed"`.
3. **Up to `588` additional handwritten-tagged rows** are excluded because `annotation_status == "pending"`. Auditing which of those `588` rows already have clean, verified transcriptions (vs. blank/unverified) could substantially expand the handwritten training set beyond `247` crops.
4. **Recommendation:** Before launching TrOCR optimization experiments, approve a read-only audit of the `134` (`FORM_SECTION` + `handwritten`) and `588` (`pending`) rows to determine how many clean handwritten crops can be legitimately included.
