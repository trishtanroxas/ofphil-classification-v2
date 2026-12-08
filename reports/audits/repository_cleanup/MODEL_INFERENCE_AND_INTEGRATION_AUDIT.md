# OFPHIL — 14-Model Inference & System Integration Audit

| Model | Smoke Test Status | Details |
|---|---|---|
| ResNet-50 | LOADED_OK | type=dict | 113.0ms |
| PaddleOCR Printed | VERIFIED_ON_DISK | size_mb=66.82 (dedicated env: venv_paddle / safetensors) | 0.0ms |
| PaddleOCR Handwritten | VERIFIED_ON_DISK | size_mb=66.82 (dedicated env: venv_paddle / safetensors) | 0.0ms |
| YOLO11n | LOADED_OK | type=dict | 261.4ms |
| EfficientNetV2-S (Gov ID) | LOADED_OK | type=OrderedDict | 168.1ms |
| EfficientNetV2-S (Supporting Docs) | LOADED_OK | type=OrderedDict | 176.1ms |
| Signature Random Forest | INFERENCE_OK | 12-feat predict_proba=[0.612, 0.388] | 2158.4ms |
| Logo Random Forest | INFERENCE_OK | 12-feat predict_proba=[0.708, 0.292] | 127.8ms |
| Stamp Random Forest | INFERENCE_OK | 12-feat predict_proba=[0.563, 0.437] | 126.7ms |
| SBERT (V2 Regularized) | VERIFIED_ON_DISK | size_mb=448.83 (dedicated env: venv_paddle / safetensors) | 0.2ms |
| Interview Random Forest | LOADED_OK | type=dict | 60.9ms |
| CatBoost | LOADED_OK | trees=300 | 1096.8ms |
| Explainable Boosting Machine (EBM) | LOADED_OK | type=ExplainableBoostingClassifier | 292.2ms |
| Soft-Voting Ensemble | LOADED_OK | type=dict | 2.0ms |

## Stage 4C Integration Findings & Blockers
- **Training-to-Inference Compatibility:** All 3 experimental Stage 4C RF checkpoints (signature, logo, stamp) load cleanly and execute predict_proba on the exact 12-feature morphological vector (width, height, aspect_ratio, fg_pixels, fg_ratio, connected_components, perimeter, solidity, stroke_width_mean, stroke_width_std, edge_density, hu_moment_0_log).
- **Remaining Integration Blockers (Intentional / Pending Authorization):**
  1. Stage 4C RF checkpoints remain **experimental** and are not yet wired into models/registry/active_model_registry.json or live backend Stage 4C inference.
  2. seal (ink seal, single-class) and dry_seal (0 masks) remain unsupported for binary classification.
  3. PaddleOCR runs in env_paddle (Paddle 3.0.0) while the main backend runs in env312 (PyTorch/CatBoost/EBM).