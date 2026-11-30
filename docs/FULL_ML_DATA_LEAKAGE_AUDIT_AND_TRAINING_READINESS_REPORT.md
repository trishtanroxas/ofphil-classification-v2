# FULL ML DATA LEAKAGE AUDIT & TRAINING READINESS REPORT

**Date:** 2026-11-30  
**Repository:** `ofphil-classification-v2`  
**Audit Scope:** All implemented machine learning and deep learning models in Pipeline 1, with deep forensic focus on **Mask R-CNN**, **Stage 4A**, **Stage 4B**, **ResNet-50**, **TrOCR (Printed & Handwritten)**, **PaddleOCR**, and **Siamese Signature Verification**.  
**Execution Mode:** Strictly non-destructive forensic verification. No training was launched, and no existing checkpoints or labels were overwritten.

---

## 1. Executive Summary

| Model / Stage | Entry Point | Verified Dataset | Cross-Split SHA-256 | Cross-Split `_p_`/`_s_` | Cross-Split EXIF `dHash <= 2` | Readiness Status |
|---|---|---|---:|---:|---:|---|
| **Stage 4A — EfficientNetV2-S ID Forgery** | `train_efficientnetv2s_id.py` + `*_minority_exp.py` | `443` imgs (`355` groups) | `0` | `0` | `0` | **PASS WITH WARNINGS** |
| **Stage 4B — EfficientNetV2-S Supporting Docs** | `train_efficientnetv2s_documents.py` + `*_exp.py` | `670` imgs (`413` groups) | `0` | `0` | `0` | **PASS** |
| **Stage 1 — ResNet-50 (Candidate 6)** | `train_resnet50.py` *(needs config pointer)* | `824` imgs (`697` groups) | `0` | `0` | `0` | **PASS WITH WARNINGS** |
| **Stage 1 — ResNet-50 (Candidate 5, historical)** | `run_training.py --stage stage1` | `824` imgs | `0` | `0` | **`33`** (`15` same-source) | **FAIL** *(superseded by Cand 6)* |
| **Stage 3 — Mask R-CNN (ResNet-50-FPN)** | `train_maskrcnn.py` → `run_maskrcnn_test_training.py` | `475` imgs (`0/475` valid paths) | `0` | `0` | **`11`** | **FAIL** |
| **Stage 2B — TrOCR Printed** | `train_trocr_printed.py` (`trocr_common.py`) | `9,906` crops (`1,064` docs) | N/A | **`78`** | N/A | **FAIL** |
| **Stage 2B — TrOCR Handwritten** | `train_trocr_handwritten.py` (`trocr_common.py`) | `607` crops (`96` docs) | N/A | **`17`** | N/A | **FAIL** |
| **Stage 2A — PaddleOCR Detection** | `train_paddleocr_detection.py` | Blocked | — | — | — | **FAIL** *(BLOCKED)* |
| **Stage 2B — PaddleOCR Recognition** | `train_paddleocr_recognition.py` | Standalone CTC | — | — | — | **NOT VERIFIED** |
| **Stage 4C — Siamese Signature Verification** | `train_siamese.py` | No verified forgery pairs | — | — | — | **FAIL** *(BLOCKED)* |

---

## 2. Complete Model Inventory

1. **Stage 1 — ResNet-50 Document Classification:** `experiments/scripts/pipeline_1_document_processing/classification/train_resnet50.py` (`train_resnet50_classifier.py`)
2. **Stage 2A — PaddleOCR Detection:** `experiments/scripts/pipeline_1_document_processing/ocr/train_paddleocr_detection.py` (status: `BLOCKED`)
3. **Stage 2B — PaddleOCR Recognition:** `experiments/scripts/pipeline_1_document_processing/ocr/train_paddleocr_recognition.py`
4. **Stage 2B Alt — TrOCR Printed & Handwritten:** `train_trocr_printed.py`, `train_trocr_handwritten.py`, shared `trocr_common.py`
5. **Stage 3 — Mask R-CNN + ResNet-50-FPN:** `train_maskrcnn.py`, `train_maskrcnn_sig_stamp.py`, `run_maskrcnn_test_training.py`
6. **Stage 4A — EfficientNetV2-S ID Forgery:** `train_efficientnetv2s_id.py`, `train_efficientnetv2s_id_minority_exp.py`
7. **Stage 4B — EfficientNetV2-S Supporting Docs:** `train_efficientnetv2s_documents.py`, `train_efficientnetv2s_documents_exp.py`
8. **Stage 4C — Siamese Signature Verification:** `signature_verification/train_siamese.py`

---

## 3. Dataset Inventory

