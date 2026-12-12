# Panel Recommendation Traceability Matrix

| Panel Recommendation | Status | Repository Evidence |
|---|---|---|
| Basis of charity patient eligibility | **Addressed (Pending formal written sign-off)** | `ELIGIBILITY_CLASSIFICATION_BASIS.md`, `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv` |
| Inclusion of official eligibility criteria | **Addressed** | `INSTITUTIONAL_ELIGIBILITY_CRITERIA.md`, `OFFICIAL_ASSESSMENT_RUBRIC.md` |
| Patient screening process | **Addressed** | `EXISTING_PATIENT_SCREENING_PROCESS.md`, `PROPOSED_AI_PATIENT_SCREENING_PROCESS.md` |
| Feature matrix (16 predictors) | **Addressed** | `FINAL_16_FEATURE_MATRIX.csv`, `HISTORICAL_FEATURE_SELECTION_MATRIX.csv` |
| Document verification | **Addressed** | `SUPPORTING_DOCUMENT_REQUIREMENTS_MATRIX.csv`, Pipeline 1 Stages 1–4 |
| Data validation & leakage controls | **Addressed** | `OFPHIL_SOP1_DATA_LEAKAGE_AUDIT.md`, `partb_dev_only_diagnostics.json` |
| Patient consent & data privacy | **Partially Addressed (Pending formal institutional copy)** | `STORAGE_POLICY.md`, sanitized `deploy/ubuntu24-clean` |
| Final eligibility classification (locked test) | **Pending One-Time Execution** | `scripts/evaluation/evaluate_pipeline2_partb_final_locked_test.py` |
