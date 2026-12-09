# Chapter 4 — SOP 1 Manuscript-Ready Tables

*All descriptive statistics below are computed directly from the authoritative authentic patient dataset (`n = 119`) unless explicitly labeled as Unified (`n = 916`).*

## Table 4.1 — Dataset Composition
| Data Source | Frequency | % of Unified | Eligible (n, %) | Ineligible (n, %) | Purpose in Study |
| --- | --- | --- | --- | --- | --- |
| Authentic Patients (Unique) | 119 | 12.99% | 75 (63.03%) | 44 (36.97%) | Primary descriptive statistics & patient-level validation |
| Authentic Encounters (Unified) | 133 | 14.52% | 91 (68.42%) | 42 (31.58%) | Encounter-level authentic records grouped by patient_group |
| Synthetic Augmentation Records | 783 | 85.48% | 368 (47.0%) | 415 (53.0%) | Training-fold augmentation only (not real patients) |
| **Unified Cleaned Dataset** | **916** | **100.00%** | **459 (50.11%)** | **457 (49.89%)** | **Combined modeling dataset** |

## Table 4.2 — Demographic Profile (Authentic Patients, n = 119)
### Numerical Demographic Variables
| Variable | Unit | Valid n | Missing n | Mean | SD | Median | Min – Max | Retention |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| age | years | 119 | 0 | 54.18 | 12.69 | 55.0 | 17.0 – 80.0 | Excluded (demographic fairness/ablation) |
| household_size | persons | 107 | 12 | 4.06 | 1.93 | 4.0 | 1.0 – 13.0 | Retained |
| number_of_dependents | persons | 85 | 34 | 1.65 | 1.16 | 2.0 | 0.0 – 5.0 | Retained |

### Categorical Demographic Variables
| Variable | Category | Freq (n) | % | Denom (N) | Retention |
| --- | --- | --- | --- | --- | --- |
| sex | M | 68 | 57.14% | 119 | Excluded (protected attribute) |
| sex | F | 51 | 42.86% | 119 | Excluded (protected attribute) |
| marital_status | Married | 67 | 56.3% | 119 | Excluded (demographic ablation) |
| marital_status | Single | 17 | 14.29% | 119 | Excluded (demographic ablation) |
| marital_status | Widowed | 15 | 12.61% | 119 | Excluded (demographic ablation) |
| marital_status | Missing/Unknown | 10 | 8.4% | 119 | Excluded (demographic ablation) |
| marital_status | Common-Law | 5 | 4.2% | 119 | Excluded (demographic ablation) |
| marital_status | Separated | 5 | 4.2% | 119 | Excluded (demographic ablation) |
| educational_attainment | Missing/Unknown | 59 | 49.58% | 119 | Excluded (demographic ablation) |
| educational_attainment | College Graduate | 22 | 18.49% | 119 | Excluded (demographic ablation) |
| educational_attainment | High School Graduate | 17 | 14.29% | 119 | Excluded (demographic ablation) |
| educational_attainment | High School Level | 7 | 5.88% | 119 | Excluded (demographic ablation) |
| educational_attainment | Elementary Graduate | 4 | 3.36% | 119 | Excluded (demographic ablation) |
| educational_attainment | Vocational | 3 | 2.52% | 119 | Excluded (demographic ablation) |
| educational_attainment | College Level | 3 | 2.52% | 119 | Excluded (demographic ablation) |
| educational_attainment | Elementary Level | 3 | 2.52% | 119 | Excluded (demographic ablation) |
| educational_attainment | High School Level (Senior High) | 1 | 0.84% | 119 | Excluded (demographic ablation) |

## Table 4.3 — Socioeconomic and Employment Factors (Authentic Patients, n = 119)
### Numerical Socioeconomic Variables
| Variable | Unit | Valid n | Missing n | Mean | SD | Median | Min – Max | Retention |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| monthly_family_income | PHP | 101 | 18 | 18229.28 | 16096.6 | 15000.0 | 0.0 – 124250.0 | Retained |
| monthly_household_obligations_expenses | PHP | 94 | 25 | 18408.48 | 9618.44 | 18750.0 | 0.0 – 46500.0 | Retained |
| monthly_utility_expenses | PHP | 106 | 13 | 3128.99 | 2326.59 | 2900.0 | 0.0 – 15160.0 | Retained |

