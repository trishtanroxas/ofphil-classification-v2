# ResNet-50 Candidate 5 — Template Family & Connected-Component Analysis

This document analyzes the `14` EXIF-transposed `dHash <= 2` connected components responsible for all `33` cross-split near-duplicate pairs in `group_split_manifest_resnet50_candidate5_seed505_dhash2.csv`.

---

## 1. Cross-Split Connected Component Inventory (`14` Components)

| Component ID | Document Class | Resolution | Total Images | Train | Val | Test | Cross-Split Pairs | Leakage Mechanism |
|---|---|---|---:|---:|---:|---:|---:|---|
| `COMP_2` | Certificate of Indigency (`ind_f_*`) | `1000x1410` | 8 | 5 | 2 | 1 | 9 | **Same-source base photograph** (re-toned variants) |
| `COMP_18` | Certificate of Indigency (`ind_f_*`) | `1000x1413` | 7 | 6 | 1 | 0 | 1 | **Same-source base photograph** (Barangay Holy Spirit) |
| `COMP_22` | Certificate of Indigency (`ind_f_*`) | `989x1450` | 6 | 5 | 1 | 0 | 4 | **Same-source base photograph** (Barangay San Isidro) |
| `COMP_28` | Certificate of Indigency (`ind_f_*`) | `1000x1333` | 7 | 6 | 0 | 1 | 1 | **Same-source base photograph** (`MAE = 4.15`) |
| `COMP_478` | Driver's License (`lic_f_*`) | `1774x887` | 2 | 1 | 0 | 1 | 1 | **Shared-scene synthetic template** (identical desk/card overlay) |
| `COMP_106` | Electricity Bill (`elec_f_*`) | `850x1134` | 3 | 1 | 0 | 2 | 2 | **Synthetic Meralco template family** |
| `COMP_112` | Electricity Bill (`elec_f_*`) | `850x1134` | 3 | 2 | 1 | 0 | 1 | **Synthetic Meralco template family** |
| `COMP_140` | Electricity Bill (`elec_f_*`) | `850x1134` | 3 | 2 | 1 | 0 | 1 | **Synthetic Meralco template family** |
| `COMP_597` | Water Bill (`water_f_*`) | `850x1134` | 7 | 6 | 0 | 1 | 6 | **Synthetic Maynilad template family** |
| `COMP_606` | Water Bill (`water_f_*`) | `850x1134` | 3 | 2 | 0 | 1 | 1 | **Synthetic Maynilad template family** |
| `COMP_611` | Water Bill (`water_f_*`) | `850x1134` | 3 | 1 | 0 | 2 | 2 | **Synthetic Manila Water template family** |
| `COMP_618` | Water Bill (`water_f_*`) | `850x1134` | 6 | 4 | 2 | 0 | 2 | **Synthetic Maynilad template family** |
| `COMP_625` | Water Bill (`water_f_*`) | `850x1134` | 2 | 1 | 1 | 0 | 1 | **Synthetic Maynilad template family** |
| `COMP_638` | Water Bill (`water_f_*`) | `850x1134` | 2 | 1 | 0 | 1 | 1 | **Synthetic Manila Water template family** (shared hand-held edge) |

---

## 2. Structural Findings

1. **Same-Source Leakage Is Concentrated in Synthetic Indigency Certificates (`ind_f_*`):**
   - Four base photographed sheets (`COMP_2`, `COMP_18`, `COMP_22`, `COMP_28`) were duplicated with minor lighting/color/augmentation variations and split across `train`, `val`, and `test`.
   - Grouping by **EXIF-transposed `dHash <= 2`** cleanly captures all 4 base sheets as intact components (`6` to `8` images each) without triggering the transitive chaining seen at `dHash <= 6`.

2. **Shared-Scene Synthetic Dependence in Driver's Licenses (`lic_f_*`):**
   - `COMP_478` (`lic_f_093.png` in `train`, `lic_f_003.png` in `test`) uses an identical wooden-table background photograph and card placement. Even though the portrait and text fields differ, a CNN classifier can exploit the exact background texture and card layout. Keeping `COMP_478` in a single split eliminates this shortcut.

3. **Template-Level Dependence in Synthetic Utility Bills (`elec_f_*`, `water_f_*`):**
   - All synthetic Meralco (`elec_f_*`), Maynilad, and Manila Water (`water_f_*`) bills are rendered at fixed `850x1134` resolution from a small number of underlying utility bill templates.
   - While individual bill instances have different lighting, crumpling, backgrounds, and text values (`MAE = 20–52`), they remain **template-dependent** rather than fully independent real-world documents.
   - **Research Reporting Implication:** Even after fixing the `14` cross-split EXIF-transposed `dHash <= 2` components, the thesis should explicitly report that synthetic utility bills share underlying utility templates (Meralco, Maynilad, Manila Water) and distinguish **within-template synthetic generalization** from **authentic real-world generalization** (where `0` cross-split `dHash <= 2` pairs exist).

---

## 3. Recommended Remediation for Corrected Split

1. Reconstruct connected components using **SHA-256 + EXIF-transposed `dHash <= 2`** (matching the exact `ImageOps.exif_transpose()` preprocessing used in `train_resnet50_classifier.py`).
2. Assign each connected component atomically to a single split (`train`, `val`, or `test`), verifying **0 cross-split SHA-256 matches** and **0 cross-split EXIF-transposed `dHash <= 2` pairs**.
3. Retrain ResNet-50 on the corrected group-disjoint split before performing the one-time held-out test evaluation.
