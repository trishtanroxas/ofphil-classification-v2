# ResNet-50 Candidate 6 — Group-Leakage & Split Integrity Report

**Proposed Manifest:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50_candidate6_exif_dhash2_seed606.csv`  
**Preserved Historical Manifest:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50_candidate5_seed505_dhash2.csv` (untouched)  
**Grouping Rule:** Connected components of **SHA-256 exact match** OR **EXIF-transposed `dHash <= 2`** (`ImageOps.exif_transpose(im).convert("L").resize((9, 8), Image.BILINEAR)`).  
**Random Seed:** `606` (deterministic stratified group-disjoint assignment targeting 70/15/15 per class).

---

## 1. Leakage Verification: Candidate 5 vs. Candidate 6

| Integrity Metric | Candidate 5 (Historical) | Candidate 6 (Proposed) | Status |
|---|---:|---:|---|
| Readable images | `824` | `824` | Preserved (`lic_f_098.png` excluded) |
| Connected components (EXIF-transposed `dHash <= 2` + SHA-256) | — | `697` | Atomic group units |
| Mixed-class connected components | `0` | `0` | Clean |
| **Cross-split exact SHA-256 duplicates** | `0` | **`0`** | Pass |
| **Cross-split EXIF-transposed `dHash <= 2` pairs** | `33` (`15` same-source, `18` template) | **`0`** | **Resolved** |
| Residual cross-split `dHash 3–6` pairs | `302` | `335` | Template-level similarity (documented below) |

---

## 2. Resolution of the 33 Candidate 5 Cross-Split Pairs

- All **15 confirmed same-source Certificate of Indigency (`ind_f_*`) pairs** (`COMP_2`, `COMP_18`, `COMP_22`, `COMP_28`) are now sealed inside single splits.
- The **1 shared-scene Driver's License (`lic_f_*`) pair** (`lic_f_093.png` / `lic_f_003.png`, identical wooden-desk background) is now sealed inside a single split.
- All **17 remaining cross-split `dHash <= 2` synthetic utility bill pairs** (`4` `elec_f_*`, `13` `water_f_*`) are now sealed inside single splits.

---

## 3. Transparent Limitations (Not Claiming Zero Template Dependence)

1. **Template-Level Dependence (`dHash 3–6`):** `335` cross-split pairs remain at `dHash` distance `3–6`. As established in the Candidate 5 investigation, synthetic utility bills (`elec_f_*` Meralco, `water_f_*` Maynilad/Manila Water) share fixed `850x1134` templates across distinct synthetic instances. Grouping at `dHash <= 6` was previously shown to cause severe transitive chaining (mixed-class mega-clusters), so `dHash <= 2` is the scientifically defensible perceptual boundary, while template-level dependence is explicitly documented as a dataset limitation.
2. **Small-Sample Class (`medical_certificate`):** Contains only `27` total images (`27` independent components: `19` train / `4` val / `4` test). With `n = 4` in validation and `n = 4` in test, a single misclassification shifts class recall by `25.0%`. This limitation will be reported alongside per-class support and Wilson confidence intervals rather than fabricating or oversampling test data.
