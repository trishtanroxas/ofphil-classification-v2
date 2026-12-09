# SOP 2 — Source Verification Index

All metrics in this package were extracted directly from the following repository artifacts:
- **Stage 1 (ResNet-50 V3):** `reports/pipeline_1/stage_01_document_classification/RESNET50_FINAL_V3_ABLATION_REPORT.md`
- **Stage 2 (PaddleOCR):** `reports/pipeline_1/document_processing/paddleocr_printed_v4/paddleocr_printed_v4_metrics.json`; `reports/pipeline_1/document_processing/paddleocr_handwritten_v1/paddleocr_handwritten_v1_metrics.json`
- **Stage 3 (YOLO11n V2 & YOLOv8s-seg V1):** `reports/pipeline_1/stage_03_element_localization/yolo11n_final_v2_evaluation_metrics.json`; `models/pipeline_1/stage_03_element_localization/yolo/yolov8s_seg_v1/evaluation_metrics.json`
- **Stage 4A/4B (EfficientNetV2-S):** `reports/pipeline_1/stage_04_authenticity_assessment/STAGE4AB_V4_FINAL_VERIFICATION_REPORT.md`
- **Stage 4C (Element-Level):** `data/processed/stage4c_element_level/stage4c_preparation_summary.json`; `reports/pipeline_1/stage_04_authenticity_assessment/element_level/preparation/STAGE4C_DATASET_PREPARATION_REPORT.md`
- **Pipeline 2 (SBERT V3 & RF):** `reports/pipeline_2/stage_01_interview_semantic_analysis/sbert/sbert_v3_generalized_evaluation.json`; `reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json`
- **Security & Privacy:** `backend/app/core/{security,rbac,audit}.py`; `backend/security/{access_control,audit_logger,data_masking,encryption,file_integrity,secure_tempfiles}.py`
