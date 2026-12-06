# OFPHIL — Chapter 4 SOP 1: Actual Training Feature Verification

**Verification Mode:** Read-only inspection of trained model artifacts, ablation JSONs, global importance CSVs, and authentic patient records ($N = 119$).

## 1. Confirmation of the 23-Predictor Schema
**CONFIRMED.** The revised 23-predictor CatBoost, EBM, and Soft-Voting Ensemble experiments (`ablation_24_vs_23_results.json`) consume **the exact 23 predictors** specified across Sections A–D and F of SOP 1:
- **Section A — Demographic Profile (2 predictors):** `household_size`, `number_of_dependents` *(4 protected/demographic variables—`age`, `sex`, `marital_status`, `educational_attainment`—were explicitly excluded from classification and retained for descriptive statistics only).*
- **Section B — Socioeconomic & Employment (7 predictors):** `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `employment_status`, `residence_status`, `housing_condition`, `sectoral_membership`.
- **Section C — Medical & Treatment (5 predictors):** `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`, `patient_clinical_type`.
- **Section D — Financial & Assistance (2 predictors):** `cost_of_treatment`, `assistance_type`.
- **Section E — Social Worker Interview & Assessment (0 direct eligibility predictors):** Evaluated separately via Pipeline 2 SBERT + Random Forest on `data/processed/pipeline_2_sbert/` (`135` synthetic Q&A records across `99` train / `18` val / `18` test; `45` Taglish, `45` English, `45` Filipino; Task A Relevance `135` rows, Task B Categorization `135` rows, Task D Extraction `360` rows; Task C Pre/Post Consistency = `0` authentic pairs available).
- **Section F — Eligibility Documentation & Certification (7 predictors):** `certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, `medical_record_diagnosis_treatment_plan`.

## 2. Historical 27-Predictor vs. Intermediate 24-Predictor vs. Final 23-Predictor Reconciliation
| Schema Version | Feature Count | Excluded Demographics | Source File |
|---|---:|---|---|
| **Historical V1/V2 Baseline** | **27** | None | `shap_global_importance.csv`, `ebm_global_importance.csv`, `v2_optimization_results.json` |
| **Fairness Ablation (27 → 24)** | **24** | `age`, `sex`, `marital_status` | `ablation_27_vs_24_results.json` |
| **Revised Final Ablation (24 → 23)** | **23** | `age`, `sex`, `marital_status`, `educational_attainment` | `ablation_24_vs_23_results.json` |

*Note: Full per-variable train/val/test mapping is recorded in `SOP1_TRAIN_VAL_TEST_FEATURE_MAPPING.csv`.*
