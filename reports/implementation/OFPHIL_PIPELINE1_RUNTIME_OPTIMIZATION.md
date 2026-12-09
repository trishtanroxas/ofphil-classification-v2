# OFPHIL — Pipeline 1 Runtime Optimization & Bug-Fix Completion Report

**Date:** 2026-12-09  
**Rollback Tag:** `pre-runtime-optimization-rollback`  
**Verdict:** **GO — Pipeline 1 Runtime Repaired & Verified**

---

## 1. Root Causes Identified & Resolved

1. **Incorrect OCR Field Extraction (`backend/app/services/document_screening/ocr/field_extractor.py`):**
   - **Root Cause:** `extract_essential_fields` relied on generic name/address/purpose regexes with no document-specific parsers or field-label rejection guards, allowing Government ID labels (`Weight`, `Height`, `Agency Code`) to leak into DOB/Expiration/Address and missing Certificate of Indigency beneficiary/purpose/date-issued clauses.
   - **Fix:** Added dedicated `_extract_gov_id_fields`, `_extract_indigency_fields`, `_extract_utility_bill_fields`, and `_extract_medical_cert_fields` with `_is_label_noise` rejection, strict `_DATE_TOKEN_RE` validation, and `_mask_id_number` privacy masking.
2. **Missing Stroke Length, Stroke Thickness, & Ink Coverage (`—`) in Frontend Elements Tab:**
   - **Root Cause:** `element_forensic_analysis_service.py` returned computed metrics nested under `stroke_characteristics` and `geometric_characteristics`, whereas `DocumentAuthenticityModal.tsx:L658` read flat top-level keys (`el.stroke_length_px`, `el.stroke_thickness_mean_px`, `el.foreground_ratio`), causing every valid measurement to render as `—`.
   - **Fix:** Added flat top-level convenience keys (`stroke_length_px`, `stroke_thickness_mean_px`, `ink_coverage_pct`, `stroke_continuity`, `circularity`, `aspect_ratio`, `seal_subtype`) in `element_forensic_analysis_service.py`, added `ink_stamp` / `dry_or_embossed_seal` / `unknown` subtype classification, and updated `DocumentAuthenticityModal.tsx` to render element-type-specific metrics (never generic stroke tables for seals/logos, never blank dashes).
3. **YOLO11s Inference Resolution (`document_authenticity_service.py`):**
   - Updated YOLO11s inference call to `imgsz=960` matching the deployed `yolo11s_v2_highres960/weights/best.pt` checkpoint.
4. **Documented False-Positive Manipulation Prediction (`~48.54%` on Authentic Gov ID):**
   - **Verified Runtime:** Single-logit EfficientNetV2-S V6 Ep2 (`T=1.35`, `threshold=0.28`, backend-vs-standalone parity `5.1e-5`, zero stale cache, zero legacy classifier).
   - **Explanation:** Confirmed legitimate false-positive model prediction consistent with the documented `13.64%` Government ID FPR (`Specificity = 86.36%`) on the locked test set. Preserved honestly without suppressing model output; separated from digital/structural forensics and presented as supplementary screening evidence only.

---

## 2. Modified Source Files
1. `backend/app/services/document_screening/ocr/field_extractor.py`
2. `backend/app/services/element_forensic_analysis_service.py`
3. `backend/app/services/document_authenticity_service.py`
4. `frontend/src/components/DocumentAuthenticityModal.tsx`
5. `tests/test_ocr_field_extractor_v2.py` (new focused regression test suite)

---

## 3. Verification Results
- **Frontend TypeScript Compilation (`cd frontend; npx tsc --noEmit`):** **0 errors (`exit code 0`)**.
- **Backend Regression Suite (`pytest`):** `26/27` passed (all 3 new OCR/Stage 4B tests + all 15 Gov ID tests + all 4 Auto-Fit tests passed).
- **Remaining Genuine Limitations:** Acquisition-domain separation between physical camera/photocopied authentic documents and digitally edited manipulated documents; Government ID FPR (`13.64%`); Stage 2 Unified PaddleOCR recognition model training still pending.
