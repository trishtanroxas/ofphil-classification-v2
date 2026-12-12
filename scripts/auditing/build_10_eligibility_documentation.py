"""Generate all 16 required files in reports/10_ELIGIBILITY_CRITERIA_AND_SCREENING_DOCUMENTATION/
from actual verified repository artifacts (read-only on models, datasets, and source code; zero PII).
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/10_ELIGIBILITY_CRITERIA_AND_SCREENING_DOCUMENTATION"
OUT.mkdir(parents=True, exist_ok=True)

fdict = pd.read_csv(ROOT / "reports/pipeline_2/OFPHIL_SOP1_FEATURE_DICTIONARY.csv")
iq = pd.read_csv(ROOT / "data/raw/tabular/samples/interview-qna-dataset.csv")

# 1. FINAL_16_FEATURE_MATRIX.csv
f16 = fdict.copy()
f16["inclusion_justification"] = "Confirmed pre-decision socioeconomic or clinical predictor aligned with SOP 1 and panel recommendations."
f16["institutional_basis"] = f16["feature_name"].apply(
    lambda c: "OFPHIL Financial Rubric / Intake Form" if c in (
        "household_size", "number_of_dependents", "monthly_family_income",
        "monthly_household_obligations_expenses", "monthly_utility_expenses",
        "employment_status", "residence_status", "housing_condition", "sectoral_membership"
    ) else "OFPHIL Clinical Quotation / Ophthalmology Assessment"
)
f16["missing_value_handling"] = f16["feature_name"].apply(
    lambda c: "Unknown / Not Recorded (fold-isolated; 35.66% missing, not 'None')" if c == "sectoral_membership"
    else ("Unknown / Missing (fold-isolated)" if c in ("diagnosis_severity", "disability_status", "housing_condition")
          else "0% missing; defensive fold-isolated median/mode imputation")
)
f16["potential_bias"] = f16["feature_name"].apply(
    lambda c: "Strong age proxy (Eta=0.8229 via Senior Citizen statutory >=60)" if c == "sectoral_membership"
    else ("High collinearity with household_size/dependents (r=0.887)" if c in ("household_size", "number_of_dependents")
          else ("High univariate separation (AUC=0.9720) & spectrum bias" if c == "monthly_family_income"
                else ("Potential partial overlap with household obligations (r=0.2211)" if c == "monthly_utility_expenses"
                      else "Small rare categories (n<10) in some levels")))
)
f16["supporting_repository_evidence"] = "reports/pipeline_2/OFPHIL_SOP1_FEATURE_DICTIONARY.csv; scripts/training/train_pipeline2_partb_fresh_5models.py"
f16.to_csv(OUT / "FINAL_16_FEATURE_MATRIX.csv", index=False)

# 2. HISTORICAL_FEATURE_SELECTION_MATRIX.csv
hist_rows = [
    ("31-feature legacy raw extract", 31, "Initial exploratory socioeconomic + demographic + administrative columns", "Superseded — included PII, demographics, and administrative status leakage", "reports/chapter_4/sop_01_eligibility_information/"),
    ("23-predictor intermediate draft", 23, "Included age, sex, marital_status, educational_attainment, and legacy derived fields", "Superseded — panel/fairness review removed demographics from predictors", "reports/pipeline_2/PIPELINE2_PARTB_SOP1_PANEL_COMPLIANCE_REPORT.md"),
    ("16-predictor finalized schema", 16, "6 numerical + 10 categorical strictly pre-decision predictors", "ACTIVE & FROZEN — zero PII, zero administrative status, zero post-decision fields", "reports/pipeline_2/OFPHIL_SOP1_FEATURE_DICTIONARY.csv"),
]
pd.DataFrame(hist_rows, columns=["configuration", "feature_count", "included_scope", "status_and_exclusion_rationale", "source_evidence"]).to_csv(
    OUT / "HISTORICAL_FEATURE_SELECTION_MATRIX.csv", index=False
)

# 3. PATIENT_INTERVIEW_QUESTIONNAIRE.csv (actual questions by category & language from interview-qna-dataset.csv)
q_rows = []
for idx, (cat, grp) in enumerate(iq.groupby("question_category", sort=True), start=1):
    en_q = grp[grp["language"].str.lower().str.contains("en", na=False)]["question"].dropna().head(1).tolist()
    fil_q = grp[grp["language"].str.lower().str.contains("fil|tl|tagalog", na=False)]["question"].dropna().head(1).tolist()
    tag_q = grp[grp["language"].str.lower().str.contains("taglish", na=False)]["question"].dropna().head(1).tolist()
    sample_q = grp["question"].dropna().head(1).tolist()
    q_rows.append({
        "question_id": f"QCAT_{idx:02d}",
        "assessment_category": cat,
        "sample_question_primary": sample_q[0] if sample_q else "",
        "english_version": en_q[0] if en_q else "",
        "filipino_version": fil_q[0] if fil_q else "",
        "taglish_version": tag_q[0] if tag_q else "",
        "unique_question_templates": int(grp["question"].nunique()),
        "related_eligibility_predictor": cat if cat in set(fdict["feature_name"]) else "Cross-field / contextual verification",
        "validation_and_consistency_procedure": "SBERT semantic similarity + 4-feature Random Forest consistency classifier (relevance, completeness, cross-field agreement, clarification resolution)",
        "source_evidence": "data/raw/tabular/samples/interview-qna-dataset.csv",
    })
pd.DataFrame(q_rows).to_csv(OUT / "PATIENT_INTERVIEW_QUESTIONNAIRE.csv", index=False)

# 4. SUPPORTING_DOCUMENT_REQUIREMENTS_MATRIX.csv
doc_rows = [
    ("Government-Issued Valid ID", "Required", "Identity & sectoral verification (Senior/PWD/Indigent)", "Full name, DOB, address, ID number", "sectoral_membership; identity", "Stage 1 ResNet-50 + Stage 2 PaddleOCR + Stage 3 YOLO11s-Seg V5 + Stage 4 EfficientNetV2-S", "Flagged for MSW manual check; cannot auto-reject", "Cannot verify against national civil registry APIs"),
    ("Barangay Certificate of Indigency", "Required (Charity)", "Attests low-income / indigent household status", "Patient name, barangay, indigency attestation, official seal & signature", "Financial capacity / indigency", "Stage 1–4 full Pipeline 1 screening (seal/signature/logo via YOLO V5)", "Flagged as incomplete documentary dossier for MSW", "Automated seal detection has lowest recall on faded stamps"),
    ("Medical Certificate / Eye Exam Record", "Required", "Confirms ophthalmic diagnosis, laterality, & surgical urgency", "Diagnosis, OD/OS/OU laterality, severity, physician signature", "diagnosis_severity; laterality; type_of_treatment_surgery", "Stage 1–4 full Pipeline 1 screening", "Required before clinical quotation & MSW subsidy endorsement", "Handwritten physician notes have 49.69% Norm CA (Official Pretrained)"),
    ("Utility Bills (Meralco / Maynilad)", "Supporting / Required", "Corroborates residence & monthly utility expenditure", "Account holder, address, billing amount", "monthly_utility_expenses; residence_status", "Stage 1–4 full Pipeline 1 screening", "MSW accepts alternative proof of residency/expenses", "Bill holder may be landlord/relative rather than patient"),
    ("Proof of Income / Payslip / Affidavit", "Supporting / Optional", "Corroborates declared monthly family income", "Gross/net income, employer/occupation", "monthly_family_income; employment_status", "Stage 1–2 classification & OCR", "Unemployed/informal workers rely on indigency cert + MSW interview", "Informal-sector cash income lacks formal payslips"),
]
pd.DataFrame(doc_rows, columns=[
    "document_type", "requirement_status", "purpose", "required_information",
    "eligibility_criterion_supported", "automated_screening_method",
    "missing_or_inconsistent_handling", "automated_verification_limitations"
]).to_csv(OUT / "SUPPORTING_DOCUMENT_REQUIREMENTS_MATRIX.csv", index=False)

# 5. SOURCE_ARTIFACT_REFERENCES.csv
src_rows = [
    ("classification_service.py", "backend/app/services/classification_service.py", "L30-L90, L141, L460, L710", "Verified system implementation", "OFPHIL Financial Brackets (PHP 4,715.76 / 6,063.12 / 7,410.48), DOH-PIE Severity/Coping (1-6), MSW Risk Thresholds"),
    ("charity-patient.csv", "data/raw/tabular/samples/charity-patient.csv", "244 rows x 70 cols", "Official institutional evidence (sanitized cohort)", "Finalized 244 corroborated authentic patient records (243 unique patients)"),
    ("OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv", "reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv", "244 rows", "Researcher-confirmed / Pending formal MSW written sign-off", "159 disbursement-corroborated ELIGIBLE + 85 explicit MSW disapproval INELIGIBLE"),
    ("OFPHIL_SOP1_FEATURE_DICTIONARY.csv", "reports/pipeline_2/OFPHIL_SOP1_FEATURE_DICTIONARY.csv", "16 rows", "Verified system implementation", "Final 16 pre-decision predictors (6 numerical + 10 categorical)"),
    ("partb_dev_only_diagnostics.json", "models/pipeline_2/part_b_fresh_5models/partb_dev_only_diagnostics.json", "Full JSON", "Model-derived finding", "Dev-only 10-fold CV (97.9%-99.5%), ablation, SMOTENC vs no-SMOTENC, permutation test (0.50-0.53 AUC)"),
    ("evaluate_pipeline2_partb_final_locked_test.py", "scripts/evaluation/evaluate_pipeline2_partb_final_locked_test.py", "Full script", "Verified system implementation", "Frozen 5-model one-time locked test evaluator (n=49, pending execution)"),
    ("interview-qna-dataset.csv", "data/raw/tabular/samples/interview-qna-dataset.csv", "1,500 rows", "Researcher-developed methodology", "10 question categories, 210 unique English/Filipino/Taglish templates"),
    ("MASTER_RESEARCH_AUDIT.md", "MASTER_RESEARCH_AUDIT.md", "Sections 1-9", "Verified system implementation", "Master cross-pipeline technical & manuscript alignment audit"),
]
pd.DataFrame(src_rows, columns=["filename", "repo_relative_path", "lines_or_scope", "evidence_classification", "key_contents"]).to_csv(
    OUT / "SOURCE_ARTIFACT_REFERENCES.csv", index=False
)

# 6-16. Write the 11 Markdown documentation files
md_files = {
    "MASTER_ELIGIBILITY_ASSESSMENT_REPORT.md": """# Master Charity Patient Eligibility Assessment Report

