# OFPHIL — Chapter 4 SOP 2: Final Verified Technical Report

**Research Question (SOP 2):** How can the proposed framework securely process patient-submitted documents and assessment information through document classification, authenticity assessment, pre-interview and post-interview semantic analysis, and information validation while ensuring data security and privacy?

*(Note: Eligibility classification models—CatBoost, EBM, and Soft-Voting Ensemble—are intentionally excluded from SOP 2 as they belong to SOP 3 and SOP 4.)*

## Executive Verification Summary
- **A.1 Document Classification (ResNet-50 Final V3):** Locked production checkpoint (`95.12%` accuracy, `0.9402` Macro F1, `0.9973` ROC-AUC, `96.10%` center-crop accuracy on $N=205$ eval images). Final V2 (`97.56%` acc, `0.9706` Macro F1) preserved as benchmark.
- **A.2 Text Recognition (PaddleOCR `en_PP-OCRv5_mobile_rec`):** Printed V4/V3 achieved `CER=0.2799`, `Char Acc=72.01%` on full test ($N=1,481$; `83.05%` on 200-sample benchmark); Handwritten V1 achieved `CER=0.4661`, `Char Acc=53.39%` ($N=83$). Both remain experimental pending V2 clean-corpus retraining.
- **A.3 Element Localization (YOLO11n Final V2):** Preferred baseline (`Box mAP50=67.82%`, `Box F1=69.19%`, `9.83 ms/img` on $N=104$ test images, `276` boxes). Alternative `YOLOv8s-seg V1` (`Box mAP50=11.84%`, `Mask mAP50=2.57%` on $N=69$ filtered polygon subset) was rejected as a replacement.
- **A.4 Document Authenticity (EfficientNetV2-S):** Stage 4A V3 (Government ID, $N=98$) achieved `97.96%` acc, `0.9821` F1, `0.9903` PR-AUC, `0.03673` calibrated ECE (`T=0.1461`). Stage 4B V4 (Supporting Docs, $N=101$) achieved `100.00%` acc and `1.0000` ROC-AUC (`T=0.1000`), with explicit disclosure of synthetic-rendering separability.
- **A.5 Element-Level Manipulation (Stage 4C):** Dataset prepared (`1,884` unique elements, `1,699` color crops, `829` connected-component groups), but Random Forest training is **PENDING** manual element-level authenticity verification (`87` verified vs. `1,797` unverified).
- **B.1–B.4 Interview Semantic Analysis (SBERT V3 & Structured RF):** On the locked synthetic multilingual test set ($N=108$; EN/FIL/Taglish), SBERT V3 achieved `89.81%` acc, `0.8979` Macro F1, `0.9691` ROC-AUC (`11.02 ms/pair`), outperforming the structured RF baseline. Authentic paired pre/post interview validation remains pending (`Task C = 0` authentic pairs).
- **C & D. Evidence Consolidation & Security:** Implemented in backend (`rbac.py`, `security.py`, `encryption.py`, `file_integrity.py`, `data_masking.py`, `secure_tempfiles.py`, `audit_logger.py`). Software controls support confidentiality and integrity but do not constitute formal regulatory certification.
