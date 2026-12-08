# OFPHIL — Stage 4A Government ID Dataset Class Distribution Audit

**Audit Date:** 2026-12-08  
**Scope:** Read-only inspection of raw Government ID folders (`data/raw/supporting document/physical/{authentic,fake}/government_id/{license,passport,philid,photocopy,umid}`), locked Stage 4A v3 manifest (`data/processed/authenticity/stage4a_v3/manifest_v3_locked.csv`), and Water Billing dataset (`water_bill` raw + `data/processed/authenticity/stage4b_v4/manifest_v4_locked.csv`).  
**Status:** Read-only audit complete. No files were modified, moved, deleted, or generated; no training was started.

---

## 1. Raw Dataset Class Distribution (`data/raw/supporting document/physical/.../government_id/`)

| Document Category | Authentic | Synthetic Manipulated | Total | Authentic % | Synthetic % |
|---|---:|---:|---:|---:|---:|
| Driver's License (`license`) | 50 | 100 | 150 | 33.33% | 66.67% |
| Passport (`passport`) | 25 | 100 | 125 | 20.00% | 80.00% |
| PhilID (`philid`) | 50 | 70 | 120 | 41.67% | 58.33% |
| Photocopy (`photocopy`) | 72 | 0 | 72 | 100.00% | 0.00% |
| UMID (`umid`) | 25 | 20 | 45 | 55.56% | 44.44% |
| **Total (Raw)** | **222** | **290** | **512** | **43.36%** | **56.64%** |

---

## 2. Locked Stage 4A v3 Manifest Distribution (`manifest_v3_locked.csv`, N = 493)

The locked Stage 4A v3 manifest deduplicates exact duplicates and excludes 19 raw images (leaving 493 images: 210 Authentic, 283 Synthetic Manipulated).

### 2.1 Overall Partition Distribution

| Partition | Authentic (`0`) | Synthetic Manipulated (`1`) | Total | Authentic % | Synthetic % |
|---|---:|---:|---:|---:|---:|
| **Train** | 126 | 171 | 297 | 42.42% | 57.58% |
| **Validation** | 42 | 56 | 98 | 42.86% | 57.14% |
| **Test** | 42 | 56 | 98 | 42.86% | 57.14% |
| **Total** | **210** | **283** | **493** | **42.60%** | **57.40%** |

### 2.2 Per-Subtype Partition & Unique Source-Group Counts (`group_id`)

| Subtype (`id_subtype`) | Authentic (Unique Groups) | Synthetic (Unique Groups) | Train (Auth / Syn) | Val (Auth / Syn) | Test (Auth / Syn) |
|---|---:|---:|---:|---:|---:|
| `license` | 50 (42) | 96 (55) | 33 / 57 | 5 / 24 | 12 / 15 |
| `passport` | 19 (19) | 97 (69) | 13 / 63 | 4 / 8 | 2 / 26 |
| `philid` | 50 (40) | 70 (62) | 30 / 38 | 14 / 21 | 6 / 11 |
| `UNKNOWN` (`photocopy`) | 71 (68) | 0 (0) | 42 / 0 | 12 / 0 | 17 / 0 |
| `umid` | 20 (20) | 20 (19) | 8 / 13 | 7 / 3 | 5 / 4 |
| **Total** | **210 (189)** | **283 (205)** | **126 / 171** | **42 / 56** | **42 / 56** |

---

## 3. Class Imbalance & Shortcut Risk Assessment

### 3.1 Per-Category Ratios (Raw Counts)
- **Driver's License:** `1 : 2.00` (33.3% authentic / 66.7% synthetic) — moderately imbalanced toward synthetic.
- **Passport:** `1 : 4.00` (20.0% authentic / 80.0% synthetic) — **severely underrepresented authentic class** (only 2 authentic passport test images in `stage4a_v3`).
- **PhilID:** `1 : 1.40` (41.7% authentic / 58.3% synthetic) — already exceeds 40:60.
- **Photocopy:** `72 : 0` (100.0% authentic / 0.0% synthetic) — **major shortcut risk**: because 100% of grayscale/photocopied IDs are authentic, a CNN can learn "photocopy/grayscale appearance => authentic" as a spurious shortcut.
- **UMID:** `1.25 : 1` (55.6% authentic / 44.4% synthetic) — balanced ratio, but **small absolute sample size** (only 45 total raw images; 20/20 in `stage4a_v3`).

### 3.2 Exact Raw SHA-256 Duplicates Detected (8 Pairs)
1. Cross-category duplicate: `fake/license/lic_f_009.png` == `fake/passport/pass_f_011.png`
2. Cross-category duplicate: `fake/license/lic_f_040.png` == `fake/passport/pass_f_026.png`
3. Intra-category duplicate: `fake/license/lic_f_031.png` == `fake/license/lic_f_032.png`
4. Intra-category duplicate: `fake/license/lic_f_048.png` == `fake/license/lic_f_056.png`
5. Intra-category duplicate: `fake/license/lic_f_057.png` == `fake/license/lic_f_058.png`
6. Intra-category duplicate: `fake/license/lic_f_081.png` == `fake/license/lic_f_082.png`
7. Intra-category duplicate: `fake/passport/pass_f_004.png` == `fake/passport/pass_f_017.png`
8. Intra-category duplicate: `authentic/photocopy/photo_a_004.jpg` == `authentic/photocopy/photo_a_010.jpg`

