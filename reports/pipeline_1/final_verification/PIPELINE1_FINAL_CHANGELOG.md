# Pipeline 1 — Final Changelog

- `backend/app/services/document_screening/checkpoints.py`: Prioritized canonical `models/pipeline_1/...` checkpoints for ResNet-50 (`final_v3`), YOLO11n (`final_v3`), Stage 4A (`v3`), Stage 4B (`v4`), and Stage 4C (`experimental` RF).
- `backend/app/services/efficientnet_stage4_loader.py`: Implemented strict 1-logit sigmoid loader for Stage 4A & 4B.
- `backend/app/services/paddleocr_bridge.py`: Implemented `venv312` → `venv_paddle` subprocess OCR bridge.
- `backend/app/services/stage4c_auto_inference_service.py`: Implemented category-specific Stage 4C RF auto-inference with strict `UNSUPPORTED_CATEGORY` routing for seals.
