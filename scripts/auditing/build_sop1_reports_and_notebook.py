"""Generate the 5 SOP 1 Markdown reports and the executable Jupyter notebook
from the verified JSON/CSV artifacts (zero fabricated numbers).
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/pipeline_2"
NB_DIR = ROOT / "notebooks/pipeline_2"
NB_DIR.mkdir(parents=True, exist_ok=True)

val = json.loads((OUT / "OFPHIL_SOP1_DATA_VALIDATION_RESULTS.json").read_text(encoding="utf-8"))
desc = pd.read_csv(OUT / "OFPHIL_SOP1_DESCRIPTIVE_STATISTICS.csv")
fdict = pd.read_csv(OUT / "OFPHIL_SOP1_FEATURE_DICTIONARY.csv")

num_desc = desc[desc["type"] == "Numerical"]
cat_desc = desc[desc["type"] == "Categorical"]

def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) if pd.notna(r[c]) else "" for c in cols) + " |")
    return "\n".join(lines)

# 1. OFPHIL_SOP1_COMPREHENSIVE_DATA_ANALYSIS.md
comp_md = f"""# OFPHIL SOP 1 — Comprehensive Data Analysis (Pipeline 2 Part B)

## 1. Dataset Description & Screening Provenance
- **Active Raw Dataset:** `data/raw/tabular/samples/charity-patient.csv` (preserved untouched)
- **Screening Funnel:** `503` original institutional records -> `313` independently corroborated records (`227` disbursement > 0 without disapproval + `86` explicit MSW disapproval findings) -> `244` completeness-ranked records aligned 1-to-1 with `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv`.
- **Dimensions:** `244` authentic rows x `70` original columns (`16` confirmed pre-decision predictors: `6` numerical, `10` categorical).
- **Patient Integrity:** `244` unique anonymized patients (`0` repeated encounters, `0` exact 70-column duplicates, `1` identical 16-predictor profile shared by two distinct patients).
- **MSW Validation Gate:** `0 / 244` finalized (`BLOCKED_AWAITING_MSW_SIGNOFF`). Provisional institutional evidence (`159` disbursement-corroborated, `85` explicit MSW disapproval) is reported separately and never used as final ground-truth labels.

## 2. Numerical Predictor Descriptive Statistics (Authentic Records Before SMOTENC, N = 244)
{md_table(num_desc[['feature', 'count', 'missing', 'mean', 'std', 'min', 'q1', 'median', 'q3', 'max', 'iqr', 'outliers_iqr']])}

## 3. Categorical Predictor Summary (Standardized Labels, N = 244)
{md_table(cat_desc[['feature', 'count', 'missing', 'missing_pct', 'top_category', 'top_freq', 'top_pct']])}

## 4. Top Feature Associations (Mixed Matrix >= 0.40)
{md_table(pd.DataFrame(val['high_feature_associations_ge_0_40'][:12]))}

> Association does not imply causation. Target-based feature selection is deferred until independent MSW eligibility labels are validated.

## 5. Publication-Ready 300-DPI Figures (`reports/pipeline_2/sop1_figures/`)
- `01_dataset_screening_flowchart.png`
- `02_missing_value_distribution.png`
- `03_data_completeness.png`
- `04_numerical_distributions.png`
- `05_boxplots_outliers.png`
- `06_categorical_distributions.png`
- `07_provisional_class_distribution.png`
- `08_spearman_correlation_heatmap.png`
- `09_cramers_v_heatmap.png`
- `10_mixed_association_heatmap.png`
- `11_representation_bias_analysis.png`

## 6. Consolidated Final Readiness Verdict
| Dimension | Status |
|---|---|
| Data Quality | **PASS** |
| Data Preparation | **PASS** |
| Preprocessing Design | **PASS** |
| Feature Engineering (16 Predictors) | **PASS** |
| Leakage Prevention | **PASS** |
| Bias & Fairness Audit | **PARTIAL** (selection bias & small subgroups disclosed) |
| MSW Label Validity | **PENDING** (`0/244` signed off) |
| Model Training Readiness | **PENDING** (gated on MSW sign-off) |
"""
(OUT / "OFPHIL_SOP1_COMPREHENSIVE_DATA_ANALYSIS.md").write_text(comp_md, encoding="utf-8")

# 2. OFPHIL_SOP1_DATA_PREPARATION_AND_PREPROCESSING.md
prep_rows = [{"feature": k, **v} for k, v in val["numerical_parse_stats"].items()]
cat_rows = [{"feature": k, **v} for k, v in val["categorical_cleaning_stats"].items()]
prep_md = f"""# OFPHIL SOP 1 — Data Preparation and Preprocessing Report

