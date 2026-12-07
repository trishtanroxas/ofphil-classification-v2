# Pipeline 1 — Image and Annotation Quality Audit Report

**Audit Date:** 2026-11-30  
**Images Inspected:** All **896** raw images in `data/raw/supporting document/supporting_docu/` and all **900** rows in `image_quality_authenticity_annotations.csv`.

---

## 1. Image Readability, Corruption, and EXIF Orientation

| Check | Result | Notes |
|---|---:|---|
| Total raw images checked | **896** | All `.jpg`, `.jpeg`, `.png` files under `supporting_docu/` |
| Corrupt / unreadable images | **0** | 100% readable with `PIL.ImageFile.LOAD_TRUNCATED_IMAGES = True` |
| Non-default EXIF orientation tags | **98** | Orientation `0`: 85, `6` (90° CW): 5, `3` (180°): 5, `8` (270° CW): 3 |

> **Actionable Finding:** Because **98** images carry non-default EXIF orientation tags (including 13 rotated 90°/180°/270°), all future training and evaluation loaders **must** apply `PIL.ImageOps.exif_transpose()` before resizing or cropping.

---

## 2. Image Quality Distribution (`image_quality_authenticity_annotations.csv`)

| Image Quality Label | AUTHENTIC | SYNTHETIC_MANIPULATED | NEEDS_VERIFICATION | Total |
|---|---:|---:|---:|---:|
| `CLEAR` | 172 | 580 | 1 | **753** |
| `LOW_RESOLUTION` | 51 | 39 | 0 | **90** |
| `BLURRED` | 12 | 45 | 0 | **57** |
| **Total** | **235** | **664** | **1** | **900** |

---

## 3. Missing / Stale Annotation Rows (`4` rows)

The following `4` rows in `image_quality_authenticity_annotations.csv` reference files that do **not** exist on disk:

| Row Index | Filename | Document Type | Authenticity Label | Verification Status |
|---:|---|---|---|---|
| 0 | `Fictional Citizen ID Cards on Table-1.png` | `fake/government_id/draft` | `SYNTHETIC_MANIPULATED` | `VERIFIED` |
| 1 | `Fictional Citizen ID Cards on Wood-6.png` | `fake/government_id/draft` | `SYNTHETIC_MANIPULATED` | `VERIFIED` |
| 2 | `med_f_030.png` | `medical_certificate` | `SYNTHETIC_MANIPULATED` | `VERIFIED` |
| 234 | `umi_p_002.jpg` | `government_id` | `NEEDS_VERIFICATION` | `NEEDS_VERIFICATION` |

## 4. Cross-Manifest Completeness Discrepancy

- `image_quality_authenticity_annotations.csv` contains **896** valid existing images (`900` rows minus `4` missing).
- `authenticity_ground_truth.csv` contains **825** rows (`235` authentic + `590` synthetic manipulated) and omits the **71** `fake/medical_certificate` images.
