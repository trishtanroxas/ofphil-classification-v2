# OFPHIL — Complete Model Inventory

**Thesis Title:** A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification  
**Architecture Baseline:** Finalized & Locked (`pin#arch`)  
**Date:** 2026-11-29  

---

## Master Model Status Matrix

| Model / Component | Architecture | Checkpoint | Actual Inference | Validation | Final Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ResNet-50** | `torchvision.models.resnet50` (5-class head) | [models/phase_04/resnet50/best_model.pt](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/models/phase_04/resnet50/best_model.pt) | Loaded & executed on CUDA via `ResNet50DocumentClassifier.classify_image()` | Held-out Test (n=54): **Acc=88.89%**, **Macro-F1=0.8213**; Best Val Macro-F1=0.8580 | `IMPLEMENTED_AND_TESTED` |
| **PaddleOCR PP-OCRv6** | PaddleOCR 3.7.0 / PaddleX 3.7.2 | Pretrained runtime + fine-tuning manifests (`15,043 / 3,536 / 2,778`) | Active in `document_authenticity_service.py` (`test_document_authenticity_full_flow` passed) | Text extraction & structured field parsing verified; custom PP-OCRv6 fine-tuning not yet run in this session | `IMPLEMENTED_AND_TESTED` |
| **EdgeDoc** | EdgeDoc ID Forgery & Localization | Missing (`models/phase_04/edgedoc/edgedoc_weights.pth` absent) | Returns `MODEL_NOT_CONFIGURED` honestly; zero fabricated scores | Blocked on official EdgeDoc package & pretrained weights | `NOT_CONFIGURED` |
| **Mask R-CNN** | `torchvision.models.detection.maskrcnn_resnet50_fpn` (3 classes: bg, `SIGNATURE`, `STAMP_OR_SEAL`) | [models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt) | Trained & evaluated on CUDA (weak box-derived masks disclosed) | Held-out Test (n=35): **SIG F1=0.4730 (mIoU=0.6400)**, **STAMP F1=0.2000 (P=1.0000, mIoU=0.8017)** — below 0.75 target due to 59 stamp samples | `PARTIALLY_IMPLEMENTED` |
| **Qwen3-4B-Instruct-2507** | Ollama `/api/chat` (`qwen3:4b-instruct-2507`) | Configurable `QWEN_MODEL_TAG` | Live HTTP client implemented in `qwen_client.py`; Ollama daemon offline (`OLLAMA_UNREACHABLE`) | Availability check verified; live generation awaits `ollama serve` + model pull | `NOT_CONFIGURED` |
| **Logistic Regression** | scikit-learn `Pipeline` (27 predictors) | [models/phase_05/logistic_regression_baseline.joblib](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/models/phase_05/logistic_regression_baseline.joblib) | Live inference verified (`prob=0.9607`, 6 explanations) | `test_ml_integration.py` & `test_pipeline3_ml_regression` passed | `IMPLEMENTED_AND_TESTED` |
| **CatBoost** | CatBoost `Pipeline` (27 predictors) | [models/trained/gradient_boosting/catboost_model.joblib](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/models/trained/gradient_boosting/catboost_model.joblib) | Live inference verified (`prob=0.8992`, 6 SHAP values) | `test_ml_integration.py` & `test_pipeline3_ml_regression` passed | `IMPLEMENTED_AND_TESTED` |
| **EBM** | InterpretML EBM `Pipeline` (27 predictors) | [models/trained/interpretable/ebm_model.joblib](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/models/trained/interpretable/ebm_model.joblib) | Live inference verified (`prob=0.9513`, 6 local explanations) | `test_ml_integration.py` & `test_pipeline3_ml_regression` passed | `IMPLEMENTED_AND_TESTED` |
| **Soft Voting Ensemble** | Equal-weight `(1/3)` average of LR, CatBoost, EBM | Combines the 3 `.joblib` artifacts above | Live inference verified (`prob=0.9371`) | `test_pipeline3_ml_regression` passed | `IMPLEMENTED_AND_TESTED` |
| **SHAP** | CatBoost `ShapValues` + `shap` package | Applied to CatBoost + local additive/linear for EBM/LR | 6 feature contributions returned per prediction | Functional validation passed in `test_ml_integration.py` | `IMPLEMENTED_AND_TESTED` |
