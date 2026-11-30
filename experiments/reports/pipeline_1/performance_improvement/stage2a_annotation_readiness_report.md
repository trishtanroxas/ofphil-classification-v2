# Stage 2A — Text Detection Annotation Readiness Report

**Date:** 2026-11-30  
**Status:** **`BLOCKED`**

## Findings
- `0` full-page text-detection polygon annotations exist on disk.
- Existing `rec_gt_*.txt` manifests (`15,043 / 3,536 / 2,778`) are line-level recognition crops and must NOT be substituted for full-page detection annotations.

## Required Annotation Format & Preparation Plan
1. Export full-page 4-point word/line polygons in PaddleOCR `det_gt_train.txt` / `det_gt_val.txt` JSON-line format:
   `relative/path/to/image.jpg\t[{"transcription": "TEXT", "points": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]}]`
2. Apply document-level `SHA-256` + `dHash` grouped splitting before training.
3. Install official PaddleOCR `tools/train.py` with trainable DBNet `.pdparams` weights.
