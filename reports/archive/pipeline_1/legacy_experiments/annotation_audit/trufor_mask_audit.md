# Pipeline 1 — Stage 4B: TruFor + NoisePrint++ Pixel-Level Mask & Implementation Audit

**Audit Date:** 2026-11-30  
**Manifest Audited:** `data/interim/document_processing/ground_truth_annotations/forgery_localization_manifest.csv`  
**Implementation Audited:** `experiments/scripts/pipeline_1_document_processing/forgery_detection/check_trufor_readiness.py`, `trufor/run_trufor.py`, `backend/app/services/document_screening/forgery_detection/noiseprint_pp.py`

---

## 1. Pixel-Level Manipulation Mask Audit

| Annotation Type | Count on Disk | Status |
|---|---:|---|
| Pixel-accurate binary manipulation masks (`*mask*.png`, `.tif`, `.npy`) | **0** | **MISSING** |
| Polygon manipulation annotations | **0** | **MISSING** |
| Manipulated-region bounding boxes | **0** | **MISSING** |
| Unrelated signature/stamp detection boxes (Mask R-CNN) | Present | **EXCLUDED** (not forgery masks) |

### Findings from `forgery_localization_manifest.csv` (`590` rows)
- `has_pixel_mask = False` for **590 / 590** rows (100%).
- `mask_path = ""` for **590 / 590** rows (100%).
- `mask_status = NOT_AVAILABLE_ANNOTATOR_BBOX_ONLY` for **590 / 590** rows (100%).
- `fake/medical_certificate` (`71` images) is not yet listed in `forgery_localization_manifest.csv` and also has `0` pixel masks.

### Findings from `data/processed/tampering/splits/`
- `train.csv` (`1,361` rows) and `test.csv` (`341` rows) are legacy clinical intake archive manifests with `is_tampered = 0` (`authentic_original`) for **100%** of rows (`0` tampered samples, `0` masks).

---

## 2. TruFor Implementation Requirements Audit

| Requirement | Status | Evidence |
|---|---|---|
| Official TruFor checkpoint (`models/phase_04/trufor/trufor.pth.tar`) | **VERIFIED** | Exists on disk (`268.46 MB`, `952` state_dict keys) |
| Integrated NoisePrint++ (DnCNN residual extractor) | **IMPLEMENTED** | `backend/app/services/document_screening/forgery_detection/noiseprint_pp.py` |
| Full GRIP-UNINA TruFor SegFormer/CMX localization & confidence decoder | **UNAVAILABLE** | Not vendored/integrated; `run_trufor.py` only outputs NoisePrint++ residuals |
| Pixel-level ground-truth manipulation masks | **UNAVAILABLE** | `0` masks on disk |
| Compatible training loss & evaluation pipeline | **UNAVAILABLE** | No TruFor fine-tuning loop or pixel-level F1/AUC evaluator implemented |

---

## 3. Readiness Decision

- **Status:** **`BLOCKED`**
- **Main Reasons:** (1) `0` pixel-level manipulation masks exist on disk; (2) full GRIP-UNINA TruFor decoder is not integrated; (3) NoisePrint++ residual extraction alone does not constitute complete TruFor training or localization inference.

---

## 4. PII-Redacted Visual Preview

- 3-panel audit preview (Redacted Original | Missing Overlay | Missing Binary Mask): `experiments/reports/pipeline_1/annotation_audit/previews/trufor_missing_mask_preview.png`
