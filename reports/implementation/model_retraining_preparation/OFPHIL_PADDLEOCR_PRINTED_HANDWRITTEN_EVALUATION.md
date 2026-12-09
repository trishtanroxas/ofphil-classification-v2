# PaddleOCR PP-OCRv5 Printed & Handwritten Evaluation
**Date**: 2026-12-08
- **Architecture**: PaddleOCR PP-OCRv5 (executed via `venv_paddle` subprocess bridge; EasyOCR retained internally as fallback; technical engine names hidden in user-facing UI).
- **Printed (`9,885`: 6,948/1,456/1,481)**: Finetuned checkpoint `experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_final/best_model.pdparams` — **RETAIN**.
- **Handwritten (`680`: 498/99/83)**: Finetuned checkpoint `experiments/checkpoints/pipeline_1/paddleocr_handwritten_v1/best_model.pdparams` — **RETRAIN** recommended (small cursive dataset; common errors occur on cursive names, addresses, and multiline fields, distinct from text detection and field-extraction regex errors).
