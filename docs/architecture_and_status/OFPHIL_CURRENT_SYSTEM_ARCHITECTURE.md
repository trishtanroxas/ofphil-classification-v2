# OFPHIL — Complete Current System Architecture Audit

**Audit Date:** 2026-12-01  
**Repository:** `c:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2`  
**Audit Type:** Read-Only Source Code, Configuration, Checkpoint, Dataset, and Evaluation Artifact Audit

---

## Executive Summary

OFPHIL is a three-pipeline, human-in-the-loop Medical Social Worker (MSW) decision-support system for charity patient eligibility assessment. This audit distinguishes strictly between:
1. **Actively integrated backend/frontend components** (what actually runs in FastAPI/Next.js today),
2. **Trained and evaluated offline models** (verified checkpoints and metrics on disk that are not yet wired into FastAPI), and
3. **Proposed, simulated, replaced, or blocked components**.

**Key Headline Findings:**
- **Pipeline 1 (Document Examination)** has strong trained offline models (**EfficientNetV2-S Stage 4A/4B**, **YOLO11n Stage 3**), but the live backend (`backend/app/services/document_authenticity_service.py`) still runs the historical Phase 04 ResNet-50 (with a class-index mismatch bug), pretrained PaddleOCR, unconfigured `EdgeDocForgeryService` (`MODEL_NOT_CONFIGURED`), and OpenCV signature/stamp heuristics. **ResNet-50 Candidate 7** passed pre-training leakage audit but is **not yet trained**. **SigNet (Stage 4C)** and **Trusted Reference Registry** are **blocked / not implemented**.
- **Pipeline 2 (AI-Assisted Interview)** does **not** implement a separate Pre-Interview vs. Post-Interview split; it implements a single **Stage 2 Qualitative Intake Interview** with rule-based 4-dimension consistency scoring (`PROTOTYPE_SIMULATED`). **Qwen3-4B-Instruct-2507** (`q4_K_M`, inference-only) is evaluated on a 27-case stratified benchmark (`100%` JSON validity, `96.3%` relevance) and has a standalone Ollama client (`backend/app/services/interview_assistant/`), but is **not wired into FastAPI**. **SBERT** has been **replaced and archived**.
- **Pipeline 3 (Patient Eligibility Classification)** is the most mature ML pipeline: **Logistic Regression**, **CatBoost**, **EBM**, and a **3-Model Soft-Voting Ensemble** are trained, leak-audited on 119 authentic patients (95 train/dev 10-fold CV, 24 untouched test, 27 leak-free features), and integrated into `POST /api/v1/ml/predict` with native SHAP/EBM explanations—though gated (`production_4tier_enabled: False`) behind the authoritative deterministic 4-tier OFPHIL rubric (`classification_service.py`).
- **Centralized Evidence Consolidation** is **partially implemented** (read-only MSW Dossier + `assessments_store.json`), with live cross-pipeline discrepancy reconciliation still isolated to `prototype_system_service.py` (`PROTOTYPE_SIMULATED`).
- **Security Layer** has strong implemented & tested primitives (RBAC, AES-256-GCM, SHA-256 integrity, upload validation, PII masking, audit logging), with partial gaps in staff token authentication (header-based `x-user-role`), plaintext JSON operational stores, and cloud KMS.

---

## 1. Pipeline 1 — Document Examination