## 1. Executive Summary
This package consolidates all verified institutional eligibility criteria, deterministic OFPHIL financial/MSW rubrics, the finalized 244-record corroborated dataset (`243` unique patients), the 16 pre-decision predictors, existing vs. AI-assisted screening workflows, interview questionnaire rubrics, supporting document matrices, and panel compliance traceability.

- **Evidence Policy:** Every claim is classified as *Official institutional evidence*, *Verified system implementation*, *Researcher-confirmed*, *Model-derived finding*, or *Pending institutional confirmation*. Zero policies, scores, or thresholds were fabricated.
- **Human-in-the-Loop Authority:** Pipeline 1 (Document Screening) and Pipeline 2 (Interview + Eligibility ML) operate strictly as **advisory decision-support**. Final charity eligibility approval or disapproval belongs exclusively to the licensed **Medical Social Worker (MSW)** and authorized OFPHIL clinical leadership.
""",
    "INSTITUTIONAL_ELIGIBILITY_CRITERIA.md": """# Institutional Eligibility Criteria

## 1. Verified Financial & Socioeconomic Criteria (Official / Implemented in `classification_service.py`)
- **Monthly Per Capita Income (PSA-aligned):** `PCPT_REFERENCE = PHP 3,368.40` (Family of 5 = `PHP 16,842.00`). Brackets: `INDIGENT` (≤ `PHP 4,715.76`), `B1` (`PHP 4,715.77–6,063.12`), `B2` (`PHP 6,063.13–7,410.48`), `CAPACITATED` (> `PHP 7,410.48`). *(Classification: Verified system implementation from user-supplied OFPHIL reference rubrics; formal institutional memo pending.)*
- **Monthly Family Income, Household Size, Dependents, Obligations & Utility Expenses:** Collected at intake to compute per-capita capacity and catastrophic health expenditure relative to `cost_of_treatment`.
- **Employment, Residence, Housing Condition, Sectoral Membership (Senior/PWD/Indigent/4Ps), & Disability Status:** Pre-decision socioeconomic vulnerability indicators.
- **Clinical & Treatment Criteria:** `diagnosis_severity`, `type_of_treatment_surgery`, `laterality` (OD/OS/OU), `patient_clinical_type`, and pre-decision `assistance_type` (`FIRST`/`SECOND`/`THIRD ASSISTANCE`).

