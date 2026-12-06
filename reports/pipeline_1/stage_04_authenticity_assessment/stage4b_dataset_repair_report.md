# Stage 4B — Dataset Repair & Leakage Prevention Report

**Date:** 2026-11-30  
**Status:** **REPAIRED & VERIFIED (Training Not Launched — Awaiting Approval)**

---

## 1. Final PASS / FAIL Verification Checklist

| # | Verification Check | Result | Verified Evidence |
|---|---|---:|---|
| 1 | Timestamped backups created before repair | **PASS** | `image_quality_authenticity_annotations_pre_stage4b_repair_20261130_205134.csv` & `group_split_manifest_stage4b_corrected_pre_repair_20261130_205134.csv` |
| 2 | All manifest paths exist and images decode | **PASS** | **`670 / 670`** images decoded via `ImageOps.exif_transpose(Image.open(p)).convert("RGB")` (`0` unreadable) |
| 3 | Both classes represented in train, val, and test | **PASS** | Train `209/260`, Val `45/56`, Test `45/55` (`AUTHENTIC` / `SYNTHETIC_MANIPULATED`) |
| 4 | Zero cross-split document-family (`_p_`/`_s_`) leakage | **PASS** | **`0`** cross-split `_p_`/`_s_` counterpart pairs (reduced from `73`) |
| 5 | Zero cross-split duplicate / near-duplicate leakage | **PASS** | **`0`** cross-split SHA-256 duplicates, **`0`** cross-split EXIF `dHash <= 2` pairs (reduced from `72`), **`0`** mixed-class groups |
| 6 | Corrected manifest actually loaded by training script | **PASS** | `train_efficientnetv2s_documents.py --dry-run` confirmed `using_group_split_manifest: true` |
| 7 | Held-out test data untouched during training/selection | **PASS** | `test` (`100` images, `79` groups) excluded from `df_tr` and `df_va` |
| 8 | Per-epoch `training_history.json` persistence & checkpoint backup | **PASS** | Flushes `training_history.json` every epoch; automatically backs up pre-existing `best_model.pth` before overwriting |

---

## 2. Corrected Stage 4B Stratified Group Split (`group_split_manifest_stage4b_corrected.csv`, `seed=42`)

| Split | Total Images | Atomic Groups | `AUTHENTIC` | `SYNTHETIC_MANIPULATED` | Share |
|---|---:|---:|---:|---:|---:|
| **Train** | `469` | `254` | `209` | `260` | `70.0%` |
| **Validation** | `101` | `80` | `45` | `56` | `15.1%` |
| **Held-Out Test (untouched)** | `100` | `79` | `45` | `55` | `14.9%` |
| **Total** | **`670`** | **`413`** | **`299`** | **`371`** | **`100.0%`** |

---

## 3. Deliverables Created / Updated
1. **Timestamped Backups:** `data/interim/document_processing/ground_truth_annotations/backups/image_quality_authenticity_annotations_pre_stage4b_repair_20261130_205134.csv` and `group_split_manifest_stage4b_corrected_pre_repair_20261130_205134.csv`
2. **Path Repair Log:** `experiments/reports/pipeline_1_document_processing/stage4b_path_repair_log.csv` (`0` new stale paths; `524` non-ID paths already repaired in Stage 4A pass)
3. **Corrected Stage 4B Split Manifest:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4b_corrected.csv`
4. **Updated Training Script:** `experiments/scripts/pipeline_1_document_processing/forgery_detection/train_efficientnetv2s_documents.py`
5. **This Report:** `experiments/reports/pipeline_1_document_processing/stage4b_dataset_repair_report.md`

**Stopped as instructed — Stage 4B is now leakage-free and READY FOR TRAINING upon your explicit approval.**
