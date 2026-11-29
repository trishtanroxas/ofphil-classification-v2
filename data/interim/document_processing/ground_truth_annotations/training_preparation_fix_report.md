# Pipeline 1 — Training Preparation Fix Report

**Date:** 2026-11-29  
**Mode:** Training preparation & validation only (zero model training started; zero checkpoints modified)

---

## 1. Files Modified & Backed Up
1. [backend/scripts/train_resnet50_classifier.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/scripts/train_resnet50_classifier.py) *(backup: `train_resnet50_classifier.py.bak`)*
   - Replaced in-memory random split with `load_manifest_splits()` consuming `group_split_manifest_resnet50.csv` (`825` verified paths, `570 train / 123 val / 132 test`, all 5 classes present, `0` silent omissions).
   - Added `PIL.ImageOps.exif_transpose()` to `DocDataset.__getitem__()`.
2. [backend/scripts/train_maskrcnn_sig_stamp.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/scripts/train_maskrcnn_sig_stamp.py) *(backup: `train_maskrcnn_sig_stamp.py.bak`)*
   - Replaced in-memory random split with `load_manifest_splits()` consuming `group_split_manifest_maskrcnn.csv` (`475` annotated images: `69 val / 77 test`, `0` SHA-256 leakage).
   - Replaced raw `cv2.imread()` with `PIL.ImageOps.exif_transpose(Image.open(path)).convert("RGB")` in `SigStampDataset.__getitem__()`.
3. Created [backend/tests/test_training_preparation.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/tests/test_training_preparation.py).

---

## 2. EXIF Coordinate Verification (`ind_p_009.jpg`, `ind_p_038.jpg`, `ind_p_045.jpg`)
- All 3 images are stored raw as `4080×2296` (landscape) with an EXIF portrait orientation tag (`2296×4080`).
- Ground-truth coordinates were recorded **after EXIF orientation** (matching browser rendering).
- After applying `PIL.ImageOps.exif_transpose()`:
  - `ind_p_009.jpg`: `(2296, 4080)` · `0` out-of-bounds boxes
  - `ind_p_038.jpg`: `(2296, 4080)` · `0` out-of-bounds boxes
  - `ind_p_045.jpg`: `(2296, 4080)` · `0` out-of-bounds boxes
- **Zero 1px clipping** and **zero modifications** to original images or CSV coordinates.

---

## 3. Pair Grouping Audit (Honest Limitation)
- Exact SHA-256 duplicates (`31` groups) are 100% isolated within single splits (`0` leakage).
- Clean↔manipulated `pair_id` provenance is **not available** in existing metadata (`PAIR_PENDING_*`). No pair relationships were fabricated; counterpart leakage prevention remains incomplete until human-verified pair IDs are supplied.

---

## 4. Unresolved Files Status (`path_resolution_exceptions.csv`)
- `ind_f_006.png` → **Recoverable** (exists as `data/raw/supporting document/supporting_docu/fake/certificate_of_indigency/ind_f_006.jpg` — extension mismatch; not substituted without approval).
- `ind_f_007.png` → **Recoverable** (exists as `data/raw/supporting document/supporting_docu/fake/certificate_of_indigency/ind_f_007.jpg` — extension mismatch; not substituted without approval).
- `indigency_023.jpg` → **Not found anywhere under `data/`** — requires manual restoration or explicit exclusion review.

---

## 5. Final Readiness Verdict
- **ResNet-50 (5-Class):** **`READY FOR PRELIMINARY TRAINING`** (manifest loader verified on all 825 paths, 0 SHA-256 leakage, EXIF-aware loading active; subject to pair-ID limitation above).
- **Mask R-CNN (Sig/Stamp):** **`READY FOR PRELIMINARY TRAINING`** (manifest loader + EXIF transpose verified with 0 out-of-bounds boxes; subject to weak box-derived masks, 3 unresolved filenames, and 85 total stamp boxes).