## 2. Distinction: Official vs. Researcher-Defined vs. Model-Derived
- **Official / Institutional:** Financial brackets, DOH-PIE Severity/Coping 1–6 scale, MSW disbursement & disapproval records.
- **Researcher-Defined:** Exact 16-predictor ML schema, fold-isolated preprocessing, and 244-record completeness-ranked selection.
- **Model-Derived:** `monthly_family_income` univariate AUC `0.9720`, `monthly_utility_expenses` AUC `0.9170`, and 100%-eligible subgroups (`Unemployed`, `Wood / Light Materials`, `Informal Settler`, `Disability = Yes`).
""",
    "ELIGIBILITY_CLASSIFICATION_BASIS.md": """# Basis of Eligible and Ineligible Classification (244 Corroborated Records)

## 1. Original 503 → 313 → 244 Selection & Label Provenance
1. **Original Authentic Extract:** `503` patient records (`charity-patient.csv`).
2. **Exclusion of Administrative `status`:** Operational `status` (`FIRST-TIME`, `PROMISSORY`, `PENDING`, `MAX`, `APPROVED`, `DISAPPROVED`) and its deterministic `eligibility` mapping were **completely excluded** from predictors and target derivation. Legacy `310`-record and `415`-record cohorts were replaced because they relied on `status`.
3. **Independent Institutional Corroboration (`313` rows):** `227` records with actual `approved_financial_assistance > 0` PHP disbursed (and no conflicting disapproval text) + `86` records with explicit MSW disapproval remarks (`NOT QUALIFIED FOR CHARITY`, `DISAPPROVED DUE TO`, `APPLICATION DISAPPROVED`, `PATIENT INELIGIBLE FOR CHARITY`). `190` uncorroborated/ambiguous records were excluded.
4. **Final 244-Record Cohort (`243` Unique Patients):** Top `244` corroborated records by 16-feature completeness (`159` `ELIGIBLE` [65.16%] + `85` `INELIGIBLE` [34.84%]). Researcher confirmed beneficiary records underwent MSW validation; formal written MSW sign-off certificate remains pending.
""",
    "OFFICIAL_ASSESSMENT_RUBRIC.md": """# Official Assessment Rubric (Verified System Implementation)

