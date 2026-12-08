# Stage 4C Automatic Element-Level Inference Report

- **Service Implemented:** `backend/app/services/stage4c_auto_inference_service.py`.
- **Strict Routing Verified:** `signature`, `logo`, and `stamp` execute automatic Otsu mask generation + 12 morphological features + experimental RF `predict_proba`; `ink_seal`, `dry_seal`, and ambiguous `SEAL_OR_STAMP` return `UNSUPPORTED_CATEGORY`.
