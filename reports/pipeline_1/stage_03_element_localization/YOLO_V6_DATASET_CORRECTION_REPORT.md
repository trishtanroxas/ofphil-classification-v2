# OFPHIL Stage 3 — YOLO11s-Seg V6 Institutional Dataset Correction Report

**Date:** 2026-12-12  
**Mode:** CPU-Only Non-Destructive Preparation (V4 & V5 preserved untouched; zero training launched; PaddleOCR undisturbed)

---

## 1. Resolved Dataset Issues

1. **743 vs. 744 Institutional Train Discrepancy Resolved:** `v4_sam_expanded/images/train` contained `744` files; `water_a_055.jpg` was an exact SHA-256 duplicate of `train/elec_a_067.jpg` and was removed in V6 → **`743` unique institutional training images**.
2. **EXIF-Rotated Out-of-Bounds Polygons Repaired (Not Blindly Clamped):**
   - `ind_a_041.jpg` (`train`, EXIF orientation `6`, `4080×2296`): `inverse_aspect_renormalized` (`4` polygons kept).
   - `med_a_059.jpg` (`train`, EXIF orientation `8`, `2296×4080`): `inverse_aspect_renormalized` (`8` polygons kept).
   - `med_a_092.jpg` (`train`, EXIF orientation `6`, `2250×4000`): `inverse_aspect_renormalized` (`6` polygons kept).
   - `ind_a_009.jpg` (`test`, separate V6 copy only — original V4/V5 test untouched; EXIF orientation `6`, `4080×2296`): `inverse_aspect_renormalized` (`4` polygons kept).
3. **Before-and-After Overlays Generated:** Saved in `reports/pipeline_1/stage_03_element_localization/v6_before_after_overlays/` (`BEFORE_*.jpg` and `AFTER_*.jpg` for all 4 repaired documents).
4. **Degenerate Tiny Polygons Removed:** `2` degenerate polygons (`area < 1e-5` or `w/h < 0.005`) removed cleanly.
5. **754 Public Supplementary Scans Excluded:** Only OFPHIL institutional authentic + synthetic images are included in V6 so domain adaptation focuses 100% on OFPHIL camera/document characteristics and complete 3-class supervision.

---

## 2. Visual Verification & Remaining Documented Items

- **12 Removed OOB Polygons (`ind_a_041`, `med_a_059`, `med_a_092`, `ind_a_009`):** Visual inspection confirmed that the OOB polygons remained misaligned on blank margins even after aspect-renormalization, while valid in-bounds polygons accurately localized real elements. Those 12 mis-projected polygons were dropped rather than feeding false-positive labels into training (legitimate missing objects on `ind_a_041` top-left logo & `ind_a_009` specimen signature are documented for future manual re-annotation; no polygons were fabricated).
- **Restored `elec_a_025.jpg` & `med_a_085.jpg` (`val`):** Visual inspection (`VAL_CHECK_elec_a_025.jpg`, `VAL_CHECK_med_a_085.jpg`) confirmed their clamped polygons sit as degenerate edge lines at `x=1.0` rather than on the visible MERALCO logo / physician signature. They are documented as unverified degenerate val labels (explaining why Ultralytics originally scored `111` val images / `317` instances).
- **10 Suspected Boxy Signature Masks (`fill_ratio > 0.96`):** Documented as **unverified / unresolved** pending manual visual review; preserved untouched.
- **V5 Local Checkpoint Compatibility:** `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt` is **not yet downloaded locally** (`V5_LOCAL_EXISTS: False`), so CPU load/inference test is pending user download from Google Drive.
- **No New Independent Test Set:** `test` (`104` images) is the preserved institutional test split. Use `val` strictly for checkpoint selection.

---

## 3. Final V6 Institutional Dataset Distribution (0 Cross-Split SHA-256 / dHash Overlap)

| Split | Images | `SIGNATURE` | `SEAL_OR_STAMP` | `LOGO` | Total Instances | OOB Errors |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Train** | **743** | 694 | 333 | 648 | **1,675** | 0 |
| **Val** | **113** | 142 | 73 | 104 | **319** | 0 |
| **Test (V6 Copy)** | **104** | 116 | 62 | 96 | **274** | 0 |

---

## 4. Verified Deliverables & Checksums

- **V6 Dataset Directory:** `data/processed/yolo11s_seg_stage3_v6_institutional/`
- **V6 Verified ZIP64:** `data/processed/yolo11s_seg_stage3_v6_institutional.zip`
  - **Size:** `2,839,157,472` bytes (`2,707.63 MiB`)
  - **Integrity:** `zipfile.is_zipfile() = True`, `testzip() = None`
  - **SHA-256:** `6d2018f9722ce9474f84c0b7e390bb951322a8f10edf7671f15d776b2d08ffc4`
- **V6 Config YAML:** `configs/yolo11s_seg_v6_institutional.yaml` (all 27 parameters verified supported by Ultralytics `SegmentationTrainer`)
- **V6 Colab Notebook:** `experiments/notebooks/colab/ofphil_yolo11s_seg_v6_colab.ipynb`
- **V6 Colab Setup Guide:** `reports/pipeline_1/stage_03_element_localization/COLAB_V6_SETUP.md`
- **V6 Evaluation Script:** `scripts/evaluation/evaluate_yolo11s_seg_v6.py`
- **V6 Build Script:** `scripts/data_preparation/build_yolo11s_seg_v6_institutional.py`
