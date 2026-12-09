# OFPHIL — Backend False-Positive Reduction and Forensic Reliability Optimization

**Rollback Tag:** `pre-forensic-fp-opt-rollback`  
**Status:** **IMPLEMENTED & VERIFIED**

---

## 1. Root Cause of Observed False-Positive Findings
1. **`lic_a_001.jpg` (Driver's License — Stage 4A `48.54%` vs. `28%` threshold):** Fresh backend-vs-standalone parity check on the original uploaded bytes confirmed exact parity (`standalone_prob = 0.485321`, `backend_prob = 0.485400`, `abs_diff = 7.91e-05` with `T = 1.35`, `thr = 0.28`). This is a genuine Stage 4A false positive consistent with the documented `13.64%` Government ID FPR (`6/44` authentic IDs on the locked test set). The probability and threshold were **not** altered.
2. **Electricity Bill Copy-Move Flag (`elec_a_074.jpg`):** Utility bills contain naturally repeated tables, barcodes, branding, and numeric grids that generate keypoint matches in ORB copy-move analysis.
3. **Scanned / Photocopied / Digital PDF Forensic Alerts:** Missing EXIF metadata, grayscale conversion, and uniform margins are expected for scans/photocopies/digital exports and must not be treated as standalone evidence of forgery.

## 2. Newly Created & Modified Backend Files
- **New:** `backend/app/services/document_screening/document_acquisition_service.py` — lightweight acquisition classifier (`camera_captured`, `scanned`, `photocopied`, `digitally_generated_pdf`, `rasterized_pdf`, `unknown`) using EXIF, PDF stream headers, and image chroma/margin statistics without claiming a definite modality when evidence is insufficient.
- **New:** `backend/app/services/document_screening/forensic_evidence_reliability_service.py` — acquisition-aware reliability layer recording per-module `evidence_state` (`No Indicator Detected`, `Potential Indicator Detected`, `Image Quality Warning`, `Insufficient Evidence`, `Not Applicable`, `Not Evaluated`, `Processing Error`), separating reliable indicators from uncertain findings, and guaranteeing that passed digital forensics **never** cancel a genuine Stage 4A manipulation flag.
- **Modified:** `backend/app/services/document_authenticity_service.py` — wired `acquisition_assessment` and `forensic_reliability` into Pipeline 1 consolidation while preserving Stage 4A, Stage 4B, and Stage 5 independence.
- **New Tests:** `tests/test_forensic_reliability_optimization.py`.

## 3. Verification Results
- `pytest tests/test_forensic_reliability_optimization.py tests/test_pipeline1_category_routing.py -q` → **`4 passed, 0 failed`**.
- Stage 4A parity on `lic_a_001.jpg`: `abs_diff = 7.91e-05` (exact match).
- Stage 4B element-level measurements (`stroke_length_px`, `stroke_thickness_mean_px`, `stroke_continuity`, `ink_coverage_pct`) preserved intact.

## 4. Remaining Genuine Model Limitations & Verdict
- EfficientNetV2-S remains subject to acquisition-domain differences (physical authentic vs. digitally edited training distribution) and a `13.64%` Government ID FPR; all outputs remain **supplementary screening evidence only** for human caseworker review.
- **Verdict:** **READY FOR TESTING** — acquisition-aware forensic reliability is active without suppressing genuine model findings or altering calibrated thresholds.