### Categorical Socioeconomic Variables
| Variable | Category | Freq (n) | % | Denom (N) | Retention |
| --- | --- | --- | --- | --- | --- |
| employment_status | Unemployed | 60 | 50.42% | 119 | Retained |
| employment_status | Employed | 27 | 22.69% | 119 | Retained |
| employment_status | Self-Employed | 18 | 15.13% | 119 | Retained |
| employment_status | Missing/Unknown | 10 | 8.4% | 119 | Retained |
| employment_status | Pensioner | 2 | 1.68% | 119 | Retained |
| employment_status | Retired | 1 | 0.84% | 119 | Retained |
| employment_status | Student | 1 | 0.84% | 119 | Retained |
| residence_status | Owned | 55 | 46.22% | 119 | Retained |
| residence_status | Rented | 27 | 22.69% | 119 | Retained |
| residence_status | Missing/Unknown | 18 | 15.13% | 119 | Retained |
| residence_status | Shared / Living with Relatives | 6 | 5.04% | 119 | Retained |
| residence_status | Rent-Free | 6 | 5.04% | 119 | Retained |
| residence_status | Informal Settler | 5 | 4.2% | 119 | Retained |
| residence_status | Mortgaged | 2 | 1.68% | 119 | Retained |
| housing_condition | Missing/Unknown | 45 | 37.82% | 119 | Retained |
| housing_condition | Concrete | 31 | 26.05% | 119 | Retained |
| housing_condition | Semi-Concrete | 9 | 7.56% | 119 | Retained |
| housing_condition | Wood / Light Materials | 5 | 4.2% | 119 | Retained |
| housing_condition | Rented | 4 | 3.36% | 119 | Retained |
| housing_condition | Owned | 4 | 3.36% | 119 | Retained |
| housing_condition | Rented (3000.00/mo) | 2 | 1.68% | 119 | Retained |
| housing_condition | Owned House | 2 | 1.68% | 119 | Retained |
| housing_condition | Living with parents | 2 | 1.68% | 119 | Retained |
| housing_condition | Inherited / Owned by mother | 1 | 0.84% | 119 | Retained |
| housing_condition | Mortgaged - Relocation Pabahay | 1 | 0.84% | 119 | Retained |
| housing_condition | Brick / Wooden Furniture | 1 | 0.84% | 119 | Retained |
| housing_condition | Shared House | 1 | 0.84% | 119 | Retained |
| housing_condition | Wooden / Cramped | 1 | 0.84% | 119 | Retained |
| housing_condition | Rented permanent residence | 1 | 0.84% | 119 | Retained |
| housing_condition | Owned by great-grandmother | 1 | 0.84% | 119 | Retained |
| housing_condition | Mortgaged owned by mother (3035.61/mo) | 1 | 0.84% | 119 | Retained |
| housing_condition | Informal Settlement / Resides with friend | 1 | 0.84% | 119 | Retained |
| housing_condition | Shared / Underground garage in mother-in-law's house | 1 | 0.84% | 119 | Retained |
| housing_condition | Rented Apartment | 1 | 0.84% | 119 | Retained |
| housing_condition | Owned by mother-in-law | 1 | 0.84% | 119 | Retained |
| housing_condition | Temporary Dwelling | 1 | 0.84% | 119 | Retained |
| housing_condition | Apartment unit | 1 | 0.84% | 119 | Retained |
| housing_condition | Informal Settlement / Sibling's residence | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Missing/Unknown | 62 | 52.1% | 119 | Retained |
| sectoral_membership | Senior Citizen | 28 | 23.53% | 119 | Retained |
| sectoral_membership | PWD | 14 | 11.76% | 119 | Retained |
| sectoral_membership | Indigent | 3 | 2.52% | 119 | Retained |
| sectoral_membership | Informal Economy | 2 | 1.68% | 119 | Retained |
| sectoral_membership | 4Ps Beneficiary | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Senior Citizen; YAKAP PhilHealth | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Senior Citizen (RA 10645) | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Senior Citizen / PWD | 1 | 0.84% | 119 | Retained |
| sectoral_membership | PWD / 4Ps Beneficiary | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Student / LGU Taguig Scholar | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Category C | 1 | 0.84% | 119 | Retained |
| sectoral_membership | Senior Citizen / Widowed | 1 | 0.84% | 119 | Retained |
| sectoral_membership | PWD / Senior | 1 | 0.84% | 119 | Retained |
| sectoral_membership | PWD / PhilHealth Yakap | 1 | 0.84% | 119 | Retained |

