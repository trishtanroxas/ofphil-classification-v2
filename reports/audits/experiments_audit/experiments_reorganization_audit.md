# Experiments Reorganization Audit

**Project:** `ofphil-classification-v2`  
**Audit Mode:** Read-Only (no files moved, renamed, edited, or deleted)  
**Full Machine-Readable Inventory:** `reports/experiments_audit/experiments_migration_manifest.csv` (252 rows: 167 `.py` + 85 `.ipynb`)

---

## 1. Executive Summary

- **Total `.py` files discovered:** **167**
  - `backend/app/`: 88 (FastAPI runtime, routers, services, DB, schemas — **KEEP IN PLACE**)
  - `backend/tests/`: 24 (pytest regression suite — **KEEP IN PLACE**)
  - `backend/scripts/`: 24 (2 active Pipeline 1 training scripts → migrate; 22 one-off notebook update/reconstruct scripts → archive)
  - `backend/shared/`: 5 (**EXACT DUPLICATES** of `backend/app/shared/*` → archive after import check)
  - `experiments/scripts/`: 2 (MSW validation scripts → migrate to `pipeline_3_ml_classification/evaluation/`)
  - `src/`: 4 (shared `document_processing` & `tabular_evaluation` utilities — **KEEP IN PLACE**)
  - `data/external/`: 20 (third-party dataset repo scripts — **KEEP IN PLACE**)
- **Total `.ipynb` files discovered:** **85**
  - `experiments/notebooks/`: 38 active notebooks (12 Pipeline 1, 5 Pipeline 2, 21 Pipeline 3 / data prep & reporting)
  - `experiments/archive/`: 46 already archived historical notebooks (1 Random Forest, 10 YOLO/SBERT, 21 Phase 04 obsolete, 14 Phase 05 obsolete)
  - `data/external/multilingual_llm/`: 1 external notebook — **KEEP IN PLACE**

---

## 2. Duplicate & Deprecated File Findings

1. **Exact Duplicate Modules (`backend/shared/` vs `backend/app/shared/`):** 5 identical files (`__init__.py`, `configuration/settings.py`, `logging/logger.py`, `schemas/__init__.py`, `schemas/pipeline_schemas.py`). Verify imports before archiving `backend/shared/`.
2. **One-Off Notebook Patch/Reconstruct Scripts (`backend/scripts/`):** 22 scripts (`update_*.py`, `reconstruct_*.py`, `check_notebooks.py`, `inspect_*.py`, `validate_*.py`, `generate_calibrated_synthetic_data.py`) — recommend archiving to `experiments/archive/scripts/`.
3. **Already Archived Notebooks (`experiments/archive/`):** 46 notebooks — preserve under `experiments/archive/notebooks/`.
4. **Obsolete Artifact Warning:** `models/phase_04/resnet50/label_mapping.json` contains a stale 2-class (`authentic`/`fake`) mapping, whereas `best_model.pt` and `training_metrics.json` are for the 5-class document classifier.

---

## 3. Proposed Migration Map (Summary)

- **Migrate to `experiments/scripts/pipeline_1_document_processing/`:**
  - `backend/scripts/train_resnet50_classifier.py` → `resnet50/train_resnet50_classifier.py` *(update `PROJECT_ROOT = Path(__file__).resolve().parents[4]`)*
  - `backend/scripts/train_maskrcnn_sig_stamp.py` → `maskrcnn_signature_stamp/train_maskrcnn_sig_stamp.py` *(update `PROJECT_ROOT = Path(__file__).resolve().parents[4]`)*
- **Migrate to `experiments/scripts/pipeline_3_ml_classification/evaluation/`:**
  - `experiments/scripts/compute_rsw_validation_agreement.py`
  - `experiments/scripts/export_msw_validation_packet.py`
- **Migrate to `experiments/notebooks/pipeline_1_document_processing/`:** 12 notebooks from `04_document_processing_and_ocr/` (including `resnet50/`).
- **Migrate to `experiments/notebooks/pipeline_2_interview_llm/`:** 5 notebooks from `05_model_selection_and_training/08_llm_interview_assistant/`.
- **Migrate to `experiments/notebooks/pipeline_3_ml_classification/`:** 21 notebooks from `01_data_collection/`, `02_data_preparation/`, `03_feature_engineering/`, `05_model_selection_and_training/` (01–07), and `06_model_artifacts_and_reporting/`.
- **Keep in Place (136 `.py` + 1 `.ipynb`):** All `backend/app/` (88), `backend/tests/` (24), `src/` (4), and `data/external/` (20 `.py` + 1 `.ipynb`).

---

## 4. Migration Risks & Post-Migration Verification Checklist

- **Risk 1 (Path Depth):** `train_resnet50_classifier.py` and `train_maskrcnn_sig_stamp.py` compute `PROJECT_ROOT = Path(__file__).resolve().parents[2]`. Moving them 2 levels deeper requires updating `parents[2]` → `parents[4]`.
- **Risk 2 (Import Paths):** Archiving `backend/shared/` requires confirming zero runtime imports reference `shared.*` instead of `app.shared.*`.
- **Risk 3 (Notebook Relative Paths):** Notebooks using `../..` relative paths will need path resolution checks after moving.
- **Verification Checklist:**
  1. Run `pytest backend/tests/` — all tests must pass.
  2. Run `python -m py_compile` on all migrated scripts.
  3. Verify `PROJECT_ROOT` resolves identically in migrated training scripts.
  4. Confirm zero changes to `models/`, `data/`, or `frontend/`.
