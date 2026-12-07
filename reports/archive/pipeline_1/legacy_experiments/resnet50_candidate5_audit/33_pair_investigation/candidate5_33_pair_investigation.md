# ResNet-50 Candidate 5 — 33 Cross-Split Near-Duplicate Investigation

**Scope:** Read-only visual and forensic investigation of all 33 cross-split EXIF-transposed `dHash <= 2` image pairs in `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50_candidate5_seed505_dhash2.csv` (`824` readable images: `582` train / `127` val / `115` test).  
**Restrictions Honored:** No model retraining, no manifest/dataset/checkpoint modifications, and no held-out test evaluation performed.

---

## 1. Executive Summary & Final Recommendation

- **Total Cross-Split `dHash <= 2` Pairs Investigated:** `33` (spanning `14` EXIF-transposed `dHash <= 2` connected components).
- **Domain Breakdown:** **100% (`33 / 33`) are synthetic (`*_f_*`) documents.** Zero authentic (`*_a_*`) documents appear in any cross-split `dHash <= 2` pair.
- **Visual & Forensic Classification Breakdown:**
  - **Category A (Exact copies or repeated scans of the same source document):** `0` pairs (`0` cross-split exact SHA-256 matches).
  - **Category B (Same source document with minor modifications):** **`15` pairs (`PAIR_01`–`PAIR_15`, all `ind_f_*` Certificate of Indigency)**. Visual side-by-side and pixel-difference inspection confirms these are re-toned, brightness/contrast-shifted, or lightly augmented copies of the **exact same photographed paper sheets** (identical creases, shadows, background table edges, red synthetic watermarks, text, and signatures) split across `train`, `val`, and `test`.
  - **Category C (Different documents generated from the same template):** **`18` pairs (`PAIR_16`–`PAIR_33`: `4` `elec_f_*`, `1` `lic_f_*`, `13` `water_f_*`)**. These are distinct synthetic instances rendered from shared base templates (Meralco, Maynilad, Manila Water, and LTO Driver's License). Notably, `PAIR_20` (`lic_f_093.png` in `train` vs `lic_f_003.png` in `test`) shares the **exact same wooden-desk background photograph and card overlay** (`MAE = 8.05`, `corr = 0.9687`), differing only in the swapped portrait photo and text fields.
  - **Category D (Different documents sharing generic visual characteristics):** `0` pairs.
  - **Category E (Inconclusive):** `0` pairs.

### Final Recommendation

> **C. Genuine same-source leakage exists; retraining on a corrected group-disjoint split is necessary.**

**Justification:** Because `15` cross-split pairs (`ind_f_*`) are confirmed **same-source document variants** leaking directly across `train <-> val`, `train <-> test`, and `val <-> test` (including `ind_f_089.jpg` and `ind_f_018.jpg` in the held-out test set, and `ind_f_006.jpg`, `ind_f_045.jpg`, `ind_f_056.jpg`, `ind_f_086.jpg` in validation), the Candidate 5 split is **not** strictly group-disjoint under EXIF-transposed orientation. Running one-time held-out test evaluation on this split would report metrics partially inflated by direct same-source leakage (and shared-scene template leakage in `lic_f_*`). A corrected split constructed using **EXIF-transposed `dHash <= 2`** (plus SHA-256) connected components is required before retraining and final held-out evaluation.

---

## 2. Why These 33 Pairs Escaped Candidate 5 Grouping

Candidate 5 originally grouped images using `dHash <= 2` computed **without** `ImageOps.exif_transpose()` (or with a different hash/grouping pass). When images are decoded with `ImageOps.exif_transpose(im)` — which matches the actual `train_resnet50_classifier.py` DataLoader pipeline — `14` connected components that were previously split across `train`, `val`, and `test` collapse into `33` cross-split `dHash <= 2` pairs.

---

## 3. Forensic Summary by Document Class

| Document Class | Cross-Split Pairs | Components | Splits Involved | Primary Visual Relationship | Leakage Severity |
|---|---:|---:|---|---|---|
| **Certificate of Indigency (`ind_f_*`)** | 15 (`PAIR_01`–`PAIR_15`) | 4 (`COMP_2`, `COMP_18`, `COMP_22`, `COMP_28`) | `train <-> val`, `train <-> test`, `val <-> test` | **Category B:** Identical photographed paper sheets with brightness/color/tone shifts | **High (Direct same-source leakage)** |
| **Driver's License (`lic_f_*`)** | 1 (`PAIR_20`) | 1 (`COMP_478`) | `train <-> test` | **Category C:** Identical wooden-desk scene & card overlay; portrait/text swapped (`corr = 0.9687`) | **High (Shared-scene template dependence)** |
| **Electricity Bill (`elec_f_*`)** | 4 (`PAIR_16`–`PAIR_19`) | 3 (`COMP_106`, `COMP_112`, `COMP_140`) | `train <-> test`, `train <-> val` | **Category C:** Same synthetic Meralco template; different lighting, creases, amounts, stamp positions | **Moderate (Template-level dependence)** |
| **Water Bill (`water_f_*`)** | 13 (`PAIR_21`–`PAIR_33`) | 6 (`COMP_597`, `COMP_606`, `COMP_611`, `COMP_618`, `COMP_625`, `COMP_638`) | `train <-> test`, `train <-> val` | **Category C:** Same synthetic Maynilad / Manila Water templates; different backgrounds, lighting, creases | **Moderate (Template-level dependence)** |
| **Medical Certificate (`med_*`)** | 0 | 0 | None | N/A | **None** |

---

## 4. Key Evidence Highlights

1. **`PAIR_03` (`train: ind_f_083.jpg` vs `val: ind_f_006.jpg`):** `dHash = 0`, `MAE = 9.14`, `corr = 0.8924`. Identical Barangay San Isidro sheet, identical creases and header banner, differing only in tone/lighting.
2. **`PAIR_06` (`test: ind_f_018.jpg` vs `train: ind_f_007.jpg`):** `dHash = 2`, `MAE = 4.15`, `corr = 0.9776`, only `3.5%` of pixels differ by `> 15/255`. Identical photographed sheet in both training and held-out test sets.
3. **`PAIR_01`, `02`, `07`, `08`, `09`, `11`, `12`, `14`, `15` (`COMP_2`, `1000x1410`):** A single photographed Certificate of Indigency sheet (`8` variants total) is split across **all three splits**: `5` in `train`, `2` in `val` (`ind_f_045.jpg`, `ind_f_056.jpg`), and `1` in `test` (`ind_f_089.jpg`).
4. **`PAIR_20` (`train: lic_f_093.png` vs `test: lic_f_003.png`):** `dHash = 2`, `MAE = 8.05`, `corr = 0.9687`, only `7.9%` of pixels differ by `> 15/255`. The pixel-difference map confirms that the entire wooden table background, card borders, and back of the license are pixel-aligned and nearly identical; only the front portrait photo and name/text fields were swapped.

---

## 5. Artifacts Generated

- **Visual Contact Sheet (all 33 pairs, side-by-side + amplified difference map):** `candidate5_33_pair_visual_contact_sheet.png`
- **Structured Per-Pair Forensic Table:** `candidate5_33_pair_investigation.csv`
- **Template Family & Connected-Component Analysis:** `candidate5_template_family_analysis.md`
