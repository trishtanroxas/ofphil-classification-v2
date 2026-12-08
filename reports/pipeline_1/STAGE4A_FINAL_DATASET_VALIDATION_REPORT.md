# OFPHIL — Final Stage 4A Dataset Validation Report

**Validation Date:** 2026-12-08  
**Locked Manifest:** `data/processed/authenticity/stage4a_v4/manifest_v4_locked.csv`  
**Summary Artifact:** `data/processed/authenticity/stage4a_v4/v4_summary.json`  
**Final Training Readiness Verdict:** **READY**

---

## 1. Verified Raw vs. Locked Dataset Counts

All original files on disk were preserved without deletion or modification. Every image passed PIL readability and integrity verification (`0` corrupted files).

| Document Category | Raw Authentic | Raw Synthetic | Raw Total | Locked Authentic (`stage4a_v4`) | Locked Synthetic (`stage4a_v4`) | Locked Total | Locked Auth % | Locked Syn % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Driver's License (`license`) | 70* | 100 | 170 | 68 | 96 | 164 | 41.46% | 58.54% |
| Passport (`passport`) | 50 | 100 | 150 | 50 | 97 | 147 | 34.01% | 65.99% |
| PhilID (`philid`) | 50 | 70 | 120 | 50 | 70 | 120 | 41.67% | 58.33% |
| Photocopy (`photocopy`) | 72 | 0 | 72 | 71 | 0 | 71 | 100.00% | 0.00% |
| UMID (`umid`) | 25 | 20 | 45 | 25 | 20 | 45 | 55.56% | 44.44% |
| **Total (Stage 4A Gov ID)** | **267** | **290** | **557** | **264** | **283** | **547** | **48.26%** | **51.74%** |

*\*Note: `authentic/government_id/license` contains 70 raw image files, of which 2 are exact SHA-256 duplicates, yielding exactly **68** unique authentic Driver's Licenses in the locked manifest.*

### Supporting Document Verification — Water Billing (`water_bill`)
- **Verified Raw Counts:** **100 Authentic (50.00%)** | **100 Synthetic Manipulated (50.00%)** | **Total = 200** (`water_a_001.jpg` – `water_a_100.jpg`).

---

## 2. Locked Partition Distributions (`stage4a_v4/manifest_v4_locked.csv`, N = 547)

### 2.1 Overall Train / Validation / Test Distribution

| Partition | Authentic (`0`) | Synthetic Manipulated (`1`) | Total | Partition % | Authentic % | Synthetic % |
|---|---:|---:|---:|---:|---:|---:|
| **Train** | 145 | 157 | 302 | 55.21% | 48.01% | 51.99% |
| **Validation** | 53 | 59 | 112 | 20.48% | 47.32% | 52.68% |
| **Test** | 66 | 67 | 133 | 24.31% | 49.62% | 50.38% |
| **Total** | **264** | **283** | **547** | **100.00%** | **48.26%** | **51.74%** |

### 2.2 Per-Category Partition & Unique Source-Group Counts (`group_id`)

| Document Category | Authentic (Unique Groups) | Synthetic (Unique Groups) | Train (Auth / Syn) | Val (Auth / Syn) | Test (Auth / Syn) |
|---|---:|---:|---:|---:|---:|
| `license` | 68 (61) | 96 (55) | 39 / 57 | 14 / 24 | 15 / 15 |
| `passport` | 50 (48) | 97 (54) | 30 / 44 | 10 / 17 | 10 / 36 |
| `philid` | 50 (31) | 70 (59) | 25 / 44 | 11 / 14 | 14 / 12 |
| `photocopy` | 71 (61) | 0 (0) | 37 / 0 | 13 / 0 | 21 / 0 |
| `umid` | 25 (25) | 20 (18) | 14 / 12 | 5 / 4 | 6 / 4 |
| **Total** | **264 (226)** | **283 (186)** | **145 / 157** | **53 / 59** | **66 / 67** |

*(Total distinct connected source groups across the entire dataset: **406**.)*

---

## 3. Duplicate & Cross-Split Leakage Audit Results

| Audit Check | Result | Status |
|---|---:|---|
| Corrupted / unreadable images | 0 | **PASS** |
| Exact SHA-256 duplicates excluded from manifest (raw files preserved) | 10 | **PASS** |
| Perceptual near-duplicate pairs grouped (64-bit dHash Hamming $\le 10$) | 296 pairs $\to$ 406 groups | **PASS** |
| Cross-split exact SHA-256 leakage | **0** | **PASS** |
| Cross-split `group_id` leakage | **0** | **PASS** |
| Cross-split perceptual near-duplicate leakage (dHash Hamming $\le 10$) | **0** *(27 prior pairs resolved)* | **PASS** |

---

## 4. Remaining Dataset Limitations

1. **Photocopy Acquisition Modality Bias:** All 71 locked `photocopy` images are authentic (`0` synthetic photocopies). During training, grayscale/desaturation/photocopy-style data augmentation on both authentic and synthetic samples is recommended to prevent the model from using grayscale/photocopy appearance as an "authentic" shortcut.
2. **UMID Sample Size:** Although UMID is well-balanced (`25` authentic / `20` synthetic), its absolute count (`45` total) remains smaller than License (`164`), Passport (`147`), and PhilID (`120`).
3. **Passport Ratio:** Improved substantially from `20.0%` to `34.0%` authentic (`50` authentic vs. `97` synthetic; `10` authentic test samples vs. `2` previously).

---

## 5. Final Training Readiness Verdict

**VERDICT: `READY`**

The locked Stage 4A v4 dataset (`data/processed/authenticity/stage4a_v4/manifest_v4_locked.csv`, **N = 547**, **48.26% Authentic / 51.74% Synthetic**) has **0 corrupted images**, **0 exact cross-split duplicates**, **0 group-level leakage**, and **0 perceptual near-duplicate cross-split pairs**, with all 27 previously reported cross-split near-duplicate pairs resolved. Ready to proceed with EfficientNetV2-S Stage 4A training upon researcher approval.
