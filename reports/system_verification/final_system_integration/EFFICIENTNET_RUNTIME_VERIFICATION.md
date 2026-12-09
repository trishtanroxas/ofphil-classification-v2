# EfficientNetV2-S Runtime Verification
- Stage 4A & 4B loaded with `strict=True`, `nn.Linear(1280, 1)` + `sigmoid`, 384x384 ImageNet norm.
- Stage 4A: auth `0.2196` vs fake `0.8192`.
- Stage 4B: auth `0.3084` vs fake `0.9498`.


---

## Government-Issued ID Critical Repair Addendum (2026-12-08)

### 1. Stage 4A & Stage 4B Checkpoint Architecture Compatibility
- **Root Cause**: Both active EfficientNetV2-S checkpoints (`stage4a_efficientnetv2s_v3/best_model.pt` and `stage4b_efficientnetv2s_v4/best_model.pt`) were trained with `nn.BCEWithLogitsLoss()` using a single-logit binary head (`classifier.1.weight` shape `[1, 1280]`, `classifier.1.bias` shape `[1]`) and `torch.sigmoid` positive-class probability (`1 = SYNTHETIC_MANIPULATED`, `0 = AUTHENTIC`). The runtime loaders in `stage4_forgery_service.py` and `automated_pipeline.py` previously hardcoded a 2-output head (`[2, 1280]`) and `torch.softmax`, causing `MODEL_LOADING_FAILED` under `strict=True`.
- **Fix**: Reconstructed the exact trained classifier dimensionality from `classifier.1.weight.shape[0]` (`1`) with `strict=True`, updated probability extraction to `sigmoid(logit)` for 1-logit checkpoints, and loaded the validated operating thresholds from each checkpoint's sibling `evaluation_metrics.json` (**0.55** for Stage 4A v3; **0.15** for Stage 4B v4).
- **Standalone vs Backend Parity**:
  - `lic_a_001.jpg` (Ground Truth: `AUTHENTIC`): Standalone `p_manip=0.2867` (`AUTHENTIC`) vs Backend `p_manip=0.2866` (`AUTHENTIC`, Stage 4A, threshold `0.55`).
  - `lic_f_002.png` (Ground Truth: `SYNTHETIC_MANIPULATED`): Standalone `p_manip=0.7536` (`SYNTHETIC_MANIPULATED`) vs Backend `p_manip=0.7534` (`SYNTHETIC_MANIPULATED`, Stage 4A, threshold `0.55`).

### 2. Government ID Category Routing & Non-Substitution
- Supported Government ID categories (**PhilID/ePhilID**, **Driver's License**, **Passport**, **UMID**) route strictly to `STAGE_4A_ID_FORGERY` using ResNet-50 predicted category, submitted document type, and OCR-derived ID markers.
- **PhilHealth ID** remains explicitly excluded (`SKIPPED`).
- Supporting documents route to `STAGE_4B_DOCUMENT_MANIPULATION`.
- If Stage 4A is unavailable or fails to load, the service returns an explicit `MODEL_NOT_CONFIGURED` / `MODEL_LOADING_FAILED` result and **never substitutes Stage 4B**.
- Absolute local checkpoint paths are sanitized to repository-relative paths in API responses.

### 3. Regression Verification
- Added `tests/test_pipeline1_gov_id_regression.py` covering `lic_a_001.jpg`, `lic_f_002.png`, and labeled PhilID/ePhilID, Driver's License, Passport, and UMID samples, plus repeat-inference determinism and Stage 4C element evaluation.
- **Result**: `14 passed` (0 failed).
