# OFPHIL Pipeline 1 Stage 1 — ResNet-50 V6 Watermark & Dataset Bias Assessment

**Date:** 2026-12-11  
**Model & Manifest Audited:** ResNet-50 V6 (`models/pipeline_1/stage_01_document_classification/resnet50/final_v6_jpeg95_10ep/best_model.pt`)  
**Exact Dataset Manifest:** `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv`  
**Quantitative Table:** `reports/pipeline_1/stage1_watermark_distribution.csv`  
**Scope:** CPU-only dataset audit (no training, no checkpoint modification, original files and research watermarks preserved).

---

## 1. Dataset Overview & Split Composition

- **Total Images:** `1,254` (`838` train / `211` val / `205` locked test)
- **Authenticity Composition:** `595` `AUTHENTIC` (`AUTHENTIC_PHYSICAL_OR_SCAN`) and `659` `SYNTHETIC_MANIPULATED` (`SYNTHETIC_RESEARCH_SPECIMEN`)
- **Acquisition (`capture_type`):** `SYNTHETIC` (`659`), `PHYSICAL_PHOTO` (`382`), `SCAN_OR_NO_EXIF` (`142`), `PHOTOCOPY` (`71`)
- **Format Standardization:** All `1,254` training/evaluation images are re-encoded `.jpg` (JPEG95), derived from `806` `.jpg`, `365` `.png`, and `83` `.jpeg` raw source files.

### Per-Category and Per-Split Breakdown

| Category | Split | Total | Authentic | Synthetic | Raw `.png` % | Portrait % | Median Res (W×H) | High-Sat Red Overlay % | Center Red Marking % | Verified Groups | Near-Dup (`dHash≤6`) |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| `certificate_of_indigency` | train | 131 | 68 | 63 | 0.0% | 100.0% | 1000×1450 | 7.6% | 0.0% | 78 | 67 |
| `certificate_of_indigency` | val | 33 | 17 | 16 | 0.0% | 100.0% | 1000×1430 | 0.0% | 0.0% | 20 | 14 |
| `certificate_of_indigency` | test | 33 | 15 | 18 | 0.0% | 100.0% | 1000×1392 | 0.0% | 0.0% | 17 | 18 |
| `electricity_bill` | train | 128 | 68 | 60 | 0.8% | 99.2% | 1157×1789 | 9.4% | 0.0% | 102 | 54 |
| `electricity_bill` | val | 32 | 17 | 15 | 46.9% | 100.0% | 1336×2172 | 6.2% | 3.1% | 32 | 1 |
| `electricity_bill` | test | 20 | 15 | 5 | 20.0% | 100.0% | 2256×4000 | 10.0% | 0.0% | 20 | 1 |
| `government_id` | train | 343 | 153 | 190 | 53.6% | 52.8% | 1774×1448 | 43.4% | 36.4% | 231 | 48 |
| `government_id` | val | 86 | 35 | 51 | 59.3% | 50.0% | 1774×1024 | 44.2% | 47.7% | 86 | 0 |
| `government_id` | test | 75 | 33 | 42 | 53.3% | 50.7% | 1774×1448 | 41.3% | 33.3% | 61 | 6 |
| `medical_certificate` | train | 136 | 69 | 67 | 43.4% | 97.1% | 1359×1900 | 39.0% | 0.7% | 135 | 7 |
| `medical_certificate` | val | 34 | 17 | 17 | 0.0% | 100.0% | 1874×2827 | 38.2% | 0.0% | 34 | 2 |
| `medical_certificate` | test | 29 | 14 | 15 | 37.9% | 100.0% | 1211×1666 | 41.4% | 0.0% | 29 | 0 |
| `water_bill` | train | 100 | 50 | 50 | 0.0% | 100.0% | 943×1356 | 7.0% | 1.0% | 77 | 48 |
| `water_bill` | val | 26 | 13 | 13 | 0.0% | 100.0% | 1069×1434 | 0.0% | 0.0% | 26 | 9 |
| `water_bill` | test | 48 | 11 | 37 | 0.0% | 100.0% | 850×1134 | 16.7% | 0.0% | 31 | 33 |

