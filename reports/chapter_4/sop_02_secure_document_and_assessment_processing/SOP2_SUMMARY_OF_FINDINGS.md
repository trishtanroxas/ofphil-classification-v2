# SOP 2 — Concise Summary of Findings

- **Document Classification (ResNet-50 Final V3):** 95.12% accuracy, 0.9402 Macro F1, 0.9973 ROC-AUC ($N=205$).
- **Text Recognition (PaddleOCR):** Printed 72.01% char acc ($N=1,481$); Handwritten 53.39% char acc ($N=83$) — experimental.
- **Element Localization (YOLO11n Final V2):** 67.82% Box mAP50, 69.19% Box F1, 9.83 ms/img ($N=104$); retained over YOLOv8s-seg V1.
- **Document Authenticity (EfficientNetV2-S):** Stage 4A V3 97.96% acc ($N=98$); Stage 4B V4 100.00% acc ($N=101$, synthetic-rendering limitation disclosed).
- **Element-Level Manipulation (Stage 4C):** 1,884 unique elements prepared; RF training pending manual verification.
- **Interview Semantic Analysis (SBERT V3):** 89.81% acc, 0.8979 Macro F1, 0.9691 ROC-AUC on locked synthetic test ($N=108$).
- **Security & Privacy:** 7 core security/privacy mechanisms verified in backend source code.
