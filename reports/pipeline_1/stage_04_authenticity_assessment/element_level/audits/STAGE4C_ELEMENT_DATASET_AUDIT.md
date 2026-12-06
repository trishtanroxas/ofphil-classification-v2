# OFPHIL — Stage 4C Element-Level Dataset Comprehensive Audit

**Scope:** Read-only audit of all existing element-level crops, segmentation masks, feature manifests, and Stage 3 YOLO11n annotations intended for **Pipeline 1, Stage 4C — Element-Level Manipulation Assessment (Random Forest)**.  
**Primary Sources Audited:**
- `data/interim/document_processing/element_masks/` (`signature`, `logo`, `seal`, `dry_seal`, `stamp`)
- `data/processed/pipeline1_final_v2/stage3_yolo11n/manifest_yolo_v2_recovered.csv`
- `data/interim/document_processing/ground_truth_annotations/document_elements_manifest.csv`
- `data/interim/document_processing/extracted_roi_crops/extracted_roi_manifest.csv`

---

## 1. Dataset Inventory

| Element | Total Samples (Masks on Disk) | Feature CSV Rows | Paired Crops (`_crop.png`) | Authentic (Verified) | Manipulated (Verified) | Unverified | Verified Masks | Unverified Masks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Signature** | 1,530 | 1,024 | 0 | 1 | 0 | 1,529 | 1 | 1,529 |
| **Logo** | 565 | 79 | 423 | 50 | 29 | 486 | 79 | 486 |
| **Ink Seal** | 320 | 181 | 0 | 2 | 0 | 318 | 3 | 317 |
| **Dry/Embossed Seal** | 187 | 100 | 100 | 2 | 0 | 185 | 3 | 184 |
| **Stamp** | 192 | 144 | 0 | 2 | 1 | 189 | 4 | 188 |
| **Total** | **2,794** | **1,528** | **523** | **57** | **30** | **2,707** | **90** | **2,704** |

### Provenance & Independent Source Breakdown (Feature CSVs)
- **Signature** (`1,024` CSV rows across `546` unique documents): `225` authentic docs, `277` physical/photocopy docs, `394` synthetic/fake docs, `128` scanned docs.
- **Logo** (`79` verified CSV rows across `45` unique documents): `50` authentic docs, `29` synthetic/fake docs. *(486 additional masks on disk are unverified / not in `logo_features.csv`.)*
- **Ink Seal** (`181` CSV rows across `130` unique documents): `102` authentic docs, `45` physical/photocopy docs, `32` synthetic/fake docs, `2` scanned docs.
- **Dry/Embossed Seal** (`100` CSV rows across `84` unique documents): `62` authentic docs, `33` physical/photocopy docs, `3` synthetic/fake docs, `1` scanned doc, `1` unknown.
- **Stamp** (`144` CSV rows across `96` unique documents): `52` authentic docs, `90` synthetic/fake docs, `2` scanned docs.

> **Important Distinction:** Document-level provenance (`authentic_doc` vs. `synthetic_or_fake_doc`) is **not** counted as verified element-level authenticity. Only explicit element-level verified labels (`verified_manipulation_label` / `authenticity_label`) are counted in the `Authentic` and `Manipulated` columns above.

---

## 2. Annotation and Label Validation

Inspected `manifest_yolo_v2_recovered.csv` (`1,369` bounding boxes across `689` documents; see `STAGE4C_ANNOTATION_QUALITY_AUDIT.csv`):
- **Bounding Box Validity:**
  - `SIGNATURE`: `685` boxes (`351` unique `source_document_id`s), `0` out-of-bounds, `0` zero/negative area, `0` duplicate boxes.
  - `SEAL_OR_STAMP`: `413` boxes (`250` unique `source_document_id`s), `1` out-of-bounds, `0` zero/negative area, `0` duplicate boxes, `1` polygon box.
  - `LOGO`: `271` boxes (`139` unique `source_document_id`s), `1` out-of-bounds, `0` zero/negative area, `0` duplicate boxes.
- **Class Granularity Gap:** Stage 3 YOLO11n merges **Ink Seal**, **Dry/Embossed Seal**, and **Stamp** into a single `SEAL_OR_STAMP` class (`413` boxes). Separate downstream sub-classification or manual triage is required to route crops to element-specific Stage 4C pipelines.
- **Element-Level Authenticity Verification Gap:** `0` of the `1,369` YOLO11n boxes carry element-level authenticity labels (they only carry document-level `authenticity_label`). In `element_masks/*_features.csv`, only **87** total elements (`57` authentic, `30` manipulated — `79` of which are `Logo`) have verified element-level authenticity labels.
- **Missing Metadata:** `document_category` is `100%` NaN (`79/79`) in `logo_features.csv`; `authenticity_label` and `mask_verification_status` are `98–99.9%` NaN in `signature`, `seal`, `dry_seal`, and `stamp` feature CSVs.