## Table 4.4 — Medical and Treatment Factors (Authentic Patients, n = 119)
| Variable | Category | Freq (n) | % | Denom (N) | Retention |
| --- | --- | --- | --- | --- | --- |
| disability_status | Missing/Unknown | 51 | 42.86% | 119 | Retained |
| disability_status | No | 38 | 31.93% | 119 | Retained |
| disability_status | Yes | 14 | 11.76% | 119 | Retained |
| disability_status | Visual Disability | 13 | 10.92% | 119 | Retained |
| disability_status | Physical Disability / Visual Disability | 1 | 0.84% | 119 | Retained |
| disability_status | Physical Disability | 1 | 0.84% | 119 | Retained |
| disability_status | Physical / Visual | 1 | 0.84% | 119 | Retained |
| diagnosis_severity | Severe | 41 | 34.45% | 119 | Retained |
| diagnosis_severity | Missing/Unknown | 40 | 33.61% | 119 | Retained |
| diagnosis_severity | Moderate | 33 | 27.73% | 119 | Retained |
| diagnosis_severity | Mild | 3 | 2.52% | 119 | Retained |
| diagnosis_severity | Controlled Type 2 Diabetes, Hypertension, CKD | 1 | 0.84% | 119 | Retained |
| diagnosis_severity | Severe PDR Early OD | 1 | 0.84% | 119 | Retained |
| type_of_treatment_surgery | Surgery | 103 | 86.55% | 119 | Retained |
| type_of_treatment_surgery | Missing/Unknown | 9 | 7.56% | 119 | Retained |
| type_of_treatment_surgery | Outpatient | 6 | 5.04% | 119 | Retained |
| type_of_treatment_surgery | Diagnostic / Consultation | 1 | 0.84% | 119 | Retained |
| laterality | OD | 60 | 50.42% | 119 | Retained |
| laterality | OS | 52 | 43.7% | 119 | Retained |
| laterality | OU | 7 | 5.88% | 119 | Retained |
| patient_clinical_type | New | 66 | 55.46% | 119 | Retained |
| patient_clinical_type | Old | 42 | 35.29% | 119 | Retained |
| patient_clinical_type | Missing/Unknown | 11 | 9.24% | 119 | Retained |

## Table 4.5 — Financial and Assistance Factors (Authentic Patients, n = 119)
### Numerical Financial Variables
| Variable | Unit | Valid n | Missing n | Mean | SD | Median | Min – Max | Retention |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cost_of_treatment | PHP | 119 | 0 | 12612.42 | 8280.32 | 11000.0 | 1070.0 – 60500.0 | Retained |

### Categorical Assistance Variables
| Variable | Category | Freq (n) | % | Denom (N) | Retention |
| --- | --- | --- | --- | --- | --- |
| assistance_type | FIRST ASSISTANCE | 116 | 97.48% | 119 | Retained (leakage-flagged) |
| assistance_type | SECOND ASSISTANCE | 3 | 2.52% | 119 | Retained (leakage-flagged) |

> **Leakage Flag:** `assistance_type` is retained in the 23-feature schema, but must be verified as an intake-level requested assistance category rather than a post-decision award to rule out target leakage.

## Table 4.6 — Social Worker Interview and Assessment Information
| Interview / Assessment Metric | Verified Count | Notes |
| --- | --- | --- |
| Total Authentic Patient Records | 119 | Unique patients in `ofphil_authentic_patients.csv` |
| Records with Non-Null `interview_responses` | 110 | Authentic intake/social worker interview text |
| Records with Non-Null `case_study_narrative` | 110 | Social worker case study narratives |
| PII-Masked Interview Corpus (`ofphil_interview_pii_masked.csv`) | 110 | De-identified interview narratives for Pipeline 2 Stage 01 |
| Pre-/Post-Interview Consistency Pairs | Template / Annotated Subset | Processed via SBERT + RF validation (not direct tabular eligibility input) |

