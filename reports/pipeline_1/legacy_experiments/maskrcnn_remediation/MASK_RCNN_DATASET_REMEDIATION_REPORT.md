# MASK R-CNN DATASET REMEDIATION REPORT

**Date:** 2026-12-01  
**Pipeline:** Pipeline 1 — Stage 3 (`maskrcnn_resnet50_fpn`)  
**Output Directory:** `experiments/reports/pipeline_1_document_processing/maskrcnn_remediation/`

---

## 1. Root Causes Investigated & Remediated

1. **Broken Image Paths (`0/475` valid as written in original `group_split_manifest_maskrcnn.csv`):**
   - **Cause:** Stale `data/raw/supporting document/supporting_docu/` prefix after folder migration to `data/raw/supporting document/physical/` and `scan/`.
   - **Remediation:** Resolved paths relative to project root without moving or renaming any source images (`475/475` original manifest entries resolvable; expanded cleanly to all **`586` verified images** with target annotations in live `text_detection_annotations.csv`).
   - **Unresolved Legacy Files (`5` explicitly documented, not silently dropped):** `ind_f_006.png`, `ind_f_007.png`, `indigency_001.jpg`, `indigency_023.jpg`, `med_f_030.png`.

2. **Cross-Split Near-Duplicate Leakage (`11` EXIF `dHash <= 2` pairs in original manifest):**
   - **Remediation:** Reconstructed splits using **Union-Find connected components** over `(_p_/_s_ parent document stem, exact SHA-256, EXIF-transposed dHash <= 2)` across `412` atomic document groups (`seed=42`, 70/15/15).
   - **Verified Leakage:**
     - `cross_split_exact_duplicates = 0`
     - `cross_split_near_duplicates_dhash_le_2 = 0`
     - `cross_split_document_group_overlap = 0`
     - `cross_split_p_s_stem_overlap = 0`

3. **Canonical Annotation Category Mapping (`mask_rcnn_category_mapping.json`):**
   - `1: SIGNATURE` — `811` instances (`SIGNATURE`: `811`)
   - `2: SEAL_OR_STAMP` — `418` instances (`SEAL`: `280`, `STAMP`: `138`, `STAMP_OR_SEAL`: `0` remaining)
   - `3: LOGO` — `271` instances (`LOGO`: `271`, all from verified live annotations — none fabricated)
   - **Total Valid Boxes:** `1,500` (`0` zero-area/invalid boxes; `2` out-of-bounds boxes cleanly clamped to image boundaries).

4. **Mask Quality Disclosure (`mask_rcnn_mask_quality_report.json`):**
   - **Mask Type:** `RECTANGULAR_BOX_DERIVED_WEAK_MASKS` (`annotation_mode: OBJECT_DETECTION_BBOX_ONLY`).
   - `0` polygon or pixel-level segmentation masks exist in `text_detection_annotations.csv`.
   - **Research Disclosure:** Mask R-CNN is trained for **bounding-box localization** of signatures, seals/stamps, and logos; reported metrics must focus on bounding-box Precision, Recall, F1, and mAP@0.50 and must **not** claim validated pixel-level segmentation performance.

---

## 2. Rebuilt Split Distribution (`mask_rcnn_grouped_split_manifest.csv`)

| Split | Images | `SIGNATURE` | `SEAL_OR_STAMP` | `LOGO` | Total Boxes |
|---|---:|---:|---:|---:|---:|
| **Train** | `394` | `543` | `302` | `172` | `1,017` |
| **Validation** | `92` | `122` | `47` | `42` | `211` |
| **Held-Out Test** *(untouched)* | `100` | `146` | `69` | `57` | `272` |
| **Total** | **`586`** | **`811`** | **`418`** | **`271`** | **`1,500`** |

Original manifest (`group_split_manifest_maskrcnn.csv`), original annotations, and existing checkpoints (`models/phase_04/maskrcnn/`) were preserved untouched.