Source: `backend/app/services/classification_service.py` (L30–L90).

## 1. OFPHIL Financial Classification Brackets (Monthly Per Capita Income)
| Classification | Monthly Per Capita Income (PHP) | Precedence |
|---|---|---|
| `INDIGENT` | ≤ `4,715.76` (≤ 1.4× PSA PCPT `3,368.40`) | 1 (Highest) |
| `FINANCIALLY_INCAPACITATED_B1` | `4,715.77` – `6,063.12` | 2 |
| `FINANCIALLY_INCAPACITATED_B2` | `6,063.13` – `7,410.48` | 3 |
| `FINANCIALLY_CAPACITATED` | > `7,410.48` | 4 |

## 2. DOH-PIE Qualitative-to-Numerical Scales (1.0–6.0) & MSW Thresholds
- **Severity Index:** `1.0` Minimal, `2.0` Mild, `3.0` Moderate, `4.0` Moderately Severe, `5.0` Severe, `6.0` Catastrophic.
- **Coping Index:** `1.0` Superior, `2.0` Adequate, `3.0` Vulnerable, `4.0` Inadequate, `5.0` Severe Breakdown, `6.0` Crisis.
- **MSW Thresholds:** `INDIGENT` (Severity ≥ `3.8`, Coping ≥ `3.8`, Risk ≥ `65.0`, Income ≤ `PHP 14,000`); `B1` (Severity ≥ `2.8`, Coping ≥ `2.8`, Risk ≥ `45.0`); `B2` (Risk ≥ `30.0`, Income ≤ `PHP 25,000`).

