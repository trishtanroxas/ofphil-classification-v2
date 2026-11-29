# OFPHIL — Pipeline 1 Phase 2: Validation, Detection Accuracy, and Assessment Logic Report

**Validation Date:** 2026-11-29  
**Architecture Baseline:** Finalized & Locked (`pin#arch`)  
**Validation Suite:** [backend/tests/test_pipeline1_phase2_validation.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/tests/test_pipeline1_phase2_validation.py)

---

## 1. Files Inspected & Modified

### Files Inspected
- [backend/app/services/document_screening/signature_screening/signature_verification_service.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_screening/signature_screening/signature_verification_service.py)
- [backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py)
- [backend/app/services/document_screening/forgery_detection/forensic_analyzer.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_screening/forgery_detection/forensic_analyzer.py)
- [backend/app/services/document_screening/validation/evidence_aggregation.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_screening/validation/evidence_aggregation.py)
- [backend/app/services/document_authenticity_service.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_authenticity_service.py)
- [backend/app/services/ml_prediction_service.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/ml_prediction_service.py)
- [frontend/src/app/(caseworker)/documents/page.tsx](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/frontend/src/app/(caseworker)/documents/page.tsx)
- [frontend/src/app/(caseworker)/assessment/page.tsx](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/frontend/src/app/(caseworker)/assessment/page.tsx)
- Ground-truth annotations: `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv` (2,921 total rows: 392 `SIGNATURE`, 59 `STAMP_OR_SEAL`)

### Files Modified
1. [backend/app/services/document_screening/validation/evidence_aggregation.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_screening/validation/evidence_aggregation.py) — Added `MODEL_NOT_CONFIGURED` tracking for ResNet-50 and EdgeDoc into `not_evaluated_modules` (fixing Case F); exempted utility bills (`ELECTRICITY`, `WATER`, `UTILITY`, `BILL`) from signature-required penalty (fixing Case H).
2. [backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py) — Tightened Circular Hough Transform (`param2=80`, `minDist=90`, `edge_density >= 0.05`) and added monochrome top-header decorative circular logo suppression (`cy < 0.25 * h` and `colored_ratio < 0.04`).
3. [backend/tests/test_pipeline1_phase2_validation.py](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/backend/tests/test_pipeline1_phase2_validation.py) — Created comprehensive validation suite covering real GT metrics, synthetic edge cases, Stage 6 Cases A–J, forensic artifact PNG validation, and Pipeline 3 regression.

---

## 2. Ground-Truth Detection Metrics (Real vs. Synthetic)

### A. Real Institutional Annotated Documents (224 Documents Evaluated)
Evaluated against manually annotated ground-truth bounding boxes (`IoU >= 0.15`) from `text_detection_annotations.csv` matched to files under `data/raw/supporting document/supporting_docu/`:

| Detector | Version | TP | FP | FN | Precision | Recall | F1-Score | Mean IoU |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Signature (`SignatureScreeningService`)** | Current | 81 | 725 | 311 | 0.1005 | 0.2066 | 0.1352 | 0.5244 |
| **Stamp/Seal (`StampSealScreeningService`)** | Before Fix | 4 | 1,005 | 55 | 0.0040 | 0.0678 | 0.0075 | 0.5030 |
| **Stamp/Seal (`StampSealScreeningService`)** | **After Fix** | **4** | **833** | **55** | **0.0048** | **0.0678** | **0.0089** | **0.5290** |

> **Honest False-Positive Analysis:** Classical morphological/Hough-circle heuristics alone exhibit high false-positive rates on complex real-world institutional documents (dense printed text lines in the lower half trigger signature candidates; circular emblems, zeros, and photo borders trigger Hough circles). Reference matching remains `NOT_EVALUATED` when no verified specimen exists, and presence detection never claims signer identity or issuing-authority legitimacy.

### B. Synthetic Controlled Edge Cases (Programmatically Generated)
Clearly separated from institutional samples (`_make_synthetic_doc`):

| Synthetic Scenario | Before Fix | After Fix | Expected | Result |
| :--- | :---: | :---: | :---: | :---: |
| Unsigned document (signature count) | 0 | 0 | 0 | PASS |
| Signed document (signature count) | 1 | 1 | ≥ 1 | PASS |
| Faint signature (signature count) | 1 | 1 | ≥ 1 | PASS |
| Multiple signatures (2 signatures) | 2 | 2 | 2 | PASS |
| Single stamped document | 2 | **1** | 1 | **IMPROVED / PASS** |
| Multiple stamps (2 stamps) | 3 | **2** | 2 | **IMPROVED / PASS** |
| Monochrome circular header logo (FP test) | 2 | **0** | 0 | **FIXED / PASS** |
| Low-resolution unsigned document (200×280) | 0 | 0 | 0 | PASS |

---

## 3. Stage 6 Deterministic Assessment Rules Validation (Cases A–J)

### Exact Assessment Rules (`evidence_aggregation.py`)
1. `INSUFFICIENT_IMAGE_QUALITY` (resolution failure or `>= 3` insufficient modules) → **`INCONCLUSIVE`**
2. `len(suspicious_modules) >= 3` → **`COUNTERFEIT`**
3. `len(suspicious_modules) == 2` → **`NEEDS_VERIFICATION`**
4. `len(suspicious_modules) == 1` → **`INCONCLUSIVE`** *(Never `COUNTERFEIT` from a single abnormal metric)*
5. `final_status == "NEEDS_VERIFICATION"` or `len(not_evaluated_modules) >= 1` (including `MODEL_NOT_CONFIGURED` for ResNet-50 / EdgeDoc, or missing signature on signature-required docs) → **`NEEDS_VERIFICATION`**
6. `len(passed_modules) >= 4` and `0` suspicious and `0` insufficient → **`AUTHENTIC`** *(with explicit disclaimer that automated screening does not constitute issuing-authority verification)*
7. Fallback → **`INCONCLUSIVE`**

