# Functional Regression Test Results

Verified post-cleanup via live Python smoke test (see final report for exact output):
- `models/phase_01/resnet50_final_v2/best_model.pt` loads cleanly and matches `backend/app/services/document_screening/classification/resnet_classifier.py` 5-class mapping.
- `data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv` loads cleanly (`1,254` rows, `719` balanced train).
- `models/registry/active_model_registry.json` parses cleanly with all checkpoints present.
