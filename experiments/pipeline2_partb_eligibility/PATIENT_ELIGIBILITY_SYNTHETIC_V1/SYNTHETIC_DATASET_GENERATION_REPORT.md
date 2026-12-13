# Synthetic Dataset Generation Report — V1 (Revised)

## 1. Executive Summary
This report documents the controlled generation of **244 fully synthetic patient records** (`charity_patient_synthetic_244_v1.csv`) grounded in the statistical characteristics of the 244 authentic patient records in `data/raw/tabular/samples/charity-patient.csv`. Generation was executed deterministically using `SYNTHETIC_GENERATION_SCRIPT.py` with fixed random seed `20260413`.

No original patient records, production models, or prior experimental results were modified. No SMOTE/SMOTENC or supervised model training was performed.

## 2. Reference Dataset Statistical Foundation
Analysis of `charity-patient.csv` (n = 244) established the following baseline:
- **Eligibility:** 157 Eligible (64.34%), 87 Ineligible (35.66%).
- **Financial Classification (PSA-aligned MPCI thresholds):**
  - Indigent (≤ ₱4,715.76): 146 (145 Eligible, 1 Ineligible — `PROMISSORY` status)
  - Incapacitated B1 (₱4,715.77–₱6,063.12): 9 (9 Eligible, 0 Ineligible)
  - Incapacitated B2 (₱6,063.13–₱7,410.48): 13 (2 Eligible, 11 Ineligible)
  - Financially Capacitated (> ₱7,410.48): 76 (1 Eligible, 75 Ineligible)
- **Key Relationships:** Strong correlation between `household_size` and `number_of_dependents` (r = 0.8836), moderate positive correlation between `monthly_family_income` and `monthly_household_obligations_expenses` (r = 0.5827) and `household_size` and `monthly_household_obligations_expenses` (r = 0.4550).
- **Missingness:** Restricted to 4 categorical predictors: `sectoral_membership` (35.66%), `diagnosis_severity` (2.87%), `disability_status` (1.64%), and `housing_condition` (1.23%). All 6 numerical predictors and the remaining 6 categorical predictors have 0% missingness.

## 3. Proposed vs. Generated Scenario Distribution

| Financial Classification | Actual (Elig / Inelig / Total) | Proposed (Elig / Inelig / Total) | Synthetic Assigned (Elig / Inelig / Pending MSW / Total) |
|---|---:|---:|---:|
| Indigent | 145 / 1 / 146 | 112 / 6 / 118 | 112 / 0 / 6 / 118 |
| Incapacitated B1 | 9 / 0 / 9 | 22 / 8 / 30 | 22 / 0 / 8 / 30 |
| Incapacitated B2 | 2 / 11 / 13 | 12 / 18 / 30 | 12 / 18 / 0 / 30 |
| Financially Capacitated | 1 / 75 / 76 | 3 / 63 / 66 | 1 / 63 / 2 / 66 |
| **Total** | **157 / 87 / 244** | **149 / 95 / 244** | **147 / 81 / 16 / 244** |

### Justification of Deviations (`PENDING_MSW_VALIDATION`)
Per Section 6 governance rules, eligibility labels were **not** assigned solely to satisfy proposed quotas:
1. **Indigent Ineligible (6 cases -> `PENDING_MSW_VALIDATION`):** The actual dataset contains 0 confirmed non-promissory denials among Indigent patients (the single `INELIGIBLE` Indigent record `MSW_FA_1225-08` carries `status=PROMISSORY`, which is itself pending MSW confirmation).
2. **Incapacitated B1 Ineligible (8 cases -> `PENDING_MSW_VALIDATION`):** The actual dataset contains 0 observed Ineligible cases in Incapacitated B1.
3. **Financially Capacitated Eligible (1 Confirmed `ELIGIBLE`, 2 `PENDING_MSW_VALIDATION`):** One extreme catastrophic-hardship case (`SYN_PAT_242`) directly mirrors documented actual precedent `MSW_FA_0226-04` (unemployed patient, obligations exceeding monthly income, high surgical cost). The remaining 2 proposed cases are held as `PENDING_MSW_VALIDATION` pending formal MSW override policy confirmation.

All 16 `PENDING_MSW_VALIDATION` records are logged in `MSW_VALIDATION_REQUIRED.csv` and flagged `excluded_from_supervised_training=True` in `SYNTHETIC_ELIGIBILITY_RATIONALE.csv`.

## 4. Retained 16 Predictors & Pre-Decision Timing Flags
All 16 predictors (6 numerical, 10 categorical) are retained with exact schema compatibility for the existing preprocessing pipeline. Per `PREDICTOR_PROVENANCE_MATRIX.csv`, three predictors are flagged for unverified pre-decision timestamps:
- `cost_of_treatment` (`MODERATE_TIMING_CHECK`)
- `patient_clinical_type` (`LOW` — verify intake timestamp)
- `assistance_type` (`MODERATE_TIMING_CHECK`)

Assessment rationales are stored strictly in `SYNTHETIC_ELIGIBILITY_RATIONALE.csv` and excluded from `charity_patient_synthetic_244_v1.csv` to prevent target leakage.