### Actual Live Backend Workflow (`backend/app/api/v1/endpoints/documents.py` → `backend/app/services/document_authenticity_service.py`)
1. **Upload & Hashing (`POST /api/v1/documents/upload`)**: Validates extension/magic bytes/size (`<=20 MB`), computes SHA-256, saves to `storage/uploads/originals/`, logs audit event, registers in `storage/documents_registry.json`.
2. **Background Processing (`POST /api/v1/documents/{document_id}/process`)** executes `_execute_processing_pipeline()`:
   - **Step 0 — Preprocessing**: Minimal `cv2.imdecode` / PDF check. *(Richer `DocumentImagePreprocessor` in `backend/app/services/document_screening/image_processing/preprocessing.py` is not wired to the API.)*
   - **Stage 1 — Document Classification**: `resnet50_classifier.classify_image()` loads `models/phase_04/resnet50/best_model.pt` (5-class historical 324-image model; Test Acc `88.89%`, Macro-F1 `0.8213`). **Bug found**: `resnet_classifier.py` hardcodes `DOCUMENT_CATEGORIES` in a different index order than `models/phase_04/resnet50/training_metrics.json`.
   - **Stage 2 — OCR & Field Extraction**: `pypdfium2` for PDFs; pretrained `PaddleOCR(use_angle_cls=True, lang="en")` with `easyocr` fallback for images; regex field parsing in `field_extractor.py`.
   - **Stage 3 — ID Forgery Detection**: Calls `EdgeDocForgeryService` (`edgedoc_service.py`), which looks for missing `models/phase_04/edgedoc/edgedoc_weights.pth` and returns `MODEL_NOT_CONFIGURED`.
   - **Stage 4 — Signature & Stamp Screening**: Pure OpenCV heuristics (`signature_verification_service.py` morphological stroke clustering + NMS; `stamp_verification_service.py` HSV color contours + Circular Hough Transform). Presence-only; reference matching returns `NOT_EVALUATED`.
   - **Stage 5 — Digital Image Forensics**: `DocumentForensicAnalyzer` (`forensic_analyzer.py`) computes ELA, Laplacian noise, chromatic dispersion, ORB copy-move, edge gradient, metadata, and anomaly heatmap.
   - **Stage 6 — Evidence Consolidation**: `EvidenceAggregationEngine` (`evidence_aggregation.py`) applies deterministic rules to output 4-tier advisory status (`NO_SUSPICIOUS_INDICATORS`, `NEEDS_VERIFICATION`, `FLAGGED_FOR_MANUAL_REVIEW`, `INSUFFICIENT_IMAGE_QUALITY`).

### Verified Status of All Pipeline 1 Models & Components
- **ResNet-50 Candidate 7**: **PREPARED FOR TRAINING** — Pre-training leakage audit **PASS** (`824` images / `577` connected-component groups, 0 exact/EXIF `dHash<=4`/pHash<=4/rot-flip leaks), config `resnet50_candidate7_seed707.yaml` ready, **but not yet trained** (no checkpoint or trained metrics). *(Candidate 5 checkpoint exists with `98.43%` Val Acc, but failed leakage audit with 33 EXIF `dHash<=2` leaks.)*
- **TrOCR (Printed & Handwritten)**: **TRAINED AND EVALUATED (Zero-Shot) / NOT INTEGRATED** — Printed zero-shot `83.02%` CharAcc / `85.0%` NormExact (`n=200`); Handwritten zero-shot `26.81%` CharAcc / `0.7319` NormCER (`n=85`). Fine-tuning split leaked (`78` printed / `17` handwritten `_p_`/`_s_` pairs). Not wired to backend.
- **PaddleOCR**: **IMPLEMENTED BUT NOT FULLY VALIDATED** — Sole OCR engine integrated in live backend (pretrained runtime); detection fine-tuning is **BLOCKED** (no polygon annotations).
- **Mask R-CNN**: **TRAINED AND EVALUATED / NOT INTEGRATED** — 3-class checkpoint (`stage3_maskrcnn_3class/best_model.pth`) achieved Test Macro-F1@0.50 `0.5377` (`SIG 0.6105`, `SEAL/STAMP 0.3653`, `LOGO 0.6372`, `276.9 ms/img`), but uses weak rectangular box masks and historical split had 8 group leaks.
- **YOLO11n**: **TRAINED AND EVALUATED / NOT INTEGRATED** — 3-class 30-epoch checkpoint (`experiments/stage3_yolo11n/runs/yolo11n_stage3_30ep/weights/best.pt`) on 475 leak-free groups achieved `mAP50 = 0.3908`, Macro-F1@0.50 `0.4231`, `132.82 ms/img` (2.1× faster than Mask R-CNN). Evaluated as leak-free replacement benchmark, not yet wired to backend.
- **EfficientNetV2-S Stage 4A (ID Forgery)**: **TRAINED AND EVALUATED / NOT INTEGRATED** — Untouched test (`n=66`): Acc `98.48%`, Macro-F1 `0.9831`, ROC-AUC `1.0000`, `79.11 ms/img`. Leakage audit `PASS WITH WARNINGS` (modality confound: 87.8% authentic photocopies vs. 100% digital synthetic).
- **EfficientNetV2-S Stage 4B (Document Manipulation)**: **TRAINED AND EVALUATED / NOT INTEGRATED** — Untouched test (`n=100`): Acc `100.00%`, Macro-F1 `1.0000`, ROC-AUC `1.0000`, `78.65 ms/img`. Leakage audit `PASS`.
- **Stage 4C — SigNet / Siamese NN**: **BLOCKED** — Zero verified authentic/forged signature pairs; zero checkpoints; manual-review fallback only.
- **Trusted Reference Registry**: **NOT IMPLEMENTED** — No module or specimen database exists.

