# Source Artifact References (Chapter 4 — SOP 4)

All tables, metrics, and figures in `CHAPTER4_SOP4_RESULTS/` are traceable to the following verified repository artifacts:

1. **Authentic Institutional Dataset**
   - `data/raw/tabular/samples/charity-patient.csv` (`244` records, `243` unique patients; SHA-256: `df1946726943c06d9bf7a8753f6b2d90a80b5f004bbc548f5edd25b2d0e95f3f`).

2. **Frozen 12-Predictor Candidate Configuration & Partition Audit**
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/PARTITION_MEMBERSHIP_VERIFICATION.csv`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/DEPLOYMENT_READINESS_REPORT.md`

3. **Canonical Controlled 10-Fold Cross-Validation Pipeline & Outputs**
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/run_controlled_experiments.py`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/EXPERIMENT_COMPARISON.csv`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/BASELINE_COMPARISON.csv`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/FEATURE_ABLATION_RESULTS.csv`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/FINANCIAL_SUBGROUP_RESULTS.csv`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/MASTER_EXPERIMENT_REPORT.md`
   - `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/LEAKAGE_AND_BIAS_AUDIT.md`

4. **Prior SOP 3 Package Handoff Artifacts**
   - `CHAPTER4_SOP3_RESULTS/SOP4_EVALUATION_ARTIFACTS/sop4_10fold_cv_results_12feat.csv`
   - `CHAPTER4_SOP3_RESULTS/SOP4_EVALUATION_ARTIFACTS/sop4_oof_predictions_anonymized.csv` *(audited in `METRIC_CONSISTENCY_VERIFICATION.md` for fold-split discrepancy)*

5. **Generated Canonical SOP 4 Verification Artifacts**
   - `CHAPTER4_SOP4_RESULTS/sop4_oof_predictions_canonical_anonymized.csv` (100% exact match with `sop4_10fold_cv_results_12feat.csv` and `EXPERIMENT_COMPARISON.csv`, max Brier difference `0.00000000`).
   - `CHAPTER4_SOP4_RESULTS/COMPLETE_SOP4_TABLES.xlsx`
   - `CHAPTER4_SOP4_RESULTS/COMPLETE_FIGURE_INVENTORY.csv`