- **Raw Supporting Documents (`data/raw/supporting document/`):**
  - `physical/authentic/`: `government_id` (`82`), `certificate_of_indigency` (`60`), `electricity_bill` (`38`), `water_bill` (`28`), `medical_certificate` (`27`)
  - `physical/fake/`: `government_id` (`290`), `certificate_of_indigency` (`100`), `electricity_bill` (`100`), `water_bill` (`100`), `medical_certificate` (`71`)
  - `scan/`: scanned `_s_` counterparts (`government_id`: `73`, plus supporting documents)
- **Live Annotation CSVs (`data/interim/document_processing/ground_truth_annotations/`):**
  - `text_detection_annotations.csv` (`10,874` boxes), `ocr_transcription_annotations.csv` (`10,799` rows), `image_quality_authenticity_annotations.csv` (`1,195` rows, `896` stale paths repaired).

---

## 4. Detailed Mask R-CNN Leakage Investigation (`FAIL`)

Audited `maskrcnn.yaml`, `train_maskrcnn.py`, `group_split_manifest_maskrcnn.csv` (`475` rows: `329` train / `69` val / `77` test), and `text_detection_annotations.csv`:

- **A. Image-Level Leakage:**
  - Exact SHA-256 cross-split duplicates: **`0`**.
  - **EXIF-transposed `dHash <= 2` cross-split pairs: `11` (`FAIL`)** — perceptual near-duplicates cross train/val/test boundaries.
  - **Path Resolution Failure (`FAIL`):** **`0 / 475`** paths in `group_split_manifest_maskrcnn.csv` exist as written (all `475` still use the stale `supporting_docu/` prefix; all `475` exist and decode cleanly under `physical/`).
- **B. Document-Level Leakage:**
  - Cross-split `_p_`/`_s_` counterpart pairs: `0` (only physical `_p_` and synthetic `_f_` files are in the `475`-row manifest).
- **C. Annotation & Mask Integrity (`FAIL`):**
  - `maskrcnn.yaml` runs in `OBJECT_DETECTION_BBOX_ONLY` mode (no polygon segmentation masks).
  - **Class Mapping Drift:** `maskrcnn.yaml` only defines `1: SIGNATURE, 2: STAMP_OR_SEAL`, whereas live `text_detection_annotations.csv` now contains `SIGNATURE` (`811`), `STAMP_OR_SEAL` (`218`), `SEAL` (`201`), `STAMP` (`3`), `LOGO` (`275`), and `THUMBMARK` (`23`). Running without updating the class map silently drops `201` `SEAL`, `3` `STAMP`, and `275` `LOGO` boxes.
- **D. Split Leakage:** `11` cross-split EXIF `dHash <= 2` pairs violate strict perceptual group disjointness; manifest must be rebuilt with `physical/` paths + EXIF `dHash <= 2` + `_p_`/`_s_` grouping before training.

---

## 5. Stage 4A Audit Findings (`PASS WITH WARNINGS`)

- **Manifest:** `group_split_manifest_stage4a_id_forgery.csv` (`443` readable images, `355` atomic groups: Train `310` [`107 AUTH` / `203 SYNTH`], Val `67` [`23` / `44`], Test `66` [`23` / `43`]).
- **Leakage:** `0` cross-split SHA-256, `0` cross-split `_p_`/`_s_` stems, `0` cross-split EXIF `dHash <= 2`, `0` mixed-class groups.
- **Entry Point Verified:** `train_efficientnetv2s_id.py` and `train_efficientnetv2s_id_minority_exp.py` both load `group_split_manifest_stage4a_id_forgery.csv`, enforce binary-class guardrails, and lock `test`.
- **Warning:** Modality confound (`87.8%` authentic physical IDs are photocopies vs. `100%` digital color renders for synthetic IDs) — documented for thesis reporting.

---

## 6. Stage 4B Audit Findings (`PASS`)

- **Manifest:** `group_split_manifest_stage4b_corrected.csv` (`670` readable images, `413` atomic groups: Train `469` [`209 AUTH` / `260 SYNTH`], Val `101` [`45` / `56`], Test `100` [`45` / `55`]).
- **Leakage:** `0` cross-split SHA-256, `0` cross-split `_p_`/`_s_` stems (reduced from `73`), `0` cross-split EXIF `dHash <= 2` (reduced from `72`), `0` mixed-class groups.
- **Entry Point Verified:** `train_efficientnetv2s_documents.py` and `train_efficientnetv2s_documents_exp.py` both load the corrected manifest, enforce binary guardrails, flush `training_history.json` per epoch, and back up old `best_model.pth`.

---

## 7. ResNet-50 Audit Findings (`PASS WITH WARNINGS` on Candidate 6 / `FAIL` on Candidate 5)

