# OFPHIL Repository Reorganization Report (Two-Pipeline Architecture)

## Summary
- **Architecture:** Consolidated into two canonical analytical pipelines (**Pipeline 1: Document Processing & Authenticity Assessment**; **Pipeline 2: Interview Semantic Analysis & Patient Eligibility Classification**). Independent Pipeline 3 directories have been removed from active `experiments/notebooks/`, `experiments/scripts/`, and `experiments/configs/`.
- **Total Files Moved:** 181 (all tracked files moved via `git mv`)
- **Total Files Archived:** 27 (legacy Qwen/LLM, TrOCR, Mask R-CNN, Siamese, and Pipeline 3 configs)
- **Python Syntax Check:** 109/109 moved `.py` files passed `py_compile` (0 errors)
- **Active Scripts with Legacy String References:** 7 (documented in `BROKEN_REFERENCE_AUDIT.json` for historical provenance/output paths)

## Deliverables Generated
1. `reports/audits/repository_cleanup/REPOSITORY_REORGANIZATION_REPORT.md`
2. `reports/audits/repository_cleanup/FILE_MIGRATION_MAP.csv`
3. `reports/audits/repository_cleanup/FINAL_REPOSITORY_STRUCTURE.txt`
4. `reports/audits/repository_cleanup/BROKEN_REFERENCE_AUDIT.json`
5. `reports/audits/repository_cleanup/ACTIVE_AND_ARCHIVED_MODEL_INVENTORY.csv`
6. `reports/audits/repository_cleanup/DEFERRED_MIGRATION_LIST.md`

## Key Structural Changes
- **Notebooks (`experiments/notebooks/`):**
  - `pipeline_1_document_processing/` standardized to `stage_01_document_classification/` through `stage_05_information_validation/`.
  - `pipeline_2_interview_and_eligibility/` created, consolidating SBERT/interview notebooks and all former `pipeline_3_ml_eligibility/` notebooks into `stage_01_interview_semantic_analysis/` through `stage_05_model_explainability/`.
  - `chapter4/` organized into `sop_01_eligibility_information/` through `sop_05_system_quality_evaluation/`.
  - Legacy Qwen/LLM and TrOCR notebooks moved to `experiments/archive/notebooks/`.
- **Scripts (`experiments/scripts/`):**
  - `pipeline_1_document_processing/` organized into `stage_01_document_classification/` through `stage_05_information_validation/` with model-level subfolders.
  - `pipeline_2_interview_and_eligibility/` created, consolidating `pipeline_2_sbert_rf`, `pipeline_2_interview_llm/sbert`, `pipeline_2_multimodal_fusion`, `pipeline_2_eligibility_final`, `pipeline_3_eligibility_classification`, and `pipeline_3_ml_eligibility`.
  - Updated `Path(__file__).resolve().parents[N]` depth in moved Python scripts to match their new nesting level.
- **Deferred Migrations:**
  - Active `yolov8s-seg` experiment, running backend server, `models/`, and `experiments/checkpoints/` were left untouched (see `DEFERRED_MIGRATION_LIST.md`).
