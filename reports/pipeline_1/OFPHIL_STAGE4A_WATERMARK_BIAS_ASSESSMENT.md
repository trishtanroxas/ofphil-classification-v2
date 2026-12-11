# OFPHIL Pipeline 1 Stage 4A — Watermark & Acquisition Bias Assessment

**Date:** 2026-12-11  
**Total Inspected Documents:** `1,357` raw images (`667` Authentic, `690` Manipulated) across all 5 categories (`data/raw/supporting document/physical/` — read-only).  
**Quantitative Table:** `reports/pipeline_1/stage4a_watermark_distribution.csv`

---

## 1. Watermark, Format & Layout Distribution Summary

| Document Category | Class | Total | `.png` % | Portrait % | High-Sat Red Overlay % | Center Red Marking % |
|---|---|---:|---:|---:|---:|---:|
| **Government ID** | Authentic | 267 | 0.0% | 83.1% | 44.6% *(card design/flag)* | 39.3% |
| **Government ID** | Manipulated | 290 | **97.2%** | **29.7%** | 37.9% | 38.6% |
| **Certificate of Indigency** | Authentic | 100 | 0.0% | 100.0% | 3.0% | 1.0% |
| **Certificate of Indigency** | Manipulated | 100 | 0.0% | 100.0% | 9.0% | 0.0% |
| **Medical Certificate** | Authentic | 100 | 0.0% | 96.0% | **0.0%** | 0.0% |
| **Medical Certificate** | Manipulated | 100 | **70.0%** | 100.0% | **78.0%** | 1.0% |
| **Electricity Bill** | Authentic | 100 | 0.0% | 99.0% | 8.0% | 2.0% |
| **Electricity Bill** | Manipulated | 100 | **40.0%** | 100.0% | 13.0% | 0.0% |
| **Water Bill** | Authentic | 100 | 0.0% | 100.0% | 28.0% | 6.0% |
| **Water Bill** | Manipulated | 100 | 0.0% | 100.0% | 24.0% | 0.0% |

---

## 2. Confirmed Dataset Biases & Confounding Factors
1. **Class-Exclusive Watermark Shortcut (Severe in Medical Certificates):** `78.0%` of manipulated medical certificates contain high-saturation red research/stamp overlays vs. `0.0%` of authentic medical certificates. Synthetic research markings (`SAMPLE`, `SYNTHETIC`, `RESEARCH ONLY`) also appear exclusively in the manipulated class across categories.
2. **Physical vs. Digital Acquisition Confounding:** Authentic documents are `100%` camera-captured `.jpg/.jpeg` (`0/667` `.png`), whereas manipulated documents are heavily `.png` / digitally rendered (`97.2%` Gov ID, `70.0%` Medical Certificate, `40.0%` Electricity Bill).
3. **Government ID Layout Confounding:** `83.1%` of authentic Gov IDs are portrait (`w < h`) vs. only `29.7%` of manipulated Gov IDs (`70.3%` landscape/combined front-and-back).
4. **AI-Generated vs. Verified Local Manipulation:** Fully synthetic/AI-rendered documents exhibit global texture/rendering differences compared to localized copy-move/text-splicing manipulations and must not be treated as equivalent real-world forgery ground truth.

---

## 3. Evaluation of Standardized Research Annotations on Derived Copies
- **Feasibility & Limitation:** Applying an identical, class-independent research annotation (e.g., uniform footer badge in a separate derived directory) to both authentic and manipulated copies **preserves all original files and existing safety markings**, **but does NOT eliminate watermark bias**.
- **Why:** Because existing synthetic watermarks (varied diagonal text, colors, placements, and red overlays) remain visible ONLY on the manipulated class, EfficientNetV2-S can still trivially detect the *pre-existing* synthetic watermark as a class shortcut even when both classes share an added standardized footer.
- **Recommended Scientific Alternative:**
  1. Use **authorized controlled local-edit manipulations** created directly from authentic-capture-style templates (printed & recaptured under matched camera lighting/compression, with no class-exclusive visual watermarks).
  2. Supplement evaluation with established public document forgery benchmarks (e.g., **DocTamper**, **MIDV-2020** tampered subsets) under proper academic licensing.

---

## 4. Practical Dataset Correction Plan (No Full Regeneration)
1. **Retain:** All `100%` `.jpg`-matched `certificate_of_indigency` (`189` deduplicated) and `water_bill` (`194` deduplicated) samples, plus deduplicated authentic samples (`exclusion_manifest_v8.csv` already removes `49` exact/perceptual duplicates).
2. **Review / Flag:** `78` red-overlay manipulated medical certificates and `282` `.png` manipulated Gov IDs — tag with `has_research_watermark` and `acquisition_source` metadata so subgroup evaluation can measure shortcut reliance.
3. **Exclude from Unbiased Generalization Claims:** Do not use watermark-confounded synthetic samples to claim unbiased real-world forgery detection.
4. **Independent Test Set:** Lock a small, manually audited, **acquisition-matched** test set (printed & camera-recaptured controlled edits + authentic captures) strictly excluded from training.

---

## 5. Final Dataset Readiness Verdict: **`NO-GO`** *(for watermark-free / unbiased Stage 4A retraining)*
- **Reason:** Severe class-exclusive watermark (`78%` vs `0%` in Medical Certificates), `.jpg` vs. `.png` acquisition confounding (`97.2%` in Gov IDs), and Gov ID layout skew (`83.1%` vs `29.7%` portrait) remain unresolved in the raw manipulated pool.
- **For Sunday's Defense:** Keep the existing production V6 checkpoint untouched, do **not** launch new Stage 4A retraining on watermark-confounded data, and report this watermark/acquisition bias assessment transparently in Chapter 4/5 Limitations.
