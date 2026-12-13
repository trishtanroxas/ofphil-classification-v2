# Explainability Results Report — 12-Predictor Candidate (`dev_195`)

## 1. Global Feature Importance Convergence
Both **CatBoost TreeSHAP** (`CATBOOST_SHAP_IMPORTANCE.csv`) and **EBM Global Additive Contributions** (`EBM_FEATURE_CONTRIBUTIONS.csv`) converge on the exact same Top 5 socioeconomic predictors on `dev_195`:

| Rank | CatBoost TreeSHAP (Mean \|SHAP\|) | EBM Global Contribution (Mean \|Score\|) |
|---:|---|---|
| 1 | `monthly_family_income` (`2.5379`) | `employment_status` (`6.5760`) |
| 2 | `monthly_utility_expenses` (`2.0075`) | `monthly_family_income` (`6.2958`) |
| 3 | `employment_status` (`1.7415`) | `monthly_utility_expenses` (`5.5320`) |
| 4 | `housing_condition` (`0.2497`) | `housing_condition` (`3.5831`) |
| 5 | `household_size` (`0.2430`) | `household_size` (`2.2238`) |

## 2. Documented Income–Eligibility Relationship
In both models, income and socioeconomic capacity dominate eligibility predictions (consistent with the `MPCI_Only_Baseline` 10-fold CV ROC-AUC of `0.9967` on `dev_195`). Lower `monthly_family_income` (`+1.7997` mean SHAP for Eligible vs. `-3.3038` for Ineligible), lower `monthly_utility_expenses`, and unemployed/vulnerable `employment_status` drive positive eligibility log-odds. Clinical predictors (`diagnosis_severity`, `type_of_treatment_surgery`, `laterality`) provide secondary adjustment rather than primary separation.

Accordingly, the ML ensemble must be positioned strictly as **calibrated decision support** alongside the rule-based financial tier and MSW psychosocial assessment—never as an independent replacement for MSW review.

## 3. Visualizations (300 DPI)
- `figures/01_catboost_shap_importance_12feat.png`
- `figures/02_ebm_global_contributions_12feat.png`
