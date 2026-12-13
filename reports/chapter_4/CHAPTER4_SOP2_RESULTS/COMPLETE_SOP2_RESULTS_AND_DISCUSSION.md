# Chapter 4 — Statement of the Problem 2 (SOP 2): Complete Results and Discussion

- **01 ResNet-50:** `95.12%` accuracy, `94.02%` macro F1, `0.9973` macro ROC-AUC (`n = 205`).
- **02 PaddleOCR:** Printed `89.31%` Norm CA (`n = 1,478`), Handwritten `49.69%` Norm CA (`n = 83`), Combined sample-weighted `86.87%` Norm CA (`n = 1,561`).
- **03 YOLO11s-Seg:** `1,714` images (`3,513` instances); Box mAP@50 `76.79%`, Mask mAP@50 `74.87%`, Box mAP@50–95 `56.93%`, Mask mAP@50–95 `50.01%` (localization only, not authenticity).
- **04 EfficientNetV2-S (Fixed):** `100.00%` accuracy, `100.00%` precision/recall/specificity, `1.0000` ROC-AUC on locked test `n = 146` (`TN=75, FP=0, FN=0, TP=71`; synthetic manipulation screening only).
- **05 Element-Level Manipulation (Experimental):** `90.97%` accuracy, `0.9620` ROC-AUC (`n = 288`); disabled by default, advisory only, `20.15%` dataset contamination disclosed.
- **06 Digital Image Forensics:** Active ELA, ORB-Based CMFD, Image Noise Analysis, Metadata Analysis, and Edge Gradient Analysis; real visual outputs generated in `06_DIGITAL_FORENSICS/`.
- **08 Sentence-BERT + Random Forest:** `90.74%` accuracy, `90.74%` F1, `0.9698` ROC-AUC (`n = 108` synthetic multilingual test set); Top-10 SHAP engineered semantic features plotted.
- **09–11 Rule-Based Information Validation & Unified Patient Dossier:** System-level consolidation of document verification, OCR text, semantic screening, and validation alerts (not feature-level multimodal fusion).
- **12 Data Security & Privacy:** `46/49` local security pytest cases passed (`93.88%`); `3` failed assertions reported transparently in `SECURITY_TEST_RESULTS.md`.
