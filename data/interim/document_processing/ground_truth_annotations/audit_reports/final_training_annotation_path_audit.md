# Final Training Annotation Path Audit & Data Loader Verification

**Project:** `ofphil-classification-v2`  
**Audit Date:** 2026-11-29  
**Mode:** Read-Only Audit (no CSVs, images, checkpoints, training scripts, or splits modified)  
**Primary Finding:** `image_quality_authenticity_annotations.csv` is **NOT yet connected** to any training script or data loader, and currently contains **0 rows**. It is the intended future image-level metadata source for EdgeDoc-inspired training, but **EdgeDoc training is NOT ready** because no training script/data loader exists, 0 verified `AUTHENTIC`/`COUNTERFEIT` labels exist, and 0 pixel-level forgery masks exist.

---

## 1. Exact Final Annotation Paths Per Model (Training Path Matrix)

| Model | Training image path | Annotation CSV | Label source | Split manifest | Ready? |
|---|---|---|---|---|---|
| **ResNet-50 Document Classification** | `data/raw/supporting document/supporting_docu/` (recursive `.jpg/.jpeg/.png`) | None consumed by `train_resnet50_classifier.py` (unused manifest exists at `data/interim/document_processing/resnet50/resnet50_dataset_manifest.csv`) | Folder path substring match (`certificate_of_indigency`, `water_bill`, `government_id`, `electricity_bill`, `medical_certificate`) | None saved — inline file-level random 70/15/15 split (`seed=42`) in `backend/scripts/train_resnet50_classifier.py` | **PARTIAL / LEAKAGE RISK** (checkpoint `models/phase_04/resnet50/best_model.pt` exists, but inline split does not group 31 SHA-256 duplicate groups or counterpart pairs) |
| **EdgeDoc-Inspired Forgery Detection (EdgeNeXt-XXS + NoisePrint++)** | `data/raw/supporting document/supporting_docu/` (intended; no training loader implemented) | **Not connected** — intended: `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv` (0 rows) and/or `authenticity_ground_truth.csv` (825 rows, all unverified) | **None verified** — 0 verified `AUTHENTIC`/`COUNTERFEIT` rows; folder names must NOT be used as ground truth | None for EdgeDoc (`models/phase_04/edgedoc/training_config_template.yaml` requires `document_level_disjoint` split after provenance audit) | **NO** (no training script/DataLoader, 0 verified labels, 0 pixel masks) |
| **PaddleOCR PP-OCRv6 (Det + Rec)** | Cropped ROIs referenced in `data/interim/document_processing/paddleocr_dataset/` (source boxes from `text_detection_annotations.csv` / `ocr_transcription_annotations.csv`) | Detection: Inference-only (`PP-OCRv6_medium_det`). Recognition: `data/interim/document_processing/paddleocr_dataset/rec_gt_train.txt`, `rec_gt_val.txt`, `rec_gt_test.txt` | Tab-separated `crop_path\ttranscription` derived from `ocr_transcription_annotations.csv` | `rec_gt_train.txt` / `rec_gt_val.txt` / `rec_gt_test.txt` (plus `data/interim/document_processing/splits/document_level_split_manifest.json`) | **PARTIAL** (config exists at `models/phase_04/paddleocr_recognition/config.yaml`; 78 OCR rows still `pending`; 943 box rows have unresolved `relative_path`) |
| **Mask R-CNN Signature & Stamp Detection** | `data/raw/supporting document/supporting_docu/` (matched by `file_name`) | `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv` | `box_type` filtered to `SIGNATURE` (1) and `STAMP_OR_SEAL` (2); rectangular weak-supervision masks from `bbox_x, bbox_y, bbox_width, bbox_height` | None saved — inline random 70/15/15 split by `file_name` (`seed=42`) in `backend/scripts/train_maskrcnn_sig_stamp.py` | **PARTIAL / LEAKAGE RISK** (checkpoint `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` exists, but inline split does not group duplicates/counterparts; weak rectangular masks only) |

---

## 2. Actual Training Data Loader References