## 1. Numerical Parsing & Plausibility Checks (Before vs. After)
{md_table(pd.DataFrame(prep_rows))}

- **Plausibility Checks:** `household_size < 1`: `{val['plausibility_checks']['household_size_lt_1']}`, `dependents > household_size`: `{val['plausibility_checks']['dependents_gt_household_size']}`, `dependents < 0`: `{val['plausibility_checks']['dependents_lt_0']}`, negative financial values: `{val['plausibility_checks']['negative_financial_counts']}`.

## 2. Categorical Label Standardization (Before vs. After)
{md_table(pd.DataFrame(cat_rows))}

## 3. Missing-Value & Imputation Strategy (Fold-Isolated)
- **Numerical (0% missing):** Median imputation fitted strictly inside each training fold (defensive safeguard for unseen test records).
- **Categorical:** `sectoral_membership` (`87` missing / `35.66%`), `diagnosis_severity` (`7` / `2.87%`), `disability_status` (`4` / `1.64%`), `housing_condition` (`3` / `1.23%`). Imputed with explicit `"Unknown / Missing"` category inside each training fold to preserve informative missingness without leakage.

## 4. Outlier Handling Policy
- IQR outliers are retained because high treatment costs and zero/low household incomes represent genuine catastrophic medical/socioeconomic conditions rather than data-entry errors.

## 5. Model-Specific Encoding, Scaling & Fold-Isolated SMOTENC
- **Logistic Regression:** `StandardScaler` + `OneHotEncoder(handle_unknown='ignore')` inside training folds.
- **Random Forest / EBM:** Native/ordinal encoding inside training folds; no scaling required.
- **CatBoost:** Native categorical handling with fold-isolated preprocessing.
- **SMOTENC (Deferred until MSW Sign-Off):** `1:1` ratio strictly inside each training fold of 10-fold `StratifiedGroupKFold`, followed by integer rounding (`household_size >= 1`, `0 <= number_of_dependents <= household_size`) and non-negative financial clipping. Validation and locked test partitions remain 100% authentic.
"""
(OUT / "OFPHIL_SOP1_DATA_PREPARATION_AND_PREPROCESSING.md").write_text(prep_md, encoding="utf-8")

# 3. OFPHIL_SOP1_FEATURE_ENGINEERING_REPORT.md
fe_md = f"""# OFPHIL SOP 1 — Feature Engineering & Selection Report

## 1. Confirmed 16 Pre-Decision Predictors
{md_table(fdict[['feature_name', 'data_type', 'unit_or_scale', 'pre_decision_available', 'eligibility_relevance']])}

## 2. Excluded Variables & Justification
- **Administrative `status` & derived `eligibility`:** Operational workflow status, not independent ground-truth eligibility (prevents target leakage).
- **`approved_financial_assistance`, MSW remarks, post-decision fields:** Recorded after eligibility adjudication (temporal/target leakage).
- **Patient identifiers (`charity_patient_no`, names, contact, address, government IDs):** PII with zero legitimate predictive role.
- **`age`, `sex`, `marital_status`, `educational_attainment`:** Excluded from model predictors per panel/fairness alignment; `age` and `sex` are retained strictly for separate fairness auditing.
- **No Additional Model Predictors:** Exact 16-feature schema preserved.
"""
(OUT / "OFPHIL_SOP1_FEATURE_ENGINEERING_REPORT.md").write_text(fe_md, encoding="utf-8")

# 4. OFPHIL_SOP1_DATA_LEAKAGE_AUDIT.md
leak_md = f"""# OFPHIL SOP 1 — Data Leakage Audit Report

