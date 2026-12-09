# OFPHIL — Repository Cleanup and Final Folder Organization Report

**Date:** 2026-12-09  
**Repository:** `ofphil-classification-v2`  
**Rollback Checkpoint:** Branch `checkpoint/pre-repo-organization-20261209` / Tag `pre-repo-organization-20261209` (Commit `94357cf034967a2d605ee878ef3f7fa23e3d0733`)

---

## 1. Before-and-After Repository Folder Tree

### Before Organization (Root)
```text
ofphil-classification-v2/
├── .env, .gitignore, README.md, RUN.md
├── .git/, .vscode/, .pytest_cache/
├── backend/
├── catboost_info/
├── colab_exports/
├── configs/
├── data/
├── docs/
├── experiments/
├── exports/
├── frontend/
├── models/
├── previews/
├── reports/
├── requirements/
├── runs/
├── scripts/                (20 flat files + __pycache__)
├── security/
├── src/
├── storage/
├── tests/
├── tools/
├── venv312/
├── venv_paddle/
├── yolo11n.pt
├── yolo11s.pt
└── yolov8s-seg.pt
```

### After Organization (Root)
```text
ofphil-classification-v2/
├── .env, .gitignore, README.md, RUN.md
├── .git/, .vscode/
├── archive/
│   ├── colab_exports/      (colab_efficientnetv2s_v6, paddleocr_unified_v1, yolo11s_v3_1280)
│   ├── previews/           (med_f_001.jpg .. med_f_100.jpg)
│   ├── runs/               (detect/, pipeline_1/, segment/)
│   └── scripts_backup/     (train_efficientnetv2s_optionC2_20ep.py.bak)
├── backend/
├── configs/
├── data/
├── docs/
│   └── REPOSITORY_STRUCTURE.md
├── experiments/            (retained in place: active runtime & test dependencies)
├── frontend/
├── models/
│   ├── pipeline_1/         (active Pipeline 1 checkpoints + preserved benchmarks)
│   ├── pipeline_2/         (active Pipeline 2 checkpoints + preserved benchmarks)
│   ├── pretrained/         (yolo11n.pt, yolo11s.pt, yolov8s-seg.pt)
│   ├── registry/           (active_model_registry.json)
│   └── archive/            (inactive historical/diagnostic checkpoints)
├── reports/
│   ├── pipeline_1/
│   ├── pipeline_2/
│   ├── chapter_4/          (consolidated Chapter 4 results & bundle)
│   ├── system_verification/
│   ├── security/
│   ├── implementation/
│   ├── research_limitations/
│   ├── audits/
│   ├── defense/
│   ├── archive/
│   └── OFPHIL_FINAL_RESEARCH_RESULTS/
├── requirements/
├── scripts/
│   ├── training/
│   ├── evaluation/
│   ├── data_preparation/
│   ├── diagnostics/
│   ├── exports/
│   └── maintenance/
├── security/
├── src/                    (retained in place: shared Python modules)
├── storage/                (protected — untouched)
├── tests/
├── tools/
├── venv312/                (protected — untouched)
└── venv_paddle/            (protected — untouched)
```

---

## 2. List of Moved Files and Directories

### Root Pretrained Weights
- `yolo11n.pt` -> `models/pretrained/yolo11n.pt`
- `yolo11s.pt` -> `models/pretrained/yolo11s.pt`
- `yolov8s-seg.pt` -> `models/pretrained/yolov8s-seg.pt`

### Scripts (`scripts/`)
- **Training (`scripts/training/`):** `train_efficientnetv2s_optionC2_20ep.py`, `train_efficientnetv2s_stage4.py`, `train_efficientnetv2s_v2_20ep.py`, `train_resnet50_final_10ep.py`, `train_resnet50_regularized_10ep.py`, `train_yolo11s_stage3.py`
- **Evaluation (`scripts/evaluation/`):** `evaluate_efficientnetv2s_v6_final.py`
- **Data Preparation (`scripts/data_preparation/`):** `fix_resnet50_val_coverage.py`, `prepare_efficientnetv2s_optionC2_direct_raw_q95.py`, `prepare_local_paddleocr_config.py`, `prepare_unified_paddleocr_dataset.py`, `prepare_yolo11s_dataset.py`, `preprocess_stage4_standardized.py`
- **Diagnostics (`scripts/diagnostics/`):** `audit_resnet50_bias.py`, `investigate_effnet_v5_perfect_val.py`, `investigate_yolo11s_seal_recall.py`
- **Exports (`scripts/exports/`):** `build_chapter4_final_package.py`, `build_paddleocr_colab_package.py`, `build_yolo11s_colab_package.py`