### Actual Test Results (Cases A–J)

| Case | Scenario | Before Fix | After Fix | Status |
| :---: | :--- | :---: | :---: | :---: |
| **A** | Normal document with sufficient supporting evidence | `AUTHENTIC` | `AUTHENTIC` | PASS |
| **B** | Controlled manipulation (3+ independent suspicious indicators) | `COUNTERFEIT` | `COUNTERFEIT` | PASS |
| **C** | Isolated 1 suspicious forensic indicator | `INCONCLUSIVE` | `INCONCLUSIVE` | PASS |
| **D** | Multiple (2) independent suspicious indicators | `NEEDS_VERIFICATION` | `NEEDS_VERIFICATION` | PASS |
| **E** | Missing reference specimens (`NOT_EVALUATED`) | `NEEDS_VERIFICATION` | `NEEDS_VERIFICATION` | PASS |
| **F** | Unavailable ResNet-50 & EdgeDoc (`MODEL_NOT_CONFIGURED`) | `AUTHENTIC` *(Bug)* | **`NEEDS_VERIFICATION`** | **FIXED / PASS** |
| **G** | Poor image quality (`INSUFFICIENT_EVIDENCE`) | `INCONCLUSIVE` | `INCONCLUSIVE` | PASS |
| **H** | Document not requiring signature (Electricity Bill) | `NEEDS_VERIFICATION` *(Bug)* | **`AUTHENTIC`** | **FIXED / PASS** |
| **I** | Document with no detected stamp | `AUTHENTIC` | `AUTHENTIC` | PASS |
| **J** | Conflicting evidence (passed forensics + suspicious sig + missing metadata) | `INCONCLUSIVE` | `INCONCLUSIVE` | PASS |

---

## 4. Forensic Artifact Validation

Executed `DocumentForensicAnalyzer.generate_forensic_artifacts(raw_bytes, output_dir, max_dim=1200)`:
- **All 6 spatial artifacts generated & verified:** `ela.png`, `laplacian.png`, `edge_gradient.png`, `orb_copy_move.png`, `anomaly_heatmap.png`, `anomaly_overlay.png`.
- **PNG Validity & Dimensions:** All 6 files exist on disk, decode as valid `PNG` via PIL, and share identical `(width, height)` dimensions.
- **Spatial Compatibility:** `spatial_sources` is strictly `['Error Level Analysis (ELA)', 'Laplacian Noise Residual', 'Edge Gradient Magnitude']`. Non-spatial EXIF metadata is **never** represented as a spatial anomaly.

---

## 5. API & Pipeline 3 Regression Test Results

Command executed:
```powershell
$env:PYTHONPATH="backend"; .\venv312\Scripts\python.exe -m pytest backend/tests/test_pipeline1_phase2_validation.py backend/tests/test_documents_authenticity.py backend/tests/test_ml_integration.py -s -v
```
**Result:** **`10 passed in 99.61s`** (0 failures)
- **Pipeline 3 Regression (27 predictors intact — 7 numeric, 20 categorical):**
  - Logistic Regression: `0.9607`
  - CatBoost (with `ShapValues`): `0.8992`
  - EBM (with local explanations): `0.9513`
  - Soft Voting Ensemble: `0.9371` (`mean(0.9607, 0.8992, 0.9513)`)
- **Document Authenticity API Tests:** `test_document_authenticity_full_flow` and `test_invalid_file_upload_rejected` both **PASSED**.

---

## 6. Frontend End-to-End Validation & Remaining Limitations

### Actual Frontend Status (Honest Audit)
- Static inspection of [frontend/src/app/(caseworker)/documents/page.tsx](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/frontend/src/app/(caseworker)/documents/page.tsx) and [frontend/src/app/(caseworker)/assessment/page.tsx](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/frontend/src/app/(caseworker)/assessment/page.tsx) confirms that the **6-tab Document Authenticity modal** (`Overview & OCR`, `Pipeline Progress`, `Digital Forensics`, `Signature & Stamp`, `ID Forgery Detection`, `Evidence Aggregation`), **forensic image gallery**, and **lightbox** are **NOT_IMPLEMENTED** in the current frontend (`0` references to `edgedoc`, `heatmap`, `ela_image`, `stage_progress`).
- Therefore, browser tab screenshots are **not fabricated**; this UI work remains an open frontend implementation task.

### Remaining Limitations
1. **Heuristic Detection Ceiling:** Without a trained deep-learning object detector/segmenter (e.g., Mask R-CNN per `pin#arch`), classical morphological/Hough heuristics produce low precision on cluttered real-world institutional documents (`Signature Precision: 0.1005`, `Stamp Precision: 0.0048`).
2. **Unconfigured Checkpoints:** `models/phase_04/resnet50/best_model.pt` and `models/phase_04/edgedoc/edgedoc_weights.pth` are not present; Stage 6 now honestly routes these to `NEEDS_VERIFICATION`.
3. **Frontend Visual Forensics Modal:** Backend forensic artifacts (`ela.png`, `anomaly_heatmap.png`, etc.) are generated and validated, but the frontend 6-tab gallery & lightbox still need to be built.
