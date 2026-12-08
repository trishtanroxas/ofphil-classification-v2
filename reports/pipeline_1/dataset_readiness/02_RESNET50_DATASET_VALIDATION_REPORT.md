# ResNet-50 Dataset Validation Report (Corrected)

**Status:** **READY WITH LIMITATIONS**  
**Manifest:** `data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv`  
**Active Backend Checkpoint:** `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/best_model.pt`

- **Root Cause of Prior "1,254 Missing" Error:** The previous audit scanned `data/processed/pipeline1_final_v2/stage1_resnet50/` for image files, which only holds the CSV manifest. Resolving the manifest's `file_path` column directly against repo root (`data/raw/supporting document/physical/...`) located **1,254 / 1,254** images (`missing = 0`, `corrupt = 0`).
- **Partitions:** `Train = 878`, `Val = 171`, `Test = 205` (`Total = 1,254`).
- **Actual File Encodings:** `889 JPEG` (`806 .jpg`, `83 .jpeg`) + `365 PNG` (`.png`), `0` extension–encoding mismatches.
- **Leakage Audit:** `cross_sha256 = 0`, `cross_group = 0`, **`cross_dhash_le_4 = 13`** perceptual near-duplicate pairs across splits (documented limitation; no retraining performed).
