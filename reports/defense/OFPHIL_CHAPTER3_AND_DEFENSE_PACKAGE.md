# OFPHIL Classification V2 — Chapter 3 & Defense Readiness Package

**Official Title:** *A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

---

## 1. Chapter 3 — Finalized Two-Pipeline Architecture & Methodology

### Pipeline 1: Document Processing & Authenticity Screening (Image Modality — SOP 2)
1. **Stage 1 — Document Classification (CNN):** Fine-tuned **ResNet-50** (`final_v6_jpeg95_10ep/best_model.pt`) classifying 5 document types: `Government Issued ID`, `Certificate of Indigency`, `Electricity Bill`, `Water Bill`, `Medical Certificate`.
2. **Stage 2 — Hybrid OCR:** Primary **PaddleOCR PP-OCRv5 Mobile** (isolated `venv_paddle` bridge) -> optional **Google Cloud Vision API** (`DOCUMENT_TEXT_DETECTION`, disabled by default until authorized) -> offline **EasyOCR** fallback + document-specific structured field parser.
3. **Stage 3 — Element Localization:** **YOLO11s** (`yolo11s_v2_highres960/weights/best.pt`) localizing `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO`.
4. **Stage 4A — Document Manipulation Classification:** Unified **EfficientNetV2-S** (`efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt`, staging V7 Gov ID bias-corrected fine-tune ready) outputting calibrated binary `Authentic` / `Tampered` assessment.
5. **Stage 4B/4C — Element & Digital Forensics:** OpenCV/scikit-image descriptive stroke/stamp metrics + ELA, noise, copy-move, and metadata screening.
6. **Stage 5 — Information Validation:** Separate tracking of `Category Match/Mismatch`, `Extracted/Incomplete/Not Extracted` OCR fields, and consolidated MSW evidence summary (human MSW remains final authority).

### Pipeline 2: Interview Relevance & Patient Eligibility Classification (Text + Tabular — SOP 1)
- **Part A — AI-Assisted Interview Relevance (Transformer + RF):**
  - Base Transformer: `paraphrase-multilingual-MiniLM-L12-v2` (384-dim) fine-tuned inside each CV fold on 1,388 supplementary multilingual Q&A records (English, Filipino, Taglish; informed by beneficiary validations and PSA 2025 references; 112 unanswered excluded; 0 cross-split group overlap).
  - Classifier: **Random Forest** on 1,537-dim pair features `[u, v, |u-v|, u*v, cos(u,v)]`.
- **Part B — Patient Eligibility Classification (Tabular Ensemble):**
  - Dataset: **503 authentic OFPHIL beneficiary records** (477 unique patients, 26 repeated encounters grouped by anonymous SHA-256 `patient_group_id`) -> 88 `PENDING` excluded -> **415 verified authentic binary records** (`228 Eligible`, `187 Ineligible`; 332 dev / 83 locked test; 0 cross-split overlap).
  - Predictors: **16 approved pre-decision predictors** (6 numerical, 10 categorical; post-decision leakage fields such as `status` strictly excluded).
  - Evaluation: **10-Fold StratifiedGroupKFold** with **SMOTENC** strictly inside training folds only (validation & locked test never oversampled).
  - Models: **CatBoost (CUDA GPU)** + **Explainable Boosting Machine (EBM, CPU)** + **50/50 Soft-Voting Ensemble** (`0.5 * P(CatBoost) + 0.5 * P(EBM)`) with SHAP & EBM explainability.

---

## 2. Security & Ethical Compliance Evidence
- **Password Hashing:** Argon2id (`time_cost=3`, `memory_cost=64 MiB`, `parallelism=4`).
- **Encryption at Rest:** AES-256-GCM (`backend/security/encryption.py`, `backend/app/core/security.py`).
- **Integrity & Access Control:** SHA-256 file hashing, signed Bearer tokens (`itsdangerous` with persistent `.env` `SECRET_KEY`), strict RBAC (`Admin`, `MSW`, `Nurse`, `Patient`), and RA 10173 Data Privacy consent attestation.
- **Institutional Authorizations:** Signed Letter of Agreement, Patient Consent Forms, and Certificate of Data & System Output Validation on file; statistician consultation completed.

---

## 3. End-to-End Live System Demonstration Flow
1. **Start Backend & Frontend:** Run `uvicorn` (reload restricted to `backend/`) and `npm run dev`.
2. **Login & RBAC:** Sign in as MSW (`401 Unauthorized` enforced for unauthenticated `/api/v1/patients`).
3. **Patient Dossier (`M26-11-000002`):** Open Unified Patient Dossier -> show persistent records, RA 10173 consent, and screening stages.
4. **SOP 2 — Document Verification:** Open Document Verification Modal -> show `Document Assessment: Authentic / Tampered`, `Category Mismatch`, `Elements` (YOLO11s), `Forensic Analysis`, and `Validation` tabs.
5. **SOP 1 — Eligibility & Interview:** Show MSW Assessment -> 16-predictor Eligibility Recommendation (`CatBoost + EBM Ensemble`) + EBM/SHAP factor explanations -> MSW Final Decision.