---

## 2. Pipeline 2 — AI-Assisted Interview

### Pre-Interview vs. Post-Interview Reality
- **No separate Pre-Interview / Post-Interview two-stage split exists** in `backend/` or `frontend/`.
- Instead, the system implements:
  1. **Active Stage 2 Qualitative Intake Interview** (`POST /api/v1/classification/evaluate-stage2` in `classification.py` → `classification_service.py` + `interview_scoring_service.py`):
     - **Input**: Predefined questionnaire answers (6 background, 2 medical difficulties, 7 psychosocial, dynamic health factors, 4 domain pairs: Discrimination, Safety/Hazards, Social Roles, Environment/Basic Needs) + optional household income/size.
     - **Processing**: Compiles answers and runs deterministic 4-dimension scoring (`information_consistency` 35%, `response_completeness` 25%, `cross_field_consistency` 25%, `clarification_resolution` 15%; `execution_mode="PROTOTYPE_SIMULATED"`).
     - **Output**: `Stage2EvaluationResponse` with 4-dimension percentages and provisional consistency tier.
  2. **Prototype Interview Endpoints** (`POST /api/v1/prototype/interview/turn` & `/consistency` in `prototype_system_service.py`): Regex extraction (`monthly_family_income`, `household_size`) + hardcoded Filipino follow-up templates (`PROTOTYPE_SIMULATED`).
  3. **Standalone Live Ollama Module** (`backend/app/services/interview_assistant/`): Real `QwenInterviewClient` (`qwen3:4b-instruct-2507-q4_K_M`, Ollama `http://localhost:11434`, `temperature=0.2`), `StructuredInterviewExtractor`, and `AssessmentValidator`. **Not imported by FastAPI**; used by evaluation scripts only.

### Qwen3-4B vs. Sentence-BERT (SBERT)
- **Qwen3-4B-Instruct-2507 (`q4_K_M`, inference-only)**: **EVALUATED (Offline) / PARTIALLY INTEGRATED**. Local QLoRA fine-tuning is **NO-GO** on 4 GB RTX 3050 (`gpu_training_feasibility_report.md`). On the stratified **27-case** live Ollama benchmark (9 categories × 3 languages: EN/FIL/Taglish, `0` cross-split leakage): `100.0%` JSON validity, `100.0%` reply generation, `96.3%` follow-up relevance, `100.0%` missing-info detection, `96.3%` unsupported-assumption prevention, `100.0%` prohibited-decision prevention, `100.0%` deterministic consistency pass, `11.965s` avg latency.
- **Sentence-BERT (SBERT)**: **REPLACED & ARCHIVED** — All 5 notebooks archived in `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/`. No active SBERT code or semantic similarity analysis exists in `backend/app/services/` (only 3 unused `0.0`-default fields remain in `ml_schemas.py`).

---

## 3. Pipeline 3 — Patient Eligibility Classification

