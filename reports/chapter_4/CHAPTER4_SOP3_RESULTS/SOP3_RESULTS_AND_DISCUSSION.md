# Chapter 4 — Statement of the Problem 3 (SOP 3): Results and Discussion

Aligned strictly with **Objective 2** (*implement classification models to classify patients as Eligible or Ineligible based on structured patient assessment information*), this section documents the dataset partitioning (`244` authentic corroborated records, `243` unique patients: `195` development / `49` locked held-out test), reduction from `31` panel-reviewed variables to `12` leak-free pre-decision structured predictors, controlled imbalance/feature experiments, and the implementation and explainability of **CatBoost**, **Explainable Boosting Machine (EBM)**, and the **Equal Soft-Voting Ensemble**.

- **CatBoost** models non-linear interactions across the 5 numerical and 7 categorical predictors; global SHAP values quantify each predictor's contribution to predicted eligibility probabilities without implying causality or official institutional rules.
- **EBM** provides an inherently interpretable generalized additive model (`interactions = 0`) where each predictor contributes an explicit additive score to the log-odds of eligibility.
- **Equal Soft-Voting Ensemble** combines CatBoost and EBM probabilities with equal `0.50 / 0.50` weights and a `0.50` classification threshold.
- **Human Decision Support:** Model probabilities classify structured patient assessment data only (visual and textual pipeline outputs are consolidated separately at the system level in the Unified Patient Dossier) and serve strictly as advisory decision support for authorized Medical Social Workers.

*Detailed 10-fold cross-validation performance metrics (Accuracy, Precision, Recall, F1-Score, Confusion Matrix, ROC-AUC, and Probability Calibration) are separated into `SOP4_EVALUATION_ARTIFACTS/` for Objective 3 / SOP 4.*
