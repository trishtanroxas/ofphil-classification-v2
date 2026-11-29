# OFPHIL — Final Model Status Matrix

**Date:** 2026-11-29  

| Model / Component | Architecture | Checkpoint / Runtime | Held-Out / Live Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **ResNet-50** | `torchvision.models.resnet50` (5-class) | `models/phase_04/resnet50/best_model.pt` | Test Acc=`88.89%`, Macro-F1=`0.8213`; live CUDA load verified | `COMPLETED` |
| **PaddleOCR PP-OCRv6** | PaddleOCR 3.7.0 / PaddleX 3.7.2 | Pretrained runtime + manifests | Active in `document_authenticity_service.py`; E2E passed | `COMPLETED` |
| **Mask R-CNN** | `maskrcnn_resnet50_fpn` (3 classes) | `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` | Test (n=35): SIG F1=`0.4730` (`mIoU=0.6400`), STAMP F1=`0.2000` (`P=1.0`, `mIoU=0.8017`); weak box masks | `PARTIALLY_IMPLEMENTED` |
| **EdgeDoc** | EdgeDoc ID Forgery & Localization | Missing (`models/phase_04/edgedoc/edgedoc_weights.pth`) | Returns `MODEL_NOT_CONFIGURED` honestly; zero fabrication | `UNCONFIGURED` |
| **Qwen3-4B-Instruct-2507** | Ollama `/api/chat` (`qwen3:4b-instruct-2507-q4_K_M`, 2.5 GB) | Live Ollama v0.40.19 (`34%/66% CPU/GPU`, 3.5 GB) | `check_availability()` → `READY`; live Filipino/English follow-up & JSON extraction verified | `COMPLETED` |
| **Logistic Regression** | scikit-learn `Pipeline` (27 predictors) | `models/phase_05/logistic_regression_baseline.joblib` | Live prob=`0.9607`, 6 explanations | `COMPLETED` |
| **CatBoost** | CatBoost `Pipeline` (27 predictors) | `models/trained/gradient_boosting/catboost_model.joblib` | Live prob=`0.8992`, 6 `ShapValues` | `COMPLETED` |
| **EBM** | InterpretML EBM `Pipeline` (27 predictors) | `models/trained/interpretable/ebm_model.joblib` | Live prob=`0.9513`, 6 local explanations | `COMPLETED` |
| **Soft Voting Ensemble** | Equal-weight `(1/3)` LR+CatBoost+EBM | Combines 3 `.joblib` models | Live prob=`0.9371` (`E2E` & pytest passed) | `COMPLETED` |
| **SHAP** | CatBoost `ShapValues` + `shap` | Applied to CatBoost + local EBM/LR | 6 feature contributions verified in E2E & pytest | `COMPLETED` |
