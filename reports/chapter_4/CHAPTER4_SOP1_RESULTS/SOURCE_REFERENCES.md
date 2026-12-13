# Source References, Calculation Methods, and Limitations (Chapter 4 — SOP 1)

## 1. Authentic Patient Dataset Source
- **File:** `data/raw/tabular/samples/charity-patient.csv`
- **SHA-256:** `df1946726943c06d9bf7a8753f6b2d90a80b5f004bbc548f5edd25b2d0e95f3f`
- **Verified Record Count:** `244` corroborated authentic institutional patient records (`243` unique patient groups)
- **Verified Class Distribution:** `157` Eligible (`64.34%`), `87` Ineligible (`35.66%`)
- **Privacy Safeguard:** Zero raw patient rows, names, contact numbers, addresses, or personal identifiers are exported in `CHAPTER4_SOP1_RESULTS.zip`.

## 2. Final Feature Selection Reference
- **Frozen Configuration:** `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`
- **Selected 12 Predictors:** 5 Numerical (`household_size`, `number_of_dependents`, `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`) + 7 Categorical (`employment_status`, `residence_status`, `housing_condition`, `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`).
- **Excluded vs. 16-Predictor Schema (4):** `assistance_type`, `patient_clinical_type`, `cost_of_treatment` (unverified pre-decision timestamps), and `sectoral_membership` (`35.7%` missingness).

## 3. Supporting Document Dataset Source & Government ID Correction
- **Raw Supporting Document Directory:** `data/raw/supporting document/physical/`
- **Authentic Supporting Documents (Final Selected):** `500` images total (`100` Government-Issued ID, `100` Certificate of Indigency, `100` Medical Certificate, `100` Electricity Bill, `100` Water Bill).
- **Synthetic Supporting Documents (Reported Separately):** `500` images total (`100` per category).
- **Government-Issued ID Dataset:** `100` authentic images and `100` synthetic images (`200` total).

## 4. Calculation Methods
- **Numerical Variables:** Mean, median, sample standard deviation (`ddof = 1`), minimum, and maximum computed strictly on non-missing authentic records; missing counts and percentages reported against `N = 244`.
- **Categorical Variables:** Frequencies and percentages computed against `N = 244` (including explicit `Missing / Not Recorded` counts). `residence_status` canonicalizes `Owned -> Owner` and `Renting`/`Rented -> Renter` to match the frozen preprocessing configuration.

## 5. Limitations
1. Descriptive statistics reflect the `244` corroborated institutional patient records and do not generalize beyond OFPHIL's charity intake population.
2. Document image counts (`500` authentic, `500` synthetic) represent the curated vision dataset and must not be interpreted as unique patients or matched patient submissions.
3. This package is strictly descriptive for SOP 1 and intentionally omits all model performance metrics, ROC/PR curves, SHAP plots, and held-out test evaluations.
