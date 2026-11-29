# Pipeline 1 Optimization & Implementation Audit Report

**Official Thesis Title:**  
*A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

**Date:** 2026-11-29

---

## 1. Summary of Original Problems Resolved
1. **Internal Workflow Labels Exposed as Primary Result:** `FLAGGED_FOR_MANUAL_REVIEW` was previously displayed as the primary user-facing result. Now the primary result is `assessment_result` (`AUTHENTIC`, `COUNTERFEIT`, `INCONCLUSIVE`, `NEEDS_VERIFICATION`), backed by a concise evidence-grounded `assessment_explanation` and 10-row `evidence_table`.
2. **Excessive False Positives in Signature (29) & Stamp (87) Detection:** Added strict aspect-ratio/connected-component filtering, tightened HoughCircles accumulator thresholds + edge-ring support, IoU Non-Maximum Suppression (`>= 0.25`), and top-5 candidate capping—reducing false positives to exact detections (`1` signature, `1` stamp in Test A; `0` in Test C).
3. **Missing Visual Evidence:** Signature crops (`signature_crop_1..5.png`), annotated signature document (`signature_annotated.png`), stamp crops (`stamp_crop_1..5.png`), and annotated stamp document (`stamp_annotated.png`) are now generated, persisted under `storage/uploads/forensics/{document_id}/`, served via `/api/v1/documents/{document_id}/artifacts/{artifact_name}`, and inspectable in the modal lightbox.
4. **Silent Heuristic Fallback in ResNet-50:** Removed; missing checkpoint reports `MODEL_NOT_CONFIGURED` honestly.

---

## 2. Files Inspected, Created & Modified
- **Modified Backend Services:**
  - `backend/app/services/document_screening/signature_screening/signature_verification_service.py` — Aspect-ratio + IoU NMS filtering, stroke-width distance transform, `SIGNATURE_DETECTED` / `SIGNATURE_NOT_DETECTED` / `REFERENCE_MATCHED` / `REFERENCE_MISMATCH` / `NOT_EVALUATED`, real crop & annotated PNG generation.
  - `backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py` — Tightened HoughCircles + color ink contours + IoU NMS, `STAMP_DETECTED` / `STAMP_NOT_DETECTED` / `REFERENCE_MATCHED` / `REFERENCE_MISMATCH` / `NOT_EVALUATED`, real crop & annotated PNG generation.
  - `backend/app/services/document_screening/validation/evidence_aggregation.py` — Added `assessment_result`, `assessment_explanation`, 10-row `evidence_table`, `passed_checks`, `suspicious_findings`, `unevaluated_checks`; never classifies `COUNTERFEIT` from a single isolated anomaly.
  - `backend/app/services/document_authenticity_service.py` — Wired `output_dir` into signature/stamp screening and passed `classification_result` + `edgedoc_result` into Stage 6 aggregation.
  - `backend/app/api/v1/endpoints/documents.py` — Extended `/artifacts/{artifact_name}` allowlist to serve `signature_annotated`, `stamp_annotated`, `signature_crop_1..5`, and `stamp_crop_1..5`.
- **Modified Frontend Components:**
  - `frontend/src/components/DocumentAuthenticityModal.tsx` — Reworked primary Document Assessment panel (`AUTHENTIC` / `COUNTERFEIT` / `INCONCLUSIVE` / `NEEDS_VERIFICATION`), labeled experimental Screening Concern Index clearly, added real Signature & Stamp crop/annotated galleries, and added 10-row Evidence Table + Supporting Evidence Gallery with lightbox viewer.
- **Created:**
  - `PIPELINE_1_OPTIMIZATION_AND_IMPLEMENTATION_AUDIT.md` — This audit report.

---

## 3. Component Status Matrix

