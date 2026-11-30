# Stage 4A — EfficientNetV2-S ID Forgery Dataset Repair & Verification Report

**Date:** 2026-11-30  
**Status:** **REPAIRED & VERIFIED (Training Not Launched — Awaiting Approval)**  
**Preservation Guarantee:** Existing checkpoints, original images, and all `1,195` original CSV rows were preserved untouched (timestamped backup created before repair).

---

## 1. Path Repair Summary

- **Timestamped Backup:** `data/interim/document_processing/ground_truth_annotations/backups/image_quality_authenticity_annotations_pre_stage4a_repair_20261130_203924.csv`
- **Repaired CSV:** `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv`
- **Paths Repaired (`supporting_docu/` → `physical/` verified on disk):** **`896`** rows (logged in `stage4a_path_repair_log.csv`). Zero paths guessed; zero labels modified.
- **Unmatched / Unverified `government_id` Records Flagged (`76` rows in `stage4a_unmatched_records_review.csv`):**
  - `2` missing `SYNTHETIC_MANIPULATED` draft files (`Fictional Citizen ID Cards on Table-1.png`, `Fictional Citizen ID Cards on Wood-6.png`) — preserved untouched for manual review.
  - `1` `NEEDS_VERIFICATION` record (`umi_p_002.jpg`) — preserved untouched (never auto-relabeled).
  - `73` duplicate/stale `scan/government_id/id_s_*.jpg` rows (missing `/photocopy/` subfolder; the `71` valid `scan/government_id/photocopy/id_s_*.jpg` rows are already included in the verified pool).

---

## 2. Corrected Stratified Group Split (`group_split_manifest_stage4a_id_forgery.csv`)

- **Total Verified Readable Stage 4A Images:** **`443`** (`0` unreadable; `100%` verified via `ImageOps.exif_transpose(Image.open(p))`)
  - `SYNTHETIC_MANIPULATED`: **`290`**
  - `AUTHENTIC`: **`153`** (`82` physical + `71` scan)
- **Grouping:** **`355`** atomic document-family components (unified by `parent_stem` `_p_`/`_s_` + exact `SHA-256` + EXIF-transposed `dHash <= 2`).
  - Mixed-class components: **`0`**
  - Cross-split SHA-256 duplicates: **`0`**
  - Cross-split `_p_`/`_s_` counterpart pairs: **`0`**
  - Cross-split EXIF-transposed `dHash <= 2` pairs: **`0`**

| Split | Total Images | Independent Groups | `AUTHENTIC` | `SYNTHETIC_MANIPULATED` | Share |
|---|---:|---:|---:|---:|---:|
| **Train** | `310` | `240` | `107` | `203` | `70.0%` |
| **Validation** | `67` | `58` | `23` | `44` | `15.1%` |
| **Held-Out Test (untouched)** | `66` | `57` | `23` | `43` | `14.9%` |
| **Total** | **`443`** | **`355`** | **`153`** | **`290`** | **`100.0%`** |

---

## 3. Training Script Guardrails Added

Updated `experiments/scripts/pipeline_1_document_processing/forgery_detection/train_efficientnetv2s_id.py`:
- Loads `group_split_manifest_stage4a_id_forgery.csv` directly when present.
- Enforces **hard binary-class guardrails** (`ValueError` abort if the overall dataset, `train` split, or `val` split lacks either `AUTHENTIC` or `SYNTHETIC_MANIPULATED`).
- Verified with `--dry-run` (no training launched).

---

## 4. Deliverables Created / Updated
1. Backup: `data/interim/document_processing/ground_truth_annotations/backups/image_quality_authenticity_annotations_pre_stage4a_repair_20261130_203924.csv`
2. Path Repair Log: `experiments/reports/pipeline_1_document_processing/stage4a_path_repair_log.csv`
3. Unmatched Records Review: `experiments/reports/pipeline_1_document_processing/stage4a_unmatched_records_review.csv`
4. Corrected Split Manifest: `data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4a_id_forgery.csv`
5. Guardrailed Training Script: `experiments/scripts/pipeline_1_document_processing/forgery_detection/train_efficientnetv2s_id.py`
6. This Report: `experiments/reports/pipeline_1_document_processing/stage4a_id_forgery_dataset_repair_report.md`