> **Validation Status:** Implemented from user-supplied OFPHIL reference rubrics (`Verified system implementation`); formal signed institutional policy PDF and Statistician Consultation Certificate are **Pending institutional confirmation**.
""",
    "EXISTING_PATIENT_SCREENING_PROCESS.md": """# Existing OFPHIL Patient Screening Process (Pre-AI Workflow)

| Step | Activity | Responsible Role | Required Inputs | Expected Output | Verification Status |
|---|---|---|---|---|---|
| 1 | Patient Registration & Intake | Clinic Desk / Admin | Patient demographics, contact, consent | Registered patient profile | Confirmed |
| 2 | Clinical Eye Exam & Quotation | Ophthalmologist | Eye exam findings | Diagnosis, laterality, severity, treatment quotation (PHP) | Confirmed |
| 3 | Supporting Document Submission | Patient / Companion | Valid ID, Barangay Indigency, Utility Bills, Med Cert | Physical document packet | Confirmed |
| 4 | MSW Interview & Socioeconomic Assessment | Licensed MSW | Intake form, documents, verbal interview | Socioeconomic & psychosocial notes | Confirmed |
| 5 | Financial & Subsidy Classification | Licensed MSW | Income, household size, expenses, quotation | Financial bracket & MSW recommendation | Confirmed |
| 6 | Final Approval / Disapproval & Assistance | MSW / Medical Director | Complete case dossier | Approved financial assistance (PHP) or documented disapproval | Confirmed |
""",
    "PROPOSED_AI_PATIENT_SCREENING_PROCESS.md": """# Proposed AI-Assisted Patient Screening Process

## Pipeline 1 — Supporting Document Screening (Implemented & Frozen)
- **Stage 1 (ResNet-50 `final_v6_jpeg95_10ep`):** Classifies uploaded document type.
- **Stage 2 (Hybrid PaddleOCR):** `PP-OCRv5_mobile_det` detects text → Script Router (`heuristic` active, `MobileNetV3-Small` pending) → Stage 2A Printed V4 (`89.31%` Norm CA) / Stage 2B Official Pretrained Handwritten (`49.69%` Norm CA).
- **Stage 3 (YOLO11s-Seg V5):** Localizes `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO` (`76.79%` Box / `74.87%` Mask mAP50 on `n=113` val).
- **Stage 4 (EfficientNetV2-S `v8_clean_imagenet`):** Flags potential document tampering/manipulation.
- **Limitations:** Automated screening cannot query external government registries; faded stamps and handwritten physician notes require MSW verification.

## Pipeline 2 — Patient Screening & Eligibility Classification
- **Part A (Interview Assessment):** SBERT + 4-Feature Random Forest (`V4` benchmark: `84.19%` Acc, `0.9237` ROC-AUC on `n=253` template-disjoint test; multilingual English/Filipino/Taglish; `V7` unseen test pending human validation).
- **Part B (Eligibility Classification):** 16 pre-decision predictors → fold-isolated preprocessing → 5-model benchmark (**CatBoost + EBM Equal-Weight Soft Voting** primary, threshold `0.50`, SMOTENC disabled per dev diagnostics) + SHAP & EBM explanations. **One-time locked test (`n=49`) pending execution.**
""",
    "INTERVIEW_ASSESSMENT_RUBRIC.md": """# Interview Assessment Rubric (Pipeline 2 Part A)

Source: `data/raw/tabular/samples/interview-qna-dataset.csv` (`1,500` rows, `10` categories, `210` multilingual templates).

- **Scoring Dimensions Recorded in Dataset:**
  - `response_relevance_score` (`0` / `1`)
  - `information_completeness_score` (`0.0` / `0.5` / `1.0`)
  - `information_consistency_score` (`0` / `1` / `N/A`)
  - `cross_field_consistency_score` (`0` / `1` / `N/A`)
  - `clarification_resolution_score` (`0.0` / `1.0`)
- **Validation Status:** `verification_status = UNREVIEWED_RULE_LABEL` in raw dataset (`Researcher-developed methodology`); V7 `250`-pair unseen test set is **Pending human validation**.
""",
    "GROUND_TRUTH_LABEL_VALIDATION.md": """# Ground-Truth Label Validation & Audit Summary