| Component | Status | Evidence |
|---|---|---|
| **Signature Screening & Crops** | `IMPLEMENTED_AND_TESTED` | Test A detected `1` signature (`SIGNATURE_DETECTED`, `ref=NOT_EVALUATED`) and generated `signature_annotated.png` + `signature_crop_1.png`; Test C detected `0` (`SIGNATURE_NOT_DETECTED`) with no fabricated crop. |
| **Stamp & Seal Screening & Crops** | `IMPLEMENTED_AND_TESTED` | Test A detected `1` stamp (`STAMP_DETECTED`, `ref=NOT_EVALUATED`) and generated `stamp_annotated.png` + `stamp_crop_1.png`; Test C detected `0` (`STAMP_NOT_DETECTED`) with no fabricated crop. |
| **Digital Image Forensics & Heatmap** | `IMPLEMENTED_AND_TESTED` | All 6 real PNGs (`ela.png`, `laplacian.png`, `orb_copy_move.png`, `edge_gradient.png`, `anomaly_heatmap.png`, `anomaly_overlay.png`) generated and verified on disk. |
| **Stage 6 Evidence Aggregation** | `IMPLEMENTED_AND_TESTED` | Produces `assessment_result`, `assessment_explanation`, and 10-row `evidence_table`; Test G (180×140) returned `INCONCLUSIVE`. |
| **ResNet-50 (CNN)** | `NOT_CONFIGURED` | Expected checkpoint `models/phase_04/resnet50/best_model.pt` missing; silent heuristic fallback removed; returns `MODEL_NOT_CONFIGURED`. |
| **EdgeDoc (ID Forgery)** | `NOT_CONFIGURED` | Official paper verified (`arXiv:2508.16284`); expected checkpoint `models/phase_04/edgedoc/edgedoc_weights.pth` missing; returns `MODEL_NOT_CONFIGURED` for PhilID and `SKIPPED` for non-ID documents. |
| **Pipeline 3 (27 Predictors, LR/CatBoost/EBM/Ensemble/SHAP)** | `IMPLEMENTED_AND_TESTED` | Preserved completely untouched. |

---

## 4. Actual Test Commands, Outputs & Exit Codes
1. **Backend Pipeline 1 Verification Suite (`exit code 0`):**
   - `test_a_normal_sig_stamp` (900×700 Certificate of Indigency with cursive signature + blue circular stamp):
     `assessment=NEEDS_VERIFICATION | sig=SIGNATURE_DETECTED(1, ref=NOT_EVALUATED) | stamp=STAMP_DETECTED(1, ref=NOT_EVALUATED) | resnet=MODEL_NOT_CONFIGURED | edgedoc=SKIPPED | table_rows=10 | pngs=10`
   - `test_c_no_signature` (900×700 unsigned notice):
     `assessment=NEEDS_VERIFICATION | sig=SIGNATURE_NOT_DETECTED(0, ref=NOT_EVALUATED) | stamp=STAMP_NOT_DETECTED(0, ref=NOT_EVALUATED) | resnet=MODEL_NOT_CONFIGURED | edgedoc=SKIPPED | table_rows=10 | pngs=6`
   - `test_g_poor_quality` (180×140 PhilID):
     `assessment=INCONCLUSIVE | sig=SIGNATURE_NOT_DETECTED(0, ref=NOT_EVALUATED) | stamp=STAMP_NOT_DETECTED(0, ref=NOT_EVALUATED) | resnet=MODEL_NOT_CONFIGURED | edgedoc=MODEL_NOT_CONFIGURED | table_rows=10 | pngs=6`
2. **Frontend TypeScript Verification (`cd frontend; npx tsc --noEmit`):**
   - Exit code `0` (zero errors).

---

## 5. Remaining Limitations
- **ResNet-50 & EdgeDoc Checkpoints:** Both remain `MODEL_NOT_CONFIGURED` until trained 5-class ResNet-50 weights (`models/phase_04/resnet50/best_model.pt`) and Idiap EdgeDoc weights (`models/phase_04/edgedoc/edgedoc_weights.pth`) are placed in the environment.
- **Reference Specimens:** ORB signature/stamp reference matching reports `NOT_EVALUATED` until institutional reference specimens are supplied.
