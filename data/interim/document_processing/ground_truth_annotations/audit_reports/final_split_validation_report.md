# Pipeline 1 — Final Dataset Split Validation Report

**Date:** 2026-11-29  
**Mode:** Strict Read-Only Validation (no training started, no scripts/annotations/checkpoints modified)

---

## 1. Remaining Unresolved Paths (`path_resolution_exceptions.csv`)
- **Total unresolved rows:** `27` in `text_detection_annotations.csv` (+ `27` matching rows in `ocr_transcription_annotations.csv` = `54` total exception rows).
- **Unique filenames (`3`):** `ind_f_006.png`, `ind_f_007.png`, `indigency_023.jpg`.
- **Root Cause:** `FILE_NOT_FOUND_ON_DISK` (`0` exact matches under `data/raw/supporting document/supporting_docu/` — likely extension mismatch `.png` vs `.jpg` or renamed during dataset cleanup). **Manual review required**; no records were removed.

---

## 2. Class Distributions per Split & Leakage Verification

### A. ResNet-50 (`group_split_manifest_resnet50.csv` — `825` images, `0` SHA-256 leakage)
| Document Category | Train | Val | Test | Total |
| :--- | :---: | :---: | :---: | :---: |
| `certificate_of_indigency` | 111 | 24 | 25 | 160 |
| `electricity_bill` | 93 | 21 | 24 | 138 |
| `government_id` | 259 | 55 | 58 | 372 |
| `medical_certificate` | 18 | 4 | 5 | 27 |
| `water_bill` | 89 | 19 | 20 | 128 |
| **Total** | **570** | **123** | **132** | **825** |

*By source domain:* `authentic` = `162 / 34 / 39` (`235`), `fake` = `408 / 89 / 93` (`590`). All 5 classes are present in every split.

### B. Mask R-CNN (`group_split_manifest_maskrcnn.csv` — `475` annotated images, `0` SHA-256 leakage)
| Document Category | Train | Val | Test | Total |
| :--- | :---: | :---: | :---: | :---: |
| `certificate_of_indigency` | 75 | 16 | 17 | 108 |
| `electricity_bill` | 95 | 20 | 23 | 138 |
| `government_id` | 122 | 25 | 27 | 174 |
| `medical_certificate` | 18 | 4 | 5 | 27 |
| `water_bill` | 19 | 4 | 5 | 28 |
| **Total** | **329** | **69** | **77** | **475** |

### C. Counterpart & Template Grouping Check
- **Exact SHA-256 Duplicates:** **PASSED** (`0` cross-split leakage across all 31 duplicate groups).
- **Clean/Manipulated Counterparts & Augmented Derivatives:** **PENDING** — `pair_id` entries in `forgery_localization_manifest.csv` are still `PAIR_PENDING_*` (no explicit clean↔manipulated pairing provenance exists yet).

---

## 3. Bounding-Box Review (5 `COORD_OUT_OF_BOUNDS` Records)

| ID | File | Type | Raw Disk Dims (W×H) | Original `(x, y, w, h)` | Proposed Clipped | Technically Justified? |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `1376` | `ind_p_009.jpg` | `STAMP_OR_SEAL` | `4080×2296` | `(613, 2805, 487, 495)` | `(613, 2295, 487, 1)` | **NO** — EXIF rotation mismatch |
| `1740` | `ind_p_038.jpg` | `SIGNATURE` | `4080×2296` | `(1495, 2315, 157, 390)` | `(1495, 2295, 157, 1)` | **NO** — EXIF rotation mismatch |
| `1741` | `ind_p_038.jpg` | `STAMP_OR_SEAL` | `4080×2296` | `(1377, 2296, 459, 412)` | `(1377, 2295, 459, 1)` | **NO** — EXIF rotation mismatch |
| `1827` | `ind_p_045.jpg` | `SIGNATURE` | `4080×2296` | `(1244, 2244, 430, 137)` | `(1244, 2244, 430, 52)` | **NO** — EXIF rotation mismatch |
| `1828` | `ind_p_045.jpg` | `STAMP_OR_SEAL` | `4080×2296` | `(1279, 2166, 516, 486)` | `(1279, 2166, 516, 130)` | **NO** — EXIF rotation mismatch |

- **Diagnosis:** All 3 images (`ind_p_009.jpg`, `ind_p_038.jpg`, `ind_p_045.jpg`) are stored raw as `4080×2296` (landscape) with an EXIF orientation tag so the browser renders them as `2296×4080` (portrait). Clipping to `2296` height collapses 3 boxes to `1px` height. **Do NOT clip** — apply `PIL.ImageOps.exif_transpose()` in the dataset loader and re-verify in human review.

---

## 4. Training-Loader Compatibility Check
- `backend/scripts/train_resnet50_classifier.py`: **INCOMPATIBLE AS-IS** (`uses group_split_manifest: False` — currently builds its own random split in memory).
- `backend/scripts/train_maskrcnn_sig_stamp.py`: **INCOMPATIBLE AS-IS** (`uses group_split_manifest: False` — currently builds its own random split and reads raw `cv2.imread()` without EXIF transpose).

---

## 5. Final Preliminary Training Readiness Verdict

| Model | Verdict | Exact Blockers Before Training |
| :--- | :---: | :--- |
| **ResNet-50 (5-Class)** | **CONDITIONAL / ALMOST READY** | Update `train_resnet50_classifier.py` to consume `group_split_manifest_resnet50.csv` (and verify clean/manipulated counterpart grouping if desired). |
| **Mask R-CNN (Sig/Stamp)** | **NOT READY YET** | (1) Update `train_maskrcnn_sig_stamp.py` to consume `group_split_manifest_maskrcnn.csv` + `exif_transpose`; (2) resolve the 3 missing filenames (`ind_f_006.png`, `ind_f_007.png`, `indigency_023.jpg`); (3) note weak box-derived masks and `85` total stamp boxes. |
