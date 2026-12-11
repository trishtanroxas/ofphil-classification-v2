# OFPHIL Pipeline 1 — Corrected Stage 1 & Stage 4A Dataset Correction Plan

**Date:** 2026-12-11  
**Policy:** Preserve all RAW originals, checkpoints, and synthetic research watermarks; no automatic training or unnecessary full dataset regeneration.

---

## 1. Stage 1 (ResNet-50 V6)
- **Action:** Retain `final_v6_jpeg95_10ep/best_model.pt` untouched (**CONDITIONAL GO**).
- **Important Correction:** Do **not** automatically downsample Government IDs to 200 samples — adequate subtype coverage (`PhilID`, `Driver's License`, `Passport`, `UMID`) must be preserved.

## 2. Stage 4A (EfficientNetV2-S) — Exact Data Requirements Before Corrective Training
1. **Verified Controlled Manipulation Samples:** Create authorized, localized manipulations (text/date/amount/photo edits) on authentic-style templates, printed and camera-recaptured under matched lighting, background, and JPEG compression — with **zero** class-exclusive visual watermarks.
2. **Balanced Gov ID Layout Coverage:** Match portrait vs. landscape/combined-layout distributions across authentic and manipulated Gov IDs.
3. **Holder & Template-Family Metadata:** Record physical source-document ID, holder ID, and capture session so all derivatives remain strictly grouped within a single split.
4. **Independent Public Benchmark Evaluation:** Supplement evaluation with licensed public document forgery benchmarks (e.g., **DocTamper**, **MIDV-2020** tampered subsets) to validate generalization independent of OFPHIL synthetic markings.
5. **Standardized Research Annotations Caveat:** Uniform class-independent annotations on derived copies do **not** erase pre-existing class-exclusive synthetic watermarks and cannot substitute for acquisition-matched controlled manipulations.
