# OFPHIL Medical Social Worker (MSW) — Patient Eligibility Criteria & Label Validation Form

**Institution:** Operation Eyesight / OFPHIL Charity Eye Clinic (Medical Social Services)  
**Purpose:** Formal institutional confirmation of charity eligibility criteria, supporting documentary requirements, and historical outcome label definitions for the OFPHIL Thesis (Pipeline 2 — Patient Eligibility Classification).  
**Status:** **PENDING INSTITUTIONAL SIGN-OFF** *(No thresholds, income brackets, or policies are pre-filled as approved.)*

---

## Section A: Verification of Charity Eligibility Criteria

*Instructions for MSW: Please review each criterion observed from OFPHIL intake records, mark **Confirmed / Needs Correction / Not Applicable**, and write any official institutional basis, threshold, or correction in the Remarks column.*

| # | Eligibility Criterion | Observed Basis (Intake Schema) | Required Supporting Evidence | Applicable Dataset Features (Final 16-Feat) | MSW Confirmation | MSW Corrections / Remarks |
|---|---|---|---|---|---|---|
| 1 | **Financial Capacity & Household Burden** | Household income, obligations, utility expenses, household size, dependents, employment | Proof of Income / Employment, Utility Bills | `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `household_size`, `number_of_dependents`, `employment_status` | `[ ] Confirmed` `[ ] Revise` `[ ] N/A` | |
| 2 | **Treatment Cost vs. Ability to Pay** | Estimated procedure/surgery cost relative to household financial capacity | Medical Record / Treatment Plan / Quotation | `cost_of_treatment`, `type_of_treatment_surgery`, `assistance_type` | `[ ] Confirmed` `[ ] Revise` `[ ] N/A` | |
| 3 | **Clinical Urgency & Ophthalmic Need** | Ophthalmic diagnosis severity, laterality (unilateral/bilateral), clinical patient type | Medical Certificate / Ophthalmologist Assessment | `diagnosis_severity`, `laterality`, `patient_clinical_type` | `[ ] Confirmed` `[ ] Revise` `[ ] N/A` | |
| 4 | **Socioeconomic & Sectoral Vulnerability** | Residence/housing condition, priority sector membership (Indigent, Senior, PWD, Solo Parent), disability status | Certificate of Indigency, Gov ID, PWD/Senior ID | `residence_status`, `housing_condition`, `sectoral_membership`, `disability_status` | `[ ] Confirmed` `[ ] Revise` `[ ] N/A` | |
| 5 | **Documentary Completeness (Workflow Hold Policy)** | Presence/authenticity of supporting documents (excluded from 16-feat financial ML so missing docs do not auto-deny) | Certificate of Indigency, Proof of Income, Gov ID, Utility Bill, Referral Letter, PhilHealth, Medical Record | Handled separately in Pipeline 1 (`Pending / Resubmission Required`) | `[ ] Confirmed` `[ ] Revise` `[ ] N/A` | |

---

## Section B: Verification of OFPHIL Financial & DOH-PIE MSW Classification Tiers

*Reference implemented in `backend/app/services/classification_service.py` (PCPT Reference = `₱3,368.40` / Family of 5 = `₱16,842.00`; DOH-PIE 6-level Severity & Coping rubrics `1.0–6.0`). Please confirm or revise each tier:*

| Classification Tier | Monthly Per Capita Income (PHP) | MSW Scoring Thresholds (DOH-PIE) | MSW Confirmation | MSW Corrections / Remarks |
|---|---|---|---|---|
| **`INDIGENT`** | `≤ ₱4,715.76` | Severity `≥ 3.8`, Coping `≥ 3.8`, Risk `≥ 65.0`, Init Income `≤ ₱14,000.00` | `[ ] Confirmed` `[ ] Revise` | |
| **`FINANCIALLY_INCAPACITATED_B1`** | `₱4,715.77 – ₱6,063.12` | Severity `≥ 2.8`, Coping `≥ 2.8`, Risk `≥ 45.0` | `[ ] Confirmed` `[ ] Revise` | |
| **`FINANCIALLY_INCAPACITATED_B2`** | `₱6,063.13 – ₱7,410.48` | Risk `≥ 30.0`, Init Income `≤ ₱25,000.00` | `[ ] Confirmed` `[ ] Revise` | |
| **`FINANCIALLY_CAPACITATED`** | `> ₱7,410.48` | Below all indigent / incapacitated thresholds | `[ ] Confirmed` `[ ] Revise` | |

---

## Section C: Verification of Official Outcome / Status Definitions

*Please confirm the exact institutional meaning of each historical status label and how it maps to binary Charity Eligibility (`ELIGIBLE` vs. `INELIGIBLE` vs. `SEPARATE CATEGORY`):*

| Original Status Label | Observed Meaning in Historical Registry | Institutional Classification (Check One) | MSW Clarification / Official Definition |
|---|---|---|---|
| **`CHARITY` / `FIRST-TIME` / `APPROVED`** | Patient approved for charity eye care assistance | `[ ] Eligible` `[ ] Ineligible` `[ ] Other` | |
| **`PROMISSORY`** | Patient placed on promissory-note payment arrangement | `[ ] Eligible` `[ ] Ineligible` `[ ] Payment Arrangement (Separate)` | |
| **`MAX`** | Patient reached maximum charity assistance cap/limit | `[ ] Eligible` `[ ] Ineligible` `[ ] Admin Cap (Separate)` | |
| **`DISAPPROVED`** | Patient denied charity assistance | `[ ] Eligible` `[ ] Ineligible` `[ ] Other` | |
| **`PENDING`** | Unadjudicated / incomplete screening (`88` excluded from ML) | `[ ] Exclude Until Adjudicated` `[ ] Other` | |

---

## Section C: Institutional Validation & Sign-Off

- **Validated By (Name & Title):** ___________________________________________________
- **License / PRC No. (if applicable):** ______________________________________________
- **Department / Clinic:** ___________________________________________________________
- **Signature & Date:** _____________________________________________________________
