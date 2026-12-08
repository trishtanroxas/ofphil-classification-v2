# PaddleOCR Dataset Validation Report (Corrected)

**Status:** **READY**  
No destructive document-level preprocessing applied to OCR text crops.

## 1. Printed Text Recognition (`data/processed/pipeline_1_paddleocr_printed`)
- **Disk PNGs:** `10,930` | **Labeled Crops (`train_list.txt`, `val_list.txt`, `test_list.txt`):** `9,885` (`Train = 6,948`, `Val = 1,456`, `Test = 1,481`).
- **Integrity:** `0` missing files, `0` empty transcriptions, `100%` genuine PNG (`9,885/9,885`).
- **Leakage Audit:** `cross_sha256 = 0`, `cross_source_group = 0`.

## 2. Handwritten Text Recognition (`data/processed/pipeline_1_paddleocr_handwritten_v1`)
- **Disk PNGs:** `734` | **Labeled Crops (`train_list.txt`, `val_list.txt`, `test_list.txt`):** `680` (`Train = 498`, `Val = 99`, `Test = 83`).
- **Integrity:** `0` missing files, `0` empty transcriptions, `100%` genuine PNG (`680/680`).
- **Leakage Audit:** `cross_sha256 = 0`, `cross_source_group = 0`.
