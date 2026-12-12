# Institutional Eligibility Criteria

## 1. Verified Financial & Socioeconomic Criteria (Official / Implemented in `classification_service.py`)
- **Monthly Per Capita Income (PSA-aligned):** `PCPT_REFERENCE = PHP 3,368.40` (Family of 5 = `PHP 16,842.00`). Brackets: `INDIGENT` (≤ `PHP 4,715.76`), `B1` (`PHP 4,715.77–6,063.12`), `B2` (`PHP 6,063.13–7,410.48`), `CAPACITATED` (> `PHP 7,410.48`). *(Classification: Verified system implementation from user-supplied OFPHIL reference rubrics; formal institutional memo pending.)*
- **Monthly Family Income, Household Size, Dependents, Obligations & Utility Expenses:** Collected at intake to compute per-capita capacity and catastrophic health expenditure relative to `cost_of_treatment`.
- **Employment, Residence, Housing Condition, Sectoral Membership (Senior/PWD/Indigent/4Ps), & Disability Status:** Pre-decision socioeconomic vulnerability indicators.
- **Clinical & Treatment Criteria:** `diagnosis_severity`, `type_of_treatment_surgery`, `laterality` (OD/OS/OU), `patient_clinical_type`, and pre-decision `assistance_type` (`FIRST`/`SECOND`/`THIRD ASSISTANCE`).

## 2. Distinction: Official vs. Researcher-Defined vs. Model-Derived
- **Official / Institutional:** Financial brackets, DOH-PIE Severity/Coping 1–6 scale, MSW disbursement & disapproval records.
- **Researcher-Defined:** Exact 16-predictor ML schema, fold-isolated preprocessing, and 244-record completeness-ranked selection.
- **Model-Derived:** `monthly_family_income` univariate AUC `0.9720`, `monthly_utility_expenses` AUC `0.9170`, and 100%-eligible subgroups (`Unemployed`, `Wood / Light Materials`, `Informal Settler`, `Disability = Yes`).
