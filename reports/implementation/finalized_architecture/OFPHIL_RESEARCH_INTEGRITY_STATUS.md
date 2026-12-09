# OFPHIL Research Integrity & Leakage Verification Status
**Date**: 2026-12-08
- **Stage 4A v3 (493) & Stage 4B v4 (650)**: Verified 0 train/val, 0 train/test, and 0 val/test path overlap.
- **Seeded Application Records (`doc-001`..`doc-006`)**: Strictly excluded from formal ML metrics.
- **Pipeline 2 Part B (916 unified records)**: 119 unique authentic patients, 133 authentic encounters, 783 synthetic derivatives -> requires Patient-Level Stratified 10-Fold CV so authentic patients and their synthetic derivatives never cross folds.
- **Pre-Retraining Requirement**: Before any approved retraining of SBERT+RF or PaddleOCR Handwritten, run automated exact/near-duplicate and patient-group separation verification on the locked split.
