# OFPHIL — Certificate of Indigency Missing Bounding Boxes Recovery Report

- **Generated**: 2026-12-04 11:12:01
- **Intact Backups Restored From**:
  - Detection CSV: `text_detection_annotations_20261204_110745.csv` (13,335 total rows across all categories)
  - OCR CSV: `ocr_transcription_annotations_20261204_110751.csv` (13,260 total rows across all categories)
- **Pre-Recovery Snapshot Preserved**: `backups/snapshot_before_recovery_*`

## 1. Exact Root Cause

Backup timeline forensic analysis (`backups/text_detection_annotations_*.csv`):
- `10:44:55` (pre-audit backup): **13,335** total rows, **1,400** `authentic/certificate_of_indigency` rows, `ind_p_024.jpeg` = **28** boxes.
- `11:06:49` – `11:07:45` (after all automated indigency correction scripts completed at `11:03`): **13,335** total rows, **1,400** indigency rows, `ind_p_024.jpeg` = **28** boxes (100% intact).
- `11:07:51` → `11:08:00` → `11:08:40`: A concurrent/partial CSV overwrite truncated `text_detection_annotations.csv` from **13,335** → **7,313** → **567** → **8,947** rows (and `ocr_transcription_annotations.csv` to **10,100** rows), causing `26` indigency documents (including `ind_p_024.jpeg`, which dropped from 28 → 3 boxes) and other categories to lose rows.

## 2. Recovery Summary (All 60 `authentic/certificate_of_indigency` Documents)

| Metric | Count |
|---|---:|
| Total documents audited | **60** |
| Original bounding boxes (pre-audit) | **1400** |
| Broken bounding boxes (before recovery) | **908** |
| Total missing bounding boxes detected | **534** |
| Total bounding boxes recovered | **534** |
| Final restored bounding boxes | **1400** |
| Unrecoverable records | **0** |
| Documents passing `svc.get_boxes()` load check | **60 / 60** |
| `ind_p_024.jpeg` box count (before → restored → loaded) | **3 → 28 → 28** |
| Re-merged transcription / class corrections | **2 transcription, 0 class** (all prior verified corrections preserved) |

## 3. Deliverables Generated

- `INDIGENCY_BEFORE_AFTER_BOX_COUNTS.csv` (all 60 documents)
- `INDIGENCY_MISSING_ANNOTATIONS_AUDIT.csv` (26 affected documents)
- `INDIGENCY_ANNOTATION_RECOVERY_REPORT.md`