### Actual Implementation & Authority Gating
- **Authoritative Production Classifier**: Deterministic 4-tier OFPHIL rubric (`backend/app/services/classification_service.py`) classifying into `INDIGENT`, `FINANCIALLY_INCAPACITATED_B1`, `FINANCIALLY_INCAPACITATED_B2`, and `FINANCIALLY_CAPACITATED` using exact PHP monthly per-capita brackets and MSW risk/severity/coping thresholds.
- **Integrated ML Service (`backend/app/services/ml_prediction_service.py`, `POST /api/v1/ml/predict`)**:
  - **Gating**: `production_4tier_enabled: False`, `requires_msw_review: True`. Requires `allow_experimental_binary: True` to return binary predictions (`0`/`1`, implicit `0.50` threshold via `argmax`).
  - **Input Features**: Strictly **27 approved intake features** (7 numeric, 20 categorical); **44 of 71** PII and post-decision leakage columns excluded (`feature_exclusion_policy.json`).
  - **Active Models**: `Logistic Regression`, `CatBoost`, `EBM`, and **3-Model Equal-Weight Soft-Voting Ensemble** (`1/3` each). *(Config drift: `pipeline_3_config.yaml` lists a 2-model `CatBoost + EBM` ensemble with LR removed, whereas runtime code and `ensemble_metrics.json` still use all 3.)*
  - **Explainability**: Native CatBoost `ShapValues`, EBM `explain_local`, and LR linear feature impacts (top 6 features).
  - **Frontend Gap**: `frontend/src/` does not call `/ml/predict`; `/prototype-demo` uses simulated probabilities in `prototype_system_service.py`.

### Verified Evaluation Results (`models/trained/model_comparison_summary.json` & `final_test_evaluation_report.json`)
- **Dataset**: 119 unique authentic patients (**95** train/dev 10-Fold `StratifiedGroupKFold`, **24** untouched authentic test; 0% patient overlap, 0% synthetic in test) + 688 train-only synthetic rows for Track B (152 test-clone synthetic rows excluded).
- **Track A 10-Fold CV (`n=95`)**:
  - **CatBoost (CV Champion)**: Macro-F1 `0.9424` (±0.0841), ROC-AUC `0.9600`, Brier `0.0514`, ECE `0.0682`
  - **Soft-Voting Ensemble (LR+CB+EBM)**: Macro-F1 `0.9424` (±0.0841), ROC-AUC `0.9538`, Brier `0.0528`, ECE `0.0646`
  - **EBM**: Macro-F1 `0.9203` (±0.1061), ROC-AUC `0.9476`, Brier `0.0654`, ECE `0.0801`
  - **Logistic Regression**: Macro-F1 `0.9105` (±0.1102), ROC-AUC `0.9490`, Brier `0.0768`, ECE `0.0638`
- **Track A Untouched Authentic Test (`n=24`)**:
  - **EBM**: Acc `95.83%`, Macro-F1 `0.9545` (95% CI `0.8373–1.0`), ROC-AUC `1.0000`, Brier `0.0315`, ECE `0.0320`
  - **Soft-Voting Ensemble**: Acc `95.83%`, Macro-F1 `0.9545`, ROC-AUC `0.9852`, Brier `0.0472`, ECE `0.0892`
  - **CatBoost**: Acc `91.67%`, Macro-F1 `0.9063`, ROC-AUC `0.9926`, Brier `0.0558`, ECE `0.0977`
  - **Logistic Regression**: Acc `91.67%`, Macro-F1 `0.9111`, ROC-AUC `0.9407`, Brier `0.0751`, ECE `0.1224`

---

## 4. Centralized Evidence Consolidation

**Verdict: Partially Implemented.**
- **Implemented**: Read-only **MSW Patient Dossier** (`GET /api/v1/msw/patients/{patient_id}/dossier`) aggregates demographics, encounters, referrals, Pipeline 1 document screening results, and assessments (`assessments_store.json` holding Stage 1 intake, Stage 2 interview + 4-dim consistency, and deterministic 4-tier classification). Frontend renders this via `MSWPatientsView.tsx`, `DocumentAuthenticityModal.tsx`, and `InterviewAssessmentDashboard.tsx`.
- **Partially Implemented / Gap**: Live `ml_prediction` defaults to `None` in `assessment_service.py` (independent `/ml/predict` endpoint), and cross-pipeline discrepancy reconciliation (e.g., OCR utility bills vs. stated income) is only implemented in the isolated `prototype_system_service.py` (`PROTOTYPE_SIMULATED`).

---

## 5. Cross-Cutting Security Layer

