# Stage 4C — Leakage, Overfitting, and Shortcut Audit

- **Exact Duplicates:** 0
- **Near-Duplicate dHash Collisions:** Removed prior to splitting and merged via connected source groups.
- **Zero Group Overlap Across All 5 Folds:** Verified via runtime `assert`.
- **Scale-Normalized 8-Feature Ablation:**
  - `signature`: Full-12 ROC-AUC = `0.9416` vs Scale-Norm-8 ROC-AUC = `0.9360` (delta = `-0.0056`)
  - `logo`: Full-12 ROC-AUC = `0.9144` vs Scale-Norm-8 ROC-AUC = `0.9295` (delta = `+0.0151`)
  - `stamp`: Full-12 ROC-AUC = `0.9886` vs Scale-Norm-8 ROC-AUC = `0.9803` (delta = `-0.0083`)
