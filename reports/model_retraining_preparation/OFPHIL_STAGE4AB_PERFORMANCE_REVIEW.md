# EfficientNetV2-S Stage 4A & Stage 4B Performance Review
**Date**: 2026-12-08 | **Thresholds Preserved**: Stage 4A = `0.55`, Stage 4B = `0.15` (1-logit `BCEWithLogitsLoss` + `sigmoid`).
- **Stage 4A v3 (Government ID, `493`: 297/98/98, best_epoch=5)**:
  - Accuracy `0.9796`, Precision `0.9821`, Recall `0.9821`, F1 `0.9821`, Macro F1 `0.9792`, ROC-AUC `0.9796`, PR-AUC `0.9903`, Specificity `0.9762`, Sensitivity `0.9821`, Confusion Matrix `{tn:41, fp:1, fn:1, tp:55}`.
  - **Decision**: **RETAIN**.
- **Stage 4B v4 (Supporting Docs, `650`: 448/101/101, best_epoch=27)**:
  - Calibrated test: Accuracy `1.0000`, F1 `1.0000`, ROC-AUC `1.0000`, PR-AUC `1.0000` (`{tn:48, fp:0, fn:0, tp:53}`). Uncalibrated test: Accuracy `0.9802`, Precision `0.9636`, Recall `1.0000`, F1 `0.9815` (`{tn:46, fp:2, fn:0, tp:53}`).
  - **Decision**: **ADDITIONAL EVALUATION** on newly captured external real-world supporting documents before any retraining (do not tune threshold on test data).