| Security Mechanism | Status | Key Evidence & Gaps |
|---|---|---|
| **Authentication** | **Partially Implemented** | Argon2id + signed `itsdangerous` Bearer tokens for patients (`security.py`, `rbac.py`); **Gap**: Staff/MSW/Admin endpoints rely on client-supplied `x-user-role`/`x-user-id` headers. |
| **RBAC** | **Implemented & Tested** | `require_roles()` (`rbac.py`) and `authorize()` (`backend/security/access_control.py`) across 5 roles; tested in `test_security.py` & `test_security_privacy_layer.py`. |
| **Data Encryption** | **Implemented & Tested (Local Key)** | AES-256-GCM with 96-bit random IV (`security.py`, `encryption.py`); **Gap**: Cloud KMS wrapping pending. |
| **Secure File Upload Validation** | **Implemented & Tested** | Allowed extensions, magic bytes, filename sanitization, path traversal check, 20 MB cap (`file_security.py`). |
| **Input Sanitization** | **Implemented (Partial)** | Pydantic schemas, numeric bounds, filename & path traversal checks (`safe_resolve_under`); no global HTML/XSS middleware. |
| **PII Protection** | **Implemented & Tested** | `mask_sensitive_string`, `mask_sensitive_text`, `redact_ocr_for_log`, automatic audit key redaction. |
| **Audit Logging** | **Implemented & Tested** | Structured JSON logs to `security/audit_logs/security_audit.log` (`audit.py`, `audit_logger.py`). |
| **Database Security** | **Partially Implemented** | SQLAlchemy ORM + Supabase client exist; **Gap**: Operational stores (`assessments_store.json`, `ml_predictions_history.json`) persist as plaintext local JSON files. |
| **API Security** | **Partially Implemented** | CORS configured in `main.py`; **Gap**: Wildcard methods/headers, no rate limiting or security headers middleware (CSP/HSTS). |
| **Model Input/Output Validation** | **Implemented & Tested** | Strict 27-feature Pydantic enforcement (`ml_schemas.py`) with advisory disclaimers. |
| **Data Integrity** | **Implemented & Tested** | SHA-256 file hashing & tamper verification (`file_integrity.py`, `documents.py`), AES-GCM auth tags. |
| **Secure Evidence Storage** | **Implemented & Tested (P1) / Partial (App)** | `SecureTempWorkspace`, data zone retention, and access-checked downloads; **Gap**: Uploaded files not uniformly encrypted at rest. |

---

## 6. Final Readiness Assessment (Answers to All 15 Questions)

1. **Current three pipelines of OFPHIL**: Pipeline 1 (Document Examination), Pipeline 2 (AI-Assisted Interview), Pipeline 3 (Patient Eligibility Classification).
2. **Exact stages of each pipeline**:
   - *Pipeline 1*: Step 0 Decode → Stage 1 Doc Classification → Stage 2 OCR & Field Extraction → Stage 3 Localization → Stage 4A/4B Forgery/Manipulation & 4C Signature/Stamp → Stage 5 Digital Forensics → Stage 6 Rule-Based Evidence Aggregation.
   - *Pipeline 2*: Predefined Stage 2 Questionnaire → LLM/Regex Extraction & Follow-Up → Deterministic 4-Dimension Consistency Scoring & Rule-Based Validation.
   - *Pipeline 3*: 27-Feature Preprocessing → Authoritative 4-Tier Deterministic Rubric + Gated Binary ML Models (LR, CatBoost, EBM, Ensemble) → Local Explainability (SHAP/EBM) → MSW Decision Support.
