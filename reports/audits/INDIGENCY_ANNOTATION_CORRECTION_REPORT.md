# OFPHIL — Certificate of Indigency Final Annotation Correction & Export Report

- **Dataset Scope**: `authentic/certificate_of_indigency` (60 documents, 1,400 bounding boxes)
- **Finalized**: 2026-12-04 10:58:32

## 1. Reconciled Audit Counts (Traceable to Unique `annotation_id`s)

- **EasyOCR high-confidence discrepancy scan** (`conf >= 0.80, sim < 0.85`): **88** candidates.
  - **20** of those 88 were visually verified & corrected in Batch 1 (`discrepancy_top20.png`), leaving `88 - 20 = 68` candidates.
  - **5** additional typos were visually caught on the `printed_to_handwritten_sample20.png` sheet (`ind_p_005.jpeg` boxes 1, 3, 5; `ind_p_006.jpeg` boxes 1, 5; EasyOCR `conf < 0.80`), giving `20 + 5 = 25` Batch 1 actual transcription fixes.
  - In Batch 2, all **68** remaining EasyOCR discrepancy candidates + **4** empty boxes (**72 total**) were visually inspected across `review_sheet_1.png`–`review_sheet_4.png`:
    - **29** more actual transcription errors visually verified & corrected directly.
    - **39** visually confirmed as already accurate GT (EasyOCR word-order scramble or single-char OCR error — GT preserved).
    - **4** empty boxes visually confirmed as `INVALID_CROP` (tiny empty background/border clicks with no text).
- **Total visually verified actual transcription corrections**: `25 + 29 = 54`
- **Total Unicode normalization corrections (`en_dict.txt`)**: `24`
- **Total visually verified semantic class corrections**: `5` (`signatory_title`→`signatory_name` ×2, `address`→`marital_status` ×1, `date_issue`→`issuing_authority` ×1, `document_title`→`signatory_title` ×1)
- **Total printed/handwritten box-type corrections**: `3` H→P (93 unverified heuristic P→H flips reverted) + `4` non-text box-type alignments

## 2. Actual Multiline OCR Recognition Dataset Export

Executed `multiline_line_split.py` and exported clean, rectified, `en_dict.txt`-validated single-line recognition crops:

- **Before split (total recognition text boxes)**: 1124
- **After split — Printed exported (`pipeline_1_paddleocr_printed/indigency_verified_export/rec_gt.txt`)**: 882
- **After split — Handwritten exported (`pipeline_1_paddleocr_handwritten_v1/indigency_verified_export/rec_gt.txt`)**: 51
- **Multiline crops aligned & split**: 0
- **Multiline crops with unaligned single-line GT (held for manual alignment, not guessed)**: 187

## 3. Final Dataset Readiness Breakdown (1,124 Text Recognition Boxes + 276 Non-Text Visual Elements)

| Readiness Status | Count |
|---|---:|
| `VERIFIED_READY` (exported to clean recognition dataset) | **933** |
| `REQUIRES_MANUAL_REVIEW` (excluded from clean export, original preserved) | **187** |
| `EXCLUDED_UNREADABLE` | **0** |
| `INVALID_CROP` (4 empty background/border boxes, original preserved) | **4** |
| Non-text visual elements (`SEAL`, `SIGNATURE`, `LOGO`, `STAMP`, `THUMBMARK`) | **276** |

## 4. Visual Contact Sheets & Deliverables

- `comparison_previews/verified_corrections_before_after.png`
- `comparison_previews/exported_recognition_crops_sample.png`
- `comparison_previews/review_sheet_1.png` through `review_sheet_4.png`
- `INDIGENCY_DATASET_READINESS.csv`
- `INDIGENCY_TRANSCRIPTION_CORRECTIONS.csv`
- `INDIGENCY_CLASS_CORRECTIONS.csv`
- `INDIGENCY_TEXT_TYPE_CORRECTIONS.csv`
- `INDIGENCY_REMAINING_MANUAL_REVIEW.csv`
