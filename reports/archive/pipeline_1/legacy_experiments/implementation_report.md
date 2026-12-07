# Pipeline 1 Implementation Report

- **Master Integrated Runner:** `experiments/scripts/pipeline_1_document_processing/run_pipeline_1.py` (sequential CUDA load/unload for 4 GB VRAM).
- **Stage 1–5 CLIs:** `infer_resnet50.py`, `run_paddleocr.py`, `infer_maskrcnn.py`, `check_edgenext_readiness.py`, `train_edgenext.py`, `check_trufor_readiness.py`, `trufor/run_trufor.py`, `run_forensics.py`.
- **Stage 6 Weighted Aggregator:** `experiments/scripts/pipeline_1_document_processing/evidence_aggregation/weighted_aggregator.py`.
- **Centralized Data Integration:** `experiments/scripts/data_integration/consolidate_patient_record.py` (27 approved Pipeline 3 predictors, provenance tracking, conflict validation).
- **Tests:** `backend/tests/test_pipeline1_stage6_and_integration.py` + `backend/tests/test_annotator_port.py` (**14 passed, 0 failed**).
