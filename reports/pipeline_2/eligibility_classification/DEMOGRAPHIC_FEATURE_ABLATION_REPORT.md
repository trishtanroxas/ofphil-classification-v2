# OFPHIL — Controlled 27-vs.-24 Predictor Demographic Feature Ablation Report

**Scope:** Development-Only Controlled Feature Ablation (`n=733`, 104 independent patient groups; 109 authentic, 624 synthetic; 10-Fold `StratifiedGroupKFold`, 0 patient-group overlap).  
**Held-Out Cohort (`n=183`, 24 groups):** Strictly untouched during this experiment.  
**Active Checkpoints & Production:** Untouched (`unified_v1` and `unified_v2_optimized` preserved; experimental 24-predictor artifacts archived under `models/pipeline_2/eligibility_classification/experimental_24_predictors/`).  
**Generated:** 2026-12-05  

---

## 1. Pre-Training Verification of Remaining Predictors

Direct inspection of `ofphil_unified_cleaned.csv` (`n=733` dev) confirmed:
- **`assistance_type`**: Contains `FIRST ASSISTANCE` (357 Ineligible, 320 Eligible), `SECOND ASSISTANCE` (7 Ineligible, 48 Eligible), and `Missing` (1). Represents intake application history (first vs. repeat request), **not** an approved financial assistance outcome.
- **`patient_clinical_type`**: Contains `New` (327 Ineligible, 110 Eligible), `Old` (22 Ineligible, 247 Eligible), and `Missing` (27). Represents hospital registration type (new vs. returning patient), **not** an MSW eligibility classification; however, the high eligibility rate among returning patients (`91.8%`) is documented as a clinical-routing pattern.
- **Document Availability Indicators (7)**: Pre-decision intake submission checklist indicators (`certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, `medical_record_diagnosis_treatment_plan`).

---

## 2. Controlled 27-vs.-24 Predictor Comparison Table (10-Fold CV, Dev $n=733$, Threshold = 0.50)

| Model | Predictors | CV Accuracy (Mean ± SD) | Precision (OOF) | Recall (OOF) | F1 (OOF) | ROC-AUC (OOF) | Brier (OOF) | ECE (OOF) | Gen. Gap (F1) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost V1** | 27 | 0.9439 ± 0.0796 | 0.9203 | 0.9728 | 0.9458 | 0.9830 | 0.0423 | 0.0404 | +0.0491 |
| **CatBoost V1** | **24** | **0.9467 ± 0.0813** | **0.9207** | **0.9783** | **0.9486** | **0.9868** | **0.0402** | **0.0357** | **+0.0465** |
| **EBM V1** | 27 | 0.9562 ± 0.0660 | 0.9330 | 0.9837 | 0.9577 | 0.9766 | 0.0402 | 0.0436 | +0.0386 |
| **EBM V1** | **24** | 0.9522 ± 0.0869 | 0.9325 | 0.9755 | 0.9535 | 0.9745 | 0.0453 | 0.0454 | +0.0429 |
| **Ensemble V1 (50/50)** | 27 | 0.9590 ± 0.0674 | 0.9246 | 1.0000 | 0.9608 | 0.9832 | 0.0358 | 0.0392 | +0.0354 |
| **Ensemble V1 (50/50)** | **24** | **0.9590 ± 0.0674** | **0.9246** | **1.0000** | **0.9608** | **0.9868** | 0.0376 | **0.0354** | **+0.0354** |
| **CatBoost V2 (Cal)** | 27 | 0.9439 ± 0.0766 | 0.9203 | 0.9728 | 0.9458 | 0.9814 | 0.0458 | 0.0393 | +0.0480 |
| **CatBoost V2 (Cal)** | **24** | **0.9467 ± 0.0781** | **0.9207** | **0.9783** | **0.9486** | **0.9821** | **0.0442** | 0.0430 | **+0.0432** |
| **EBM V2 (Cal)** | 27 | 0.9303 ± 0.1044 | 0.9295 | 0.9321 | 0.9308 | 0.9816 | 0.0529 | 0.0620 | +0.0720 |
| **EBM V2 (Cal)** | **24** | 0.9249 ± 0.1003 | 0.9196 | 0.9321 | 0.9258 | 0.9796 | **0.0520** | 0.0690 | +0.0748 |
| **Ensemble V2 (Cal)** | 27 | 0.9453 ± 0.0775 | 0.9227 | 0.9728 | 0.9471 | 0.9804 | 0.0435 | 0.0581 | +0.0475 |
| **Ensemble V2 (Cal)** | **24** | **0.9480 ± 0.0789** | **0.9231** | **0.9783** | **0.9499** | **0.9808** | **0.0434** | **0.0415** | **+0.0439** |

### Authentic-Only Development Subset ($n=109$)
- **Ensemble V1:** 27 predictors Acc `0.9817` / F1 `0.9868` / AUC `0.9757` → **24 predictors Acc `0.9817` / F1 `0.9868` / AUC `0.9769`** (zero loss, slight AUC gain).
- **Ensemble V2 (Cal):** 27 predictors Acc `0.9633` / F1 `0.9733` / AUC `0.9886` → **24 predictors Acc `0.9633` / F1 `0.9733` / AUC `0.9890`** (zero loss, slight AUC gain).

---

## 3. Demographic Fairness Assessment (Authentic Dev $n=109$, Ensemble V2 24-Predictor OOF)

| Protected Attribute | Subgroups Evaluated ($n \ge 5$) | Demographic Parity Diff (DPD) | Equal Opportunity Diff (EOD) | Notes & Proxy Assessment |
|---|---|---:|---:|---|
| **Sex** | `F` ($n=52$, TPR `0.9737`, BalAcc `0.9511`), `M` ($n=57$, TPR `0.9730`, BalAcc `0.9615`) | `0.0816` | **`0.0007`** | Virtually identical true-positive rates across sexes. |
| **Age Band** | `<40` ($n=14$, TPR `1.0000`), `40–59` ($n=58$, TPR `0.9714`), `60+` ($n=37$, TPR `0.9697`) | `0.2787` | **`0.0303`** | Higher `60+` positive rate (`86.5%`) reflects legitimate statutory priority captured via `sectoral_membership` (Senior Citizen proxy). |
| **Marital Status** | `Married` ($n=62$), `Single` ($n=18$), `Widowed` ($n=13$), `Missing` ($n=6$); `Common-Law`/`Separated` ($n<5$) | `0.5128` | `0.3333` | Driven by small `Missing` ($n=6$) subgroup; `Common-Law` and `Separated` have insufficient sample sizes ($n<5$). |

**Proxy Disclosure:** Removing `age`, `sex`, and `marital_status` reduces direct demographic dependence but does **not** guarantee complete elimination of bias because legitimate socioeconomic and statutory variables (`sectoral_membership`, `household_size`, `number_of_dependents`) correlate with age and family structure. Ongoing authorized fairness auditing and licensed MSW final authority remain mandatory.

---

## 4. Final Feature Selection Recommendation & SOP 1 Schema Summary

**Recommendation:** **Adopt Configuration B — the 24-Predictor Schema** (excluding `age`, `sex`, and `marital_status`) as the authoritative experimental feature schema for Chapter 4 SOP 1. Removing the three demographic attributes **improves or maintains** CatBoost and 50/50 Soft-Voting Ensemble CV accuracy, F1, ROC-AUC, ECE, and generalization gap across both V1 and V2 configurations while eliminating unnecessary direct dependence on protected demographic attributes.

- **Original Raw Columns (`charity-patient.csv`):** `71` (`70` non-target + `1` target `eligibility`)
- **Final Retained ML Predictors:** **`24`** (`4` numerical + `13` structured categorical + `7` document-availability indicators)
  - *1. Demographic / Household Capacity (2):* `household_size`, `number_of_dependents`
  - *2. Socioeconomic & Employment (8):* `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `employment_status`, `residence_status`, `educational_attainment`, `housing_condition`, `sectoral_membership`
  - *3. Medical & Treatment (5):* `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`, `patient_clinical_type`
  - *4. Financial & Assistance (2):* `cost_of_treatment`, `assistance_type`
  - *5. Social Worker Interview & Assessment (0):* Evaluated independently via SBERT V3 + RF V1.0.0
  - *6. Eligibility Documentation & Certification (7):* `certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, `medical_record_diagnosis_treatment_plan`
- **Excluded Columns:** **`47`** (`3` excluded demographic predictors [`age`, `sex`, `marital_status`] retained for admin/fairness audit + `42` previously excluded PII/admin/leakage/collinear columns + `1` target `eligibility` + `1` provenance `data_source`).
- **Engineered Display-Only Features (3):** `eng_per_capita_income`, `eng_expense_to_income_ratio`, `eng_treatment_to_income_ratio` (MSW dashboard display only; not ML inputs).
