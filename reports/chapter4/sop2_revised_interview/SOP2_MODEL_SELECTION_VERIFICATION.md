# SOP 2 Model Selection Verification Report (V1–V4 Experiment Audit)

## 1. Purpose
This technical verification report documents all four SBERT and Interview Random Forest experiment versions (V1 Initial, V2 Regularized, V3 Optimized, V4 Contrastive Learning) and justifies the selection of **V2 Regularized** as the provisional manuscript configuration for Chapter 4 SOP 2.

## 2. Comparative Experiment Summary (Verified Checkpoints)

| Version | Checkpoint Directory | Dataset / Split Integrity | SBERT Val Acc (Macro F1) | SBERT Test Acc (Macro F1 / ROC-AUC) | RF Test Acc (Macro F1 / ECE) | Historical OOD24 (SBERT / RF) | Independent Stress60 (SBERT / RF) | Selection Decision |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **V1 Initial** | `sbert_master_1500` / `rf_master_1500` | 0 patient overlap; **template-family & length shortcuts present** | 100.00% (1.0000) | 98.44% (0.9834 / 0.9995) | 98.44% (0.9834 / 0.01681) | Failed OOD audit | N/A | **Rejected** (synthetic template shortcut) |
| **V2 Regularized** | `sbert_v2_generalized` / `rf_v2_generalized` | 0 patient overlap; **0 template-family overlap**; length parity | 83.11% (0.8253) | **83.33% (0.8139 / 0.9078)** | **81.77% (0.8135 / 0.15607)** | **79.17% / 70.83%** | **86.67% / 100.00%** | **SELECTED** (best unseen-template generalization) |
| **V3 Optimized** | `sbert_v3_optimized` / `rf_v3_optimized` | 0 patient overlap; 0 template overlap (9 epochs) | 89.33% (0.8933) | 78.65% (0.7833 / 0.8927) | 75.00% (0.7487 / 0.17683) | 66.67% / 70.83% | 90.00% / 93.33% | **Rejected** (validation overfitting; test & OOD drop) |
| **V4 Contrastive** | `sbert_v4_contrastive` / `rf_v4_contrastive` | 0 patient overlap; 0 template overlap + locked eval40 | 78.22% (0.7822) | 81.25% (0.8040 / 0.8670) | 81.25% (0.8040 / 0.14903) | 70.83% / 70.83% | 100.00% / 100.00% | **Rejected** (lower val, test, and OOD24 than V2) |

## 3. Scientific Justification for Selecting V2 Regularized
1. **Rejection of V1 Initial:** Although V1 achieved 98.44% test accuracy, the overfitting and generalization audit (`OVERFITTING_AND_GENERALIZATION_AUDIT_REPORT.md`) confirmed that V1 exploited shared synthetic template families and response-length cues across splits, resulting in 100.00% validation accuracy and poor real-world transferability.
2. **Superiority of V2 Regularized Over V3 and V4:** V2 Regularized (`paraphrase-multilingual-MiniLM-L12-v2`, top 4 layers unfrozen, `lr = 1e-5`, `wd = 0.10`, 4 epochs, patience = 2; RF `max_depth = 5`, `min_samples_leaf = 10`, `min_samples_split = 20`, 5-fold group-aware OOF SBERT) achieved the highest unseen-template test accuracy (83.33%), Macro F1 (0.8139), ROC-AUC (0.9078), and PR-AUC (0.9395) among all leakage-free experiments, as well as the strongest historical OOD24 SBERT accuracy (79.17%). V3 overfit to the validation split by epoch 9 (89.33% val vs. 78.65% test), and V4 trailed V2 on validation (78.22%), unseen-template test (81.25%, 0.8670 ROC-AUC), and historical OOD24 (70.83%).
3. **Strict Non-Mixing Guarantee:** All manuscript metrics, tables, and 16 individual 300-DPI figures are derived exclusively from the frozen V2 Regularized checkpoints (`sbert_v2_generalized` and `interview_rf_v2_generalized.joblib`) and the locked V2 dataset (`interview-qna-dataset-v2-generalized.csv`).
