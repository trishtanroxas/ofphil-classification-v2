# Pipeline 1 — Final Readiness Report (Reconciled)

| Stage / Component | Status | Evidence |
|---|---|---|
| Stage 1: ResNet-50 Classification | **VERIFIED** | `final_v3/best_model.pt`; 7/7 exact category & routing |
| Stage 2: OCR (PaddleOCR Bridge) | **PARTIALLY VERIFIED** | PaddleOCR Printed/Handwritten verified; UI simplified to `Document Information Extraction` |
| Stage 3: YOLO11n Element Localization | **VERIFIED** | `yolo11n_final_v3/weights/best.pt`; 5x deterministic across 3 categories |
| Stage 4A: EfficientNetV2-S (Gov ID) | **VERIFIED** | `stage4a_efficientnetv2s_v3`; `strict=True`, threshold `0.55` |
| Stage 4B: EfficientNetV2-S (Supporting Docs) | **VERIFIED** *(FP documented)* | `stage4b_efficientnetv2s_v4`; `strict=True`, threshold `0.15`; `ind_a_001.jpeg` FP documented |
| Stage 4C: Element-Level Random Forest | **EXPERIMENTAL** | Tested with category-appropriate fixtures (`signature` mask, `logo` crop, `stamp` mask); seals `UNSUPPORTED` |
| Browser UI & Frontend Sync (Playwright) | **PARTIALLY VERIFIED** | Independent Playwright headless browser verified 4 routes with 4 screenshots & 0 page errors; authenticated upload/persistence requires MSW test credentials |