---

## 4. Photocopy Dataset Findings (`photocopy`)

- **Count:** 72 raw images (all authentic, named `photo_a_001`–`photo_a_072`), 71 in `stage4a_v3` across 68 unique `group_id`s (1 exact duplicate pair `photo_a_004.jpg` / `photo_a_010.jpg`).
- **Provenance / Subtype Labeling:** Currently tagged as `id_subtype = UNKNOWN` in `manifest_v3_locked.csv` rather than mapped to their underlying government ID type (License, Passport, PhilID, UMID, etc.).
- **No Exact SHA-256 Overlap with Color Originals:** Zero exact hash matches between `photocopy` and `license`/`passport`/`philid`/`umid`; however, visual/source-document linkage should still be verified before any re-split so a photocopied copy and its original never cross train/val/test boundaries.
- **Modality Treatment:** Photocopy should be recorded as an acquisition modality (`capture_type = photocopy`), never automatically labeled manipulated, and never treated as a separate government ID type.

---

## 5. Dataset Expansion Recommendation (Government IDs)

Reference target formulas (given current synthetic count $S$ and authentic count $A$):
- Additional authentic for **40:60** ($A_{\text{target}} = \lceil \frac{2}{3} S \rceil$): $\max(0, \lceil \frac{2}{3} S \rceil - A)$
- Additional authentic for **50:50** ($A_{\text{target}} = S$): $\max(0, S - A)$

| Document Category | Current Authentic | Current Synthetic | Additional Authentic for 40:60 | Additional Authentic for 50:50 | Recommended Action |
|---|---:|---:|---:|---:|---|
| Driver's License | 50 | 100 | 17 | 50 | **Priority 2:** Collect ~17–30 additional unique authentic Driver's Licenses |
| Passport | 25 | 100 | 42 | 75 | **Priority 1 (Critical):** Collect ~42–50 additional unique authentic Passports (severe 20:80 imbalance; only 2 authentic test samples) |
| PhilID | 50 | 70 | 0 | 20 | **Optional / Low Priority:** Already at 41.7% authentic; add up to 20 only if diverse unique sources are available |
| Photocopy | 72 | 0 | 0 | 0 | **Do not add more authentic photocopies**; annotate underlying ID subtype and track as acquisition modality (`capture_type=photocopy`) |
| UMID | 25 | 20 | 0 | 0 | **Priority 3 (Sample Size):** Ratio is balanced (55.6:44.4), but total N=45 is small; collect ~15–25 more authentic UMIDs if available |

### Projected Distribution After Recommended Additions (40:60 Reference Target: +17 License, +42 Passport)
- **Driver's License:** 67 Authentic / 100 Synthetic (40.1% / 59.9%)
- **Passport:** 67 Authentic / 100 Synthetic (40.1% / 59.9%)
- **PhilID:** 50 Authentic / 70 Synthetic (41.7% / 58.3%)
- **Photocopy:** 72 Authentic / 0 Synthetic (100.0% / 0.0%)
- **UMID:** 25 Authentic / 20 Synthetic (55.6% / 44.4%)
- **Projected Total:** **281 Authentic (49.21%) / 290 Synthetic (50.79%) — 571 Total**

---

## 6. Supporting Document Update — Water Billing Dataset (`water_bill`)

- **Current Raw Counts:** **75 Authentic (42.86%)** | **100 Synthetic Manipulated (57.14%)** | **Total = 175**.
- **Current Locked Stage 4B v4 Counts (`manifest_v4_locked.csv`):** **54 Authentic** (38 train, 8 val, 8 test) | **100 Synthetic** (64 train, 22 val, 14 test) | **Total = 154**.
- **Recommendation for the 25 Planned Additional Water Billing Samples (75 -> 100 Authentic):**
  - **All 25 additional samples MUST be Authentic (genuine water bills from unique source households/providers).**
  - Adding 25 unique authentic water bills brings raw `water_bill` to **100 Authentic / 100 Synthetic (50.0% / 50.0%, Total = 200)** and directly addresses the current authentic deficit in Stage 4B v4 (54 authentic vs. 100 synthetic), which also helps reduce Stage 4B false positives on genuine supporting documents.
  - **Do not** generate additional synthetic water bills.

---

## 7. Remaining Limitations & Final Readiness Recommendation

1. **Resolve the 2 cross-category raw duplicates** (`lic_f_009.png` == `pass_f_011.png` and `lic_f_040.png` == `pass_f_026.png`) and 6 intra-category duplicates during manifest rebuild.
2. **Label underlying ID subtypes for `photocopy`** so they are tracked as `capture_type=photocopy` rather than `id_subtype=UNKNOWN`, and verify no photocopy shares a source document across train/val/test.
3. **Final Recommendation:** **Pause EfficientNetV2-S Stage 4A retraining until at least Priority 1 (authentic Passports, +42) and Priority 2 (authentic Driver's Licenses, +17) are collected**, and proceed with collecting **25 authentic Water Bills** for Stage 4B.
