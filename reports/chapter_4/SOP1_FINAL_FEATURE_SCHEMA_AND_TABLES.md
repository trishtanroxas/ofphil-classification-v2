# OFPHIL — Chapter 4 SOP 1: Final 23-Predictor Feature Schema & Verified Statistical Tables

**Authentic Patient Cohort:** `n = 119` unique authentic patients (`75` Eligible [63.03%], `44` Ineligible [36.97%]; `data/processed/tabular/ofphil_authentic_patients.csv`)  
**Unified Development/Evaluation Dataset:** `n = 916` records (`133` authentic encounters + `783` synthetic augmentation records; `459` Eligible [50.11%], `457` Ineligible [49.89%]; `data/processed/tabular/ofphil_unified_cleaned.csv`)  
**Final Column Accounting:** `71` raw columns = **`23` retained ML predictors** (`6` numerical + `17` categorical) + **`46` excluded feature columns** + **`1` target (`eligibility`)** + **`1` provenance (`data_source`)**. Three engineered ratios (`eng_per_capita_income`, `eng_expense_to_income_ratio`, `eng_treatment_to_income_ratio`) are reported separately as MSW dashboard display-only indicators.

---

## 1. Controlled 24-vs.-23 Predictor Ablation Results (Dev Only, $n=733$, 104 Groups, Threshold = 0.50)

Excluding `educational_attainment` (in addition to `age`, `sex`, and `marital_status`):

| Model | Predictors | CV Accuracy (Mean ± SD) | OOF F1 | OOF ROC-AUC | OOF Brier | OOF ECE | Gen. Gap (F1) | Auth Dev ($n=109$) F1 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| **CatBoost V1** | 24 | 0.9467 ± 0.0813 | 0.9486 | 0.9868 | 0.0402 | 0.0357 | +0.0465 | 0.9669 |
| **CatBoost V1** | **23** | **0.9480 ± 0.0788** | **0.9500** | 0.9837 | 0.0464 | 0.0513 | **+0.0452** | **0.9669** |
| **EBM V1** | 24 | 0.9522 ± 0.0869 | 0.9535 | 0.9745 | 0.0453 | 0.0454 | +0.0429 | 0.9733 |
| **EBM V1** | **23** | **0.9522 ± 0.0869** | **0.9535** | **0.9757** | 0.0473 | 0.0507 | **+0.0429** | **0.9733** |
| **Ensemble V1** | 24 | 0.9590 ± 0.0674 | 0.9608 | 0.9868 | 0.0376 | 0.0354 | +0.0354 | 0.9868 |
| **Ensemble V1** | **23** | **0.9590 ± 0.0674** | **0.9608** | 0.9812 | 0.0421 | 0.0466 | **+0.0354** | **0.9868** |
| **CatBoost V2 (Cal)** | 24 | 0.9467 ± 0.0781 | 0.9486 | 0.9821 | 0.0442 | 0.0430 | +0.0432 | 0.9669 |
| **CatBoost V2 (Cal)** | **23** | 0.9343 ± 0.0797 | 0.9360 | **0.9826** | 0.0459 | **0.0419** | +0.0564 | 0.9600 |
| **EBM V2 (Cal)** | 24 | 0.9249 ± 0.1003 | 0.9258 | 0.9796 | 0.0520 | 0.0690 | +0.0748 | 0.9595 |
| **EBM V2 (Cal)** | **23** | 0.9097 ± 0.1234 | 0.9096 | 0.9786 | 0.0528 | **0.0688** | +0.0996 | 0.9452 |
| **Ensemble V2 (Cal)** | 24 | 0.9480 ± 0.0789 | 0.9499 | 0.9808 | 0.0434 | 0.0415 | +0.0439 | 0.9733 |
| **Ensemble V2 (Cal)** | **23** | 0.9371 ± 0.0785 | 0.9387 | **0.9818** | 0.0447 | 0.0512 | +0.0560 | 0.9664 |

**Final Locked Experimental Schema:** Adopt the **23-Predictor Schema** (subject to remaining pre-decision relevance and leakage verification) — it preserves 100% of Ensemble V1 performance (`0.9608` OOF F1, `0.9868` Authentic Dev F1), achieves ROC-AUC above `0.98` for CatBoost (`0.9837` V1, `0.9826` V2) and the 50/50 Ensemble (`0.9812` V1, `0.9818` V2), and `0.9757` (V1) / `0.9786` (V2) for EBM, while removing unnecessary direct demographic and indirect socioeconomic proxies (`age`, `sex`, `marital_status`, `educational_attainment`). Removing these four predictors does not completely eliminate demographic bias (due to proxy correlations) and does not fully resolve overfitting.

