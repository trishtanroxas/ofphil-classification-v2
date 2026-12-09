# Chapter 4 — Results and Discussion (SOP 1 Draft)

## 4.1 Eligibility-Related Information Identified and Processed (SOP 1)

To address Statement of the Problem 1, patient intake records, social worker assessments, and supporting document indicators from the OFPHIL charity patient dataset were audited, cleaned, and organized into six information categories. The verified dataset comprises **119 unique authentic patients** (representing **133 authentic patient encounters**) supplemented by **783 synthetic augmentation records** for model training, yielding a unified dataset of **916 records** (459 Eligible, 50.11%; 457 Ineligible, 49.89%), as summarized in Table 4.1 and illustrated in Figures 4.1 and 4.2. All descriptive analyses of patient characteristics are anchored strictly on the authentic patient population (`n = 119`).

### A. Demographic Profile
Six demographic attributes were examined (Table 4.2). Following demographic ablation and fairness review, `household_size` and `number_of_dependents` were retained as direct indicators of household dependency load, whereas `age`, `sex`, `marital_status`, and `educational_attainment` were excluded from the final 23-predictor eligibility schema to reduce demographic bias and redundancy.

### B. Socioeconomic and Employment Factors
Seven socioeconomic variables—`monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `employment_status`, `residence_status`, `housing_condition`, and `sectoral_membership`—were retained (Table 4.3). Together, these capture household cash flow, fixed obligations, housing security, and statutory priority group membership.

### C. Medical and Treatment Factors
Five clinical variables (`disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`, and `patient_clinical_type`) were verified as pre-decision intake attributes and retained (Table 4.4) to represent clinical urgency and procedural complexity.

### D. Financial and Assistance Factors
Two financial variables (`cost_of_treatment` and `assistance_type`) were retained (Table 4.5). While `cost_of_treatment` reflects pre-decision clinical quotations, `assistance_type` is flagged for strict governance to ensure it represents pre-decision requested assistance rather than a post-decision award.

### E. Social Worker Interview and Assessment Information
A total of `110` de-identified interview records (`ofphil_interview_pii_masked.csv`) were verified for Pipeline 2 Stage 01 semantic relevance and consistency validation via SBERT and Random Forest (Table 4.6). These interview signals serve as validation evidence and are kept distinct from the 23 tabular eligibility predictors.

### F. Eligibility Documentation and Certification
Seven documentary indicators—`certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, and `medical_record_diagnosis_treatment_plan`—were retained (Table 4.7), explicitly distinguishing absent documents from missing/unrecorded entries.

### Final Feature Selection Summary
As detailed in Table 4.8 and Figure 4.3, **23 pre-decision predictors** were retained across five tabular categories, while PII, administrative identifiers, post-decision outcomes (`approved_financial_assistance`, `remaining_medical_expenses`), and unstructured narratives were excluded.