- **Candidate 5 (`FAIL`):** `33` cross-split EXIF `dHash <= 2` pairs (`15` confirmed same-source `ind_f_*` pairs + `1` shared-scene `lic_f_*` pair). Preserved as historical baseline only.
- **Candidate 6 (`PASS WITH WARNINGS`):** `group_split_manifest_resnet50_candidate6_exif_dhash2_seed606.csv` (`824` readable images, `697` atomic groups: `577` train / `124` val / `123` test; `0` cross-split SHA-256, `0` cross-split EXIF `dHash <= 2`). Warnings: `medical_certificate` has `27` total images (`19/4/4`); `335` residual template-level `dHash 3–6` pairs documented.

---

## 8. Other Implemented Model Findings

- **TrOCR Printed & Handwritten (`FAIL`):** `split_by_document()` (`trocr_common.py:174-184`) splits by exact `file_name`, leaking **`78` `_p_`/`_s_` counterpart pairs in TrOCR Printed** and **`17` `_p_`/`_s_` counterpart pairs in TrOCR Handwritten** across train/val/test. Must group by `_p_`/`_s_` parent stem before retraining.
- **PaddleOCR Detection (`FAIL` — BLOCKED):** No full-page polygon manifest.
- **PaddleOCR Recognition (`NOT VERIFIED`):** Needs counterpart-grouped split verification.
- **Siamese Signature Verification (`FAIL` — BLOCKED):** No independently verified genuine-vs-forged signature pair dataset yet.

---

## 9. Training & Preprocessing Leakage Verification

- **Augmentation:** Confirmed training-only in Stage 4A Exp, Stage 4B Exp A/B, and ResNet-50 Candidate 6; validation and test receive deterministic resize + normalization only.
- **Class Weights & Samplers:** Computed exclusively from the training split (`df_tr`) in Stage 4A Exp and Stage 4B Exp A/B; test split (`df_te`) is never read during training or checkpoint selection.
- **Checkpoint Selection:** Strictly validation-only (`val_macro_f1` for Stage 4A/4B/ResNet-50, `val_char_acc_pct` for TrOCR).

---

## 10. Issues Discovered, Corrections Implemented & Remaining Blockers

- **Already Corrected:** Stage 4A (`443` imgs) & Stage 4B (`670` imgs) path repairs, stratified group manifests (`0` leakage), binary guardrails, per-epoch history persistence, and ResNet-50 Candidate 6 manifest (`824` imgs, `0` EXIF `dHash <= 2` leakage).
- **Remaining Blockers Before Training:**
  1. **Mask R-CNN:** Repair `475` stale `supporting_docu/` paths, rebuild `group_split_manifest_maskrcnn.csv` to eliminate `11` cross-split EXIF `dHash <= 2` pairs, and align `maskrcnn.yaml` classes with `SEAL`/`STAMP`/`LOGO`.
  2. **TrOCR Printed & Handwritten:** Update `split_by_document()` in `trocr_common.py` to group `_p_`/`_s_` counterparts together (eliminating `78` and `17` cross-split leaks).
  3. **ResNet-50:** Point `run_training.py` to Candidate 6 config upon approval.
  4. **Stage 2A (PaddleOCR Det) & Stage 4C (Siamese):** Require additional dataset preparation (polygons / verified forgery signature pairs).

---

## 11. Final Training-Readiness Checklist

- **READY TO TRAIN NOW:**
  - **Stage 4B — EfficientNetV2-S Supporting Docs** (`PASS` — Baseline, Exp A, Exp B)
  - **Stage 4A — EfficientNetV2-S ID Forgery** (`PASS WITH WARNINGS` — Baseline, Minority Exp)
  - **Stage 1 — ResNet-50 Candidate 6** (`PASS WITH WARNINGS` — upon switching config pointer from Candidate 5)
- **REQUIRES CODE/MANIFEST CORRECTION BEFORE TRAINING:**
  - **Stage 3 — Mask R-CNN** (`FAIL` — stale paths + `11` EXIF `dHash <= 2` leaks + class map drift)
  - **Stage 2B — TrOCR Printed & Handwritten** (`FAIL` — `78` / `17` `_p_`/`_s_` counterpart leaks in `split_by_document()`)
- **REQUIRES ADDITIONAL DATASET PREPARATION / VERIFICATION:**
  - **Stage 2B — PaddleOCR Recognition** (`NOT VERIFIED`)
  - **Stage 2A — PaddleOCR Detection** (`FAIL` — BLOCKED)
  - **Stage 4C — Siamese Signature Verification** (`FAIL` — BLOCKED)