### A. ResNet-50 Document Classification
- **Script:** `backend/scripts/train_resnet50_classifier.py`
- **Dataset class:** `DocDataset` (lines 75–88)
- **Image directory:** `data/raw/supporting document/supporting_docu` (`DOC_DIR.rglob("*")`)
- **Label source:** Folder name matching against `DOCUMENT_CATEGORIES = ["certificate_of_indigency", "water_bill", "government_id", "electricity_bill", "medical_certificate"]`. Does **not** read any CSV.
- **Split:** `stratified_split(samples, seed=42)` — 70% train / 15% val / 15% test per class at individual file level.
- **Preprocessing:** Train: `Resize(256, 256)` → `RandomResizedCrop(224, scale=(0.8, 1.0))` → `RandomRotation(8)` → `ColorJitter(0.15, 0.15)` → ImageNet normalization. Val/Test: `Resize(224, 224)` → ImageNet normalization (no val/test augmentation).

### B. EdgeDoc-Inspired Forgery Detection (EdgeNeXt-XXS + NoisePrint++)
- **Config template:** `models/phase_04/edgedoc/training_config_template.yaml` (explicitly marked `TEMPLATE ONLY — Do not start training until ID forgery dataset audit passes`)
- **Prep utilities:** `backend/app/services/document_screening/forgery_detection/edgedoc_prep.py` (loads `timm` `edgenext_xx_small.in1k` and frozen TruFor NoisePrint++ checkpoint `models/phase_04/trufor/trufor.pth.tar`; provides `preprocess_rgb_for_noiseprint` and `normalize_for_edgenext`).
- **Training script / DataLoader:** **Does not exist.**
- **Image quality metadata:** **Not consumed.**
- **Mask support:** Not implemented; `forgery_localization_manifest.csv` confirms 0/590 images have pixel masks (`has_pixel_mask = False`, `mask_status = NOT_AVAILABLE_ANNOTATOR_BBOX_ONLY`).
- **Sufficiency:** **Insufficient** to start preliminary training — 0 human-verified `AUTHENTIC` or `COUNTERFEIT` labels exist in either `authenticity_ground_truth.csv` or `image_quality_authenticity_annotations.csv`.

### C. PaddleOCR PP-OCRv6
- **Config:** `models/phase_04/paddleocr_recognition/config.yaml`
  - Detection: `PP-OCRv6_medium_det (DBNet — Pretrained / Inference-Only)` — no custom detection fine-tuning configured.
  - Recognition: `PP-OCRv6_medium_rec` (`LCNetV4 + EncoderWithLightSVTR + CTC`, 18,710 classes, `48x640`, `max_epochs=10`, `seed=42`).
- **Manifests:** `data/interim/document_processing/paddleocr_dataset/rec_gt_train.txt`, `rec_gt_val.txt`, `rec_gt_test.txt`.
- **Service:** `backend/app/services/document_screening/ocr/paddle_ocr.py`.

### D. Mask R-CNN Signature & Stamp Detection
- **Script:** `backend/scripts/train_maskrcnn_sig_stamp.py`
- **Dataset class:** `SigStampDataset` (lines 50–95)
- **Annotation CSV:** `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv`
- **Image directory:** `data/raw/supporting document/supporting_docu` (matched by `file_name` via `disk_files = {p.name: p for p in DOC_DIR.rglob("*")}`).
- **Coordinate format:** `bbox_x, bbox_y, bbox_width, bbox_height` (XYWH) converted to `[x1, y1, x2, y2]` (XYXY), scaled to `max_dim=800`, with rectangular binary masks `m[y1:y2, x1:x2] = 1`.
- **Class mapping:** `0 = background`, `1 = SIGNATURE` (501 boxes in CSV), `2 = STAMP_OR_SEAL` (85 boxes in CSV).

---

## 3. Audit of All 9 Ground-Truth Annotation CSVs