---

## 3. Segmentation Mask Quality

| Element | Verified Masks | Unverified Masks | Rejected Masks | Empty Masks (`fg=0%`) | Sparse (`<0.5%`) | Excessive BG (`>90%`) | Paired Crops | Crop–Mask Dim Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Signature** | 1 | 1,529 | 0 | 3 | 3 | 10 | 0 | 0 (N/A) |
| **Logo** | 79 | 486 | 0 | 0 | 0 | 52 | 423 | 0 |
| **Ink Seal** | 3 | 317 | 0 | 0 | 0 | 14 | 0 | 0 (N/A) |
| **Dry/Embossed Seal** | 3 | 184 | 0 | 0 | 0 | 0 | 100 | 0 |
| **Stamp** | 4 | 188 | 0 | 0 | 1 | 1 | 0 | 0 (N/A) |

- **Key Findings:**
  - **Dimension Consistency:** `0` dimension mismatches across all `523` paired `_crop.png` / `_mask.png` files (`423` Logo, `100` Dry/Embossed Seal).
  - **Missing Color/Texture Crops:** `Signature` (`1,530` masks), `Ink Seal` (`320` masks), and `Stamp` (`192` masks) have **0 paired `_crop.png` files** in `element_masks/`, meaning color, ink-texture, and boundary-forensic features cannot be recomputed from `element_masks/` alone without re-cropping from source documents.
  - **Excessive Background / Empty Masks:** `52` Logo masks, `14` Ink Seal masks, and `10` Signature masks exceed `90%` foreground coverage (indicating likely unsegmented bounding-box fills rather than tight element masks); `3` Signature masks are completely empty.

---

## 4. Data Leakage and Duplicate Audit

Full metrics are recorded in `STAGE4C_DATA_LEAKAGE_AUDIT.json`:
- **Exact SHA-256 Duplicates (Mask Files):**
  - `Signature`: `488` redundant exact-duplicate files (`488` groups)
  - `Logo`: `147` redundant exact-duplicate files (`147` groups)
  - `Ink Seal`: `139` redundant exact-duplicate files (`139` groups)
  - `Dry/Embossed Seal`: `87` redundant exact-duplicate files (`87` groups)
  - `Stamp`: `49` redundant exact-duplicate files (`49` groups)
  - *(Total: `910` exact SHA-256 duplicate mask files across `2,794` masks — `32.6%` exact duplication, primarily from repeated extraction/physical-vs-authentic filename pairs.)*
- **Perceptual Near-Duplicates (`dHash-64`, Hamming Distance `≤ 4`):**
  - `Signature`: `567` pairs | `Logo`: `565` pairs | `Ink Seal`: `216` pairs | `Dry/Embossed Seal`: `103` pairs | `Stamp`: `53` pairs.
- **Cross-Provenance Base-Stem Overlaps** (same document stem appearing in multiple provenances, e.g., `ind_a_002`, `ind_p_002`, `ind_f_002`):
  - `Signature`: `100` stems | `Stamp`: `25` stems | `Ink Seal`: `19` stems | `Logo`: `17` stems | `Dry/Embossed Seal`: `4` stems.
- **Recommended Grouping Identifiers for Partitioning:**
  1. `source_document_id` (from `source_document_registry.csv`)
  2. Normalized base document stem / `patient_group_id` (grouping `_a_`, `_p_`, `_s_`, `_f_` derivatives together)
  3. Perceptual `dHash-64` cluster ID (to prevent identical institutional logos, seals, or recurring doctor signatures from leaking across train/val/test splits)

---

## 5. Feature Extraction Readiness

Detailed per-element suitability is recorded in `STAGE4C_FEATURE_EXTRACTION_READINESS.csv`.
- **Static-Image Scientific Limitations (Mandatory Disclosure):** Static 2D document images **cannot** measure actual pen pressure, writing speed, stroke order, dynamic kinematics, ink chemical composition, or true 3D physical seal embossment depth. Any structural/relief features are strictly 2D visual/shading proxies.
- **Summary by Element:**
  - **Signature:** High suitability for structural, color/visual, and forensic features; moderate for texture. Currently missing paired `_crop.png` images (`0/1,530`).
  - **Logo:** High suitability across all 4 feature families; `71` features already extracted for `79` verified rows.
  - **Ink Seal & Stamp:** High suitability across all 4 feature families; currently missing paired `_crop.png` images (`0/320` and `0/192`).
  - **Dry/Embossed Seal:** High suitability for directional texture/gradient features (Gabor, LBP, CLAHE), moderate for structural/forensic, low-moderate for color (colorless embossing); severely degraded in photocopies.
