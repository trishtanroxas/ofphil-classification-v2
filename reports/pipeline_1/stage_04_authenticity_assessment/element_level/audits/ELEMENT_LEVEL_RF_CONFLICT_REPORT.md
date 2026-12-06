# Element-Level Random Forest (Stage 4C) — Branch & Version Conflict Report

## Branch Conflict Summary
- **Active branch (`master`)** already has `origin/annotations/oswegh` and `origin/tope` merged.
- **No unresolved Git merge conflicts** exist across branches for Stage 4C files.

## Identified Component Duplications / Gaps
1. **Stage 4C Training & Feature Extraction Scripts:**
   - Canonical target directory `experiments/scripts/pipeline_1_document_processing/stage_04_authenticity_assessment/element_level/` (`dataset_preparation/`, `segmentation_masks/`, `feature_extraction/`, `random_forest/`) is currently scaffolded and ready for implementation; no trained Stage 4C Random Forest checkpoint exists yet (`Proposed` status).
2. **Legacy Stage 4C Siamese Config vs Proposed Element-Level RF:**
   - Legacy `stage4c_siamese_signature.yaml` was archived to `experiments/archive/configs/legacy_siamese/stage4c_siamese_signature.yaml` to avoid conflict with the proposed Element-Level Random Forest.
3. **Unverified Element Masks vs Cleaned Masks on Disk:**
   - `data/processed/stage4c_element_level/stage4c_deduplicated_unique_manifest.csv` is the **recommended authoritative manifest** (`1884` unique elements, `1797` queued for manual element-level verification).
   - Untracked raw mask PNGs in `data/interim/document_processing/element_masks/` were previously cleaned; regenerate or verify against `stage4c_deduplicated_unique_manifest.csv` before feature extraction.
