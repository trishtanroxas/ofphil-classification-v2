# Pipeline 2 — Interview Semantic Analysis and Patient Eligibility Classification

Consolidated canonical scripts for OFPHIL Pipeline 2:

- `stage_01_interview_semantic_analysis/` — Multilingual SBERT & Random Forest interview semantic analysis
- `stage_02_interview_information_validation/` — Pre/post-interview processing, consistency checking, and rule-based field extraction
- `stage_03_multimodal_feature_fusion/` — Two-pipeline multimodal feature fusion evaluation and reconciliation
- `stage_04_eligibility_classification/` — Consolidated patient eligibility classification (CatBoost, EBM, Soft-Voting Ensemble, evaluation)
- `stage_05_model_explainability/` — SHAP and EBM explainability

> Note: Interview Random Forest outputs are semantic/consistency signals and are not treated as direct eligibility probabilities.
