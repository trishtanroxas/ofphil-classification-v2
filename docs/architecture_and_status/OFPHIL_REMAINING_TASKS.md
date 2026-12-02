# OFPHIL — Remaining Tasks Before Thesis Defense & Recommended Final Architecture

## 1. Critical Engineering & Integration Gaps (Pre-Defense Priority)

### P0 — Blocking Bugs & Live-Backend Alignment
1. **Fix ResNet-50 Class Index Mismatch Bug**:
   - `backend/app/services/document_screening/classification/resnet_classifier.py` hardcodes `DOCUMENT_CATEGORIES` in a different order than `models/phase_04/resnet50/training_metrics.json`. Load the exact class mapping from the checkpoint/metadata and replace the obsolete 2-class `models/phase_04/resnet50/label_mapping.json`.
2. **Integrate Trained Pipeline 1 Models into `document_authenticity_service.py`**:
   - Replace unconfigured `EdgeDocForgeryService` (`MODEL_NOT_CONFIGURED`) with **EfficientNetV2-S Stage 4A (ID Forgery)** (`stage4a_efficientnetv2s_id_minority_exp/best_model.pth`) and **EfficientNetV2-S Stage 4B (Document Manipulation)** (`stage4b_efficientnetv2s_documents/best_model.pth`).
   - Wire **YOLO11n** (`experiments/stage3_yolo11n/runs/yolo11n_stage3_30ep/weights/best.pt`) for Stage 3 signature/stamp/logo localization (replacing or augmenting OpenCV heuristics).
3. **Wire Live Ollama Qwen3-4B into Pipeline 2 FastAPI Endpoints**:
   - Connect the existing standalone `backend/app/services/interview_assistant/pipeline.py` (`QwenInterviewClient`) into FastAPI endpoints (with graceful fallback to rule-based scoring when Ollama is offline) instead of returning `PROTOTYPE_SIMULATED` regex responses.
4. **Reconcile Pipeline 3 Config vs. Runtime Ensemble Drift**:
   - Align `experiments/configs/pipeline_3/pipeline_3_config.yaml` (which declares a 2-model `CatBoost + EBM` ensemble with Logistic Regression removed) with `backend/app/services/ml_prediction_service.py` and `models/phase_05/ensemble_metrics.json` (which currently run a 3-model `LR + CatBoost + EBM` equal-weight ensemble).
5. **Wire Frontend MSW Dashboard to Live `/api/v1/ml/predict`**:
   - Connect `frontend/src/` assessment/dossier views to display live advisory ML predictions and SHAP/EBM explanations alongside the deterministic 4-tier rubric, rather than simulated values in `/prototype-demo`.

### P1 — Model Training, Validation & Evaluation Gaps
6. **Train & Evaluate Leak-Free ResNet-50 Candidate 7**:
   - Pre-training leakage audit (`candidate7_pretraining_leakage_audit.md`) has already passed (824 images / 577 groups, 0 leaks). Run training to produce `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate7/best_model.pth` and held-out test metrics, then integrate it into Stage 1.
7. **Complete RSW Expert Validation for Pipeline 3**:
   - Have a Registered Social Worker (RSW) complete and sign `reports/msw_expert_validation/msw_expert_validation_form.md` on the 25-case blind sample (`msw_synthetic_validation_sample_25_blind.xlsx`) and compute percent agreement and Cohen's $\kappa$ (target $\kappa \ge 0.70$).
8. **Address Stage 4A Modality Confound (or Document Transparently in Limitations)**:
   - Authentic IDs are 87.8% photocopies while synthetic IDs are 100% digital. Either evaluate on modality-matched physical/scanned samples or explicitly document this confound as a thesis limitation.
9. **Fix TrOCR `split_by_document()` Leakage Before Any Fine-Tuning**:
   - Group `_p_`/`_s_` counterpart pairs before retraining TrOCR; otherwise keep **Zero-Shot TrOCR Printed (83.02%)** as an offline benchmark and **Pretrained PaddleOCR** as the active runtime OCR engine.
10. **Compute & Record PR-AUC for Pipeline 3**:
    - Saved Phase 05 JSON reports omit numeric PR-AUC; add PR-AUC alongside ROC-AUC, Brier, and ECE for completeness.

### P2 — Security, Consolidation & Documentation Hardening
11. **Upgrade Staff/MSW Authentication**:
    - Replace client-supplied `x-user-role` / `x-user-id` headers in `backend/app/core/rbac.py` with verified JWT/Bearer tokens matching patient authentication.
