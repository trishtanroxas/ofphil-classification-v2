# SOP 4 — Final Verified Technical Report (Model Evaluation)

## 1. Stratified Group Cross-Validation Protocol
- **Method:** 10-Fold `StratifiedGroupKFold` grouped strictly by `patient_group` (`104` independent patient groups across `733` development records: `109` authentic + `624` synthetic; `0` cross-fold patient-group overlap).
- **Positive Class:** `Eligible (1)` vs. `Ineligible (0)`.
- **Schema Separation:**
  - **27-Predictor V2 Optimized (with saved OOF `n=733` & Holdout `n=183`):** Full fold-by-fold CV, pooled OOF, calibration, and holdout metrics recomputed directly from `oof_predictions_10fold_v2_optimized.csv` and `heldout_predictions_v2_optimized.csv`.
  - **23-Predictor Revised Fairness Schema (`ablation_24_vs_23_results.json`):** Pooled OOF (`n=733`): CatBoost Acc=`93.45%`, F1=`0.9360`, ROC-AUC=`0.9826`, ECE=`0.0419`; EBM Acc=`91.00%`, F1=`0.9096`, ROC-AUC=`0.9786`, ECE=`0.0688`. **23-predictor holdout evaluation is UNAVAILABLE** (not executed) and is not substituted with 27-predictor holdout results.