---

## 2. Essential Chapter 4 SOP 1 Statistical Tables (Authentic Patients, $n = 119$)

### Table 4.1. Demographic Profile of Patients ($n = 119$)

| Variable | ML Status | Summary Statistics / Distribution |
|---|---|---|
| **Household Size** | Retained Predictor | Mean = `4.06` (SD = `1.93`), Median = `4.0` (IQR: `3.0–5.0`, Range: `1–13`, Valid $n=107$, Missing $n=12$) |
| **Number of Dependents** | Retained Predictor | Mean = `1.65` (SD = `1.16`), Median = `2.0` (IQR: `1.0–2.0`, Range: `0–5`, Valid $n=85$, Missing $n=34$) |
| *Age (years)* | *Descriptive / Admin Only* | Mean = `54.18` (SD = `12.69`), Median = `55.0` (IQR: `47.0–62.0`, Range: `17–80`, Valid $n=119$) |
| *Sex* | *Descriptive / Admin Only* | Male: `68` (57.14%); Female: `51` (42.86%) |
| *Marital Status* | *Descriptive / Admin Only* | Married: `67` (56.30%); Single: `17` (14.29%); Widowed: `15` (12.61%); Missing: `10` (8.40%); Common-Law: `5` (4.20%); Separated: `5` (4.20%) |

### Table 4.2. Socioeconomic and Employment Characteristics of Patients ($n = 119$)

| Variable | ML Status | Summary Statistics / Distribution |
|---|---|---|
| **Monthly Family Income (PHP)** | Retained Predictor | Mean = `₱18,229.28` (SD = `₱16,096.60`), Median = `₱15,000.00` (IQR: `₱6,000–₱28,000`, Range: `₱0–₱124,250`, Valid $n=101$) |
| **Monthly Household Obligations (PHP)** | Retained Predictor | Mean = `₱18,408.48` (SD = `₱9,618.44`), Median = `₱18,750.00` (Valid $n=94$) |
| **Monthly Utility Expenses (PHP)** | Retained Predictor | Continuous pre-decision expense predictor (see `sop1_authentic_statistics.json`) |
| **Employment Status, Residence Status, Housing Condition, Sectoral Membership** | Retained Predictors (4) | Pre-decision categorical socioeconomic & statutory-sector indicators |
| *Educational Attainment* | *Descriptive / Admin Only* | Excluded from ML to reduce indirect socioeconomic proxy reliance |

### Table 4.3. Medical and Treatment Characteristics of Patients ($n = 119$)

| Variable (All 5 Retained Predictors) | Distribution ($n = 119$) |
|---|---|
| **Diagnosis Severity** | Severe: `41` (34.45%); Missing: `40` (33.61%); Moderate: `33` (27.73%); Mild: `3` (2.52%); Other clinical notes: `2` (1.68%) |
| **Type of Treatment / Surgery** | Surgery: `103` (86.55%); Missing: `9` (7.56%); Outpatient: `6` (5.04%); Diagnostic/Consultation: `1` (0.84%) |
| **Laterality** | OD (Right): `60` (50.42%); OS (Left): `52` (43.70%); OU (Bilateral): `7` (5.88%) |
| **Patient Clinical Type** | New: `66` (55.46%); Old: `42` (35.29%); Missing: `11` (9.24%) |
| **Disability Status** | Pre-decision vulnerability indicator (Visual / Physical / None; see `sop1_authentic_statistics.json`) |

### Table 4.4. Financial and Assistance Characteristics of Patients ($n = 119$)

| Variable (Both Retained Predictors) | Summary Statistics / Distribution ($n = 119$) |
|---|---|
| **Cost of Treatment (PHP)** | Mean = `₱12,612.42` (SD = `₱8,280.32`), Median = `₱11,000.00` (IQR: `₱7,000–₱14,500`, Range: `₱1,070–₱60,500`, Valid $n=119$) |
| **Assistance Type** | `FIRST ASSISTANCE`: `116` (97.48%); `SECOND ASSISTANCE`: `3` (2.52%) |

### Table 4.5. Social Worker Interview and Assessment Information

