# Model Configuration Source Artifact References

- **Stage 1 ResNet-50:** `models/pipeline_1/stage_01_document_classification/resnet50/final_v2/training_config.json`, `final_v3/training_config.json`
- **Stage 2 PaddleOCR:** `configs/stage2_paddleocr_frozen_production_ready.yaml`, `configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml`, `backend/app/services/paddleocr_bridge.py`
- **Stage 3 YOLO11s-Seg V5:** `deploy/ubuntu24/production_models_manifest.json`, `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt`
- **Stage 4A EfficientNetV2-S:** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/evaluation_metrics.json`, `staging_v8_clean_imagenet/final_evaluation.json`
- **Stage 4B V3:** `experiments/stage_4b_element_manipulation/v3/train_stage4b_v3.py`, `experiments/stage_4b_element_manipulation/v3/runs_v3/all_{efficientnet_v2_s,resnet50,inception_v3}_seed42/results.json`, `backend/app/services/stage4b_element_manipulation_service.py`
