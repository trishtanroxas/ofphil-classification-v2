# OFPHIL Model Retraining Priority Report
**Date**: 2026-12-08 | **Status**: Readiness Audit Only (No retraining started; awaiting owner approval)

## Recommended Retraining Order (Only If Approved by Project Owner)
1. **Priority 1 — Pipeline 2 Part A (SBERT + RF)**: Lock canonical 440-record split matching Table 3.7 with strict patient-level grouping, then retrain/re-evaluate RF relevance classifier.
2. **Priority 2 — Pipeline 1 Stage 2 (PaddleOCR PP-OCRv5 Handwritten)**: Expand/augment handwritten field crops (currently 680 total) if handwritten CER/WER improvement is desired.
3. **Priority 3 — Pipeline 1 Stage 4C (Element-Level RF, Experimental)**: Expand labeled element crops only if promoting beyond experimental status.

## Models Recommended to RETAIN (No Retraining Needed)
- **ResNet-50 (Stage 1)**, **PaddleOCR PP-OCRv5 Printed (Stage 2)**, **YOLO11n (Stage 3)**, **EfficientNetV2-S Stage 4A (Gov ID)**, **CatBoost + EBM 23-Predictor Soft-Voting Ensemble (Pipeline 2 Part B)**.
- **EfficientNetV2-S Stage 4B (Supporting Doc)**: Retain weights; perform additional external holdout evaluation rather than unnecessary retraining.