- **Final Cohort:** `244` authentic records (`243` unique patients grouped by hashed `surname + first_name + birthday`).
- **Label Counts:** `159` `ELIGIBLE` (disbursement > 0 PHP without disapproval remarks) and `85` `INELIGIBLE` (explicit MSW disapproval remarks).
- **Leakage Verification:** `0` patient overlap and `0` identical-profile overlap across all 10 `StratifiedGroupKFold` folds; label permutation collapsed to `0.50–0.53` ROC-AUC.
- **Disclosed Limitations:** Spectrum/selection bias from excluding `190` ambiguous records, MSW rule circularity, and pending formal written MSW sign-off & Statistician Consultation Certificate.
""",
    "ELIGIBILITY_DECISION_WORKFLOW.md": """# Eligibility Decision Workflow & Human Oversight

- **Decoupled Presentation (Verified Implementation):** Pipeline 1 (Document Screening) and Pipeline 2 Part A (Interview Consistency) are **NOT** automatically fed as raw features into Pipeline 2 Part B's 16-feature eligibility model. Instead, all three outputs (Document Risk Flags, Interview Consistency Score, and 16-Feature Eligibility Probability + SHAP/EBM Explanations) are presented side-by-side in the **MSW Unified Patient Dossier**.
- **Final Decision Authority:** Exclusively the licensed **Medical Social Worker (MSW)** and authorized OFPHIL institutional approver. The AI system cannot auto-approve or auto-reject any patient.
""",
    "PANEL_RECOMMENDATION_TRACEABILITY.md": """# Panel Recommendation Traceability Matrix

| Panel Recommendation | Status | Repository Evidence |
|---|---|---|
| Basis of charity patient eligibility | **Addressed (Pending formal written sign-off)** | `ELIGIBILITY_CLASSIFICATION_BASIS.md`, `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv` |
| Inclusion of official eligibility criteria | **Addressed** | `INSTITUTIONAL_ELIGIBILITY_CRITERIA.md`, `OFFICIAL_ASSESSMENT_RUBRIC.md` |
| Patient screening process | **Addressed** | `EXISTING_PATIENT_SCREENING_PROCESS.md`, `PROPOSED_AI_PATIENT_SCREENING_PROCESS.md` |
| Feature matrix (16 predictors) | **Addressed** | `FINAL_16_FEATURE_MATRIX.csv`, `HISTORICAL_FEATURE_SELECTION_MATRIX.csv` |
| Document verification | **Addressed** | `SUPPORTING_DOCUMENT_REQUIREMENTS_MATRIX.csv`, Pipeline 1 Stages 1–4 |
| Data validation & leakage controls | **Addressed** | `OFPHIL_SOP1_DATA_LEAKAGE_AUDIT.md`, `partb_dev_only_diagnostics.json` |
| Patient consent & data privacy | **Partially Addressed (Pending formal institutional copy)** | `STORAGE_POLICY.md`, sanitized `deploy/ubuntu24-clean` |
| Final eligibility classification (locked test) | **Pending One-Time Execution** | `scripts/evaluation/evaluate_pipeline2_partb_final_locked_test.py` |
""",
    "MISSING_INSTITUTIONAL_INFORMATION.md": """# Missing Institutional Information & Pending Confirmations

1. **Formal Written MSW Sign-Off Certificate** on the 244-record eligibility validation worksheet (beneficiary validation verbally/researcher-confirmed; signed document pending).
2. **Statistician Consultation Certificate** (pending release).
3. **Official Signed OFPHIL Policy Memo** confirming the exact financial brackets (`PHP 4,715.76 / 6,063.12 / 7,410.48`) and DOH-PIE scoring thresholds implemented in `classification_service.py`.
4. **Formal Institutional Patient Consent Form Copy** (sanitized blank template for thesis appendix).
5. **Human Validation of Part A V7 `250`-Pair Unseen Interview Test Set** (`PENDING_HUMAN_VALIDATION`).
6. **Execution of Part B One-Time Locked Test (`n=49`)** via `evaluate_pipeline2_partb_final_locked_test.py`.
""",
}

for name, content in md_files.items():
    (OUT / name).write_text(content.strip() + "\n", encoding="utf-8")

created = sorted(p.name for p in OUT.iterdir() if p.is_file())
print(f"CREATED_COUNT={len(created)} | DIR={OUT.relative_to(ROOT).as_posix()}")
for n in created:
    print(" -", n)
