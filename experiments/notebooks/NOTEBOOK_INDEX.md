# OFPHIL Notebook Index (Two-Pipeline Architecture)

## Pipeline 1 — Document Processing and Authenticity Assessment
- `pipeline_1_document_processing/stage_01_document_classification/` — ResNet-50 document classification
- `pipeline_1_document_processing/stage_02_text_recognition/` — PaddleOCR printed & handwritten recognition
- `pipeline_1_document_processing/stage_03_element_localization/` — YOLO11 / YOLOv8 element localization
- `pipeline_1_document_processing/stage_04_authenticity_assessment/` — EfficientNetV2-S (ID & supporting docs) & digital forensics
- `pipeline_1_document_processing/stage_05_information_validation/` — Evidence consolidation & validation

## Pipeline 2 — Interview Semantic Analysis and Patient Eligibility Classification
- `pipeline_2_interview_and_eligibility/stage_01_interview_semantic_analysis/` — SBERT & Random Forest interview analysis
- `pipeline_2_interview_and_eligibility/stage_02_interview_information_validation/` — Structured extraction & pre/post interview validation
- `pipeline_2_interview_and_eligibility/stage_03_multimodal_feature_fusion/` — Multimodal feature fusion
- `pipeline_2_interview_and_eligibility/stage_04_eligibility_classification/` — CatBoost, EBM, Soft-Voting Ensemble (consolidated from legacy Pipeline 3)
- `pipeline_2_interview_and_eligibility/stage_05_model_explainability/` — SHAP & EBM explainability

## Chapter 4 & Defense
- `chapter4/sop_01_eligibility_information/` through `sop_05_system_quality_evaluation/`
- `defense_final/`
- `06_two_pipeline_multimodal_fusion_evaluation.ipynb`

## Archived Legacy Notebooks
- `experiments/archive/notebooks/legacy_qwen_llm/` — Superseded Qwen3 LLM interview notebooks
- `experiments/archive/notebooks/legacy_trocr/` — Superseded TrOCR notebook
