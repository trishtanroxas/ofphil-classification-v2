# OFPHIL — Pipeline 2 Dataset Reconciliation & Multimodal Feature Integration Audit

**Audit Type**: Read-Only Scientific Verification (Zero retraining; all existing SBERT V3, Random Forest V1.0.0, CatBoost, EBM, and 50/50 Soft-Voting Ensemble checkpoints, datasets, and annotations preserved untouched.)

---

## 1. Unified Dataset Reconciliation (`916` Total Records)

- **Unified Cleaned Development Dataset (`data/processed/tabular/ofphil_unified_cleaned.csv`)**: **`916` total records** (`31` columns — `27` structured + document-availability predictors, target, and metadata), composed of **`133` authentic encounter records** + **`783` synthetic records**.
- **Reconciling `133` Authentic Records vs. `119` Unique Authentic Patients**:
  - `data/processed/tabular/ofphil_authentic_patients.csv` contains **`119` unique authentic `patient_group_id`s** (`MSW_FA_*`). The `133` authentic records in the unified dataset include `14` multi-encounter/repeat records belonging to those same `119` unique patients.
  - **Reconciling `183` Combined Held-Out vs. `24` Authentic Held-Out Patients**: A 20% held-out split of `916` unified records yields `~183` combined records (`916 × 0.20 = 183.2`), whereas a 20% patient-group-level split of `119` unique authentic patients yields **`24` authentic patients** (`119 × 0.20 = 23.8`).
- **Primary Evaluation Protocol**: Retain **patient-level stratified 10-fold CV** on the unified `916`-record cohort (strictly excluding synthetic derivatives of validation/test patients from corresponding training folds), with authentic-only (`119`-patient) evaluation reported as a supplementary experiment.

---

## 2. Case Study Narrative & Target-Leakage Audit (`ofphil_authentic_patients.csv`)

| Narrative Property | Empirical Audit Finding |
| :--- | :--- |
| **Total Authentic Patient Rows** | `119` (`ofphil_authentic_patients.csv`) |
| **Non-Empty `case_study_narrative` Rows** | **`110 / 119`** (`92.4%`) |
| **Unique Narratives** | **`109`** (`1` exact duplicate pair) |
| **Length Distribution** | `110–600` chars (median `262`); `15–100` words (median `34`) |
| **Synthetic Records (`783` in `ofphil_unified_cleaned.csv`)** | **`0` narratives** (`case_study_narrative`, `interview_responses`, and `assessment_notes` are **absent** from `ofphil_unified_cleaned.csv`) |
| **Target-Leakage Keyword Hits** (`approved`, `recommended`, `eligible`, `class A-D`, `indigent`, `subsidy`, etc.) | **`17 / 110` (`15.5%`)** — must be sanitized/stripped of post-decision phrases before any supervised feature extraction |
| **Regex PII Pattern Hits** (phone/ID/honorifics) | `0 / 110` (manual spot-check still recommended before export) |

**Key Conclusions**:
1. **Authentic-Only Textual Eligibility**: `110` authentic patients have pre-decision clinical/socioeconomic narratives (after stripping post-decision recommendation phrases from the `17` flagged rows) suitable for **SBERT V3** semantic embedding extraction.
2. **Do NOT Apply RF Q&A Relevance Classifier**: The Random Forest V1.0.0 classifier was trained on structured interview Q&A pairs, not standalone clinical case-study narratives, and must not be blindly applied to `case_study_narrative`.
3. **Unified `916`-Record Textual Gap**: Because the `783` synthetic records in `ofphil_unified_cleaned.csv` have **no** `case_study_narrative`, direct narrative-embedding fusion cannot be applied to the unified `916`-record CatBoost/EBM pipeline without fabricating narratives (which is strictly prohibited).

---

## 3. Feature-Level Fusion Readiness Matrix

| Modality Configuration | Status | Empirical Basis |
| :--- | :---: | :--- |
| **Structured features only** | **AVAILABLE** | `916` unified records (`119` unique authentic patients + `783` synthetic). |
| **Structured + Document availability indicators (27 predictors)** | **AVAILABLE (ACTIVE)** | Current production CatBoost, EBM, and 50/50 Soft-Voting Ensemble. |
| **Structured + SBERT `case_study_narrative` features** | **PARTIALLY AVAILABLE (Authentic-Only)** | `110/119` authentic patients only (after sanitizing `17` leakage-flagged narratives); `0/783` synthetic records. |
| **Structured + Validated SBERT–RF Interview Outputs** | **PARTIALLY AVAILABLE (Decoupled)** | Trained on `ANON` interview corpus; no verified 1:1 `MSW_FA` ↔ `ANON` linkage key without breaking pseudonymization. |
| **Structured + CNN Visual Document Features** | **UNAVAILABLE FOR FULL COHORT** | `patient_document_linkage_manifest.csv` (`1,338` rows) links documents via `linked_patient_id`, but Stage 1/4 visual embeddings are not yet joined at patient level for all `916` records. |
| **Complete 3-Modality Fusion (Visual + Textual + Structured)** | **NOT YET READY** | Do not claim full three-modality feature-level fusion until verified patient-level visual + textual + structured linkage exists. |

---

## 4. PSA Official Poverty Statistics Correction (2025 Full Year, Released 2026)

The previous claim that **PSA 2023** is the latest official poverty statistics release is **outdated** and must be updated in Chapter 1/2/3/4 documentation:
- **Official Release**: Philippine Statistics Authority (PSA) **2025 Full Year Official Poverty Statistics** (released 2026; `psa.gov.ph/statistics/poverty/index` & `psa.gov.ph/content/poverty-incidence-all-regions-declined-between-2023-and-2025`).
- **Key Verified Figures**:
  - National poverty incidence among population fell from **15.5% (2023)** to a historic low of **9.7% (2025)** (`17.54M → 11.08M` individuals; ~6.5M lifted out of poverty).
  - Poverty incidence among families fell from **10.9% (2023)** to **6.4% (2025)** (~1.9M poor families).
  - Average monthly poverty threshold for a family of five rose ~5.5% to **₱14,634** in 2025.
  - All 18 regions recorded statistically significant declines (NCR lowest at `0.6%`; BARMM dropped `26.0% → 12.8%`; Bicol `20.3% → 16.8%`).
- **Policy**: Retain historically applicable thresholds for historical patient assessments, use geographically/temporally appropriate 2025 thresholds for current assessments, and do **not** silently replace institutionally approved MSW financial brackets.

---

## 5. Recommendation on Eligibility Model Retraining

- **Retain Existing Models**: Keep **CatBoost**, **EBM**, and the **50/50 Soft-Voting Ensemble** (27 predictors on the `916`-record unified dataset) as the active Pipeline 2 eligibility baseline, and **SBERT V3 + Random Forest V1.0.0** as the active interview semantic analysis module.
- **No Immediate Retraining Required for Unified `916`-Record Cohort**: Because `783/916` synthetic records lack `case_study_narrative`, retraining the unified eligibility ensemble with narrative embeddings is not justified without fabricating text.
- **Optional Supplementary Experiment**: If desired for Chapter 4, a **110-patient authentic-only ablation** (structured + sanitized SBERT narrative embeddings via 10-fold CV) can be run as a supplementary multimodal demonstration while keeping the unified `916`-record 27-predictor ensemble as the primary model.