### Reports (`reports/`)
- `reports/chapter4/*` -> `reports/chapter_4/`
- `reports/OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS/` -> `reports/chapter_4/OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS/`
- `reports/OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS.zip` -> `reports/chapter_4/OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS.zip`
- `reports/system_validation/*` -> `reports/system_verification/`
- `reports/OFPHIL_PIPELINE1_FINAL_IMPLEMENTATION_VERIFICATION.md` -> `reports/system_verification/`
- `reports/finalized_architecture/`, `reports/medical_assistance_bugfix/`, `reports/model_retraining_preparation/`, `reports/OFPHIL_FORENSIC_FALSE_POSITIVE_OPTIMIZATION.md`, `reports/OFPHIL_PIPELINE1_P0_INTEGRATION_COMPLETION.md`, `reports/OFPHIL_PIPELINE1_RUNTIME_OPTIMIZATION.md` -> `reports/implementation/`

---

## 3. List of Archived Artifacts

### Root Artifacts -> `archive/`
- `previews/` -> `archive/previews/`
- `runs/` -> `archive/runs/`
- `exports/colab_efficientnetv2s_v6/` -> `archive/colab_exports/colab_efficientnetv2s_v6/`
- `colab_exports/paddleocr_unified_v1/` -> `archive/colab_exports/paddleocr_unified_v1/`
- `colab_exports/yolo11s_v3_1280/` -> `archive/colab_exports/yolo11s_v3_1280/`
- `scripts/train_efficientnetv2s_optionC2_20ep.py.bak` -> `archive/scripts_backup/`

### Inactive / Historical Model Checkpoints -> `models/archive/`
- **Pipeline 1 ResNet-50:** `_tmp_smoke_reg`, `archive_c8`, `final_v4_jpeg95`, `final_v4_jpeg95_v2`, `final_v5_jpeg95_balanced`, `final_v7_reg_10ep` -> `models/archive/pipeline_1/resnet50/`
- **Pipeline 1 YOLO:** `yolo11s_v1` -> `models/archive/pipeline_1/yolo/`
- **Pipeline 1 EfficientNetV2-S:** `_tmp_diag_1ep`, `_tmp_diag_1ep_v6_rrc`, `efficientnetv2_s_v4`, `efficientnetv2_s_v4_mitigated`, `efficientnetv2_s_v4_standardized`, `efficientnetv2_s_optionC2_20ep`, `efficientnetv2_s_optionC2_v5_direct_q95_20ep` -> `models/archive/pipeline_1/efficientnetv2_s/`
- **Pipeline 2 Eligibility:** `trained_legacy`, `experimental_23_predictors`, `experimental_24_predictors`, `unified_v2_optimized` -> `models/archive/pipeline_2/eligibility_classification/`
- **Pipeline 2 Interview Semantic Analysis:** `rf_master_1500`, `rf_v2_generalized`, `rf_v3_optimized`, `sbert_master_1500`, `sbert_v2_generalized`, `sbert_v3_optimized` -> `models/archive/pipeline_2/interview_semantic_analysis/`

---

## 4. List of Safely Removed Temporary Files

77 disposable cache directories were removed (zero model checkpoints, logs, datasets, or patient records removed):
- `.pytest_cache/`
- `catboost_info/`
- 75 `__pycache__/` directories across `backend/`, `scripts/`, `tests/`, `tools/PaddleOCR/`, and `experiments/` (strictly excluding `venv312/`, `venv_paddle/`, and `frontend/node_modules/`).

---

## 5. Updated File References

- Updated `Path(__file__).resolve().parents[1]` -> `Path(__file__).resolve().parents[2]` in 14 moved Python scripts under `scripts/` (`data_preparation/`, `diagnostics/`, `exports/`, `training/`) so `PROJECT_ROOT` continues to resolve accurately.
- Updated `.gitignore` to cover `archive/colab_exports/**/*.zip`, `archive/runs/`, `archive/previews/`, and `reports/chapter_4/OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS*`.
- Created `docs/REPOSITORY_STRUCTURE.md` documenting active, archived, generated, and protected directories.
- Retained `experiments/` and `src/` in their existing locations to avoid breaking `backend/app/services/paddleocr_bridge.py`, `backend/app/services/sbert_rf_classifier_service.py`, `backend/app/services/document_screening/checkpoints.py`, and regression tests.

