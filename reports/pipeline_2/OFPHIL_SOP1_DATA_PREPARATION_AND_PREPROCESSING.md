# OFPHIL SOP 1 — Data Preparation and Preprocessing Report

## 1. Numerical Parsing & Plausibility Checks (Before vs. After)
| feature | raw_dtype | raw_non_null | parsed_non_null | parse_failures | negative_count | zero_count |
| --- | --- | --- | --- | --- | --- | --- |
| household_size | float64 | 244 | 244 | 0 | 0 | 0 |
| number_of_dependents | float64 | 244 | 244 | 0 | 0 | 21 |
| monthly_family_income | str | 244 | 244 | 0 | 0 | 9 |
| monthly_household_obligations_expenses | str | 244 | 244 | 0 | 0 | 0 |
| monthly_utility_expenses | str | 244 | 244 | 0 | 0 | 0 |
| cost_of_treatment | str | 244 | 244 | 0 | 0 | 0 |

- **Plausibility Checks:** `household_size < 1`: `0`, `dependents > household_size`: `0`, `dependents < 0`: `0`, negative financial values: `{'monthly_family_income': 0, 'monthly_household_obligations_expenses': 0, 'monthly_utility_expenses': 0, 'cost_of_treatment': 0}`.

## 2. Categorical Label Standardization (Before vs. After)
| feature | raw_missing | cleaned_missing | raw_unique | cleaned_unique |
| --- | --- | --- | --- | --- |
| employment_status | 0 | 0 | 6 | 6 |
| residence_status | 0 | 0 | 13 | 5 |
| housing_condition | 3 | 3 | 19 | 19 |
| sectoral_membership | 87 | 87 | 11 | 11 |
| disability_status | 4 | 4 | 7 | 7 |
| diagnosis_severity | 7 | 7 | 4 | 4 |
| type_of_treatment_surgery | 0 | 0 | 3 | 3 |
| laterality | 0 | 0 | 3 | 3 |
| patient_clinical_type | 0 | 0 | 2 | 2 |
| assistance_type | 0 | 0 | 3 | 3 |

## 3. Missing-Value & Imputation Strategy (Fold-Isolated)
- **Numerical (0% missing):** Median imputation fitted strictly inside each training fold (defensive safeguard for unseen test records).
- **Categorical:** `sectoral_membership` (`87` missing / `35.66%`), `diagnosis_severity` (`7` / `2.87%`), `disability_status` (`4` / `1.64%`), `housing_condition` (`3` / `1.23%`). Imputed with explicit `"Unknown / Missing"` category inside each training fold to preserve informative missingness without leakage.

## 4. Outlier Handling Policy
- IQR outliers are retained because high treatment costs and zero/low household incomes represent genuine catastrophic medical/socioeconomic conditions rather than data-entry errors.

## 5. Model-Specific Encoding, Scaling & Fold-Isolated SMOTENC
- **Logistic Regression:** `StandardScaler` + `OneHotEncoder(handle_unknown='ignore')` inside training folds.
- **Random Forest / EBM:** Native/ordinal encoding inside training folds; no scaling required.
- **CatBoost:** Native categorical handling with fold-isolated preprocessing.
- **SMOTENC (Deferred until MSW Sign-Off):** `1:1` ratio strictly inside each training fold of 10-fold `StratifiedGroupKFold`, followed by integer rounding (`household_size >= 1`, `0 <= number_of_dependents <= household_size`) and non-negative financial clipping. Validation and locked test partitions remain 100% authentic.

## 6. Corrective Audit Updates
- **`sectoral_membership` Missingness (87 / 35.66%):** `33` of `87` missing rows have `age >= 60`, proving blanks are **`Unknown / Not Recorded`** rather than `"None"`. Blanks must never be imputed as `"None"`.
- **Category Standardization:** `diagnosis_severity` contains `1` non-severity comorbidity string (`"Controlled Type 2 Diabetes, Hypertension, CKD"`) mapped to `Unknown / Missing` in fold-isolated preprocessing; `housing_condition` (`20` raw levels) and `disability_status` (`8` raw levels) standardized inside training folds.
- **Outliers Verified:** Max `income` (`PHP 124,250`), `expenses` (`PHP 66,700`), `utility` (`PHP 15,160`), and `cost_of_treatment` (`PHP 40,000`) verified against source records as plausible high-leverage cases (no impossible values); retained with robust model comparison.
- **Expenses vs. Utility Check:** `monthly_household_obligations_expenses < monthly_utility_expenses` occurs `0` times (`Spearman r = 0.2211`); weak correlation rules out duplicate columns, though potential partial form-level overlap is disclosed.
