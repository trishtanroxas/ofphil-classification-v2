# OFPHIL — Complete Certificate of Indigency Reannotation & Alignment Report

- **Dataset Scope**: `authentic/certificate_of_indigency` (60 documents, 1,400 bounding boxes)
- **Completed**: 2026-12-04 11:23:09

## 1. Root Cause of Cross-Document Contamination
- `text_detection_annotations.csv` and `ocr_transcription_annotations.csv` had 1:1 `(file_name, box_id)` alignment (`0` missing join keys, `0` label mismatches), confirming the contamination originated in the source annotations (transcriptions copied/swapped across `ind_p_041`–`ind_p_057`, e.g., `ind_p_044.jpg` ↔ `ind_p_045.jpg`).
- Our earlier scan missed `ind_p_044.jpg` boxes 11 & 13 because of its `conf >= 0.80` filter. Removing the confidence cutoff and scanning all 1,124 text boxes caught all **53** remaining `sim < 0.60` mismatches across 3 visual contact sheets (`full_alignment_sheets/mismatch_sheet_1..3.png`).

## 2. Final Verified Counts

| Metric | Count |
|---|---:|
| Documents audited | **60** |
| Existing bounding boxes audited | **1,400** (1,124 text + 276 non-text) |
| Total visually verified actual transcription corrections | **85** (25 Batch 1 + 29 Batch 2 + 30 Batch 3 cross-doc/visual fixes) |
| Unicode normalization corrections (`en_dict.txt`) | **24** |
| Visually verified semantic class corrections | **9** (5 prior + 4 Batch 3) |
| Printed/handwritten box-type corrections | **3** H→P (+ 4 non-text alignments; 93 heuristic P→H reverted) |
| Unresolved annotations (excluded from clean export, preserved in CSV) | **33** (29 ambiguous multiline + 4 `INVALID_CROP`) |
| **Final Printed recognition samples** | **1045** |
| **Final Handwritten recognition samples** | **54** |
| **Final Total clean recognition samples** | **1099** |

## 3. Data-Loss Prevention
- Added atomic CSV writes (`_atomic_write_csv` via temp file + `os.replace`) in `backend/app/services/annotator_service.py` to prevent concurrent CSV truncation.