---

## 6. Active Model Inventory

| Pipeline | Stage / Component | Active Checkpoint Path | Verified |
|---|---|---|---|
| Pipeline 1 | Stage 1: ResNet-50 Document Classifier | `models/pipeline_1/stage_01_document_classification/resnet50/final_v6_jpeg95_10ep/best_model.pt` | Yes |
| Pipeline 1 | Stage 2: PaddleOCR PP-OCRv5 Mobile | `models/pipeline_1/stage_02_ocr/` & `venv_paddle` bridge (`experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_final/best_model.pdparams`) | Yes |
| Pipeline 1 | Stage 3: YOLO11s Element Localization | `models/pipeline_1/stage_03_element_localization/yolo11s_v2_highres960/weights/best.pt` | Yes |
| Pipeline 1 | Stage 3: YOLOv8s-seg Auxiliary | `models/pipeline_1/stage_03_element_localization/yolo/yolov8s_seg_v1/weights/best.pt` | Yes |
| Pipeline 1 | Stage 4: EfficientNetV2-S Unified Authenticity | `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt` | Yes |
| Pipeline 1 | Stage 4C: Element-Level RF | `models/pipeline_1/stage_04_authenticity_assessment/element_level/random_forest/` | Yes |
| Pipeline 2 | Stage 1: SBERT Interview Relevance | `models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v4_contrastive/` | Yes |
| Pipeline 2 | Stage 1: Random Forest Interview Relevance | `models/pipeline_2/stage_01_interview_semantic_analysis/rf_v4_contrastive/interview_rf_v4_contrastive.joblib` | Yes |
| Pipeline 2 | Stage 2: CatBoost + EBM + Soft-Voting Ensemble | `models/pipeline_2/eligibility_classification/unified/` (`catboost_unified.cbm`, `ebm_unified.joblib`, `ensemble_config.json`, `preprocessor_unified.joblib`) | Yes |

---

## 7. Protected Data Verification

All protected directories and files remain untouched and verified:
- `storage/inquiries.db`: Connected via SQLite3, 10 tables intact (`inquiries`, `inquiry_attachments`, `inquiry_replies`, `inquiry_read_receipts`, `inquiry_notifications`, `msw_notifications`, `financial_referrals`, `referral_status_audit`, `patient_id_sequences`, `registered_patient_ids`).
- `storage/patients_registry.json`: Exists, 2 entries intact.
- `storage/documents_registry.json`: Exists, 7 entries intact.
- `storage/assessments_store.json`: Exists, 38 entries intact.
- `storage/uploads/`: 450 uploaded files intact.
- `venv312/`, `venv_paddle/`, `.env`, `security/audit_logs/`: Untouched.

---

## 8. Backend and Frontend Verification Results

- **FastAPI Backend Import & App Initialization:** Passed (`app.main:app` loaded cleanly).
- **Active Checkpoint Resolution (`pipeline1_checkpoint_status()` + Pipeline 2):** Passed — all active checkpoints resolved.
- **PaddleOCR Environment Integration (`venv_paddle`):** Passed (`venv_paddle/Scripts/python.exe` verified).
- **Regression Tests (`pytest`):** Passed — `15 passed` across `test_pipeline1_category_routing.py`, `test_ocr_postprocessing.py`, `test_forensic_reliability_optimization.py`, and `test_auth_referral_sync_fix.py`.
- **Frontend TypeScript Compilation (`npx tsc --noEmit`):** Passed — exit code `0`, zero errors.

---

## 9. Rollback Instructions

To restore the repository to its exact pre-organization Git state:

```powershell
# Inspect current status
git status

# Reset tracked files to the pre-organization checkpoint
git checkout checkpoint/pre-repo-organization-20261209
# OR reset master in-place:
git reset --hard pre-repo-organization-20261209
```

Note: Because untracked large binaries (such as `models/`, `archive/colab_exports/`, `archive/runs/`, `archive/previews/`) are excluded by `.gitignore`, moving them back to their original paths listed in Sections 2 and 3 will fully restore the prior local filesystem layout without any data loss.
