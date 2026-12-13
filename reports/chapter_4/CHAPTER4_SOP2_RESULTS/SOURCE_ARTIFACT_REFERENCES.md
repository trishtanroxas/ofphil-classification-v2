# Technical Source Artifact References (SOP 2 Completion)

- **01 ResNet-50:** `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json` (deployment checkpoint: `final_v6_jpeg95_10ep`).
- **02 PaddleOCR:** `configs/stage2_paddleocr_frozen_production_ready.yaml`, `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log`, `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`.
- **03 YOLO11s-Seg:** `configs/stage3_yolo11s_seg_v5_production_ready.yaml`, `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt`.
- **04 EfficientNetV2-S:** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/evaluation_metrics.json`, `models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json`.
- **05 Element-Level Manipulation:** `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json`, `backend/app/services/stage4b_element_manipulation_service.py`.
- **06 Digital Forensics:** `backend/app/services/document_screening/forgery_detection/forensic_analyzer.py` (Generated from non-sensitive synthetic sample (ind_f_001.jpg)).
- **08 SBERT + Random Forest:** `reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json`.
- **09–11 Validation & Dossier:** `backend/app/services/smart_document_validator.py`, `backend/app/services/multimodal_fusion_service.py`.
- **12 Security:** `tests/test_security_critical_remediation.py`, `tests/test_table422_security_validation.py`, `backend/tests/test_security.py`, `backend/tests/test_security_privacy_layer.py`.
