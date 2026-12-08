# OFPHIL — Unified Stage 4 (Government IDs + Supporting Documents) Dataset Validation Report

**Validation Date:** 2026-12-08  
**Locked Manifest:** `data/processed/authenticity/unified_stage4_v1/manifest_unified_v1_locked.csv`  
**Summary Artifact:** `data/processed/authenticity/unified_stage4_v1/unified_v1_summary.json`  
**Model Target:** Single Unified **EfficientNetV2-S** Manipulation Detection Classifier (Government IDs + Supporting Documents)  
**Final Training Readiness Verdict:** **READY**

---

## 1. Overall Consolidated Class & Partition Distribution (`N = 1,322`)

From **1,357** raw images across both document families (`0` corrupted), **35** exact SHA-256 duplicates were excluded from the manifest (all original files preserved untouched on disk), yielding **1,322** unique locked images across **1,152** unique source groups (`dHash Hamming <= 4`).

| Partition | Authentic (`0`) | Synthetic Manipulated (`1`) | Total | Partition % | Authentic % | Synthetic % |
|---|---:|---:|---:|---:|---:|---:|
| **Train** | 395 | 395 | 790 | 59.76% | 50.00% | 50.00% |
| **Validation** | 133 | 130 | 263 | 19.89% | 50.57% | 49.43% |
| **Test** | 135 | 134 | 269 | 20.35% | 50.19% | 49.81% |
| **Total** | **663** | **659** | **1,322** | **100.00%** | **50.15%** | **49.85%** |

### By Document Family

| Document Family | Authentic (`0`) | Synthetic Manipulated (`1`) | Total | Authentic % | Synthetic % |
|---|---:|---:|---:|---:|---:|
| **Government ID** | 264 | 283 | 547 | 48.26% | 51.74% |
| **Supporting Document** | 399 | 376 | 775 | 51.48% | 48.52% |
| **Combined Total** | **663** | **659** | **1,322** | **50.15%** | **49.85%** |

---

## 2. Per-Category Distributions & Train / Validation / Test Counts

| Document Family | Document Category | Authentic (Groups) | Synthetic (Groups) | Total | Train (Auth / Syn) | Val (Auth / Syn) | Test (Auth / Syn) |
|---|---|---:|---:|---:|---:|---:|---:|
| Government ID | Driver's License (`license`) | 68 (67) | 96 (86) | 164 | 40 / 58 | 14 / 19 | 14 / 19 |
| Government ID | Passport (`passport`) | 50 (50) | 97 (96) | 147 | 30 / 57 | 10 / 19 | 10 / 21 |
| Government ID | PhilID (`philid`) | 50 (47) | 70 (68) | 120 | 30 / 42 | 10 / 14 | 10 / 14 |
| Government ID | Photocopy (`photocopy`) | 71 (71) | 0 (0) | 71 | 41 / 0 | 14 / 0 | 16 / 0 |
| Government ID | UMID (`umid`) | 25 (25) | 20 (20) | 45 | 15 / 12 | 5 / 4 | 5 / 4 |
| Supporting Document | Certificate of Indigency | 100 (100) | 97 (15) | 197 | 60 / 59 | 20 / 18 | 20 / 20 |
| Supporting Document | Electricity Bill | 100 (100) | 80 (53) | 180 | 60 / 48 | 20 / 16 | 20 / 16 |
| Supporting Document | Medical Certificate | 100 (99) | 99 (99) | 199 | 60 / 59 | 20 / 20 | 20 / 20 |
| Supporting Document | Water Bill (`water_bill`) | 99 (99) | 100 (58) | 199 | 59 / 60 | 20 / 20 | 20 / 20 |
| **Total** | **All 9 Categories** | **663** | **659** | **1,322** | **395 / 395** | **133 / 130** | **135 / 134** |

---

## 3. Cross-Family & Cross-Split Leakage Audit

| Audit Check | Result | Status |
|---|---:|---|
| Corrupted / unreadable images | 0 | **PASS** |
| Exact SHA-256 duplicates excluded (originals preserved) | 35 (`0` cross-family) | **PASS** |
| Perceptual near-duplicate pairs grouped (`dHash Hamming <= 4`) | 348 pairs (`0` cross-family) | **PASS** |
| Cross-split exact SHA-256 leakage | **0** | **PASS** |
| Cross-split `group_id` leakage | **0** | **PASS** |
| Cross-split perceptual near-duplicate leakage (`Hamming <= 4`) | **0** | **PASS** |
| Prior Stage 4A v3 & Stage 4B v4 test holdout preservation | Prioritized into `test` split without violating group isolation | **PASS** |

---

## 4. Photocopy Acquisition Bias & Training Recommendations

- **Photocopy Modality Bias:** All `71` locked `photocopy` images are authentic (`0` synthetic photocopies). To prevent EfficientNetV2-S from learning grayscale/photocopy appearance as an "authentic" shortcut, apply **random grayscale / photocopy-contrast augmentation** symmetrically to both authentic and synthetic samples during training.
- **No Pipeline 2 or Raw Data Changes:** Pipeline 2 and all raw dataset files remain completely untouched.

---

## 5. Final Verdict

**VERDICT: `READY`** — Ready to start unified **EfficientNetV2-S** training on `data/processed/authenticity/unified_stage4_v1/manifest_unified_v1_locked.csv` upon researcher approval.
