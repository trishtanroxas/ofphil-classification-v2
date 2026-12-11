# OFPHIL Classification V2 — Panel Compliance Matrix (REDEF)

**Target Defense:** December 2026  
**System:** `ofphil-classification-v2` (Finalized Two-Pipeline Architecture)

---

## 1. Panel Recommendation Compliance Matrix

| Panelist | Recommendation | Status | Implementation / Artifact Evidence | Remaining Issue |
|---|---|---|---|---|
| **Dr. Shiela Marie Matias** | Data validation & Data privacy consent | **DONE** | Mandatory RA 10173 consent attestation (`consent_verified`) in patient intake/document vault; PII stripped from ML datasets; signed Patient Consent Forms & LOA on file. | None |
| **Dr. Shiela Marie Matias** | Legitimacy of the document / Document legitimacy detection | **DONE** | Pipeline 1: ResNet-50 (5-class type), PaddleOCR + optional GCV + EasyOCR, YOLO11s (signature/stamp/logo), EfficientNetV2-S (`Authentic`/`Tampered`), Digital Forensics (ELA, noise, copy-move, metadata). | Run V7 Gov ID rapid fine-tuning to improve Gov ID specificity from 70% to >=90%. |
| **Dr. Shiela Marie Matias** | Eligibility basis & criteria | **DONE** | 16 pre-decision socioeconomic & clinical predictors aligned with OFPHIL MSW intake forms and PSA poverty thresholds (`https://psa.gov.ph/statistics/poverty/node/1684064929`, NCR 2023 annual threshold PHP 37,711 / monthly PHP 3,142.58 per capita); CatBoost + EBM + 50/50 Soft-Voting Ensemble + SHAP/EBM explainability. | Run final official 16-predictor Part B training and generate final 300-DPI graphs. |
| **Dr. Shiela Marie Matias** | Consult Statistician | **DONE** | Statistician consultation completed; certificate awaiting release. 10-fold `StratifiedGroupKFold`, inside-fold SMOTENC, and feature association matrices prepared. | Attach released certificate to manuscript. |
| **Dr. Kathleen Dimaano** | Chapter 3: Show the Pipeline | **DONE** | Finalized Two-Pipeline Architecture documented in `reports/defense/OFPHIL_CHAPTER3_AND_DEFENSE_PACKAGE.md` and `docs/system_architecture.md`. | None |
| **Dr. Kathleen Dimaano** | Demographic profile: only study-relevant identifications | **DONE** | Raw PII (`surname`, `first_name`, `middle_name`, `contact_no`, `address`, `birthday`, `philhealth_no`, `charity_patient_no`) stripped; `age` & `sex` separated into `eligibility_fairness_subgroups.csv`. | None |
| **Dr. Kathleen Dimaano** | Add document verification feature (SOP 2) & missing documentary evidence | **DONE** | Document Verification Hub, 4-tab modal (`Overview`, `Elements`, `Forensic Analysis`, `Validation`), `Category Mismatch` detection, and `Not Extracted` / `Incomplete` OCR field tracking. | None |
| **Dr. Kathleen Dimaano** | Matrix of the 31 features | **DONE** | Full feature audit from 31 raw/candidate columns -> 23 -> **16 approved pre-decision predictors** (`reports/OFPHIL_PIPELINE2_FINAL_MODEL_RESULTS/reports/revised_16_predictor_feature_dictionary.csv` and `reports/pipeline_2/training_readiness/PIPELINE2_FINAL_FEATURE_DICTIONARY.csv`). Excluded fields: post-decision leakage (`status` 100% deterministic with `eligibility`, `approved_financial_assistance`, `remaining_medical_expenses`, `social_worker_assessment_rating`), 7 document attachments, and raw PII. | None |
| **Dr. Kathleen Dimaano** | Informed consent & patient screening process | **DONE** | Multi-stage MSW screening workflow (Intake -> Document Verification -> Interview Relevance -> ML Eligibility -> MSW Final Decision) with RA 10173 consent gate. | None |
| **Dr. Erwin Lagda** | Patients' consent based on data gathered | **DONE** | Signed Patient Consent Forms on file + RA 10173 consent attestation in system. | None |
| **Dr. Erwin Lagda** | Encryption (passwords & files) | **DONE** | **Argon2id** password hashing (`backend/app/core/security.py`), **AES-256-GCM** file/field encryption (`file_encrypted: true`), **SHA-256** file integrity hashing, signed Bearer tokens (`itsdangerous`), and RBAC (`Admin`, `MSW`, `Nurse`, `Patient`). Verified by `tests/test_security_critical_remediation.py`. | None |
