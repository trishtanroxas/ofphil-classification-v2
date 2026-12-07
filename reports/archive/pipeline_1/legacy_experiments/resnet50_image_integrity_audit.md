# ResNet-50 Image Integrity Audit Report

**Date:** 2026-11-30  
**Manifest Audited:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50.csv`  
**Total Entries Audited:** 825 (`train: 570`, `val: 123`, `test: 132`)  
**Mode:** Non-destructive (`Image.verify()` + full `ImageOps.exif_transpose().convert("RGB")` decode; `LOAD_TRUNCATED_IMAGES` kept `False`).

---

## 1. Corrupted Image Identified (1 of 825)

| Manifest Row (0-idx) | Split | Class | File Path | Category | Error |
|---:|---|---|---|---|---|
| 332 | `train` | `government_id` | `data/raw/supporting document/supporting_docu/fake/government_id/license/lic_f_098.png` | Corrupted PNG (`IDAT` CRC failure) | `SyntaxError: broken PNG file (bad header checksum in b'IDAT')` / `OSError: unrecognized data stream contents when reading image file` |

- **Missing files:** `0`
- **Unsupported formats:** `0`
- **Valid images:** **824 / 825** (`98` images have non-default EXIF orientation and transpose cleanly via `ImageOps.exif_transpose()`).
- **Validation (`123`) & Held-Out Test (`132`):** **100% valid (0 corrupted images)** — held-out test set completely untouched.

---

## 2. Root Cause Analysis

`lic_f_098.png` has a corrupted PNG `IDAT` chunk header checksum on disk. During `DataLoader` iteration in `train_resnet50_classifier.py`, Pillow raised `OSError: unrecognized data stream contents when reading image file` without printing the offending filename.

---

## 3. Proposed Exclusion List (Pending User Approval — Manifest Untouched)

Do **not** delete the original file or silently modify `group_split_manifest_resnet50.csv` until approved:
- **Proposed Exclusion:** `data/raw/supporting document/supporting_docu/fake/government_id/license/lic_f_098.png` (row `332`, `train`, `government_id`).
- **Proposed Split Counts After Approved Exclusion:**
  - `train`: `570 → 569` (`-1` `government_id`)
  - `val`: `123` (unchanged)
  - `test` (held-out): `132` (unchanged)
  - `total`: `825 → 824`

---

## 4. Dataset Loader Fix Applied

Updated `DocDataset.__getitem__` in `experiments/scripts/pipeline_1_document_processing/classification/train_resnet50_classifier.py`:
- Preserves `with Image.open(path)` handle closing, `ImageOps.exif_transpose()`, and `.convert("RGB")`.
- Calls `img.load()` inside the context manager and raises a descriptive `RuntimeError` including `idx`, `label`, and exact `path` on any decode error.
- Does **not** enable `ImageFile.LOAD_TRUNCATED_IMAGES = True` and does **not** silently skip or replace corrupted images.
