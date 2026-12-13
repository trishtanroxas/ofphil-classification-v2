# Research Limitations — Controlled Experiments & Synthetic V2.1

1. **Small Authentic Sample Size (`dev_195`):** With 195 development records (and sparse Incapacitated B1/B2 subgroups), 10-fold CV subgroup metrics have wide confidence intervals.
2. **Provisional Synthetic Labels:** Synthetic V2.1 augmentation experiments (`ExpE1`–`ExpE3`, `ExpF`) use provisional historical-precedent/rule labels (excluding `PENDING_MSW_VALIDATION`) and must be treated as **exploratory** until blinded MSW validation sheets are completed.
3. **Strong Income-Threshold Dominance:** In the authentic cohort, `monthly_per_capita_income` alone achieves very high univariate discrimination; consequently, synthetic augmentation cannot be expected to dramatically outperform actual-only models on overall ROC-AUC and should be judged on calibration, minority-class recall, and borderline stability.
4. **Held-Out Evaluation Deferred:** The 49 held-out records remain locked until formal MSW ground-truth validation and final model selection are approved.
