# OFPHIL Recommended Model Retraining Sequence
**Date**: 2026-12-08 | **Status**: Awaiting Project Owner Approval (No training started)

1. **Step 1 — Pipeline 2 Part A (SBERT + Random Forest)**: Lock canonical dataset (`440` Table 3.7 baseline vs `1,500` v2 generalized) after patient/paraphrase group leakage check, then retrain and evaluate on untouched unseen-template test set.
2. **Step 2 — Pipeline 1 Stage 2 (PaddleOCR PP-OCRv5 Handwritten)**: Expand handwritten cursive crops with source-document grouping, then fine-tune in `venv_paddle` selecting best checkpoint by validation CER.
3. **Step 3 — External Holdout Verification for Stage 4B v4**: Collect/evaluate independent real-world supporting documents (no retraining unless external generalization drops).
4. **Retained Without Retraining**: ResNet-50 `final_v3`, PaddleOCR Printed, YOLO11n `final_v3`, Stage 4A `v3`, and CatBoost+EBM 23-Predictor Soft-Voting Ensemble.