12. **Migrate Plaintext JSON Stores & Enable Encryption at Rest**:
    - Migrate `assessments_store.json` and `ml_predictions_history.json` to PostgreSQL/Supabase with RLS, and apply `encrypt_file()` to stored document uploads.
13. **Add Live Cross-Pipeline Discrepancy Reconciliation**:
    - Port the cross-pipeline discrepancy checks (OCR extracted fields vs. Stage 1/2 interview answers) from `prototype_system_service.py` into `assessment_service.py` and auto-populate `ml_prediction` on assessment submission.
14. **Reconcile Conflicting Documentation**:
    - Archive or update outdated docs (`docs/MODEL_MANIFEST.md`, `docs/OFPHIL_FINAL_CONSOLIDATED_SYSTEM_AUDIT.md`, `docs/OFPHIL_FINAL_MODEL_STATUS_MATRIX.md`) so they match the verified `defense_final` artifacts on disk.

---

## 2. Explicitly Deferred / Out-of-Scope for Current Defense (Honest Limitations)
- **Stage 4C — SigNet / Siamese Neural Network**: Remains **BLOCKED** due to absence of verified authentic/forged signature pairs; retain manual-review fallback.
- **Trusted Reference Registry**: Not implemented; retain `NOT_EVALUATED` status for institutional specimen matching.
- **PaddleOCR Detection Fine-Tuning**: Remains **BLOCKED** due to missing polygon annotations; use pretrained runtime.
- **Qwen3-4B QLoRA Fine-Tuning**: Local 4 GB RTX 3050 is **NO-GO**; retain zero-shot/prompted `qwen3:4b-instruct-2507-q4_K_M` inference-only mode.
- **4-Tier ML Eligibility Model**: Authentic dataset ($n=119$) is currently binary-labeled; retain deterministic 4-tier OFPHIL rubric as authoritative and ML models as gated binary advisory decision-support.

---

## 3. Recommended Final Architecture (Based on Actual Available Evidence)

For the thesis defense, present a **truthful, evidence-backed 3-Pipeline Hybrid Advisory Architecture**:
- **Pipeline 1 (Document Examination)**:
  - **Stage 1**: ResNet-50 (Phase 04 active; Candidate 7 leak-free once trained)
  - **Stage 2**: Pretrained PaddleOCR (active runtime) + TrOCR Zero-Shot (printed benchmark, 83.02% CharAcc)
  - **Stage 3**: YOLO11n 3-Class (leak-free, 2.1× faster than Mask R-CNN; 132.8 ms/img)
  - **Stage 4A & 4B**: EfficientNetV2-S ID Forgery (98.48% Acc, 1.00 AUC; with modality confound disclosed) & Document Manipulation (100.00% Acc, 1.00 AUC)
  - **Stage 4C**: Manual-review fallback (SigNet blocked on missing forgery pairs)
  - **Stage 5 & 6**: OpenCV Digital Forensics + Deterministic `EvidenceAggregationEngine`
- **Pipeline 2 (AI-Assisted Interview)**:
  - **Qwen3-4B-Instruct-2507 (`q4_K_M`, inference-only via Ollama)** for multilingual (EN/FIL/Taglish) structured extraction and follow-up generation (100% JSON validity, 96.3% relevance on $n=27$ stratified benchmark) + **Deterministic 4-Dimension Consistency Scoring & `AssessmentValidator`** (SBERT formally retired/replaced).
- **Pipeline 3 (Patient Eligibility Classification)**:
  - **Authoritative**: Deterministic OFPHIL 4-Tier Financial & Risk Rubric (`INDIGENT`, `B1`, `B2`, `CAPACITATED`).
  - **Advisory ML**: **CatBoost** (CV Champion: 0.9424 Macro-F1, 0.9600 ROC-AUC) + **EBM** (Test Champion: 95.83% Acc, 0.9545 Macro-F1, 1.0000 ROC-AUC) + **Soft-Voting Ensemble** (95.83% Acc, 0.9545 Macro-F1) with native SHAP / glass-box local explanations on 27 leak-free intake features.
- **Consolidation & Security**:
  - Human-in-the-loop **MSW Patient Dossier** protected by RBAC, AES-256-GCM, SHA-256 integrity hashing, PII masking, and structured JSON audit logging.
