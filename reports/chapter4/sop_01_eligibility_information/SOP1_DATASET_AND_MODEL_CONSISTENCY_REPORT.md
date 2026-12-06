# OFPHIL — Chapter 4 SOP 1: Dataset and Model Consistency Report

## 1. Cross-Pipeline Dataset & Feature Consistency Summary
1. **Authentic Structured Patient Cohort (Pipeline 2 Descriptive & Held-Out Evaluation):**
   - Source: `data/processed/tabular/ofphil_authentic_patients.csv` ($N = 119$ authentic patients, `73` raw columns).
   - Development cohort used in 10-fold GroupKFold CV (`ablation_27_vs_24_results.json`): `n = 733` (`104` independent patient groups: `109` authentic + `624` synthetic); `10` authentic patients reserved in locked held-out test set.
2. **Pipeline 1 (5 Image Classes) vs. Pipeline 2 (7 Document Availability Indicators):**
   - Pipeline 1 (`manifest_final_v2_balanced_locked.csv`, $N = 1,254$ images) processes **5** digitized document classes: `government_id` (`504`), `medical_certificate` (`199`), `certificate_of_indigency` (`197`), `electricity_bill` (`180`), and `water_bill` (`174`).
   - Pipeline 2 (`ofphil_authentic_patients.csv`, $N = 119$ patients) uses **7** structured intake availability indicators: `electricity_bill` + `water_bill` are consolidated under `utility_bill_document`; `medical_certificate` maps conceptually to `medical_record_diagnosis_treatment_plan`; while `proof_of_income_employment`, `referral_letter`, and `philhealth_document` exist **only** as structured intake indicators.
3. **Pipeline 2 Interview Validation (SBERT + Random Forest):**
   - Operates on a completely separate synthetic multilingual Q&A dataset (`data/processed/pipeline_2_sbert/sbert_dataset_manifest.json`, $N = 135$ records: `99` train / `18` val / `18` test) and does **not** feed direct tabular predictors into the 23-predictor eligibility classifier.

## 2. Final Manuscript Alignment Recommendations
- Explicitly state in Chapter 4 SOP 1 that the **23-predictor schema** (`ablation_24_vs_23_results.json`) is the final fairness-audited feature set, while `age`, `sex`, `marital_status`, and `educational_attainment` are reported **for descriptive demographic profiling only** (excluded from classification after the 27 → 24 → 23 ablation).
- Keep the three denominators strictly separate throughout Chapter 4: **$N = 119$** authentic patients (SOP 1 descriptive tables), **$N = 1,254$** document images (Pipeline 1 Stage 1), and **$N = 135$** synthetic Q&A records (Pipeline 2 SBERT/RF).
