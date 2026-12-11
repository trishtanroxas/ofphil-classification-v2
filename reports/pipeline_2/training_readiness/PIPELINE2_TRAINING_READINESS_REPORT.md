# OFPHIL — Pipeline 2 Final Training Readiness Report

**Date:** 2026-12-09  
**Status:** Ready for Approved Official Training Launch (Full official training NOT launched yet)

---

## Master Readiness Summary

| Model | Dataset | Eligible Records | Input Features | Evaluation Protocol | Hardware | Readiness |
|---|---|---:|---|---|---|---|
| **SBERT** (`paraphrase-multilingual-MiniLM-L12-v2`) | `interview_cleaned_1388.csv` (from `interview-qna-dataset.csv`) | 1,388 (1,196 dev / 192 locked test) | Question + Response text (`max_seq_length=128`) | 10-Fold `StratifiedGroupKFold` (inside-fold fine-tuning) + Locked Test | RTX 3050 4 GB VRAM (CUDA AMP) | **CONDITIONAL GO** |
| **Random Forest** | `interview_cleaned_1388.csv` | 1,388 (1,196 dev / 192 locked test) | 1,537-dim SBERT pair features (`u, v, \|u-v\|, u*v, cos`) | 10-Fold `StratifiedGroupKFold` + Locked Test | CPU | **CONDITIONAL GO** |
| **CatBoost** | `eligibility_cleaned_415.csv` (from 503 authentic `charity-patient.csv`) | 415 (332 dev / 83 locked test) | 23 approved predictors (6 numeric, 17 categorical) | 10-Fold `StratifiedGroupKFold` + Locked Test | CPU | **GO** |
| **Explainable Boosting Machine (EBM)** | `eligibility_cleaned_415.csv` | 415 (332 dev / 83 locked test) | 23 approved predictors (6 numeric, 17 categorical) | 10-Fold `StratifiedGroupKFold` + Locked Test | CPU | **GO** |
| **Soft-Voting Ensemble (CatBoost + EBM)** | `eligibility_cleaned_415.csv` | 415 (332 dev / 83 locked test) | `0.5 * P(CatBoost) + 0.5 * P(EBM)` | 10-Fold `StratifiedGroupKFold` + Locked Test | CPU | **GO** |

---

## Detailed Readiness Audit (Items 1–16)

1. **Actual Final Dataset Sizes:**
   - Part A (Interview): **1,388** supervised records (1,500 raw − 112 excluded `MISSING_RESPONSE`).
   - Part B (Eligibility): **415** supervised records (503 authentic raw − 88 excluded `PENDING`).
2. **Exact Class Distributions:**
   - Part A: `Relevant = 750 (54.0%)`, `Irrelevant = 638 (46.0%)`.
   - Part B: `Eligible = 228 (54.9%)`, `Ineligible = 187 (45.1%)`.
3. **Authentic vs. Supplementary Record Counts:**
   - Part A: **1,388 supplementary interview records** informed by beneficiary validations and relevant references from the Philippine Statistics Authority (PSA, 2025), supporting multilingual SBERT and Random Forest relevance assessment across English, Filipino, and Taglish interview scenarios (0 raw clinical transcripts).
   - Part B: **415 authentic verified institutional records**, **0 synthetic** (experimental synthetic dataset NOT merged).
4. **Unique Patient & Interview Group Counts:**
   - Part A: **150 unique `patient_group_id`** (129 dev / 21 locked test).
   - Part B: **477 unique patients** in 503 raw (26 repeated encounters); **389 unique patients** in 415 supervised (312 dev / 77 locked test).
5. **Actual Data Splits:**
   - Part A: `dev = 1,196` (10-fold `StratifiedGroupKFold`), `locked_test = 192` (preserved original test split).
   - Part B: `dev = 332` (10-fold `StratifiedGroupKFold`), `locked_test = 83` (20% group-stratified).
6. **Final Approved Feature Inventory:**
   - Part A: 1,537-dim SBERT pair representation (`[u, v, |u - v|, u * v, cos(u, v)]`).
   - Part B: Exact **23 approved predictors** documented in `PIPELINE2_FINAL_FEATURE_DICTIONARY.csv`.
