# OFPHIL — Pipeline 1 Optimization & Final System Readiness Report

**Date:** 2026-12-09  
**Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (4,095.5 MB VRAM) + CPU  
**Active Checkpoints:** All finalized Pipeline 1 checkpoints retained and verified untouched.

---

## 1. Confirmed Root Causes
1. **Document Assessment Contradiction (`med_a_003.jpeg`):** Calibrated EfficientNetV2-S evaluated `med_a_003.jpeg` as `AUTHENTIC` (`0.39% < 28%` threshold), and `elec_a_007.jpeg` as `AUTHENTIC` (`0.18% < 28%`), but `screening_status = IMAGE_QUALITY_WARNING` caused the main document table and modal header to display `Needs Verification` / `No Indicators Flagged`.
2. **Contradictory Validation Checks:** `DocumentAuthenticityModal.tsx` displayed `Matched` for `Extracted Text Check` and `Document Category Check` even when required OCR fields were `Not Extracted` and when submitted vs. ResNet-50 detected categories differed.
3. **Medical Certificate OCR Parser Gap:** `ocr_postprocessing_service.py` matched only colon-labeled medical certificate fields (`Patient Name:`, `Diagnosis:`) and missed OFPHIL's narrative Medical Certificate wording (`have examined <NAME> ... found to have <DIAGNOSIS>`).
4. **Session Persistence & Dossier Auth:** `backend/app/core/security.py` previously fell back to a random runtime secret across reloads, and `frontend/src/app/(caseworker)/patients/[patient_id]/page.tsx` omitted `Authorization: Bearer` on `safeFetch()` requests.

## 2. Actual Implementation Fixes
- **Hybrid OCR Architecture:** Added optional Google Cloud Vision adapter (`backend/app/services/document_screening/ocr/google_vision_adapter.py`, `DOCUMENT_TEXT_DETECTION`, disabled by default) and integrated it into `run_targeted_easyocr_fallback()` in `ocr_postprocessing_service.py` (Primary: PaddleOCR PP-OCRv5 -> Optional Cloud OCR when authorized/configured -> Offline Fallback: EasyOCR).
- **Medical Certificate Structured Extraction:** Extended `ocr_postprocessing_service.py` to extract narrative OFPHIL Medical Certificate fields (`Patient Name`, `Diagnosis`, `Date Issued`, `Attending Physician`) strictly from raw OCR text without fabricating values from patient profiles.
- **Consistent Document Assessment UI:** Renamed `Authenticity` -> `Document Assessment` in `assessment/page.tsx`; mapped calibrated EfficientNetV2-S outputs directly to `Authentic` (green) and `Tampered` (red) across both the main table and `DocumentAuthenticityModal.tsx`; fixed `Extracted Text Check` and `Document Category Check` to never display `Matched` on missing fields or category mismatches.
- **Persistent Auth & Dossier Retrieval:** Fixed `.env` `SECRET_KEY` loading in `security.py`, added `_ensure_patients_registry_loaded()` in `endpoints.py`, and attached `Authorization: Bearer` headers in `[patient_id]/page.tsx`.

## 3. Files Modified / Added
- `backend/app/services/document_screening/ocr/google_vision_adapter.py` (new)
- `backend/app/services/document_screening/ocr_postprocessing_service.py`
- `backend/app/core/security.py`
- `backend/app/api/v1/endpoints/endpoints.py`
- `frontend/src/app/(caseworker)/assessment/page.tsx`
- `frontend/src/components/DocumentAuthenticityModal.tsx`
- `frontend/src/app/(caseworker)/patients/[patient_id]/page.tsx`

## 4. Document Classification, Manipulation & OCR Verification Results
- **Active Checkpoints Resolved (`pipeline1_checkpoint_status()`):** ResNet-50 (`final_v6_jpeg95_10ep/best_model.pt`), YOLO11s (`yolo11s_v2_highres960/weights/best.pt`), YOLOv8s-seg (`yolov8s_seg_v1/weights/best.pt`), EfficientNetV2-S (`efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt`), Stage 4C RF, and isolated `venv_paddle` PaddleOCR bridge — all `[OK]`.
- **Live Registered Documents Evaluated:**
  - `elec_a_007.jpeg`: Submitted `GOVERNMENT ISSUED ID` vs. Detected `Electricity Utility Bill` -> **Category Mismatch** preserved; EfficientNetV2-S `0.18%` (`< 28%` threshold) -> **`Authentic`**.
  - `med_a_003.jpeg`: Submitted `SIGNED CERTIFICATE OF INDIGENCY` vs. Detected `Medical Certificate` -> **Category Mismatch** preserved; EfficientNetV2-S `0.39%` (`< 28%` threshold) -> **`Authentic`**.
- **Signature & Stamp Analysis:** Uses YOLO11s (`SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`) and OpenCV/scikit-image descriptive measurements; screening labels remain strictly `No Manipulation Indicators` / `Potential Manipulation Indicators` / `Inconclusive` (no fabricated genuineness/authorship claims).

## 5. Processing-Time, GPU Memory & Fresh Startup Verification
- **GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (`4,095.5 MB` VRAM); lazy/cached model loading prevents simultaneous VRAM exhaustion.
- **Fresh Startup Verification (3 Complete Restart Cycles):** `unauth=401`, `list_count=2`, `M26-11-000002=200 (dossier=200)`, `M26-11-000001=200` on all 3 cycles.
- **Regression Tests:** `pytest` passed across `test_ocr_postprocessing.py`, `test_pipeline1_category_routing.py`, `test_forensic_reliability_optimization.py`, and `test_auth_referral_sync_fix.py`; `npx tsc --noEmit` passed with 0 errors.

## 6. Google Cloud Vision Configuration & Setup Instructions
External OCR is **disabled by default** (`GOOGLE_CLOUD_VISION_ENABLED=false`) for beneficiary privacy and cost protection. To enable only after institutional authorization:
1. Add to backend `.env` (never commit to Git or expose to `frontend/`):
   ```env
   GOOGLE_CLOUD_VISION_ENABLED=true
   GOOGLE_CLOUD_VISION_API_KEY=<authorized_backend_api_key>
   ```
2. Restart the backend. `google_vision_adapter` will automatically handle targeted difficult regions with timeout (`12s`), max retries (`2`), and session quota guard (`100` calls), falling back to local EasyOCR if offline or disabled.

## 7. Remaining Limitations
- **Google Cloud Vision Live API:** Integration is complete and disabled by default (`configured=False`); live cloud API calls were not executed because no institutional Cloud Vision credentials are configured.
- **Element-Level Genuineness:** No independently validated signature/stamp authorship or trusted issuer reference database exists yet; element analysis remains descriptive manipulation screening only.

## 8. Final Working Startup Commands
```powershell
# Backend (Terminal 1, from project root — reload restricted strictly to backend/)
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload --reload-dir backend

# Backend Stable / Demo Mode (no auto-reload)
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# Frontend (Terminal 2)
cd frontend
npm run dev
```
