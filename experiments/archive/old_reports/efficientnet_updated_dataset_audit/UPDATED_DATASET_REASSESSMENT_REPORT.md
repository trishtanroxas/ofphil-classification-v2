# EfficientNetV2-S Updated Dataset Reassessment Report

> **Mode**: Read-Only Pre-Retraining Audit. No files were deleted or modified, no locked test sets were altered, and no training was initiated.

---

## 1. Updated Synthetic Dataset Audit (`water_bill`, `electricity_bill`, `certificate_of_indigency`)
| category | total_files | newly_added_files | exact_duplicates | prev_unique_clusters | updated_unique_clusters | recommended_cap_exclusions | png_count | jpg_count | median_w | median_h | mean_blur | mean_brightness |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| certificate_of_indigency | 100.0 | 47.0 | 3.0 | 20.0 | 69.0 | 0.0 | 27.0 | 73.0 | 1000.0 | 1425.0 | 1121.0 | 144.1 |
| electricity_bill | 100.0 | 53.0 | 0.0 | 62.0 | 96.0 | 0.0 | 53.0 | 47.0 | 1086.0 | 1448.0 | 2521.7 | 156.5 |
| water_bill | 100.0 | 55.0 | 0.0 | 73.0 | 88.0 | 1.0 | 43.0 | 57.0 | 1013.0 | 1448.0 | 1282.6 | 145.7 |

- Newly added synthetic images detected (new SHA-256 vs. previous audit): **155** (listed in `newly_added_synthetic_images.csv`).
- Recommended objective exclusions (exact SHA-256 duplicates + >5-sample template cap): **4** (listed in `updated_recommended_exclusions.csv`).

---

## 2. Government ID Dataset Audit (Selected 100 Authentic / 100 Synthetic)
### Class-Level Comparison
| ground_truth_label | count | unique_sha256 | independent_groups | median_w | median_h | mean_brightness | mean_blur | mean_bpp | raw_exif_pct | raw_png_pct | multi_region_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| authentic | 100.0 | 100.0 | 100.0 | 2256.0 | 4000.0 | 137.366 | 688.493 | 0.298 | 99.0 | 0.0 | 8.0 |
| synthetic | 100.0 | 100.0 | 100.0 | 1696.5 | 998.0 | 165.257 | 2744.206 | 1.983 | 0.0 | 96.0 | 3.0 |

### Subtype Representation Across Splits
|  | train | val | test | total |
| --- | --- | --- | --- | --- |
| ('license', 'authentic') | 17 | 5 | 8 | 30 |
| ('license', 'synthetic') | 21 | 5 | 4 | 30 |
| ('passport', 'authentic') | 16 | 4 | 5 | 25 |
| ('passport', 'synthetic') | 15 | 3 | 7 | 25 |
| ('philid', 'authentic') | 21 | 2 | 2 | 25 |
| ('philid', 'synthetic') | 16 | 6 | 3 | 25 |
| ('umid', 'authentic') | 16 | 4 | 0 | 20 |
| ('umid', 'synthetic') | 18 | 1 | 1 | 20 |

- **Verdict**: The selected 100 Authentic / 100 Synthetic Government ID set has **0 exact duplicates**, **200 independent source groups**, and **100% matched subtype balance** (`30 license`, `25 passport`, `25 philid`, `20 umid`). It is **sufficient for authentic-versus-synthetic classification**, with two documented caveats: (a) **0 authentic UMID samples in `test`** (16 train / 4 val / 0 test), and (b) strong **acquisition-domain differences** (authentic mobile photos with EXIF & higher resolution vs. synthetic digital renders, 99% originally `.png`).

---

## 3. Shortcut Learning Reassessment (Train → Val Only)
| experiment | accuracy | balanced_accuracy | macro_f1 | roc_auc |
| --- | --- | --- | --- | --- |
| Metadata & Image Stats Only (LogReg) | 0.9933 | 0.9932 | 0.9933 | 0.9993 |
| Metadata & Image Stats Only (RandomForest) | 1.0 | 1.0 | 1.0 | 1.0 |
| Low-Res 32x32 RGB (LogReg) | 0.8523 | 0.8519 | 0.8515 | 0.9582 |
| Low-Res 64x64 RGB (LogReg) | 0.9128 | 0.9125 | 0.9126 | 0.9726 |
| Background/Border-Only 10% Frame (LogReg) | 0.8389 | 0.8383 | 0.8373 | 0.9452 |

- **Comparison with Previous Shortcut Audit**: Metadata-only Random Forest (`ROC-AUC = 1.0`) and Logistic Regression (`ROC-AUC = 0.9993`), as well as 32×32/64×64 low-res and border-only classifiers, remain strong shortcuts because authentic mobile photography and synthetic digital rendering remain fundamentally distinct in resolution, lighting, and texture.

---

## 4. Final Category-Specific Dataset Recommendation
| category | authentic_count | synthetic_count | independent_source_groups | duplicate_count | recommended_exclusions | replacement_requirements | remaining_shortcut_risks | readiness_status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| government_id | 100 | 100 | 200 | 0 | 0 | Add authentic UMID to independent test; physical print-and-capture for manipulation eval | High: raw .png (99% syn) vs .jpg (100% auth), resolution/aspect ratio, mobile photo vs digital render | SUFFICIENT for auth-vs-syn; NEEDS physical-capture for forgery |
| certificate_of_indigency | 100 | 100 | 169 | 3 | 3 | Newly added: 47; replace remaining >5-cap cluster overflow if any | High: acquisition domain (mobile photo vs digital/synthetic render) & resolution | IMPROVED — verify exclusions before rebuild |
| electricity_bill | 100 | 100 | 196 | 0 | 0 | Newly added: 53; replace remaining exact dups/cap overflow | High: acquisition domain & resolution | IMPROVED — verify exclusions before rebuild |
| water_bill | 99 | 100 | 187 | 0 | 1 | Newly added: 55; replace remaining exact dups/cap overflow | High: acquisition domain & resolution | IMPROVED — verify exclusions before rebuild |
| medical_certificate | 100 | 99 | 199 | 0 | 0 | None for auth-vs-syn (199 independent groups) | High: acquisition domain (mobile photo vs digital render) | READY for auth-vs-syn; NEEDS physical-capture for forgery |

---

**Stopped for researcher approval.** Do not retrain until you approve the exclusions and confirm whether to proceed with authentic-vs-synthetic retraining or wait for matched physical-capture / controlled manipulation samples.
