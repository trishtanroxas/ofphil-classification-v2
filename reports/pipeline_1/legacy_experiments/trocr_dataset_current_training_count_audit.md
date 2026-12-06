# TrOCR Dataset Current Training Count Audit (Read-Only)

**Date:** 2026-11-30  
**Mode:** Strictly read-only. Counts established via live execution of `load_verified_ocr_crops()` and `split_by_document()` in `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py`. Zero files, manifests, annotations, configs, or checkpoints were modified.

---

## 1. Summary Table

| Model | Total Valid Crops | Train | Validation | Test | Unique Documents |
|---|---:|---:|---:|---:|---:|
| **TrOCR Printed** | `9,906` | `7,001` | `1,403` | `1,502` | `1,064` (`744 / 159 / 161`) |
| **TrOCR Handwritten** | `607` | `440` | `85` | `82` | `96` (`67 / 14 / 15`) |

---

## 2. TrOCR Handwritten — Exact Counts & Exclusions (`seed=42`)

- **Total handwritten-tagged pool (`box_type==HANDWRITTEN_ENTRY` OR `text_modality==handwritten`):** `1,835` records
- **Total verified & completed in pool:** `1,246` records
- **Total valid handwritten crops loaded by `trocr_common.py`:** **`607`** (`96` unique documents)
  - **Train:** `440` crops (`67` docs)
  - **Validation:** `85` crops (`14` docs)
  - **Held-Out Test:** `82` crops (`15` docs)
- **Crops per document:** `min = 1`, `median = 5.0`, `mean = 6.32`, `max = 17`
- **Excluded records (`1,228` total):**
  - `annotation_status == "pending"`: `588`
  - Empty transcription: `263`
  - Bracketed placeholder (`[signature]`, `[stamp]`, etc.): `202`
  - `box_type == "FORM_SECTION"` (printed text with stale `text_modality=handwritten`): `134`
  - `box_type == "SIGNATURE"`: `35`
  - `box_type == "HANDWRITTEN_ENTRY"` with `text_modality == "printed"`: `5`
  - `is_ground_truth_verified != "True"`: `1`

---

## 3. TrOCR Printed — Exact Counts & Exclusions (`seed=42`)

- **Total printed-tagged pool (`box_type in {FORM_SECTION, TABLE_CELL}` OR `text_modality==printed`):** `11,464` records
- **Total verified & completed in pool:** `10,769` records
- **Total valid printed crops loaded by `trocr_common.py`:** **`9,906`** (`1,064` unique documents)
  - **Train:** `7,001` crops (`744` docs)
  - **Validation:** `1,403` crops (`159` docs)
  - **Held-Out Test:** `1,502` crops (`161` docs)
- **Crops per document:** `min = 1`, `median = 9.0`, `mean = 9.31`, `max = 45`
- **Excluded records (`1,558` total):**
  - `annotation_status == "pending"`: `686`
  - Bracketed placeholder: `353`
  - Empty transcription: `139`
  - `text_modality == "handwritten"` (stale modality on `FORM_SECTION`): `134`
  - Missing image file: `122`
  - Missing in `text_detection_annotations.csv`: `67`
  - Non-text box types (`STAMP_OR_SEAL`: `21`, `CHECKMARK_OR_CHECKBOX`: `18`, `HANDWRITTEN_ENTRY`: `5`): `44`
  - `is_ground_truth_verified != "True"`: `9`

---

## 4. Dataset Source Breakdown (Original vs. Synthetic Kept Separate)

| Model | Authentic Physical (`_p_`) | Authentic Scan (`_s_`) | Authentic Uploaded/Capture | Synthetic (`_f_` / `fake`) |
|---|---|---|---|---|
| **TrOCR Printed** | `2,603` crops (`232` docs) | `1,698` crops (`180` docs) | `0` crops (`0` docs) | `5,605` crops (`652` docs) |
| **TrOCR Handwritten** | `312` crops (`52` docs) | `295` crops (`44` docs) | `0` crops (`0` docs) | `0` crops (`0` docs) |

---

## 5. Dataset Integrity Verification

1. **Live CSVs Used (No Static Export):** Both `trocr_printed.yaml` and `trocr_handwritten.yaml` read the live `data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv` and `text_detection_annotations.csv` directly (latest mtime: **`2026-11-30 19:38:44`**). Recently added `_s_` scan annotations are **automatically included** by the loader.
2. **Document-Level Splitting & Counterpart Leakage Warning:**
   - `split_by_document()` splits by exact `file_name` (`seed=42`).
   - **CRITICAL FINDING:** Because physical (`_p_`) and scanned (`_s_`) counterparts of the same underlying document have different filenames (e.g., `med_p_005.jpg` vs. `med_s_005.jpg`), **`17` physical/scan counterpart pairs cross train/val/test splits in TrOCR Handwritten** and **`78` counterpart pairs cross splits in TrOCR Printed**. Grouping by counterpart base stem (`_p_`/`_s_` unified) is required before the next training run to prevent cross-split leakage.

---

## 6. Training History vs. Current Dataset Discrepancy

| Model | Latest `training_history.json` | Epochs Completed | Best Checkpoint / Metric | Matches Latest CSV (`19:38:44`)? |
|---|---|---:|---|---|
| **TrOCR Handwritten** | `2026-11-30 17:55:28` (`stage2_trocr_handwritten/`) | `20` | Epoch `15` (`CharAcc = 18.89%`, `CER = 0.8111`) | **NO (Outdated)** — trained on `312` physical-only crops (`247` train); live CSV now has **`607`** crops (`440` train) |
| **TrOCR Printed** | Not found in `stage2_trocr_printed/` | `0` | None | **N/A** (no completed full run logged in `stage2_trocr_printed/`) |
