# ResNet-50 Candidate 7 — Pre-Training Leakage Audit Report

**Audit Date:** 2026-12-01  
**Manifest:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50_candidate7_seed707.csv`  
**YAML Config:** `experiments/configs/pipeline_1_document_processing/resnet50_candidate7_seed707.yaml`  
**Pre-Training Verification Status:** **PASS (All Mandatory Checks Passed)**

---

## 1. Mandatory Pre-Training Checklist

| Check | Result | Verified Value |
|---|---|---|
| Total images verified & readable | **PASS** | 824 / 824 |
| Invalid or stale file paths | **PASS** | 0 (all 824 `supporting_docu` -> `physical` resolved) |
| Label-to-directory consistency | **PASS** | 0 mismatches |
| Cross-split exact duplicates (SHA-256) | **PASS** | 0 |
| Cross-split same-class EXIF dHash ≤ 4 | **PASS** | 0 |
| Cross-split same-class EXIF pHash ≤ 4 | **PASS** | 0 |
| Cross-split same-class rot/flip dHash ≤ 2 | **PASS** | 0 |
| Cross-split connected-component group overlap | **PASS** | 0 |
| Augmentation lineage overlap | **PASS** | 0 (online train-only) |
| Valid Candidate 7 YAML configuration | **PASS** | `resnet50_candidate7_seed707.yaml` |
| Contaminated historical checkpoint reuse | **PASS** | None (fresh ImageNet weights) |

---

## 2. Candidate 7 Split & Independent Group Distribution

| Class | Train (Imgs / Groups) | Val (Imgs / Groups) | Test (Imgs / Groups) | Total (Imgs / Groups) |
|---|---:|---:|---:|---:|
| `certificate_of_indigency` | 112 / 55 | 24 / 9 | 24 / 11 | 160 / 75 |
| `electricity_bill` | 96 / 66 | 21 / 10 | 21 / 11 | 138 / 87 |
| `government_id` | 259 / 230 | 56 / 47 | 56 / 47 | 371 / 324 |
| `medical_certificate` | 19 / 19 | 4 / 4 | 4 / 4 | 27 / 27 |
| `water_bill` | 69 / 62 | 30 / 1 | 29 / 1 | 128 / 64 |
| **Total** | **555 / 432** | **135 / 71** | **134 / 74** | **824 / 577** |

---

## 3. Documented Limitations & Residual Suspected Pairs

- **Residual Suspected Pairs (EXIF dHash 5–6):** `64` cross-split pairs with dHash distance 5–6 remain and are logged in `candidate7_residual_suspected_dhash_5to6.csv`.
- **Cross-Class Perceptual Matches (Not Merged):** `2` pairs across different document classes had pHash ≤ 4 and were intentionally not merged (`candidate7_cross_class_perceptual_matches.csv`).
- **Oversized Template Families:** `water_bill` contains two large template families (`c7_grp_0000`, size 30; `c7_grp_0001`, size 29) kept intact in `val` and `test` respectively to prevent template leakage.
- **Small Minority Class:** `medical_certificate` has only 27 total images (19 train, 4 val, 4 test), limiting statistical precision for per-class evaluation.
- **Test-Set Integrity Disclosure:** Candidate 7 reuses the 824 previously collected source documents; however, the fresh Candidate 7 ResNet-50 checkpoint is never exposed to Candidate 7 `val` or `test` samples or their connected-component groups during training.
