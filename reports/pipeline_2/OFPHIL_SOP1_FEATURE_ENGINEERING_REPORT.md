# OFPHIL SOP 1 — Feature Engineering & Selection Report

## 1. Confirmed 16 Pre-Decision Predictors
| feature_name | data_type | unit_or_scale | pre_decision_available | eligibility_relevance |
| --- | --- | --- | --- | --- |
| household_size | Numerical (Discrete) | Persons | Yes | Determines per-capita household burden and poverty threshold. |
| number_of_dependents | Numerical (Discrete) | Persons | Yes | Measures financial dependency ratio within the household. |
| monthly_family_income | Numerical (Continuous) | PHP / month | Yes | Primary indicator of household financial capacity. |
| monthly_household_obligations_expenses | Numerical (Continuous) | PHP / month | Yes | Captures recurring non-utility household financial obligations. |
| monthly_utility_expenses | Numerical (Continuous) | PHP / month | Yes | Proxy for household living standard and recurring fixed costs. |
| cost_of_treatment | Numerical (Continuous) | PHP | Yes | Measures catastrophic health expenditure relative to income. |
| employment_status | Categorical (Nominal) | Category | Yes | Indicates income stability and earning capacity. |
| residence_status | Categorical (Nominal) | Category | Yes | Reflects housing security and asset ownership. |
| housing_condition | Categorical (Nominal) | Category | Yes | Material proxy for socioeconomic vulnerability. |
| sectoral_membership | Categorical (Nominal) | Category | Yes | Identifies vulnerable sectors (Senior, PWD, Indigent, 4Ps). |
| disability_status | Categorical (Nominal) | Category | Yes | Captures disability-related vulnerability and earning limits. |
| diagnosis_severity | Categorical (Ordinal) | Severity Level | Yes | Indicates clinical urgency and sight-threatening risk. |
| type_of_treatment_surgery | Categorical (Nominal) | Procedure Type | Yes | Distinguishes surgical vs non-surgical intervention needs. |
| laterality | Categorical (Nominal) | OD / OS / OU | Yes | Indicates unilateral vs bilateral eye involvement. |
| patient_clinical_type | Categorical (Nominal) | New / Follow-up | Yes | Distinguishes new charity cases from returning clinical cases. |
| assistance_type | Categorical (Nominal) | Request Category | Yes | Captures requested charity assistance tier at application. |

## 2. Excluded Variables & Justification
- **Administrative `status` & derived `eligibility`:** Operational workflow status, not independent ground-truth eligibility (prevents target leakage).
- **`approved_financial_assistance`, MSW remarks, post-decision fields:** Recorded after eligibility adjudication (temporal/target leakage).
- **Patient identifiers (`charity_patient_no`, names, contact, address, government IDs):** PII with zero legitimate predictive role.
- **`age`, `sex`, `marital_status`, `educational_attainment`:** Excluded from model predictors per panel/fairness alignment; `age` and `sex` are retained strictly for separate fairness auditing.
- **No Additional Model Predictors:** Exact 16-feature schema preserved.

## 3. Corrective Audit Updates
- **`assistance_type` Verified Pre-Decision:** Encounter/application-order category (`FIRST`/`SECOND`/`THIRD ASSISTANCE`), not an approved assistance outcome.
- **Multicollinearity (`household_size` vs. `number_of_dependents`, `r = 0.887`):** Retained within the exact 16-predictor schema; handled via tree/EBM invariance and L2 regularization in Logistic Regression (no predictors added or dropped).
