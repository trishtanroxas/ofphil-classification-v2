# Chapter 4 — Statement of the Problem 1 (SOP 1) Results Summary

This summary presents verified descriptive findings from the **244 authentic corroborated institutional patient records** (`243` unique patients: `157` Eligible [64.34%] and `87` Ineligible [35.66%]) and the **final selected supporting document dataset** (`500` authentic and `500` synthetic images across 5 categories, reported separately). No synthetic patient records are mixed into patient descriptive statistics, and no model performance metrics are included.

## A. Demographic and Household Profile
- **Household Size** and **Number of Dependents** serve as the two demographic-household predictors retained in the final 12-predictor eligibility schema (Table `A_Demographic_Household`, `FIGURES/A_household_dependents_distribution.png`).
- Additional demographic fields (e.g., age, sex, marital status) are recorded for patient profiling but excluded from the parsimonious 12-predictor model.

## B. Socioeconomic and Employment Factors
- **Employment Status**, **Residence Status** (canonicalized: `Owned -> Owner`, `Renting/Rented -> Renter`), and **Housing Condition** capture livelihood stability and living conditions across all `244` authentic records (Table `B_Socioeconomic_Employment`, `FIGURES/B_socioeconomic_profile.png`).
- **Sectoral Membership** was excluded during the 16-to-12 feature reduction due to high missingness (`35.7%`).

## C. Medical and Treatment Factors
- **Disability Status**, **Diagnosis Severity**, **Type of Treatment or Surgery**, and **Laterality** (`OD`, `OS`, `OU`) represent the four structured clinical predictors retained in the final 12-predictor model (Table `C_Medical_Treatment`, `FIGURES/C_medical_treatment_profile.png`).

## D. Financial and Assistance Factors
- **Monthly Family Income**, **Monthly Household Obligations and Expenses**, and **Monthly Utility Expenses** represent the three financial predictors retained in the final 12-predictor model (Table `D_Financial_Assistance`, `FIGURES/D_financial_distributions_and_eligibility.png`).
- Ground-truth institutional eligibility labels comprise **157 Eligible (64.34%)** and **87 Ineligible (35.66%)** records. Post-decision financial fields (e.g., Approved Financial Assistance, Remaining Medical Expenses) are excluded from prediction to prevent target leakage.

## E. Social Worker Interview and Assessment Information
- Table `E_MSW_Interview_Assessment` summarizes the seven qualitative and institutional assessment fields captured during Medical Social Worker (MSW) intake (`Case Study Narrative`, `Patient Interview Responses`, `Socio-Economic Assessment`, `Assessment Notes`, `MSW Assessment Rating`, `Relevant MSW Findings`, and `Referring Source`), along with their exact completeness across the 244 authentic records.

## F. Eligibility Documentation and Certification
- Table `F_Documentation_Certification` and `FIGURES/F_supporting_documents_authentic_vs_synthetic.png` document the five institutional supporting document categories (`Government-Issued ID`, `Certificate of Indigency`, `Medical Certificate`, `Electricity Bill`, and `Water Bill`) and the eligibility-related fields extracted from each.
- Under the corrected final dataset configuration, **Government-Issued IDs** consist of **100 authentic images** and **100 synthetic images** (`200` total). Document image counts represent dataset images and do **not** represent unique patient counts or actual patient submissions.

## Feature Selection Matrix (31 Original -> 12 Final Predictors)
- `FEATURE_SELECTION_MATRIX.xlsx` documents all **31 panel-reviewed original features**, their data types, SOP 1 information categories, selection status, and inclusion/exclusion rationale, clearly identifying the **12 final selected predictors** (5 numerical, 7 categorical).
