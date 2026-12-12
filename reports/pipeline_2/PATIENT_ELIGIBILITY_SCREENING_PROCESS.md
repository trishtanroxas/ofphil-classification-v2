# OFPHIL Patient Screening & Eligibility Workflow Audit

**Date:** 2026-12-12  
**Scope:** End-to-end inspection of the current patient screening process across frontend and backend services.

---

## 1. Current End-to-End Screening Stages

| Stage | Current Implementation | Status | Gaps / Safeguards |
|---|---|---|---|
| **1. Patient Intake** | Online/portal intake & MSW caseworker registration (`inquiries.db`, `patients_registry.json`) | **Implemented** | Collects socioeconomic, clinical, and contact details |
| **2. Consent** | Data privacy consent step during patient registration/intake | **Implemented** | Retain signed/timestamped consent log per DPA 2012 |
| **3. Initial Screening** | MSW review of inquiry & demographic/clinical profile | **Implemented** | Formal written MSW pre-screening checklist still needs institutional sign-off |
| **4. Documentary Verification (Pipeline 1)** | Upload Document + Live Document Scanner → Stages 1–5 (ResNet-50, PaddleOCR, YOLO11s, EfficientNetV2-S, Forensics, Rules) | **Implemented** | Missing/unverified documents flag **Pending / Resubmission Required**, NOT automatic financial ineligibility |
| **5. Interview Assessment (Pipeline 2 Part A)** | Structured MSW interview questionnaire + SBERT/RF semantic scoring (`sbert_rf_classifier_service.py`) | **Implemented** | Supplementary decision-support signal only |
| **6. Eligibility Feature Extraction** | Extracts pre-decision socioeconomic & clinical features (`16`-feat core or `23`-feat with doc status) | **Implemented** | All post-decision fields excluded |
| **7. Missing-Evidence Handling** | Preserves `NaN` (median imputed inside training fold only; never replaces missing income with `0`); missing docs handled as workflow hold | **Implemented** | Do not auto-reject patients with incomplete documents |
| **8. ML Classification (Pipeline 2 Part B)** | CatBoost + Explainable Boosting Machine (EBM) equal soft-voting ensemble (`pipeline2_orchestrator_service.py`) | **Implemented** | Decision-support probability only; never autonomous final denial |
| **9. Prediction Explanation** | EBM additive feature contributions + CatBoost feature importances | **Implemented** | Surfaced to MSW caseworker for human review |
| **10. Final Institutional Assessment** | MSW caseworker final decision (`ACCEPTED` / `REJECTED` / `RESUBMISSION_REQUIRED`) with audit trail | **Implemented** | Preserves human-in-the-loop institutional authority |
