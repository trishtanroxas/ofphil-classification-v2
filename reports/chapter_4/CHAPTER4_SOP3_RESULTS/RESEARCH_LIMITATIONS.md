# Research Limitations & Verification Status (SOP 3 / SOP 4)

1. **Dataset Size & Class Imbalance:** `244` authentic corroborated records (`157` Eligible, `87` Ineligible; `243` unique patients) limit broad population generalization.
2. **Spectrum / Selection Bias & Strong Financial Predictors:** Clear financial separation between approved indigent and disapproved applicants yields very high CV scores (`0.9989` ROC-AUC) and few borderline cases; high accuracy alone does not prove real-world clinical reliability.
3. **Label Permutation Caveat:** Development-only label permutation collapsed ROC-AUC to `0.50–0.53`, confirming absence of software leakage, but does not by itself rule out institutional rule circularity.
4. **Held-Out Test Lock & Deployment Status:** The `49`-record held-out test set remains **un-evaluated and locked** (`held_out_49_evaluated = false`), and the 12-predictor candidate checkpoints remain isolated research candidates pending formal institutional approval.
