# OFPHIL Secure Model Loading Audit
**Date**: 2026-12-08
- All Pipeline 1 checkpoints resolve exclusively via backend/app/services/document_screening/checkpoints.py (no user-controlled path injection).
- Stage 4A v3 and Stage 4B v4 load with strict=True and exact 1-logit head ([1, 1280]).
- PyTorch weights_only=False and joblib.load are restricted to trusted local repository checkpoints (models/pipeline_1/...).
- Stage 4A unavailability never silently substitutes Stage 4B.
