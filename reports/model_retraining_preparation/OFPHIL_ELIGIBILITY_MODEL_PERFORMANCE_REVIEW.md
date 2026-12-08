# Pipeline 2 Part B — Patient Eligibility Classification Review
**Date**: 2026-12-08 | **Decision**: **RETAIN**
- **Dataset**: `data/processed/tabular/ofphil_unified_cleaned.csv` — **916** unified records (**119** unique authentic patients, **133** authentic encounters, **783** synthetic records; **459** Eligible / **457** Ineligible; **733** dev / **183** held-out test; **23** selected predictors).
- **Models**: CatBoost (`catboost_23.cbm`), Explainable Boosting Machine (`ebm_23.joblib`), and Soft-Voting Ensemble (no Logistic Regression in official architecture) with SHAP + EBM explanations.
- **Pooled 10-Fold OOF Metrics (`final_evaluation_metrics.json`)**:
```json
{
  "CatBoost": {
    "n_samples": 733,
    "threshold": 0.5,
    "accuracy": 0.9441,
    "precision": 0.9203,
    "recall": 0.9728,
    "f1_score": 0.9458,
    "macro_precision": 0.9456,
    "macro_recall": 0.9439,
    "macro_f1": 0.944,
    "weighted_f1": 0.944,
    "balanced_accuracy": 0.9439,
    "sensitivity": 0.9728,
    "specificity": 0.9151,
    "fpr": 0.0849,
    "fnr": 0.0272,
    "roc_auc": 0.983,
    "pr_auc": 0.9801,
    "brier_score": 0.0423,
    "ece": 0.0404,
    "confusion_matrix": {
      "TN": 334,
      "FP": 31,
      "FN": 10,
      "TP": 358
    },
    "ci_95": {
      "accuracy": [
        0.9263,
        0.9591
      ],
      "f1_score": [
        0.9283,
        0.9615
      ],
      "roc_auc": [
        0.9745,
        0.9904
      ],
      "brier_score": [
        0.0306,
        0.0553
      ]
    }
  },
  "EBM": {
    "n_samples": 733,
    "threshold": 0.5,
    "accuracy": 0.9563,
    "precision": 0.933,
    "recall": 0.9837,
    "f1_score": 0.9577,
    "macro_precision": 0.9578,
    "macro_recall": 0.9562,
    "macro_f1": 0.9563,
    "weighted_f1": 0.9563,
    "balanced_accuracy": 0.9562,
    "sensitivity": 0.9837,
    "specificity": 0.9288,
    "fpr": 0.0712,
    "fnr": 0.0163,
    "roc_auc": 0.9766,
    "pr_auc": 0.9722,
    "brier_score": 0.0402,
    "ece": 0.0436,
    "confusion_matrix": {
      "TN": 339,
      "FP": 26,
      "FN": 6,
      "TP": 362
    },
    "ci_95": {
      "accuracy": [
        0.9413,
        0.97
      ],
      "f1_score": [
        0.9416,
        0.9711
      ],
      "roc_auc": [
        0.9659,
        0.9859
      ],
      "brier_score": [
        0.0274,
        0.0543
      ]
    }
  },
  "Ensemble": {
    "n_samples": 733,
    "threshold": 0.5,
    "accuracy": 0.9591,
    "precision": 0.9246,
    "recall": 1.0,
    "f1_score": 0.9608,
    "macro_precision": 0.9623,
    "macro_recall": 0.9589,
    "macro_f1": 0.959,
    "weighted_f1": 0.959,
    "balanced_accuracy": 0.9589,
    "sensitivity": 1.0,
    "specificity": 0.9178,
    "fpr": 0.0822,
    "fnr": 0.0,
    "roc_auc": 0.9832,
    "pr_auc": 0.9799,
    "brier_score": 0.0358,
    "ece": 0.0392,
    "confusion_matrix": {
      "TN": 335,
      "FP": 30,
      "FN": 0,
      "TP": 368
    },
    "ci_95": {
      "accuracy": [
        0.9427,
        0.9727
      ],
      "f1_score": [
        0.9452,
        0.9739
      ],
      "roc_auc": [
        0.9752,
        0.9905
      ],
      "brier_score": [
        0.025,
        0.0475
      ]
    }
  }
}
```
