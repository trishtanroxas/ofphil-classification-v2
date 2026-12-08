# Verification of Previously Reported 95% ResNet-50 Accuracy
**Status**: **VERIFIED** (Independent Locked Test Set, `n = 205`, `final_v3/best_model.pt`, `best_epoch = 18`)
- **Accuracy**: `95.12%` (`0.9512`)
- **Balanced Accuracy**: `93.70%` (`0.9370`)
- **Macro Precision / Recall / F1**: `94.62%` / `93.70%` / `94.02%`
- **Weighted F1**: `95.19%` (`0.9519`)
- **Macro ROC-AUC (OvR)**: `0.9973`
- **Per-Class Metrics (`evaluation_metrics.json`)**:
```json
{
  "government_id": {
    "precision": 0.9867,
    "recall": 0.9867,
    "f1-score": 0.9867,
    "support": 75.0
  },
  "certificate_of_indigency": {
    "precision": 0.9677,
    "recall": 0.9091,
    "f1-score": 0.9375,
    "support": 33.0
  },
  "electricity_bill": {
    "precision": 1.0,
    "recall": 0.9,
    "f1-score": 0.9474,
    "support": 20.0
  },
  "water_bill": {
    "precision": 0.9583,
    "recall": 0.9583,
    "f1-score": 0.9583,
    "support": 48.0
  },
  "medical_certificate": {
    "precision": 0.8182,
    "recall": 0.931,
    "f1-score": 0.871,
    "support": 29.0
  }
}
```
