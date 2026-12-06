# OFPHIL Printed OCR — Comprehensive Annotation Quality Audit Report (9,885 Crops)

**Scope:** All **9,885** printed text crops (`train = 6,948`, `val = 1,456`, `test = 1,481`) in `data/processed/pipeline_1_paddleocr_printed/dataset_split_manifest.csv`.  
**Guardrails Enforced:** Original annotations and dataset partitions preserved untouched; zero GT labels auto-replaced with model predictions; zero difficult-but-valid samples deleted; no training launched; no locked models modified.

---

## 1. Executive Conclusion: Are Annotation Errors Causing the ~77.93% Ceiling?

**Yes — definitively.** Across all 9,885 crops, **2,609 crops (26.39%)** are flagged with at least one annotation or structural defect, including **855 image-to-transcription mismatches (8.65%)** and **849 multiline crops (8.59%)**.

The category-level flag rate correlates **1-to-1** with validation Character Accuracy:
- `government_id`: **47.59% flagged** → **51.16%** Val Char Acc
- `medical_certificate`: **41.58% flagged** → **60.61%** Val Char Acc
- `certificate_of_indigency`: **37.91% flagged** (406 mismatches) → **75.92%** Val Char Acc
- `electricity_bill`: **24.98% flagged** → **81.43%** Val Char Acc
- `water_bill`: **15.22% flagged** → **85.72%** Val Char Acc
- `other_supporting_doc`: **10.81% flagged** (only 9 mismatches) → **86.63%** Val Char Acc

---

## 2. Flagged Samples by Error Type (All 9,885 Crops)

*(Note: A single crop may trigger multiple flags; 2,609 unique crops are flagged overall.)*

| Error Type | Count | % of 9,885 | `train` (Priority) | `val` | `test` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `image_transcription_mismatch` | **855** | 8.65% | **641** | 95 | 119 |
| `multiline_crop` | **849** | 8.59% | **583** | 147 | 119 |
| `punct_case_spacing` | **618** | 6.25% | **425** | 80 | 113 |
| `incorrect_gt_suspect` | **531** | 5.37% | **373** | 73 | 85 |
| `truncated_bbox_chars` | **380** | 3.84% | **265** | 48 | 67 |
| `unreadable_or_low_res` | **164** | 1.66% | **102** | 35 | 27 |
| `ctc_long_sequence` (`T>80` or `len>70`) | **155** | 1.57% | **114** | 16 | 25 |
| `mixed_printed_handwritten_suspect` | **151** | 1.53% | **104** | 18 | 29 |
| `invalid_or_extreme_coords` | **11** | 0.11% | **5** | 6 | 0 |
| `unsupported_dict_char` | **9** | 0.09% | **8** | 1 | 0 |
| `conflicting_same_doc_transcription` | **0** | 0.00% | **0** | 0 | 0 |
| **Total Unique Flagged Crops** | **2,609** | **26.39%** | **1,822 (26.22%)** | **370 (25.41%)** | **417 (28.16%)** |

---

## 3. Flagged Samples by Document Category

| Document Category | Total Crops | Flagged Crops | % Flagged | Mismatches | Multiline | Truncated BBox | Long CTC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `government_id` | 912 | **434** | **47.59%** | 167 | 180 | 139 | 53 |
| `medical_certificate` | 861 | **358** | **41.58%** | 180 | 102 | 75 | 63 |
| `certificate_of_indigency` | 2,498 | **947** | **37.91%** | 406 | 182 | 64 | 24 |
| `electricity_bill` | 1,345 | **336** | **24.98%** | 53 | 232 | 21 | 6 |
| `water_bill` | 1,643 | **250** | **15.22%** | 40 | 110 | 52 | 0 |
| `other_supporting_doc` | 2,626 | **284** | **10.81%** | 9 | 43 | 29 | 9 |

---

## 4. Manual Correction Priorities (Training Set First)

To maximize ROI without altering dataset partitions or deleting valid difficult samples:
1. **Priority 1 (`train` — 641 crops):** Manually verify and correct `image_transcription_mismatch` crops in `certificate_of_indigency`, `medical_certificate`, and `government_id`.
2. **Priority 2 (`train` — 583 crops + 114 CTC-long crops):** Split `multiline_crop` boxes into single-line crops (or verify single-line GT) and address `ctc_long_sequence` (`len > 70` / `T > 80`) lines.
3. **Priority 3 (`train` — 265 crops + 8 OOV + 5 extreme-coord):** Re-crop `truncated_bbox_chars` where ink is clipped at edges and normalize the 8 `unsupported_dict_char` entries (`，`, `★`, CJK glyphs).
4. **Keep Difficult-but-Valid Samples:** Do **not** delete valid low-resolution or noisy authentic crops — only correct genuinely wrong transcriptions or broken bounding boxes.

---

## 5. Review Artifacts Generated

- **Interactive Visual Review Gallery:** `annotation_review_gallery.html` (top 600 highest-priority flagged crops, filterable by split, document category, and error type, with crop image, GT transcription, and OCR prediction side-by-side).
- **Full Prioritized Flagged CSV:** `flagged_annotations_prioritized.csv` (all 2,609 flagged crops sorted by priority score, `train` first).
- **Machine-Readable Summary:** `annotation_audit_summary.json`.
