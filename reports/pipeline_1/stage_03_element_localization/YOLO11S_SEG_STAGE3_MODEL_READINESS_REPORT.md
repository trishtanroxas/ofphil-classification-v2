# OFPHIL Pipeline 1 Stage 3 — YOLO11s-Seg V5 Model Readiness & Configuration Consistency Report

**Date:** 2026-12-12  
**Selected Model:** YOLO11s-Seg V5 (`models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt`)  
**Centralized Config:** `configs/stage3_yolo11s_seg_v5_production_ready.yaml`  
**Verification Mode:** CPU-only (`ultralytics 8.4.216`, `torch 2.5.1+cu121`, zero GPU usage, zero training, production backend not yet switched).

---

## 1. Selected Model & Verified Validation Comparison

Evaluated on the identical institutional validation split (`data/processed/yolo11s_seg_stage3_v6_institutional/dataset_local.yaml`, `113` images, `319` instances, `imgsz=960`):

| Candidate | Status | Box mAP50 | Box mAP50–95 | Mask mAP50 | Mask mAP50–95 |
|---|---|---:|---:|---:|---:|
| **YOLO11s-Seg V5** *(Selected)* | **`MODEL_READY_STAGED`** | **`76.79%`** | **`56.93%`** | **`74.87%`** | **`50.01%`** |
| YOLO11s-Seg V5→V6 *(10 ep)* | `EXPERIMENTAL_SUPERSEDED` | `74.18%` | — | `73.26%` | — |

- **Checkpoint SHA-256:** `4fe636ab2496a72bd545b02bb5b2b1b3854e8d1c7afde5260bbfa5ed5fdc3471` (`19.58 MB`)
- **Per-Class V5 Val mAP50:**
  - `0: SIGNATURE` — Box `67.59%`, Mask `73.33%`
  - `1: SEAL_OR_STAMP` — Box `73.91%`, Mask `64.07%`
  - `2: LOGO` — Box `88.86%`, Mask `87.21%`

---

## 2. CPU-Only Model Readiness Verification

| Check | Result | Evidence |
|---|---|---|
| Checkpoint SHA-256 & File Integrity | **PASS** | `4fe636ab2496a72bd545b02bb5b2b1b3854e8d1c7afde5260bbfa5ed5fdc3471` |
| Task & Architecture | **PASS** | `task='segment'`, `YOLO11s-seg` (`10,067,977` params) |
| Class Mapping (`nc=3`) | **PASS** | `{0: 'SIGNATURE', 1: 'SEAL_OR_STAMP', 2: 'LOGO'}` |
| Box + Mask Output & Orig Coord Reconstruction | **PASS** | Tested on `elec_a_003.jpg` (`4080 × 2296`): `1` box + `1` mask reconstructed within original pixel bounds |
| Missing-Element Handling | **PASS** | Tested on blank `960 × 720` image: `0` detections, no exceptions |
| Stage 4B/4C & Stage 5 Schema Compatibility | **PASS** | Class indices `{0, 1, 2}`, `boxes.xyxy`, and `masks.xy` match downstream contracts |
| Relative Path & Config Hygiene | **PASS** | Zero hardcoded absolute paths in `configs/stage3_yolo11s_seg_v5_production_ready.yaml` |

---

## 3. Configuration Consistency Audit

- **Active Backend Stage 3 References Inspected (`8` files):**
  - `backend/app/services/document_screening/checkpoints.py`
  - `backend/app/services/document_screening/detection/yolo_detector.py`
  - `backend/app/services/document_screening/automated_pipeline.py`
  - `backend/app/services/document_screening/validation/document_validator.py`
  - `backend/app/services/bbox_autofit_service.py`
  - `backend/app/services/document_authenticity_service.py`
  - `backend/app/services/element_forensic_analysis_service.py`
  - `backend/app/services/stage4c_auto_inference_service.py`
- **Current Production State:** Existing production detection model (`yolo11s_v2_highres960/weights/best.pt`) remains untouched and active; V5 is staged cleanly via `configs/stage3_yolo11s_seg_v5_production_ready.yaml` (`activated_in_production: false`).
- **Experimental Isolation:** V6 (`yolo11s_seg_v6_institutional_from_v5`), P2 (`configs/yolo11s-seg-p2.yaml`), and SAHI (`YOLO11S_SEG_SAHI_FEASIBILITY_REPORT.md`) are explicitly tagged as experimental/deferred and excluded from production references.

---

## 4. Files Created / Modified
- **Created:** `configs/stage3_yolo11s_seg_v5_production_ready.yaml`
- **Created:** `reports/pipeline_1/stage_03_element_localization/YOLO11S_SEG_STAGE3_MODEL_READINESS_REPORT.md`
- **Preserved Untouched:** All existing production checkpoints, backend services, datasets, and splits.

---

## 5. Remaining Production Integration Requirements (Controlled Cutover)
1. Update `backend/app/services/document_screening/checkpoints.py` and `yolo_detector.py` to read `configs/stage3_yolo11s_seg_v5_production_ready.yaml` and expose `masks.xy` polygons alongside `boxes.xyxy` when cutover is approved.
2. Run a controlled end-to-end backend smoke test (Stages 1 → 5) on sample documents using both **Upload Document** and **Live Document Scanner** before setting `activated_in_production: true`.
3. Keep `yolo11s_v2_highres960/weights/best.pt` archived as the instant rollback checkpoint.
