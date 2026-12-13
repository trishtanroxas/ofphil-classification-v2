# Technical Source Artifact References (SOP 3 & SOP 4)

- **Authentic Dataset:** `data/raw/tabular/samples/charity-patient.csv` (`244` records, `243` unique patients).
- **Frozen 12-Predictor Candidate:** `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/` (`FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`, `CATBOOST_SHAP_IMPORTANCE.csv`, `EBM_FEATURE_CONTRIBUTIONS.csv`, `checkpoints/catboost_dev195_12feat_candidate.cbm`, `checkpoints/ebm_dev195_12feat_candidate.joblib`).
- **Controlled 10-Fold CV Experiments:** `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/` (`EXPERIMENT_COMPARISON.csv`, `CROSS_VALIDATION_FOLD_RESULTS.csv`, `BASELINE_COMPARISON.csv`, `FEATURE_ABLATION_RESULTS.csv`, `FINANCIAL_SUBGROUP_RESULTS.csv`).
