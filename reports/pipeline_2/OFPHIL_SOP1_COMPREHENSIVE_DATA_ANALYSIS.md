# OFPHIL SOP 1 — Comprehensive Data Analysis (Pipeline 2 Part B)

## 1. Dataset Description & Screening Provenance
- **Active Raw Dataset:** `data/raw/tabular/samples/charity-patient.csv` (preserved untouched)
- **Screening Funnel:** `503` original institutional records -> `313` independently corroborated records (`227` disbursement > 0 without disapproval + `86` explicit MSW disapproval findings) -> `244` completeness-ranked records aligned 1-to-1 with `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv`.
- **Dimensions:** `244` authentic rows x `70` original columns (`16` confirmed pre-decision predictors: `6` numerical, `10` categorical).
- **Patient Integrity:** `244` unique anonymized patients (`0` repeated encounters, `0` exact 70-column duplicates, `1` identical 16-predictor profile shared by two distinct patients).
- **MSW Validation Gate:** `0 / 244` finalized (`BLOCKED_AWAITING_MSW_SIGNOFF`). Provisional institutional evidence (`159` disbursement-corroborated, `85` explicit MSW disapproval) is reported separately and never used as final ground-truth labels.

## 2. Numerical Predictor Descriptive Statistics (Authentic Records Before SMOTENC, N = 244)
| feature | count | missing | mean | std | min | q1 | median | q3 | max | iqr | outliers_iqr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| household_size | 244 | 0 | 4.07 | 1.54 | 1.0 | 3.0 | 4.0 | 5.0 | 9.0 | 2.0 | 1.0 |
| number_of_dependents | 244 | 0 | 2.61 | 1.58 | 0.0 | 1.0 | 3.0 | 4.0 | 8.0 | 3.0 | 0.0 |
| monthly_family_income | 244 | 0 | 19292.88 | 15542.51 | 0.0 | 8275.0 | 15000.0 | 28500.0 | 124250.0 | 20225.0 | 5.0 |
| monthly_household_obligations_expenses | 244 | 0 | 19876.61 | 10518.58 | 1200.0 | 12075.0 | 18500.0 | 25775.0 | 66700.0 | 13700.0 | 5.0 |
| monthly_utility_expenses | 244 | 0 | 2691.57 | 1974.05 | 360.0 | 1300.0 | 2120.0 | 3800.0 | 15160.0 | 2500.0 | 3.0 |
| cost_of_treatment | 244 | 0 | 10945.47 | 5535.3 | 2345.0 | 7000.0 | 11000.0 | 15000.0 | 40000.0 | 8000.0 | 2.0 |

## 3. Categorical Predictor Summary (Standardized Labels, N = 244)
| feature | count | missing | missing_pct | top_category | top_freq | top_pct |
| --- | --- | --- | --- | --- | --- | --- |
| employment_status | 244 | 0 | 0.0 | Unemployed | 105.0 | 43.03 |
| residence_status | 244 | 0 | 0.0 | Owned | 108.0 | 44.26 |
| housing_condition | 241 | 3 | 1.23 | Concrete | 91.0 | 37.3 |
| sectoral_membership | 157 | 87 | 35.66 | Senior Citizen | 99.0 | 40.57 |
| disability_status | 240 | 4 | 1.64 | No | 157.0 | 64.34 |
| diagnosis_severity | 237 | 7 | 2.87 | Moderate | 123.0 | 50.41 |
| type_of_treatment_surgery | 244 | 0 | 0.0 | Surgery | 182.0 | 74.59 |
| laterality | 244 | 0 | 0.0 | OD | 123.0 | 50.41 |
| patient_clinical_type | 244 | 0 | 0.0 | Old | 138.0 | 56.56 |
| assistance_type | 244 | 0 | 0.0 | FIRST ASSISTANCE | 227.0 | 93.03 |

## 4. Top Feature Associations (Mixed Matrix >= 0.40)
| feature_1 | feature_2 | method | association |
| --- | --- | --- | --- |
| household_size | number_of_dependents | |Spearman r| | 0.887 |
| monthly_utility_expenses | housing_condition | Eta | 0.7051 |
| monthly_family_income | monthly_household_obligations_expenses | |Spearman r| | 0.6803 |
| housing_condition | disability_status | Cramer's V | 0.6276 |
| cost_of_treatment | type_of_treatment_surgery | Eta | 0.6192 |
| housing_condition | diagnosis_severity | Cramer's V | 0.6081 |
| monthly_family_income | monthly_utility_expenses | |Spearman r| | 0.5879 |
| monthly_utility_expenses | sectoral_membership | Eta | 0.5721 |
| disability_status | diagnosis_severity | Cramer's V | 0.5684 |
| monthly_family_income | disability_status | Eta | 0.5407 |
| housing_condition | sectoral_membership | Cramer's V | 0.4998 |
| monthly_family_income | housing_condition | Eta | 0.4851 |

> Association does not imply causation. Target-based feature selection is deferred until independent MSW eligibility labels are validated.

## 5. Publication-Ready 300-DPI Figures (`reports/pipeline_2/sop1_figures/`)
- `01_dataset_screening_flowchart.png`
- `02_missing_value_distribution.png`
- `03_data_completeness.png`
- `04_numerical_distributions.png`
- `05_boxplots_outliers.png`
- `06_categorical_distributions.png`
- `07_provisional_class_distribution.png`
- `08_spearman_correlation_heatmap.png`
- `09_cramers_v_heatmap.png`
- `10_mixed_association_heatmap.png`
- `11_representation_bias_analysis.png`

## 6. Consolidated Final Readiness Verdict
| Dimension | Status |
|---|---|
| Data Quality | **PASS** |
| Data Preparation | **PASS** |
| Preprocessing Design | **PREPARED** |
| Feature Engineering (16 Predictors) | **PASS** |
| Leakage Prevention | **PREPARED** |
| Bias & Fairness Audit | **PARTIAL** (selection bias, age proxy, & small subgroups disclosed) |
| MSW Label Validity | **PENDING** (`0/244` signed off) |
| Model Training Readiness | **PENDING** (gated on MSW sign-off) |

## 7. Corrective Audit Updates
- **Unique Patients Corrected:** Internal `(surname, first_name, birthday)` check confirms **`243` genuinely unique patients** across `244` rows (`1` repeated patient with 2 distinct `charity_patient_no` IDs).
- **Unexecuted Controls Marked `PREPARED`:** Preprocessing, patient-grouped splitting, and SMOTENC are `PREPARED` (not `PASS`) until executed after MSW sign-off.
