# SOP 2 Source Verification Report

## 1. Verified Source Artifacts
Every numerical result, dataset count, and figure in this revision was verified directly against the following immutable repository artifacts:

- **Selected Dataset:** `data/processed/pipeline_2_sbert_v2/interview-qna-dataset-v2-generalized.csv` ($N = 1,500$ complete records; $n = 1,388$ nonblank; $n = 112$ missing-response gate)
- **Frozen SBERT Checkpoint:** `models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v2_generalized/`
- **Frozen Interview RF Checkpoint:** `models/pipeline_2/stage_01_interview_semantic_analysis/rf_v2_generalized/interview_rf_v2_generalized.joblib`
- **Reference Evaluation Metrics JSON:** `reports/pipeline_2/stage_01_interview_semantic_analysis/final_v2_generalized/v2_generalized_evaluation_metrics.json`
- **SBERT Training History CSV:** `reports/pipeline_2/stage_01_interview_semantic_analysis/final_v2_generalized/sbert_v2_training_history.csv`
- **Historical OOD Benchmark:** `reports/pipeline_2/stage_01_interview_semantic_analysis/overfitting_audit/ood_robustness_stress_test.csv` ($n = 24$)
- **Comparative Experiment JSONs (Audit Only):**
  - V1: `reports/pipeline_2/stage_01_interview_semantic_analysis/final_master_1500/evaluation_metrics_master_1500.json`
  - V3: `reports/pipeline_2/stage_01_interview_semantic_analysis/final_v3_optimized/v3_optimized_evaluation_metrics.json`
  - V4: `reports/pipeline_2/stage_01_interview_semantic_analysis/final_v4_contrastive/v4_contrastive_evaluation_metrics.json`

## 2. Read-Only Re-Verification Check
Independent read-only inference on the frozen V2 checkpoints reproduced the reference JSON metrics to four decimal places:
- **SBERT Test ($n = 192$, thr = 0.33):** Accuracy `0.8333` = `0.8333`, Macro F1 `0.8139` = `0.8139`, ROC-AUC `0.9078` = `0.9078`, PR-AUC `0.9395` = `0.9395`.
- **RF Test ($n = 192$, thr = 0.51):** Accuracy `0.8177` = `0.8177`, Macro F1 `0.8135` = `0.8135`, ROC-AUC `0.9041` = `0.9041`, Brier `0.16032` = `0.16032`, ECE `0.15607` = `0.15607`.

## 3. Dataset Distribution Note (V1 vs. V2 Completeness Counts)
In the V2 generalized dataset (`interview-qna-dataset-v2-generalized.csv`), `information_completeness_score` distributes as `0.0`: 750 (50.00%), `1.0`: 601 (40.07%), and `0.5`: 149 (9.93%), reflecting V2's 4:1 complete-to-incomplete ratio among relevant responses (compared to V1's 375/375 split). All tables and figures in this package report the exact V2 dataset counts.
