# Synthetic Dataset Quality Audit — V1 (Revised)

## 1. Numerical & Structural Validation
- **Negative Values:** 0 negative values across income, obligations, utilities, or treatment cost.
- **Household & Dependent Integrity:** All `household_size` values in [1, 9]; all `number_of_dependents` satisfy `0 <= number_of_dependents <= household_size - 1`.
- **Financial Classification Accuracy:** 244/244 (100.0%) records satisfy exact PSA-aligned MPCI bracket definitions (`monthly_family_income / household_size`).
- **Borderline Coverage:** ~14% of synthetic records were intentionally placed near bracket thresholds (₱4,715.76, ₱6,063.12, ₱7,410.48) to support decision-boundary stress testing.

## 2. Categorical & Semantic Validation
- **Canonical Categories:** All 10 categorical features use valid canonical labels observed in `charity-patient.csv`, eliminating free-text typos and concatenated notes while preserving core class distributions.
- **Cross-Feature Coherence:** `Informal Settler` records are paired only with `Wood / Light Materials` or `Semi-concrete`; `Pensioner`/`Retired` records carry `Senior Citizen` sectoral membership; `PWD` sectoral membership aligns with `Yes` or `Visual Disability` in `disability_status`; surgical procedures carry higher mean `cost_of_treatment` than outpatient consultations.
- **Missingness Fidelity:** Missingness occurs exclusively in the same 4 categorical columns as the actual dataset (`sectoral_membership` 31.97% vs 35.66%, `diagnosis_severity` 4.51% vs 2.87%, `disability_status` 1.64% vs 1.64%, `housing_condition` 1.64% vs 1.23%).

## 3. Statistical Similarity Audit (Actual vs. Synthetic)

### Numerical Features (KS 2-Sample Test)
| Feature | Actual Mean / Med | Synthetic Mean / Med | KS Statistic | p-value | Assessment |
|---|---:|---:|---:|---:|---|
| `household_size` | 4.07 / 4.00 | 3.84 / 4.00 | 0.1066 | 0.1253 | Strong alignment |
| `number_of_dependents` | 2.61 / 3.00 | 2.48 / 2.00 | 0.0779 | 0.4509 | Strong alignment |
| `monthly_family_income` | 19,292.88 / 15,000 | 21,866.60 / 15,850 | 0.0738 | 0.5211 | Strong alignment |
| `monthly_household_obligations_expenses` | 19,876.61 / 18,500 | 22,260.25 / 21,350 | 0.1230 | 0.0499 | Minor upward shift (hardship scenarios) |
| `monthly_utility_expenses` | 2,691.57 / 2,120 | 3,025.82 / 2,400 | 0.1762 | 0.0010 | Moderate shift (higher B1/B2 share) |
| `cost_of_treatment` | 10,945.47 / 11,000 | 10,258.61 / 10,200 | 0.1680 | 0.0020 | Narrower variance than actual |
| `monthly_per_capita_income` | 5,219.64 / 3,425 | 6,427.15 / 4,862.50 | 0.1598 | 0.0039 | **Intentional** B1/B2 stress-test expansion |

### Categorical Features (Total Variation Distance)
All 10 categorical features achieved low Total Variation Distance (TVD): `type_of_treatment_surgery` (0.0287), `laterality` (0.0328), `patient_clinical_type` (0.0328), `assistance_type` (0.0369), `diagnosis_severity` (0.0615), `sectoral_membership` (0.0697), `disability_status` (0.0738), `residence_status` (0.0902), `employment_status` (0.1025), and `housing_condition` (0.1189).

### Correlation Structure Audit
- **Preserved:** `household_size` ↔ `number_of_dependents` (actual r = 0.8836 vs synthetic r = 0.9466), `household_size` ↔ `monthly_family_income` (0.1706 vs 0.1982), and `cost_of_treatment` near-orthogonality to socioeconomic features.
- **Unintended Tightening Flagged:** `monthly_family_income` ↔ `monthly_utility_expenses` (actual r = 0.3835 vs synthetic r = 0.9344) and `monthly_household_obligations_expenses` ↔ `monthly_utility_expenses` (actual r = 0.1262 vs synthetic r = 0.7402). This occurred because `monthly_utility_expenses` was generated with a linear income slope and relatively small Gaussian noise. Future V2 generation should increase independent variance on utility expenses to avoid artificial collinearity.

## 4. Privacy & Duplicate Audit (`DUPLICATE_AND_SIMILARITY_AUDIT.csv`)
- **PII Check:** Zero names, addresses, birthdays, contact numbers, or institutional IDs reproduced. IDs are strictly `SYN_PAT_001`–`SYN_PAT_244`.
- **Exact Duplicates vs. Actual (16 predictors):** `0 / 244` (0.0%).
- **Near-Duplicates (Standardized Euclidean Distance < 0.25):** `3 / 244` (1.23%).
- **Mean Nearest-Neighbor Distance to Actual:** `0.8937` (standardized units).