7. **Missing-Value Treatment:**
   - Genuine `0` strictly preserved distinct from `NaN` (e.g., `monthly_family_income`: 22 `NaN`, 13 genuine `0`). Median imputation fitted inside training folds only; categoricals use explicit `'MISSING'`.
8. **Duplicate & Near-Duplicate Audit:**
   - Part A: 122 exact `(question, response)` duplicates; 843 repeated response strings from finite synthetic pools.
   - Part B: 12 exact 23-feature duplicates (repeated encounters grouped within the same `patient_group_id`).
9. **Cross-Split Group Overlap Counts:**
   - Part A: **0**. Part B: **0**.
10. **Target Leakage Findings:**
    - `status` in `charity-patient.csv` is 100% deterministic with `eligibility` (`APPROVED/FIRST-TIME/MAX` -> Eligible; `DISAPPROVED/PROMISSORY` -> Ineligible). Strictly excluded along with all post-decision fields.
    - High-purity legitimate intake predictors (`certificate_of_indigency` 92.8%, `employment_status` 84.3%, `housing_condition` 84.1%) are genuine pre-decision institutional criteria.
11. **Class Imbalance Findings:**
    - Both datasets are naturally near-balanced (~54–55% positive). No SMOTE/oversampling applied; training-only class weighting enabled.
12. **Bias & Shortcut-Learning Risks:**
    - Part A: Language is balanced across classes, but `Irrelevant` responses average 13.81 words (min 10) vs `Relevant` 10.66 words (min 3). Monitor short Filipino/Taglish responses during evaluation.
    - Part B: Sex subgroup distribution is balanced (`F`: 56.4% Eligible, `M`: 53.2% Eligible); `age` and `sex` are excluded from model inputs and kept in `eligibility_fairness_subgroups.csv`.
13. **SBERT GPU Smoke-Test Results (RTX 3050 4 GB VRAM):**
    - **PASSED** (`cuda`, `NVIDIA GeForce RTX 3050 Laptop GPU`): 64 samples, 1 epoch, batch size 8, AMP enabled -> **7.8 s**, **2,260.94 MB peak VRAM** (< 4 GB), finite loss, backward propagation, and checkpoint saving verified.
    - Part B CPU Smoke Test (2 folds, CatBoost + EBM + Ensemble): **PASSED** in **22.37 s**.
14. **Estimated Official Training Duration (Based on Benchmarks):**
    - Part A (10-fold leakage-free SBERT 3 epochs + RF + final model): ~15–22 minutes on RTX 3050.
    - Part B (10-fold CatBoost + EBM + Soft-Voting Ensemble + final model): ~2–4 minutes on CPU.
15. **Exact PowerShell Training Commands:** See `reports/pipeline_2/training_readiness/PIPELINE2_TRAINING_COMMANDS.md`.
16. **Critical Unresolved Blockers:**
    - **Part A (SBERT + RF):** No authentic clinical MSW interview transcripts are available yet (1,388 synthetic benchmark records with 843 repeated response strings). Ready for benchmark training (**CONDITIONAL GO**), with authentic MSW validation required before claiming real-world clinical generalization.
    - **Part B (CatBoost + EBM + Ensemble):** None (**GO**).

---

## Final Verdicts

- **SBERT:** **CONDITIONAL GO** *(zero fold leakage & RTX 3050 verified; conditional on synthetic benchmark provenance)*
- **Random Forest:** **CONDITIONAL GO** *(zero fold leakage verified; conditional on synthetic benchmark provenance)*
- **CatBoost:** **GO** *(415 authentic verified institutional records, 23 approved predictors, 0 group overlap, 0 target leakage)*
- **EBM:** **GO** *(415 authentic verified institutional records, 23 approved predictors, 0 group overlap, 0 target leakage)*
- **Soft-Voting Ensemble (CatBoost + EBM):** **GO** *(equal 0.5/0.5 probability alignment verified)*
