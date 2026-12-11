# OFPHIL Pipeline 2 — Class Imbalance and Bias Assessment Report

**Date:** 2026-12-09

---

## 1. Part A — Interview Dataset (1,388 Supervised Records)

- **Class Balance:** `Relevant = 750 (54.0%)` vs `Irrelevant = 638 (46.0%)` — well balanced.
- **Language Distribution by Class:**
  - `English`: Relevant 250 / Irrelevant 214
  - `Filipino`: Relevant 250 / Irrelevant 210
  - `Taglish`: Relevant 250 / Irrelevant 214
  - No language-to-class skew (balanced across all 3 languages).
- **Shortcut-Learning Risk (Response Length & Templates):**
  - `Relevant`: mean **10.66 words** (median 11, min 3, max 20)
  - `Irrelevant`: mean **13.81 words** (median 14, min 10, max 19)
  - Because `Irrelevant` responses have a higher minimum length (10 words) and draw from a finite synthetic pool (`843` repeated response strings), there is a **moderate shortcut-learning risk** on length/template wording. Post-training subgroup evaluation must audit short Filipino/Taglish responses explicitly.

## 2. Part B — Eligibility Dataset (415 Authentic Records)

- **Class Balance:** `Eligible = 228 (54.9%)` vs `Ineligible = 187 (45.1%)` — naturally balanced authentic institutional decisions. Both classes are genuinely represented without synthetic fabrication.
- **Authorized Fairness Subgroup Audit (Sex — excluded from model predictors):**
  - `Female (F)`: 127 Eligible / 98 Ineligible (56.4% Eligible)
  - `Male (M)`: 101 Eligible / 89 Ineligible (53.2% Eligible)
  - Minimal baseline disparity (3.2 percentage points).
- **Missing-Value Patterns:** Highest missingness occurs in `sectoral_membership` (168), `utility_bill_document` (78), `disability_status` (77), `housing_condition` (70), and `referral_letter` (70). Missingness is preserved explicitly rather than silently imputed with zero.

## 3. Selected Imbalance Handling Strategy

- **No SMOTE / No Synthetic Oversampling:** Both datasets are already near-balanced (~54–55% positive). Validation and locked test sets preserve natural distributions.
- **Training-Only Class Weighting:** `class_weight="balanced"` (Random Forest) and `auto_class_weights="Balanced"` (CatBoost) are used inside training folds only. Class weighting does not eliminate underlying institutional or synthetic bias; subgroup audits remain mandatory after official training.
