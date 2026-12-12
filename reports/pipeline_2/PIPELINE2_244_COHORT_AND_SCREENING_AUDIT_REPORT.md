# OFPHIL Pipeline 2 — Methodology Correction, Label Provenance Audit & End-to-End Screening Readiness

**Date:** 2026-12-12  
**Mode:** CPU-Only Audit & Methodology Correction (Zero training launched; original `503` records preserved untouched)

---

## 1. Critical Dataset Correction — Administrative `status` Excluded

- **Administrative Status Column Identified:** `status` in `data/raw/tabular/samples/charity-patient.csv` (`FIRST-TIME`: 147, `PROMISSORY`: 100, `PENDING`: 88, `DISAPPROVED`: 87, `MAX`: 71, `APPROVED`: 10).
- **Target-Derivation Finding:** The existing `eligibility` column (`ELIGIBLE`: 228, `INELIGIBLE`: 187, `PENDING`: 88) is a **1-to-1 deterministic mapping of `status`** (`147 + 71 + 10 = 228`; `100 + 87 = 187`; `88 = 88`).
- **Methodology Correction Applied:**
  1. Excluded `status` (and `status`-derived assumptions such as `FIRST-TIME = eligible`, `PROMISSORY = ineligible`) from both predictors and independent ground-truth label derivation.
  2. Reassessed the 244-record candidate cohort: because its inclusion was previously defined via `status`, **no independent MSW-adjudicated binary eligibility outcome currently exists in `charity-patient.csv`**.
  3. **Training Gate Verdict:** Supervised Part B eligibility training is **BLOCKED / GATED** until MSW-adjudicated ground-truth eligibility labels (independent of `status` and independent of the 16 input predictors) are provided and documented.
  4. Retained the **16 pre-decision input features** (`6` numerical + `10` categorical), CatBoost + EBM equal-weight soft voting, patient-grouped 80:20 splitting, 10-fold `StratifiedGroupKFold`, and fold-isolated plausible 1:1 `SMOTENC` for execution once MSW-adjudicated labels are confirmed.

---

## 2. Pipeline 2 Part A & Part B — Interview Linkage & Complete Workflow

- **Historical Linkage Check:** `interview-qna-dataset.csv` (`1,500` rows, English/Filipino/Taglish pre/post Q&A) has **`0` patient-ID overlap** with `charity-patient.csv` (`503` rows). Therefore, **Part A interview scores are NOT fabricated or added as historical Part B ML predictors**.
- **Separate Evaluation & Runtime Linkage:**
  - **Pipeline 2 Part A (AI-Assisted Interview Analysis):** Pre-interview and post-interview assessment using **SBERT + Random Forest** across the 5 approved indicators (`sbert_rf_classifier_service.py`), evaluated independently on `interview-qna-dataset.csv`.
  - **Pipeline 2 Part B (Patient Eligibility Classification):** Financial & psychosocial screening + 16-feature **CatBoost + EBM Soft-Voting Ensemble** (`ml_prediction_service.py`), evaluated independently on MSW-adjudicated institutional records.
  - **Live Runtime Patient-Level Linkage:** In the deployed OFPHIL workflow (`assessment/page.tsx` + `multimodal_evidence_service.py`), Pipeline 1 document verification, Pipeline 2 Part A interview findings, financial/psychosocial screening, and Pipeline 2 Part B explainable eligibility prediction are linked by `patient_id` into one consolidated advisory dossier for **final MSW adjudication**.

---

## 3. Final Readiness Verdict (Part A & Part B)

| Component | Implementation Status | Remaining Blockers | Evaluation Readiness |
| :--- | :---: | :--- | :---: |
| **Pipeline 2 Part A (SBERT + RF Interview Analysis)** | **Implemented & Verified** (`sbert_rf_classifier_service.py`, `assessment/page.tsx`) | None for technical execution | **READY** |
| **Pipeline 2 Part B (16-Feature CatBoost + EBM + Screening)** | **Pipeline & UI Implemented** (`7/10 PASS`, `3/10 PARTIAL`, `0/10 FAIL`) | **1. Independent MSW-adjudicated binary eligibility labels** (cannot derive from administrative `status`). **2. Release of signed Statistician Consultation Certificate.** | **BLOCKED (Awaiting MSW Labels)** |
