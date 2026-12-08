# Stage 4B — Duplicate & Connected-Component Grouping Audit

**Date:** 2026-11-30  
**Dataset:** `524` verified supporting documents (`153 AUTHENTIC`, `371 SYNTHETIC_MANIPULATED`)  
**Grouping Rule:** Connected components (Union-Find) linking any two images with exact `SHA-256` match **OR** 64-bit EXIF-transposed perceptual `dHash` Hamming distance `<= 4`.

---

## 1. Exact Leaked `dHash` Pairs Discovered in Previous `SHA-256`-Only Split

| Train File | Val File | Document Type | Label | dHash Hamming Distance |
|---|---|---|---|---:|
| `ind_f_011.jpg` | `ind_f_066.jpg` | `certificate_of_indigency` | `SYNTHETIC_MANIPULATED` | 0 |
| `ind_f_022.jpg` | `ind_f_066.jpg` | `certificate_of_indigency` | `SYNTHETIC_MANIPULATED` | 0 |
| `ind_f_055.jpg` | `ind_f_066.jpg` | `certificate_of_indigency` | `SYNTHETIC_MANIPULATED` | 0 |
| `ind_f_074.jpg` | `ind_f_030.jpg` | `certificate_of_indigency` | `SYNTHETIC_MANIPULATED` | 0 |

## 2. Connected-Component Grouping Summary

- **Total images:** `524`
- **Total independent connected components:** **`354`**
- **Multi-image duplicate/near-duplicate groups:** `56`
- **Exact `SHA-256` edges:** `24`
- **Perceptual `dHash` (`<= 4`) edges:** `324`
- **Corrected manifest saved separately at:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4b_corrected.csv`
""",Overwrite:true,Path: