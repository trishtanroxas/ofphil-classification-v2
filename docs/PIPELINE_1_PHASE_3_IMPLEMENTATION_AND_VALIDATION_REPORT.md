# OFPHIL — Pipeline 1 Phase 3: Detection Accuracy Investigation & Frontend Completion Report

**Date:** 2026-11-29  
**Architecture Baseline:** Finalized & Locked (`pin#arch`)  
**Status Legend:** `IMPLEMENTED_AND_TESTED` | `IMPLEMENTED_BUT_NOT_VALIDATED` | `PARTIALLY_IMPLEMENTED` | `NOT_CONFIGURED` | `FAILED`

---

## 1. Root-Cause Analysis of Phase 2 Metrics (Annotation Verification)

Inspected `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv` (2,921 rows) against all **224** matching image files on disk under `data/raw/supporting document/supporting_docu/`:

- **Coordinate & Scaling Verification:** `Dimension mismatches = 0 / 224`. All ground-truth bounding boxes match actual image dimensions on disk. **Phase 2 metrics were NOT caused by coordinate or IoU calculation bugs.**
- **Signature Root Cause (`n = 392` across 153 files):**
  - Category distribution: `government_id: 282 (71.9%)`, `certificate_of_indigency: 80 (20.4%)`, `medical_certificate: 29 (7.4%)`, `water_bill: 1 (0.3%)`.
  - Normalized vertical position `rel_y`: `min=0.11, p25=0.30, median=0.44, p75=0.60`.
  - **Root cause:** `SignatureScreeningService` searched only the lower band (`y >= 0.45 * h`), discarding >50% of real signatures (primarily on IDs), while morphological dilation merged printed text lines into false positives.
- **Stamp & Seal Root Cause (`n = 59` across 51 files):**
  - Category distribution: `certificate_of_indigency: 39`, `medical_certificate: 20` (**0** on `government_id`, `electricity_bill`, `water_bill`).
  - **Root cause:** Classical Circular Hough Transform ran across all 224 documents (including 141 IDs and utility bills with zero stamps), triggering false circles on ID photos, logos, and utility charts.

---

## 2. Document-Level Held-Out Test Split Evaluation (No Data Leakage)

Split 224 institutional documents at the document level (`seed=42`): **Train = 156 (70%)**, **Validation = 33 (15%)**, **Held-Out Test = 35 (15%)**.

| Detector & Mode | Split | TP | FP | FN | Precision | Recall | F1-Score | Mean IoU |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Signature (Baseline lower-band) | Full 224 (Phase 2) | 81 | 725 | 311 | 0.1005 | 0.2066 | 0.1352 | 0.5244 |
| Signature (Baseline lower-band) | **Held-Out Test (35)** | 6 | 125 | 47 | 0.0458 | 0.1132 | 0.0652 | 0.5056 |
| Signature (Full-page heuristic) | **Held-Out Test (35)** | 4 | 113 | 49 | 0.0342 | 0.0755 | 0.0471 | 0.4138 |
| Stamp/Seal (Phase 2 tightened) | **Held-Out Test (35)** | 1 | 124 | 8 | 0.0080 | 0.1111 | 0.0149 | 0.7302 |

### Conclusion & Approved Architecture Recommendation (No Unapproved Models Added)
Classical morphological/Hough heuristics **cannot** achieve reliable precision/recall on cluttered real-world institutional documents (`F1 <= 0.0652` for signatures, `F1 = 0.0149` for stamps). Per locked `pin#arch` rules, no unapproved model was silently introduced.

**Recommended Next Step (Requires Explicit Training Authorization):**
- **Model:** **Mask R-CNN** (ResNet-50-FPN backbone, already approved in `pin#arch` for Signature & Stamp Localization).
- **Classes:** 2 foreground classes (`SIGNATURE`, `STAMP_OR_SEAL`) + background.
- **Training Data:** Existing 392 `SIGNATURE` and 59 `STAMP_OR_SEAL` ground-truth boxes using the 156/33/35 document-level split; augment `STAMP_OR_SEAL` (rotations, scale jitter, color/contrast jitter) or collect ≥150 additional real stamp annotations to address class imbalance.
- **Validation Target:** Held-out test `F1 >= 0.75` and `mIoU >= 0.50` before replacing the heuristic fallback.

---

## 3. Frontend 6-Tab Document Authenticity Modal & Lightbox Implementation

Implemented [frontend/src/components/DocumentAuthenticityModal.tsx](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/frontend/src/components/DocumentAuthenticityModal.tsx) and integrated it into [frontend/src/app/(caseworker)/documents/page.tsx](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/frontend/src/app/(caseworker)/documents/page.tsx):

| Feature / Tab | Backend Endpoint / Artifact URL | Implementation Status |
| :--- | :--- | :--- |
| **1. Overview & OCR** | `GET /api/v1/documents/{id}`, `GET /api/v1/documents/{id}/download` | `IMPLEMENTED_BUT_NOT_VALIDATED` *(tsc passed; live browser visual QA pending)* |
| **2. Pipeline Progress** | `GET /api/v1/documents/{id}/progress` (persists across modal close/reopen) | `IMPLEMENTED_BUT_NOT_VALIDATED` |
| **3. Digital Forensics Gallery + Zoom Lightbox** | `GET /api/v1/documents/{id}/artifacts/{ela,laplacian,orb_copy_move,edge_gradient,anomaly_heatmap,anomaly_overlay}` | `IMPLEMENTED_BUT_NOT_VALIDATED` |
| **4. Signature & Stamp Gallery** | `GET /api/v1/documents/{id}/artifacts/{annotated_signatures,annotated_stamps,crop_*}` | `IMPLEMENTED_BUT_NOT_VALIDATED` |
| **5. ID Forgery Detection (EdgeDoc)** | Displays honest `MODEL_NOT_CONFIGURED` / `SKIPPED`, 4-ID scope, PhilHealth exclusion | `IMPLEMENTED_BUT_NOT_VALIDATED` |
| **6. Evidence Aggregation** | Displays `AUTHENTIC \| COUNTERFEIT \| INCONCLUSIVE \| NEEDS_VERIFICATION`, explanation, passed/suspicious/unevaluated lists, 10-row evidence table | `IMPLEMENTED_BUT_NOT_VALIDATED` |

---

## 4. Assessment Safety, API & Pipeline 3 Regression Status

| Component | Verification Evidence | Status |
| :--- | :--- | :--- |
| **Stage 6 Assessment Rules (Cases A–J)** | `test_stage6_assessment_rules_cases_a_through_j` — 10/10 cases passed; `MODEL_NOT_CONFIGURED` routes to `NEEDS_VERIFICATION`; isolated anomaly never returns `COUNTERFEIT`. | `IMPLEMENTED_AND_TESTED` |
| **Forensic Artifact Generation (6 PNGs)** | `test_forensic_artifact_generation_and_png_validity` — all 6 PNGs valid, identical dimensions, EXIF metadata excluded from spatial heatmap. | `IMPLEMENTED_AND_TESTED` |
| **Pipeline 3 ML Regression (27 Predictors)** | `test_pipeline3_ml_regression` + `test_ml_integration.py` — LR (`0.9607`), CatBoost + `ShapValues` (`0.8992`), EBM (`0.9513`), Soft Voting Ensemble (`0.9371`) all passed. | `IMPLEMENTED_AND_TESTED` |
| **Frontend TypeScript Compilation** | `Set-Location frontend; npx tsc --noEmit` — 0 errors. | `IMPLEMENTED_AND_TESTED` |
| **ResNet-50 & EdgeDoc Checkpoints** | `models/phase_04/resnet50/best_model.pt` and `models/phase_04/edgedoc/edgedoc_weights.pth` absent on disk. | `NOT_CONFIGURED` |
| **Mask R-CNN Signature/Stamp Training** | Proposed above; awaiting authorization to train on 156/33/35 split. | `NOT_CONFIGURED` |

---

## 5. Remaining Limitations
1. Classical signature/stamp heuristics remain low-precision on real institutional documents until **Mask R-CNN** is authorized and trained.
2. Live browser screenshots of the newly added 6-tab modal require an interactive browser session against a running frontend/backend server; therefore, frontend tabs are honestly marked `IMPLEMENTED_BUT_NOT_VALIDATED` rather than `IMPLEMENTED_AND_TESTED`.
3. ResNet-50 and EdgeDoc weights remain `NOT_CONFIGURED`.
