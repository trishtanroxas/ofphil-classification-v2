# Pipeline 1 — Ground-Truth Annotation & Dataset Audit Report

**Audit Date:** 2026-11-29  
**Scope:** Read-only audit of `data/raw/supporting document/supporting_docu/` and `data/interim/document_processing/ground_truth_annotations/`  

## 1. Physical vs. Unique Image Counts
- **Total Physical Image Files:** `825` (`0` corrupted/unreadable)
- **Unique Images (SHA-256):** `794`
- **Exact Duplicate Groups (SHA-256):** `31` (`31` extra duplicate files — preserved, not deleted; see `dataset_duplicate_report.csv`)

## 2. Government ID Inventory Discrepancy Investigation
- **Physical files in `authentic/government_id/*`:** `82` total (`photocopy: 72`, `philid: 4`, `passport: 3`, `license: 2`, `umid: 1`)
- **Unique SHA-256 documents in `authentic/government_id/*`:** `81`
- **Exact SHA-256 overlap between `photocopy` (72) and `philid/passport/license/umid` (10):** **`0` files** — confirming the 10 individual ID subfolder files are physically separate files from the 72 photocopy records (no exact-hash double-counting).

## 3. Signature & Stamp Annotation Audit
- **Total `SIGNATURE` boxes audited:** `481`
- **Total `STAMP_OR_SEAL` boxes audited:** `85`
- **Coordinate out-of-bounds boxes:** `5`

## 4. Missing Annotations Queue
- **Genuinely unannotated images (0 existing boxes):** `369` / `825` (see `missing_annotations_queue.csv`)
- **Images with existing annotations preserved:** `456` / `825`

## 5. Forgery Localization & Annotator Limitation
- **Pixel-level manipulation masks (`*mask*.png`):** `0`
- **Annotator (`frontend/src/app/annotator/page.tsx`):** Supports rectangular bounding boxes only (no polygon or PNG mask export).
