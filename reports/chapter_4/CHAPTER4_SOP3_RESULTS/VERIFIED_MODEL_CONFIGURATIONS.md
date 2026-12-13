# Verified Model Configurations (Chapter 4 — SOP 3)

- **Selected Schema:** `12` pre-decision structured predictors (`5` numerical, `7` categorical); actual institutional records only (`n = 195` development cohort); no class weighting, no SMOTENC, no synthetic augmentation.
- **CatBoost:** `iterations = 220`, `depth = 4`, `learning_rate = 0.05`, `random_seed = 42`, native categorical handling, threshold `0.50`.
- **Explainable Boosting Machine (EBM):** `max_bins = 32`, `interactions = 0`, `outer_bags = 4`, `n_jobs = 1`, `random_state = 42`, threshold `0.50`.
- **Equal Soft-Voting Ensemble:** $P_{\text{Ensemble}} = 0.50 \cdot P_{\text{CatBoost}} + 0.50 \cdot P_{\text{EBM}}$, decision threshold `0.50` (`Eligible` vs. `Ineligible`).
