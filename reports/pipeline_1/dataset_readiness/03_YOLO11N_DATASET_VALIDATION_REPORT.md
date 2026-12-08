# YOLO11n Dataset Validation Report (Corrected)

**Status:** **READY WITH LIMITATIONS**  
**Dataset Path:** `data/processed/pipeline1_final_v2/stage3_yolo11n/images`

- **Total Verified Images:** `689 / 689` (`Train = 478`, `Val = 107`, `Test = 104`), `0` missing/corrupt, `100%` genuine `.jpg` JPEG.
- **Bounding Box Labels:** `689 / 689` valid YOLO label files (`0` empty, `0` malformed lines; class counts: `0: 764`, `1: 395`, `2: 653`).
- **Leakage Audit:** `cross_sha256 = 0`, `cross_stem = 0`, **`cross_dhash_le_4 = 2`** perceptual near-duplicate pairs across splits (documented limitation; existing annotations and checkpoint preserved).