---

## 2. Category-Specific Watermark Patterns, Templates & Duplicate Leakage

1. **Differentiating Research Watermarks from Legitimate Document Design:**
   - **`government_id` (`41.3%–44.2%` high-sat red; `33.3%–47.7%` center red):** High-saturation red appears in both authentic (`44.6%` raw) and synthetic (`37.9%` raw) IDs largely due to legitimate Philippine flag/seal/card design elements, alongside synthetic research markings on fake IDs.
   - **`medical_certificate` (`38.2%–41.4%` high-sat red):** Driven almost entirely by class-exclusive red research/stamp overlays on synthetic medical certificates (`78.0%` of synthetic vs. `0.0%` of authentic in the Stage 4A raw audit).
   - **`water_bill` & `electricity_bill`:** Red regions primarily reflect utility provider logos/headers (e.g., Maynilad/Meralco accents) rather than research watermarks.
2. **Templates & Source-Document Groups:**
   - `21` distinct `template_id`s across `764` `dev_verified_group_id`s (`0` cross-split overlap) and `963` `verified_group_id`s (`16` cross-split overlaps).
3. **Exact & Near-Duplicate Images:**
   - **Exact SHA-256 duplicates:** `0` across all `1,254` JPEG95 images (`0` cross-split).
   - **Near-duplicates (`dHash` Hamming distance ≤ 6):** `627` total pairs, including **`39` cross-split near-duplicate pairs** concentrated in repeated form templates (`certificate_of_indigency` and `water_bill`).

---

## 3. Statistical Association with the Five Document Labels

| Feature | χ² | p-value | Cramér's V | Interpretation |
|---|---:|---:|---:|---|
| `orientation` (portrait vs. landscape) | 427.59 | 3.04e-91 | **0.5839** | Strong dataset correlation (`government_id` ~50% landscape vs. 97–100% portrait elsewhere) |
| `center_red_marking` | 324.13 | 6.75e-69 | **0.5084** | Strong dataset correlation (concentrated in `government_id` card/flag designs) |
| `high_sat_red_overlay` | 190.94 | 3.32e-40 | **0.3902** | Moderate-to-strong dataset correlation (`government_id` + synthetic `medical_certificate`) |
| `raw_ext` (`.jpg` / `.jpeg` / `.png`) | 365.72 | 3.99e-74 | **0.3819** | Moderate-to-strong dataset correlation (`.png` absent in indigency/water bills) |
| `capture_type` | 218.95 | 3.92e-40 | **0.2412** | Moderate dataset correlation |
| `authenticity_label` | 10.55 | 0.0322 | **0.0917** | Weak correlation (authentic/synthetic roughly balanced per category) |

> [!IMPORTANT]
> **Dataset Correlation vs. Model Shortcut Reliance:** The Cramér's V values above confirm **dataset-level statistical associations** only. They do **not** prove that ResNet-50 V6 relies on research watermarks as a shortcut for document classification. Confirming actual model shortcut reliance requires counterfactual/occlusion testing or attribution analysis on real-world unwatermarked documents.

---

## 4. ResNet-50 V6 Evaluation Context & Readiness Verdict

- **Recorded Performance (`reports/pipeline_1/resnet50_final_10ep/evaluation_results.json`):** Val Macro F1 `0.8799`, Locked Test (`n=205`) Macro F1 `0.9687`, Conservative Test (`n=161`) Macro F1 `0.9731`.
- **Verdict — ResNet-50 V6 Document Classification:** **`CONDITIONAL GO (Research Prototype / Controlled Scope)`** — Suitable for 5-class document routing in the thesis prototype with documented caveats (`39` cross-split near-duplicate template pairs, synthetic-class inclusion, and unverified counterfactual watermark invariance). Not claimed as shortcut-free without external/unwatermarked real-world validation.
