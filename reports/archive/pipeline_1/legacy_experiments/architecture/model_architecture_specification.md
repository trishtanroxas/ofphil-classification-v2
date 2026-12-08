# Model Architecture Specification — Pipeline 1

1. **Stage 1 (`resnet50_classifier.py`):** ResNet-50 (`224x224` RGB, 5 document classes).
2. **Stage 2 (`run_ocr.py`):** PaddleOCR PP-OCRv6 (separate detection & recognition, EXIF-aware, PII-redacted logs).
3. **Stage 3 (`maskrcnn_localizer.py`):** Mask R-CNN + ResNet-50-FPN (`SIGNATURE`, `STAMP_OR_SEAL`; bounding-box detection only).
4. **Stage 4A (`EfficientNetV2SIDClassifier`):** Pretrained `efficientnet_v2_s` -> GAP -> `Dropout(0.3)` -> `Linear(1280, 2)` (`AUTHENTIC`, `SYNTHETIC_MANIPULATED`). Independent weights & head.
5. **Stage 4B (`EfficientNetV2SDocumentClassifier`):** Pretrained `efficientnet_v2_s` -> GAP -> `Dropout(0.3)` -> `Linear(1280, 2)` (`AUTHENTIC`, `SYNTHETIC_MANIPULATED`). Independent weights & head.
