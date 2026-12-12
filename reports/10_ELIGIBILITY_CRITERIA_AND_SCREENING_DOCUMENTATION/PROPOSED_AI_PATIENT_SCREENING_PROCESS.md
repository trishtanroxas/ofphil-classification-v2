# Proposed AI-Assisted Patient Screening Process

## Pipeline 1 — Supporting Document Screening (Implemented & Frozen)
- **Stage 1 (ResNet-50 `final_v6_jpeg95_10ep`):** Classifies uploaded document type.
- **Stage 2 (Hybrid PaddleOCR):** `PP-OCRv5_mobile_det` detects text → Script Router (`heuristic` active, `MobileNetV3-Small` pending) → Stage 2A Printed V4 (`89.31%` Norm CA) / Stage 2B Official Pretrained Handwritten (`49.69%` Norm CA).
- **Stage 3 (YOLO11s-Seg V5):** Localizes `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO` (`76.79%` Box / `74.87%` Mask mAP50 on `n=113` val).
- **Stage 4 (EfficientNetV2-S `v8_clean_imagenet`):** Flags potential document tampering/manipulation.
- **Limitations:** Automated screening cannot query external government registries; faded stamps and handwritten physician notes require MSW verification.

## Pipeline 2 — Patient Screening & Eligibility Classification
- **Part A (Interview Assessment):** SBERT + 4-Feature Random Forest (`V4` benchmark: `84.19%` Acc, `0.9237` ROC-AUC on `n=253` template-disjoint test; multilingual English/Filipino/Taglish; `V7` unseen test pending human validation).
- **Part B (Eligibility Classification):** 16 pre-decision predictors → fold-isolated preprocessing → 5-model benchmark (**CatBoost + EBM Equal-Weight Soft Voting** primary, threshold `0.50`, SMOTENC disabled per dev diagnostics) + SHAP & EBM explanations. **One-time locked test (`n=49`) pending execution.**
