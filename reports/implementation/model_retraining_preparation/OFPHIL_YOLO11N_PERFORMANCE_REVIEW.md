# YOLO11n Element Localization Performance Review
**Date**: 2026-12-08 | **Checkpoint**: `models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v3/weights/best.pt`
- **Dataset**: `689` total (`478` train, `107` val, `104` test) across `SIGNATURE`, `LOGO`, `SEAL_OR_STAMP`.
- **Actual Training Results (`results.csv`)**: 90 epochs completed; **Best Epoch = 70**.
  - Precision: **0.8794**
  - Recall: **0.7444**
  - mAP50: **0.8172**
  - mAP50-95: **0.4202**
- **Decision**: **RETAIN**. Recall (0.7444) and mAP50-95 (0.4202) reflect small/faint stamp and signature localization variance rather than severe overfitting.
