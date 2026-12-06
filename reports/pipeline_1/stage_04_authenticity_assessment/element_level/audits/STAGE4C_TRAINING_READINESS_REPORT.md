# OFPHIL — Stage 4C Random Forest Training Readiness Report

**Model Target:** Pipeline 1, Stage 4C — Element-Level Manipulation Assessment (Random Forest)  
**Audit Date:** 2026-12-06  
**Audit Mode:** Strictly read-only (no training, no label assignment, no dataset modification).

---

## 1. Final Readiness Summary Table

| Element | Dataset Quality | Label Quality | Mask Quality | Leakage Status | Training Readiness |
|---|---|---|---|---|---|
| **Signature** | Moderate (`546` docs; `0` paired crops) | Critical (`1` Auth, `0` Manip, `1,529` Unverified) | Unverified (`1` verified / `1,529` unverified; `3` empty, `10` >90% BG) | High Risk (`488` exact dups, `100` cross-provenance stems) | **NEEDS AUTHENTICITY VERIFICATION** |
| **Logo** | Moderate (`45` verified docs; `423` paired crops) | Partial (`50` Auth, `29` Manip, `486` Unverified) | Partial (`79` verified / `486` unverified; `52` >90% BG) | High Risk (`147` exact dups, `565` near-dup pairs, `17` overlap stems) | **READY WITH LIMITATIONS** *(only on 79 verified rows; requires group-split & dedup)* |
| **Ink Seal** | Low-Moderate (`130` docs; `0` paired crops) | Critical (`2` Auth, `0` Manip, `318` Unverified) | Unverified (`3` verified / `317` unverified; `14` >90% BG) | High Risk (`139` exact dups, `19` cross-provenance stems) | **NEEDS AUTHENTICITY VERIFICATION** |
| **Dry/Embossed Seal** | Low (`84` docs; only `3` synth docs; photocopy degradation) | Critical (`2` Auth, `0` Manip, `185` Unverified) | Unverified (`3` verified / `184` unverified; `100` paired crops) | High Risk (`87` exact dups, `4` cross-provenance stems) | **NOT READY** |
| **Stamp** | Low-Moderate (`96` docs; `0` paired crops) | Critical (`2` Auth, `1` Manip, `189` Unverified) | Unverified (`4` verified / `188` unverified) | High Risk (`49` exact dups, `25` cross-provenance stems) | **NEEDS AUTHENTICITY VERIFICATION** |

---

## 2. Random Forest Training Readiness Assessment

1. **Class Distribution & Verified Element-Level Labels:**
   - Across all 5 element categories (`2,794` masks), only **`87` samples** (`57` Authentic, `30` Manipulated) have verified element-level authenticity labels.
   - **Logo** is the only category with a non-trivial binary class distribution (`50` Authentic vs. `29` Manipulated across `45` unique documents).
   - **Signature** (`1` Auth / `0` Manip), **Ink Seal** (`2` / `0`), **Dry/Embossed Seal** (`2` / `0`), and **Stamp** (`2` / `1`) **cannot** support binary Random Forest classification without element-level authenticity verification.
2. **Dataset Diversity & Synthetic-Generation Shortcuts:**
   - Verified `Logo` manipulated samples (`n = 29`) originate from synthetic/fake documents; without careful inspection of document-canvas rendering differences, a Random Forest may learn synthetic-generator color/compression shortcuts rather than genuine logo tampering.
   - `Dry/Embossed Seal` has only `3` samples from synthetic/fake documents in `dry_seal_features.csv` and suffers severe signal loss on photocopied documents.
3. **Feature Extraction Completeness & Missing Values:**
   - `logo_features.csv` (`71` columns, `79` rows) has complete numerical features (only `document_category` is NaN).
   - `signature_stroke_features.csv` (`25` cols), `seal_features.csv` (`20` cols), `dry_seal_features.csv` (`33` cols), and `stamp_features.csv` (`20` cols) have complete numerical features for their rows, but `97–99.9%` of verification/label metadata columns are NaN, and `Signature`, `Ink Seal`, and `Stamp` lack paired `_crop.png` files in `element_masks/`.
4. **Separate Element-Specific Models vs. Combined Classifier:**
   - **Recommendation: Separate element-specific Random Forest classifiers** (starting with **Logo** as the first feasible pilot, followed by **Signature**, **Ink Seal**, and **Stamp** once verified).
   - **Rationale:** Feature spaces are fundamentally heterogeneous (e.g., skeleton/stroke-width features for `Signature` vs. Hu moments/color for `Logo` vs. directional Gabor/CLAHE shading for `Dry/Embossed Seal`). A single combined classifier would force high missing-feature imputation or lowest-common-denominator features, degrading forensic sensitivity.

---

## 3. Remaining Work Required Before Random Forest Training

1. **Element-Level Authenticity Verification (Blocking for Signature, Ink Seal, Stamp, Dry Seal):**
   - Conduct human-in-the-loop verification of element-level authenticity (do **not** auto-inherit document-level labels) to reach a minimum viable balanced cohort (e.g., `≥ 50` verified authentic and `≥ 50` verified manipulated independent elements per category).
2. **Deduplication & Leakage-Safe Group Splitting (Blocking for All Categories, Including Logo):**
   - Remove exact SHA-256 duplicate masks (`910` redundant files across all 5 categories).
   - Assign composite group IDs `(source_document_id, normalized_base_stem, dhash_cluster_id)` before any train/val/test split so derivatives (`_a_`, `_p_`, `_s_`, `_f_`) and repeated institutional logos/seals never span partitions.
3. **Mask Triage & Paired Crop Regeneration:**
   - Review and filter empty (`3`) and excessive-background (`>90%` foreground: `77` total) masks.
   - Export paired `_crop.png` files for `Signature`, `Ink Seal`, and `Stamp` to enable unified color, texture, and boundary-forensic feature extraction.
4. **Stage 3 → Stage 4C Routing Alignment:**
   - Resolve the `SEAL_OR_STAMP` class merge in Stage 3 YOLO11n (`413` boxes) so Ink Seal, Dry/Embossed Seal, and Stamp crops are routed accurately to their respective Stage 4C classifiers.
