# Current Canonical `reports/` Structure

```text
reports/
  pipeline_1/
    stage_01_document_classification/     # ResNet-50 final_v3
    stage_02_text_recognition/            # PaddleOCR Printed (v4/final) & Handwritten
    stage_03_element_localization/        # YOLO11n v2/v3
    stage_04_authenticity_assessment/     # EfficientNetV2-S (4A/4B) & Element-Level RF (4C)
    stage_05_information_validation/      # Automated validation & defense lock
  pipeline_2/
    stage_01_interview_semantic_analysis/ # Selected SBERT V2 Regularized + Interview RF
    stage_03_multimodal_feature_fusion/   # Two-pipeline fusion & readiness
    stage_04_eligibility_classification/  # 23-predictor CatBoost, EBM, Soft-Voting Ensemble
  chapter4/                               # SOP 1, SOP 2, SOP 3 & 4 manuscript packages
  defense/                                # Defense final consolidated materials
  audits/                                 # Repository cleanup & data audits
  system_validation/                      # MSW expert validation
  archive/                                # Centralized historical reports, phases, & ZIPs
```
