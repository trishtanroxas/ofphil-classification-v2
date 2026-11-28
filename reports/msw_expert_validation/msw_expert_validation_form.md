# Subject Matter Expert (RSW) Validation & Certification Form
**Study Title:** *A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*  
**Validation Scope:** Face-Validity, Clinical Realism, and Socioeconomic Label Agreement Audit of Calibrated Synthetic Tabular Patient Profiles ($n = 25$ Stratified Sample from $N = 1,000$ Synthetic Cohort)

---

## I. Evaluator Information
- **Name of Evaluator:** `____________________________________________________`
- **Position / Designation:** `____________________________________________________`
- **Institution / Affiliation:** `____________________________________________________`
- **PRC Registered Social Worker (RSW) License No.:** `__________________________`
- **Years of Medical Social Work Experience:** `_________________________________`
- **Date of Review:** `____________________________________________________`

---

## II. Instructions for the Registered Social Worker (RSW)
1. Review the accompanying spreadsheet **`msw_synthetic_validation_sample_25_blind.xlsx`** containing **25 de-identified synthetic ophthalmology charity applicant profiles** (`SYN-VAL-01` to `SYN-VAL-25`).
2. For each case in the spreadsheet:
   - Rate **Profile Realism (`1` to `5`)**: Do the household composition, occupation, monthly income, living expenses, and eye procedure cost resemble plausible Filipino charity intake cases?
   - Record your **Independent Eligibility Judgment (`ELIGIBLE` or `INELIGIBLE`)** based on standard Medical Social Work / DOH-PIE / OFPHIL financial capacity assessment practice.
3. Complete the overall **Domain Face-Validity Rubric** below using the 5-point Likert scale:
   - **5** – Strongly Agree (Highly Realistic / Clinically Sound)
   - **4** – Agree (Realistic with Minor Acceptable Variation)
   - **3** – Neutral / Moderately Realistic
   - **2** – Disagree (Requires Adjustment)
   - **1** – Strongly Disagree (Unrealistic)

---

## III. Overall Synthetic Dataset Face-Validity Rubric

| Item # | Evaluation Criterion | Rating (1–5) | RSW Comments / Observations |
| :---: | :--- | :---: | :--- |
| **1** | **Socioeconomic Plausibility:** Household sizes, dependents, occupations, monthly family incomes, and monthly living/utility obligations reflect realistic Filipino household profiles seen in hospital intake. | `[   ]` | |
| **2** | **Clinical & Procedure Cost Alignment:** Ophthalmology diagnoses (e.g., Senile Cataract, Proliferative Diabetic Retinopathy, Glaucoma), planned interventions, and procedure estimates (PHP) are realistic. | `[   ]` | |
| **3** | **Borderline / Gray-Zone Representation:** Moderate-income households facing high surgical costs or multiple dependents realistically capture nuanced MSW casework trade-offs rather than trivial cutoffs. | `[   ]` | |
| **4** | **Intake Narrative & Interview Coherence:** Case study narratives and Taglish/English interview summaries align logically with the structured financial and household fields. | `[   ]` | |
| **5** | **Privacy & De-Identification Integrity:** Profiles contain no real patient identities or confidential personal records and are safe for academic machine learning experimentation. | `[   ]` | |
| — | **Overall Mean Face-Validity Score (out of 5.00):** | **`[     ]`** | |

---

## IV. Inter-Rater Label Agreement Summary *(To be computed upon return of Blind Review Sheet)*
- **Sample Size Reviewed ($n$):** `25` synthetic patient profiles (`13` Eligible, `12` Ineligible; blind order)
- **Observed RSW–Dataset Percent Agreement (%):** `____________ %`
- **Cohen's Kappa Coefficient ($\kappa$):** `____________` *(Target: $\kappa \ge 0.70$ Substantial Agreement)*

---

## V. Certification & Attestation
I hereby certify that I have independently reviewed the sampled synthetic patient intake profiles and generation criteria for the above-titled thesis research. Based on my professional judgment as a Registered Social Worker, the synthetic patient profiles demonstrate acceptable clinical and socioeconomic realism for academic machine learning evaluation and decision-support prototyping.

<br>

`____________________________________________________`  
**Signature over Printed Name of Evaluator (RSW)**  
PRC License No.: `_______________________`  
Date Signed: `___________________________`

