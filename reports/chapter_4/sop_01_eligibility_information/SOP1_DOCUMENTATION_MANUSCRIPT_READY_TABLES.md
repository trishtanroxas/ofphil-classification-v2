# Chapter 4, SOP 1, Section F — Manuscript-Ready Tables

## Table 4.x. Supporting Document Dataset Distribution (Pipeline 1, ResNet-50 Final V3; $N = 1,254$ Document Images)

| Document Category | Authentic | Synthetic | Total | Percentage |
|---|---:|---:|---:|---:|
| Government-issued ID (`government_id`) | 221 | 283 | 504 | 40.19% |
| Medical Certificate (`medical_certificate`) | 100 | 99 | 199 | 15.87% |
| Certificate of Indigency (`certificate_of_indigency`) | 100 | 97 | 197 | 15.71% |
| Electricity Bill (`electricity_bill`) | 100 | 80 | 180 | 14.35% |
| Water Bill (`water_bill`) | 74 | 100 | 174 | 13.88% |
| **Total** | **595** | **659** | **1,254** | **100.00%** |

*Note: Denominator is $N = 1,254$ document images in the locked Pipeline 1 Stage 1 manifest (`manifest_final_v2_balanced_locked.csv`: 878 training [719 after class-balanced training subsampling of `government_id`], 171 validation, and 205 testing images). Authentic images account for 47.45% ($n = 595$) and synthetically manipulated images account for 52.55% ($n = 659$).*

**Academic Interpretation:**  
The Pipeline 1 supporting document corpus comprises 1,254 document images spanning five operational categories required for OFPHIL patient intake verification. Government-issued IDs represent the largest class (40.19%, $n = 504$) due to multiple Philippine ID subtypes, whereas the four supporting paper document categories—medical certificates (15.87%), certificates of indigency (15.71%), electricity bills (14.35%), and water bills (13.88%)—are balanced between 174 and 199 images each. Across the corpus, authentic ($n = 595$) and synthetically manipulated ($n = 659$) specimens are nearly balanced to support downstream Stage 4A/4B authenticity modeling.

---

## Table 4.x. Eligibility Documentation and Certification Information

| Supporting Document | Information Identified | Purpose in the Framework |
|---|---|---|
| **Government-issued ID** *(Pipeline 1 & 2)* | Full name, date of birth, residential address, ID number, ID type, photograph, signature | Identity verification, demographic cross-checking, and Stage 4A ID forgery assessment |
| **Certificate of Indigency** *(Pipeline 1 & 2)* | Applicant name, barangay/municipality, issuance date, official signature, barangay seal/stamp | Socioeconomic indigence certification and Stage 4B document manipulation assessment |
| **Electricity Bill** *(Pipeline 1; consolidated in Pipeline 2)* | Account holder name, service address, billing period, utility amount due, provider logo | Proof of residency, household utility-expense verification, and Stage 4B manipulation assessment |
| **Water Bill** *(Pipeline 1; consolidated in Pipeline 2)* | Account holder name, service address, billing period, water charges, utility provider logo | Proof of residency, household utility-expense verification, and Stage 4B manipulation assessment |
| **Medical Certificate** *(Pipeline 1; corresponds to medical record in Pipeline 2)* | Patient name, clinical diagnosis, treatment/procedure recommendation, physician signature, clinic stamp | Clinical eligibility verification and Stage 4B document manipulation assessment |
| **Proof of Income / Employment** *(Pipeline 2 structured indicator only)* | Intake availability status (`Present` / `Absent` / `Unknown`) | Socioeconomic intake completeness predictor in Pipeline 2 eligibility classification |
| **Referral Letter** *(Pipeline 2 structured indicator only)* | Intake availability status (`Present` / `Absent` / `Unknown`) | Clinical referral intake completeness predictor in Pipeline 2 eligibility classification |
| **PhilHealth Document** *(Pipeline 2 structured indicator only)* | Intake availability status (`Present` / `Absent` / `Unknown`) | Health insurance coverage documentation predictor in Pipeline 2 eligibility classification |

**Academic Interpretation:**  
Within the two-pipeline OFPHIL architecture, Pipeline 1 performs computer-vision classification, OCR extraction, element localization, and visual authenticity assessment on five digitized document classes, whereas Pipeline 2 incorporates seven pre-determination structured document availability indicators recorded during social-worker intake. Distinguishing document *availability* (whether a patient submitted a document) from document *authenticity* (whether a digitized image is genuine or manipulated) ensures methodological transparency and avoids conflating structured intake checklists with image-based verification.

---

## Table 4.x. Document Availability Indicators for Eligibility Classification (Pipeline 2 Authentic Cohort; $N = 119$ Patients)

| Selected Predictor | Present ($n$) | Absent ($n$) | Unknown ($n$) |
|---|---:|---:|---:|
| `certificate_of_indigency` | 65 (54.62%) | 34 (28.57%) | 20 (16.81%) |
| `medical_record_diagnosis_treatment_plan` | 64 (53.78%) | 32 (26.89%) | 23 (19.33%) |
| `government_id` | 53 (44.54%) | 41 (34.45%) | 25 (21.01%) |
| `referral_letter` | 52 (43.70%) | 38 (31.93%) | 29 (24.37%) |
| `utility_bill_document` | 26 (21.85%) | 60 (50.42%) | 33 (27.73%) |
| `philhealth_document` | 25 (21.01%) | 60 (50.42%) | 34 (28.57%) |
| `proof_of_income_employment` | 14 (11.76%) | 79 (66.39%) | 26 (21.85%) |

*Note: Denominator is $N = 119$ authentic patients in `data/processed/tabular/ofphil_authentic_patients.csv`. All seven indicators are retained in the 23-predictor schema consumed by CatBoost, EBM, and the Soft-Voting Ensemble.*

**Academic Interpretation:**  
Among the 119 authentic OFPHIL patients, certificates of indigency ($n = 65$, 54.62%) and medical records/diagnosis-treatment plans ($n = 64$, 53.78%) were the most frequently submitted supporting documents, followed by government-issued IDs ($n = 53$, 44.54%) and referral letters ($n = 52$, 43.70%). Conversely, proof of income/employment ($n = 14$, 11.76%), PhilHealth documents ($n = 25$, 21.01%), and utility bills ($n = 26$, 21.85%) were predominantly absent or unrecorded, reflecting the informal-sector and low-income socioeconomic profile of the patient population. All seven indicators capture pre-determination intake availability rather than post-decision outcomes, mitigating direct target leakage.