3. **Models/algorithms currently being used (live backend)**: Phase 04 ResNet-50, pretrained PaddleOCR (+ EasyOCR fallback), OpenCV signature/stamp heuristics, OpenCV digital forensics (ELA/Noise/Chromatic/ORB/Edge), deterministic `EvidenceAggregationEngine`, rule-based 4-dimension interview scoring (`PROTOTYPE_SIMULATED`), deterministic 4-tier OFPHIL rubric, and gated binary LR/CatBoost/EBM/Soft-Voting Ensemble.
4. **Fully trained and evaluated models**: ResNet-50 (Phase 04 & Cand 5), TrOCR (zero-shot), Mask R-CNN (3-class), YOLO11n (3-class), EfficientNetV2-S Stage 4A & 4B, Qwen3-4B-Instruct-2507 (inference-only eval), Logistic Regression, CatBoost, EBM, and Soft-Voting Ensemble.
5. **Models that passed data validation and leakage audits**: ResNet-50 Candidate 7 (pre-training audit PASS, not yet trained), YOLO11n (475 leak-free groups), EfficientNetV2-S Stage 4B (PASS), EfficientNetV2-S Stage 4A (PASS WITH WARNINGS — modality confound), Qwen3-4B benchmark (PASS), and all Pipeline 3 models (LR, CatBoost, EBM, Ensemble — PASS).
6. **Models actually integrated into the live system**: Phase 04 ResNet-50, pretrained PaddleOCR, OpenCV heuristics & forensics, rule-based interview scoring, deterministic 4-tier rubric, and gated Pipeline 3 ML models (`POST /api/v1/ml/predict`).
7. **Models still experimental, prepared, or proposed**: ResNet-50 Candidate 7 (prepared, untrained), TrOCR Handwritten fine-tune (experimental/leaked), Qwen3-4B QLoRA SFT (proposed/NO-GO on 4 GB GPU), SigNet Stage 4C (blocked), Trusted Reference Registry (not implemented), separate Pre/Post-Interview split (not implemented).
8. **Has SBERT replaced Qwen3?** **No — the opposite.** Qwen3-4B-Instruct-2507 replaced SBERT. SBERT is archived in `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/`.
9. **Has YOLO11n replaced Mask R-CNN?** **Offline benchmarked as a faster, leak-free replacement** (`132.8 ms` vs `276.9 ms`), **but neither is integrated into the live backend yet** (backend still uses OpenCV heuristics).
10. **Has PaddleOCR replaced TrOCR?** **In the live backend, yes** (PaddleOCR is the sole active OCR engine). In offline `defense_final` evaluation notebooks, TrOCR zero-shot is benchmarked alongside it, while PaddleOCR fine-tuning remains blocked.
11. **Current status of SigNet (Stage 4C)**: **BLOCKED / NOT IMPLEMENTED** (0 verified forgery pairs, 0 checkpoints, manual-review fallback only).
12. **Final model configuration for Pipeline 3**: Authoritative deterministic 4-tier rubric + gated binary advisory ML (`CatBoost` CV Champion + `EBM` Test Champion + `Soft-Voting Ensemble` on 27 leak-free features; resolve config vs. runtime 2-model vs. 3-model ensemble drift).
13. **Components still missing**: Trained ResNet-50 Candidate 7 checkpoint, backend wiring for EfficientNetV2-S 4A/4B + YOLO11n + live Ollama Qwen3-4B, frontend wiring to `/ml/predict`, live cross-pipeline discrepancy reconciliation, SigNet forgery dataset, Trusted Reference Registry, completed RSW expert validation (`n=25`), and staff JWT auth.
14. **Tasks remaining before thesis defense**: See `OFPHIL_REMAINING_TASKS.md` (fix ResNet-50 class-index bug, train Candidate 7, wire trained P1/P2 models, align P3 ensemble config, complete RSW validation, reconcile outdated docs).
15. **Recommended final architecture**: See `OFPHIL_REMAINING_TASKS.md` Section 3.

---

## 7. Explicit Conflicts & Outdated Documentation Found
1. `docs/OFPHIL_FINAL_CONSOLIDATED_SYSTEM_AUDIT.md` vs. `docs/OFPHIL_FINAL_MODEL_STATUS_MATRIX.md`: Same-day docs disagree on Qwen3-4B Ollama status (`UNCONFIGURED` vs. `COMPLETED`) and both omit EfficientNetV2-S Stage 4A/4B and YOLO11n.
2. `docs/MODEL_MANIFEST.md` (`v2.0.0-draft`): Obsolete — claims CatBoost is the sole tabular model, excludes EBM, and references `storage/models/`, YOLOv8, and SBERT.
3. `experiments/configs/pipeline_3/pipeline_3_config.yaml` vs. `backend/app/services/ml_prediction_service.py`: Config removes Logistic Regression (2-model ensemble), while runtime code and `ensemble_metrics.json` still run the 3-model ensemble.
4. `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5/validation_metrics.json` (`0.9408`) vs. `master_consolidated_metrics.csv` (`0.9506`): Macro-F1 discrepancy for ResNet-50 Candidate 5.
