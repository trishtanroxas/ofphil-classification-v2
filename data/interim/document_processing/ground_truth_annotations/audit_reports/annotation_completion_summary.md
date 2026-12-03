# Pipeline 1 — Annotation Completion Summary

**Date:** 2026-11-29  

| Metric | Count |
| :--- | :---: |
| Existing annotations preserved (`text_detection_annotations.csv`) | **5,162** |
| New annotations completed in this audit-only pass | **0** |
| Genuinely missing annotations remaining (`missing_annotations_queue.csv`) | **369** |
| Physical image files / Unique SHA-256 images | **825 / 794** |
| Verified `AUTHENTIC` images (human-signed) | **0** *(235 marked `NEEDS_VERIFICATION`)* |
| `UNVERIFIED` synthetic/manipulated candidates (`fake/`) | **590** |
| Audited `SIGNATURE` / `STAMP_OR_SEAL` boxes | **481 / 85** |
| Available pixel-level manipulation masks | **0** |

**Training Readiness Verdict:** **NOT READY** for final authenticity classification or pixel-level forgery localization until human verification completes `authenticity_ground_truth.csv`, the `31` SHA-256 duplicate groups are reviewed, and pixel-level masks are created for manipulated samples.