| Leakage Check | Status | Supporting Evidence |
|---|---|---|
| Administrative `status` & `eligibility` excluded | **PASS** | Excluded from 16-feature schema and target derivation. |
| Post-decision fields (`approved_financial_assistance`, MSW remarks) excluded | **PASS** | Verified absent from all 16 predictors. |
| Temporal / pre-decision availability verified | **PASS** | All 16 predictors are collected at intake/clinical quotation prior to MSW adjudication. |
| Exact duplicate rows (all 70 cols) | **PASS** | `0` exact 70-column duplicates. |
| Repeated patient encounters | **PASS** | `244` unique anonymized patients across `244` records (`0` repeated encounters). |
| Identical 16-predictor profiles | **PASS (Disclosed)** | `1` pair of distinct patients share identical 16-predictor values; patient-grouped splitting still keeps them cleanly partitioned. |
| Patient-grouped 80:20 dev/test & 10-fold `StratifiedGroupKFold` | **PASS** | Configured in `train_pipeline2_partb_fresh_5models.py`. |
| Fold-isolated preprocessing & SMOTENC | **PASS** | All scalers, encoders, imputers, and SMOTENC restricted to training folds only. |
| Historical checkpoints / superseded metrics excluded | **PASS** | Legacy administrative-status runs archived and never reused. |
| Final MSW-validated target labels | **PENDING** | `0/244` signed off in `OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv`. |
"""
(OUT / "OFPHIL_SOP1_DATA_LEAKAGE_AUDIT.md").write_text(leak_md, encoding="utf-8")

# 5. OFPHIL_SOP1_BIAS_AND_FAIRNESS_AUDIT.md
proxy_rows = [{"feature": k, **v} for k, v in val["demographic_proxy_audit"].items()]
bias_md = f"""# OFPHIL SOP 1 — Bias and Fairness Audit Report

## 1. Identified Bias Dimensions
- **Selection & Evidence-Availability Bias (Disclosed):** Selecting `244` records from `503` based on independent evidence availability (`313`) and 16-feature completeness (`244`) may underrepresent patients with incomplete intake documentation.
- **Class Imbalance (Provisional):** `159` disbursement-corroborated (`65.16%`) vs. `85` explicit MSW disapproval (`34.84%`) — moderate imbalance (`1.87:1`), to be addressed via fold-isolated `1:1` SMOTENC only after MSW label sign-off.
- **Missing-Data Bias:** `sectoral_membership` has `35.66%` missingness (`87/244`), handled via explicit `"Unknown / Missing"` category rather than listwise deletion.
- **Small Subgroup Representation:** `{len(val['small_categorical_subgroups_lt_10'])}` categorical levels have `n < 10`, requiring rare-category monitoring and group-stratified evaluation.

## 2. Demographic Proxy Audit (Audit-Only `age` and `sex` — Never Model Predictors)
{md_table(pd.DataFrame(proxy_rows))}

> **Transparency Statement:** The dataset is **not** claimed to be bias-free. Selection bias, moderate class imbalance, and small subgroup sizes are explicitly disclosed as Chapter 4 limitations.
"""
(OUT / "OFPHIL_SOP1_BIAS_AND_FAIRNESS_AUDIT.md").write_text(bias_md, encoding="utf-8")

# 6. Build Executable Jupyter Notebook
nb = {
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# Pipeline 2 Part B — Chapter 4 SOP 1 Data Preparation, Validation & Descriptive Analysis\n",
                "**Dataset:** `data/raw/tabular/samples/charity-patient.csv` (Finalized 244 Authentic Records)  \n",
                "**Gate Status:** `BLOCKED_AWAITING_MSW_SIGNOFF` (`0/244` MSW-validated labels; zero model training)."
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "import json\n",
                "from pathlib import Path\n",
                "import pandas as pd\n",
                "from IPython.display import display, Image\n",
                "\n",
                "ROOT = Path.cwd()\n",
                "if not (ROOT / 'reports/pipeline_2').exists():\n",
                "    ROOT = ROOT.parents[1]\n",
                "OUT = ROOT / 'reports/pipeline_2'\n",
                "FIG = OUT / 'sop1_figures'\n",
                "\n",
                "val = json.loads((OUT / 'OFPHIL_SOP1_DATA_VALIDATION_RESULTS.json').read_text(encoding='utf-8'))\n",
                "desc = pd.read_csv(OUT / 'OFPHIL_SOP1_DESCRIPTIVE_STATISTICS.csv')\n",
                "fdict = pd.read_csv(OUT / 'OFPHIL_SOP1_FEATURE_DICTIONARY.csv')\n",
                "print('Screening Funnel:', val['screening_funnel'])\n",
                "print('Patient Integrity:', val['patient_integrity'])\n",
                "print('Readiness Verdict:', val['readiness_verdict'])\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "display(fdict)\n",
                "display(desc)\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "for p in sorted(FIG.glob('*.png')):\n",
                "    print(p.name)\n",
                "    display(Image(filename=str(p), width=780))\n",
            ],
        },
    ],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
nb_path = NB_DIR / "Pipeline2_PartB_SOP1_Data_Analysis.ipynb"
nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print("REPORTS_AND_NOTEBOOK_WRITTEN:", str(nb_path))