Base directory: `c:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2\data\interim\document_processing\ground_truth_annotations\`

| CSV File | Rows | Primary Key / ID | Path Column & Resolution | Consumed by Training Script? | Completeness & Validity |
|---|---:|---|---|---|---|
| `text_detection_annotations.csv` | 5,315 (478 unique files) | `annotation_id` / `file_name` + `box_id` | `relative_path`: **4,372 resolved, 943 missing** | **Yes** (`train_maskrcnn_sig_stamp.py` for `SIGNATURE`/`STAMP_OR_SEAL`) | Mixed case `annotation_status` (`VERIFIED`: 3,955; `verified`: 1,360); 943 stale `relative_path` entries |
| `ocr_transcription_annotations.csv` | 5,315 | `transcription_id` / `file_name` + `box_id` | `relative_path`: **4,372 resolved, 943 missing** | Indirectly (source for PaddleOCR `rec_gt_*.txt`) | 5,237 `completed`, 78 `pending`; 943 stale `relative_path` entries |
| `document_elements_manifest.csv` | 70 | `crop_id` / `document_id` | `image_path`: **65 resolved, 5 missing** | No | 5 unresolved `government_id` paths (`id_p_003.jpg`, `id_p_006.jpeg`, `id_p_015.jpeg`, etc.) |
| `structured_data_annotations.csv` | 5 | `entity_annotation_id` / `file_name` | None (`file_name` only) | No | Prototype sample only (5 rows) |
| `authenticity_ground_truth.csv` | 825 | `annotation_id` / `image_path` | `image_path`: **825/825 resolved (0 missing)** | No | **0 verified labels**: 590 `UNVERIFIED`, 235 `NEEDS_VERIFICATION`; all 825 `PENDING_HUMAN_REVIEW` |
| `image_quality_authenticity_annotations.csv` | **0** | `image_path` / `image_filename` | `image_path`: 0 rows | **No** (connected to annotator API `GET/POST /api/v1/annotator/image_metadata` only) | Empty initialized schema; **825 images missing quality & authenticity labels** |
| `forgery_localization_manifest.csv` | 590 | `pair_id` / `image_path` | `image_path`: **590/590 resolved (0 missing)** | No | All 590 `UNVERIFIED`, `has_pixel_mask = False` (`NOT_AVAILABLE_ANNOTATOR_BBOX_ONLY`) |
| `missing_annotations_queue.csv` | 369 | `image_path` | `image_path`: **369/369 resolved (0 missing)** | No (tracking queue) | 369 images missing `ALL_BOUNDING_BOXES` (217 `government_id`, 100 `water_bill`, 52 `certificate_of_indigency`) |
| `dataset_duplicate_report.csv` | 62 | `duplicate_group_id` + `image_path` | `image_path`: **62/62 resolved (0 missing)** | No (audit report) | **31 exact SHA-256 duplicate groups** (62 rows), all `KEEP_FOR_HUMAN_REVIEW` |

---

## 4. Verification of `image_quality_authenticity_annotations.csv`

- **Exact path:** `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv`
- **Columns:** `image_filename, image_path, document_type, image_quality_label, authenticity_label, verification_status, annotator, annotation_timestamp, notes` (`annotator` is optional and not required by UI or API).
- **Annotator API connection:** Connected to `backend/app/services/annotator_service.py` (`DEFAULT_IMAGE_METADATA_CSV`) and `backend/app/api/v1/endpoints/annotator.py` (`/annotator/image_metadata`, `/export`, `/import`, `/summary`).
- **Training script connection:** **Disconnected** — no training script reads this file yet.
- **Safety checks verified in backend & tests (`10/10` passing in `test_annotator_port.py`):**
  - Labels persist across navigation and reload without leaking between images.
  - CSV export/import preserves schema and rejects duplicates/invalid rows.
  - Missing labels are reported (`825/825` missing quality and authenticity).
  - Image quality and authenticity are stored in separate columns and do not overwrite each other or document classification.
  - `AUTHENTIC` and `COUNTERFEIT` are blocked unless `verification_status == VERIFIED`.

---

## 5. Authenticity Label Mapping & Class Distribution

Currently implemented in `authenticity_ground_truth.csv` (825 rows):
- `UNVERIFIED`: 590
- `NEEDS_VERIFICATION`: 235
- `AUTHENTIC`: 0
- `COUNTERFEIT`: 0
- `SYNTHETIC_AUTHENTIC`: 0
- `SYNTHETIC_MANIPULATED`: 0

No training loader currently maps these labels to binary or multiclass targets. When EdgeDoc training is implemented, `UNVERIFIED` and `NEEDS_VERIFICATION` must be **excluded** from training/evaluation, and `SYNTHETIC_AUTHENTIC` must **not** be merged with verified `AUTHENTIC` without explicit documentation and separate real vs. synthetic evaluation reporting.

---

## 6. Image Path Resolution Errors

- `text_detection_annotations.csv`: **943 / 5,315 rows** have `relative_path` values that do not exist on disk (e.g., `data/raw/supporting document/supporting_docu/fake/certificate_of_indigency/ind_f_006.png`).
- `ocr_transcription_annotations.csv`: **943 / 5,315 rows** have the same unresolved `relative_path` values.
- `document_elements_manifest.csv`: **5 / 70 rows** have unresolved `image_path` values (e.g., `id_p_003.jpg`, `id_p_006.jpeg`, `id_p_015.jpeg`).
- `authenticity_ground_truth.csv`, `forgery_localization_manifest.csv`, `missing_annotations_queue.csv`, `dataset_duplicate_report.csv`: **0 path resolution errors**.

---

## 7. Duplicate & Data Leakage Risks

- **31 exact SHA-256 duplicate groups (62 images)** exist in `dataset_duplicate_report.csv`, all currently `KEEP_FOR_HUMAN_REVIEW`.
- **ResNet-50 (`train_resnet50_classifier.py`)** and **Mask R-CNN (`train_maskrcnn_sig_stamp.py`)** both perform **inline file-level random splits (`seed=42`)** without grouping by SHA-256 hash, original document template, physical/scan counterpart, or clean/manipulated pair. Exact duplicates and counterpart pairs can therefore leak across train/val/test splits.
- **No EdgeDoc split manifest exists yet.**
- **Validation/test augmentation:** Correctly disabled in ResNet-50 (`eval_tf` uses resize + normalize only).

---

## 8. Training Readiness Summary

| Model | Readiness | Blocking Issues |
|---|---|---|
| **ResNet-50** | **Needs Re-Split** | Inline file-level split risks leakage across 31 duplicate groups & counterpart pairs; no saved split manifest. |
| **Mask R-CNN** | **Needs Re-Split & Path Cleanup** | Inline file-level split risks leakage; 943 stale `relative_path` rows in `text_detection_annotations.csv`; weak rectangular masks only. |
| **PaddleOCR PP-OCRv6** | **Partial** | Detection is inference-only; 78 OCR rows still `pending`; 943 stale `relative_path` rows in `ocr_transcription_annotations.csv`. |
| **EdgeDoc (EdgeNeXt-XXS + NoisePrint++)** | **NOT READY** | No training script/DataLoader; 0 verified labels in `image_quality_authenticity_annotations.csv` and `authenticity_ground_truth.csv`; 0 pixel masks; no document-grouped split manifest. |

---

## 9. Exact Files Requiring Completion Before Training

1. `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv` — Complete human review for image quality and verified authenticity labels (currently 0/825).
2. `data/interim/document_processing/ground_truth_annotations/dataset_duplicate_report.csv` — Resolve the 31 exact SHA-256 duplicate groups before generating document-level splits.
3. `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv` & `ocr_transcription_annotations.csv` — Reconcile 943 stale `relative_path` rows and complete 78 `pending` OCR transcriptions (plus 369 unannotated images in `missing_annotations_queue.csv` as needed).
4. EdgeDoc training script & DataLoader (not yet created) — Must consume `image_quality_authenticity_annotations.csv`, enforce `VERIFIED` filtering, and use a document-grouped split manifest.

---

## 10. Recommended Next Actions (Priority Order)

1. **Resolve exact duplicates** (31 SHA-256 groups in `dataset_duplicate_report.csv`) so duplicates cannot cross train/val/test splits.
2. **Generate a single canonical, document-grouped split manifest** (grouping by original document/template, SHA-256 hash, physical/scan counterparts, and clean/manipulated pairs) and wire ResNet-50, Mask R-CNN, and EdgeDoc to it.
3. **Complete human annotation in the OFPHIL Annotator** to populate `image_quality_authenticity_annotations.csv` with verified `image_quality_label` and `authenticity_label` (`VERIFIED` required for `AUTHENTIC`/`COUNTERFEIT`; keep `SYNTHETIC_*` distinct).
4. **Reconcile the 943 unresolved `relative_path` rows** in `text_detection_annotations.csv` and `ocr_transcription_annotations.csv` (and 5 rows in `document_elements_manifest.csv`).
5. **Implement the EdgeDoc training script and DataLoader** connected to `image_quality_authenticity_annotations.csv` and the canonical document-grouped split manifest, with separate real vs. synthetic evaluation reporting.
