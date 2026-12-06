# Pipeline 3 — Graph Index and Captions

| # | File Stem | Title | Caption |
| :---: | :--- | :--- | :--- |
| 01 | `01_class_distribution_auth_vs_syn.png` / `.pdf` | Authentic vs. Synthetic Class Distribution | Comparison of ELIGIBLE and INELIGIBLE counts across authentic patients (n=119) and deduplicated training-eligible synthetic records (n=658). |
| 02 | `02_training_dataset_composition.png` / `.pdf` | Dataset Composition Across Experiment Roles | Synthetic records are strictly confined to training folds; validation and held-out test sets remain 100% authentic. |
| 03 | `03_numerical_feature_distributions.png` / `.pdf` | Numerical Feature Distributions | Kernel density estimates comparing key numerical predictors between authentic and deduplicated synthetic training records. |
| 04 | `04_categorical_feature_distributions.png` / `.pdf` | Selected Categorical Feature Distributions | Normalized category proportions comparing authentic patients and deduplicated synthetic training records. |
| 05 | `05_cv_macro_f1_comparison.png` / `.pdf` | Cross-Validation Macro-F1 Comparison | Mean and standard deviation of Macro-F1 across 10 authentic-only validation folds. |
| 06 | `06_cv_accuracy_comparison.png` / `.pdf` | Cross-Validation Accuracy Comparison | Mean and standard deviation of accuracy across 10 authentic-only validation folds. |
| 07 | `07_roc_auc_comparison.png` / `.pdf` | ROC-AUC Comparison (OOF vs. Held-Out Test) | Side-by-side ROC-AUC showing Out-of-Fold authentic validation (n=95) separately from Authentic-Only Held-Out Test (n=24). |
| 08 | `08_per_model_metric_comparison.png` / `.pdf` | Per-Model OOF Multi-Metric Comparison | Out-of-fold Accuracy, Macro-F1, ROC-AUC, and PR-AUC across all three active models. |
| 09 | `09_fold_level_macro_f1_distribution.png` / `.pdf` | Fold-Level Macro-F1 Distribution | Distribution of fold-level Macro-F1 scores across the 10 authentic-only validation folds. |
| 10 | `10_fold_level_performance_variability.png` / `.pdf` | Fold-by-Fold Performance Variability | Per-fold Macro-F1 trajectories across all 10 StratifiedGroupKFold splits. |
| 11 | `11_catboost_confusion_matrices_oof_and_test.png` / `.pdf` | CatBoost Confusion Matrices (OOF & Held-Out Test) | Separate confusion matrices for CatBoost on Out-of-Fold authentic validation (n=95) and Authentic-Only Held-Out Test (n=24). |
| 12 | `12_ebm_confusion_matrices_oof_and_test.png` / `.pdf` | EBM Confusion Matrices (OOF & Held-Out Test) | Separate confusion matrices for EBM on Out-of-Fold authentic validation (n=95) and Authentic-Only Held-Out Test (n=24). |
| 13 | `13_ensemble_confusion_matrices_oof_and_test.png` / `.pdf` | Equal Soft Voting Ensemble Confusion Matrices (OOF & Held-Out Test) | Separate confusion matrices for Equal Soft Voting Ensemble on Out-of-Fold authentic validation (n=95) and Authentic-Only Held-Out Test (n=24). |
| 14 | `14_held_out_roc_curves.png` / `.pdf` | Held-Out Test ROC Curves | Receiver Operating Characteristic curves on the untouched Authentic-Only Held-Out Test Dataset (n=24). |
| 15 | `15_held_out_pr_curves.png` / `.pdf` | Held-Out Test Precision-Recall Curves | Precision-Recall curves on the untouched Authentic-Only Held-Out Test Dataset (n=24). |
| 16 | `16_calibration_reliability_diagrams.png` / `.pdf` | Calibration Reliability Diagram (OOF) | Reliability curves comparing predicted probabilities against observed ELIGIBLE frequencies on OOF authentic validation (n=95). |
| 17 | `17_brier_score_comparison.png` / `.pdf` | Brier Score Comparison | Probability calibration quality (Brier Score) reported separately for OOF validation and held-out testing. |
| 18 | `18_ece_comparison.png` / `.pdf` | Expected Calibration Error Comparison | 10-bin Expected Calibration Error (ECE) reported separately for OOF validation and held-out testing. |
| 19 | `19_catboost_feature_importance.png` / `.pdf` | CatBoost Top-12 Feature Importances | Top transformed predictors ranked by CatBoost built-in feature importance. |
| 20 | `20_ebm_global_feature_importance.png` / `.pdf` | EBM Top-12 Global Feature Importances | Top terms ranked by Explainable Boosting Machine (EBM) global mean absolute score. |
| 21 | `21_shap_summary_plot.png` / `.pdf` | CatBoost SHAP Summary Plot | SHAP beeswarm summary computed on the transformed Authentic-Only Held-Out Test Dataset (n=24). |
| 22 | `22_shap_dependence_plots.png` / `.pdf` | CatBoost SHAP Feature Dependence Plots | SHAP dependence plots for the top two CatBoost predictors on the Authentic-Only Held-Out Test Dataset (n=24). |