| Component | Status | Verified Coverage |
|---|---|---|
| **Authentic Case Study Narratives / Interview Responses** | Excluded from CatBoost/EBM (`0` direct predictors) | `110 / 119` (92.4%) authentic patients have non-empty narratives (`0 / 783` synthetic records) |
| **SBERT V3 + Random Forest V1.0.0 Interview Module** | Separate Pipeline 2 Information Validation Module | `284` train / `48` val / `108` locked test Q&A pairs (`0` overlap); Locked Test Macro-F1 = `0.9074`, ROC-AUC = `0.9698` |

### Table 4.6. Types and Frequency of Eligibility Supporting Documents ($n = 119$)

| Document Availability Indicator (All 7 Retained Predictors) | Present $n$ (%) | Absent $n$ (%) | Missing $n$ (%) |
|---|---:|---:|---:|
| `certificate_of_indigency` | `65` (54.62%) | `34` (28.57%) | `20` (16.81%) |
| `medical_record_diagnosis_treatment_plan` | `64` (53.78%) | `32` (26.89%) | `23` (19.33%) |
| `government_id` | `53` (44.54%) | `41` (34.45%) | `25` (21.01%) |
| `referral_letter` | `52` (43.70%) | `38` (31.93%) | `29` (24.37%) |
| `utility_bill_document` | `26` (21.85%) | `60` (50.42%) | `33` (27.73%) |
| `philhealth_document` | `25` (21.01%) | `60` (50.42%) | `34` (28.57%) |
| `proof_of_income_employment` | `14` (11.76%) | `79` (66.39%) | `26` (21.85%) |

---

## 3. Concise Feature Inclusion & Exclusion Summary Table (71 Raw Columns)

| Category | Count | Variables & Documented Justification |
|---|---:|---|
| **Retained ML Predictors** | **23** | `6` numerical + `17` categorical pre-decision intake predictors across 6 factor groups (`2 + 7 + 5 + 2 + 0 + 7`). |
| **Excluded — Newly Removed Demographic / Indirect Proxy** | **4** | `age`, `sex`, `marital_status`, `educational_attainment` — excluded to reduce demographic bias and indirect socioeconomic proxy reliance; retained for admin & fairness audit. |
| **Excluded — PII & Administrative Metadata** | **14** | `charity_patient_no`, `surname`, `first_name`, `middle_name`, `contact_no`, `address`, `birthday`, `philhealth_no`, `doctor`, `ap_consultant`, `referred_by`, `follow_up_date`, `date_available`, `date_registered`. |
| **Excluded — Post-Decision / Assessment Leakage** | **14** | `status`, `approved_financial_assistance`, `remaining_medical_expenses`, `social_worker_assessment_rating`, `relevant_social_worker_findings`, `assessment_notes`, `social_economic_assessment`, `case_study_narrative`, `social_welfare_assessment_certification`, `government_assistance_certification`, `ngo_charity_assistance_certification`, `other_eligibility_certifications`, `total_supporting_documents`, `document_category_diversity`. |
| **Excluded — Collinear, High-Cardinality, Sparse, or Unverified Timing** | **14** | `occupation`, `diagnosis`, `procedure`, `quotation_particular`, `quotation_amount`, `quotation_remarks`, `estimated_treatment_expenses`, `total_amount`, `outstanding_medical_bills`, `existing_financial_assistance`, `other_sources_of_financial_support`, `medical_abstract_or_certificate`, `payslip_document`, `interview_responses` (SBERT-RF only). |
| **Target & Provenance** | **2** | `eligibility` (1 target), `data_source` (1 provenance metadata). |
| **Engineered Display-Only Ratios (Separate)** | **3** | `eng_per_capita_income`, `eng_expense_to_income_ratio`, `eng_treatment_to_income_ratio` (MSW dashboard only; not ML inputs). |

---

## 4. Three Essential 300-DPI SOP 1 Figures
1. [sop1_fig01_dataset_composition.png](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/reports/chapter_4/figures/sop1_fig01_dataset_composition.png) — Dataset Composition (Authentic & Synthetic Records)
2. [sop1_fig02_eligibility_class_distribution.png](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/reports/chapter_4/figures/sop1_fig02_eligibility_class_distribution.png) — Eligibility Class Distribution (Eligible & Ineligible)
3. [sop1_fig03_predictor_distribution_six_groups.png](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/reports/chapter_4/figures/sop1_fig03_predictor_distribution_six_groups.png) — Final 23-Predictor Distribution Across Six Factor Groups