## Table 4.7 — Eligibility Documentation and Certification (Authentic Patients, n = 119)
| Variable | Category | Freq (n) | % | Denom (N) | Retention |
| --- | --- | --- | --- | --- | --- |
| certificate_of_indigency | Present | 65 | 54.62% | 119 | Retained |
| certificate_of_indigency | Absent | 34 | 28.57% | 119 | Retained |
| certificate_of_indigency | Missing/Unknown | 20 | 16.81% | 119 | Retained |
| proof_of_income_employment | Absent | 79 | 66.39% | 119 | Retained |
| proof_of_income_employment | Missing/Unknown | 26 | 21.85% | 119 | Retained |
| proof_of_income_employment | Present | 14 | 11.76% | 119 | Retained |
| government_id | Present | 53 | 44.54% | 119 | Retained |
| government_id | Absent | 41 | 34.45% | 119 | Retained |
| government_id | Missing/Unknown | 25 | 21.01% | 119 | Retained |
| utility_bill_document | Absent | 60 | 50.42% | 119 | Retained |
| utility_bill_document | Missing/Unknown | 33 | 27.73% | 119 | Retained |
| utility_bill_document | Present | 26 | 21.85% | 119 | Retained |
| referral_letter | Present | 52 | 43.7% | 119 | Retained |
| referral_letter | Absent | 38 | 31.93% | 119 | Retained |
| referral_letter | Missing/Unknown | 29 | 24.37% | 119 | Retained |
| philhealth_document | Absent | 60 | 50.42% | 119 | Retained |
| philhealth_document | Missing/Unknown | 34 | 28.57% | 119 | Retained |
| philhealth_document | Present | 25 | 21.01% | 119 | Retained |
| medical_record_diagnosis_treatment_plan | Present | 64 | 53.78% | 119 | Retained |
| medical_record_diagnosis_treatment_plan | Absent | 32 | 26.89% | 119 | Retained |
| medical_record_diagnosis_treatment_plan | Missing/Unknown | 23 | 19.33% | 119 | Retained |

## Table 4.8 — Final Selected Eligibility Predictors (23 Features)
| # | Feature Name | Category | Type | Pre-Decision? | Leakage Audit |
| --- | --- | --- | --- | --- | --- |
| 1 | household_size | Demographic Profile | numerical | Yes (pre-decision) | None |
| 2 | number_of_dependents | Demographic Profile | numerical | Yes (pre-decision) | None |
| 3 | monthly_family_income | Socioeconomic and Employment Factors | numerical | Yes (pre-decision) | None |
| 4 | monthly_household_obligations_expenses | Socioeconomic and Employment Factors | numerical | Yes (pre-decision) | None |
| 5 | monthly_utility_expenses | Socioeconomic and Employment Factors | numerical | Yes (pre-decision) | None |
| 6 | employment_status | Socioeconomic and Employment Factors | categorical | Yes (pre-decision) | None |
| 7 | residence_status | Socioeconomic and Employment Factors | categorical | Yes (pre-decision) | None |
| 8 | housing_condition | Socioeconomic and Employment Factors | categorical | Yes (pre-decision) | None |
| 9 | sectoral_membership | Socioeconomic and Employment Factors | categorical | Yes (pre-decision) | None |
| 10 | disability_status | Medical and Treatment Factors | categorical | Yes (pre-decision) | None |
| 11 | diagnosis_severity | Medical and Treatment Factors | categorical | Yes (pre-decision) | None |
| 12 | type_of_treatment_surgery | Medical and Treatment Factors | categorical | Yes (pre-decision) | None |
| 13 | laterality | Medical and Treatment Factors | categorical | Yes (pre-decision) | None |
| 14 | patient_clinical_type | Medical and Treatment Factors | categorical | Yes (pre-decision; verified at intake) | Low — verify no post-decision relabeling |
| 15 | cost_of_treatment | Financial and Assistance Factors | numerical | Yes (pre-decision quotation) | None |
| 16 | assistance_type | Financial and Assistance Factors | categorical | Requires verification (intake request vs post-decision award) | FLAGGED: Potential target leakage if populated post-decision |
| 17 | certificate_of_indigency | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
| 18 | proof_of_income_employment | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
| 19 | government_id | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
| 20 | utility_bill_document | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
| 21 | referral_letter | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
| 22 | philhealth_document | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
| 23 | medical_record_diagnosis_treatment_plan | Eligibility Documentation and Certification | categorical | Yes (pre-decision submission) | None |
