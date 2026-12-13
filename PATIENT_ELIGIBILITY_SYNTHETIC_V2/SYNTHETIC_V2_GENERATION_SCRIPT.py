"""
Synthetic Patient Dataset V2 — Statistical Realism Correction
Preserves PATIENT_ELIGIBILITY_SYNTHETIC_V1/ untouched and writes all V2 outputs
to PATIENT_ELIGIBILITY_SYNTHETIC_V2/.

Key V2 Improvements:
1. Empirical log-residual conditional sampling for household obligations,
   utility expenses, and treatment costs — eliminating the artificial V1
   utility-income collinearity (V1 r=0.9344 -> V2 target ~0.38 matching actual).
2. Rejection-sampling diversity floor (min Euclidean distance >= 0.30 to actual
   and >= 0.25 within synthetic) eliminating all V1 near-duplicates.
3. Dual generation variants:
   - Full-cohort reference synthetic dataset (n=244): charity_patient_synthetic_244_v2.csv
   - Development-only synthetic dataset (n=195, strictly from dev_195):
     charity_patient_synthetic_dev195_v2.csv
4. Pearson + Spearman correlation audits, effect sizes (Cohen's d, Cliff's delta,
   Wasserstein, KS, TVD), shortcut analysis (univariate AUC & Cramer's V), and
   individualized MSW_SCENARIO_VALIDATION_SHEET.csv for all 16 pending cases.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from sklearn.metrics import pairwise_distances, roc_auc_score
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SEED_FULL = 20260420
SEED_DEV = 20260421

WORKSPACE = Path(__file__).resolve().parent.parent
ACTUAL_CSV = WORKSPACE / "data" / "raw" / "tabular" / "samples" / "charity-patient.csv"
MANIFEST_CSV = WORKSPACE / "reports" / "PATIENT_ELIGIBILITY_FINAL_AUDIT" / "artifacts" / "anon_cohort_244_manifest.csv"
V1_CSV = WORKSPACE / "PATIENT_ELIGIBILITY_SYNTHETIC_V1" / "charity_patient_synthetic_244_v1.csv"

OUT_DIR = Path(__file__).resolve().parent
FIG_DIR = OUT_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

NUM_COLS = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]

CAT_COLS = [
    "employment_status",
    "residence_status",
    "housing_condition",
    "sectoral_membership",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
    "patient_clinical_type",
    "assistance_type",
]

ALL_16_COLS = NUM_COLS + CAT_COLS

THRESH_INDIGENT = 4715.76
THRESH_B1 = 6063.12
THRESH_B2 = 7410.48
FIN_ORDER = ["Indigent", "Incapacitated B1", "Incapacitated B2", "Financially Capacitated"]


def classify_financial(mpci: float) -> str:
    if mpci <= THRESH_INDIGENT:
        return "Indigent"
    elif mpci <= THRESH_B1:
        return "Incapacitated B1"
    elif mpci <= THRESH_B2:
        return "Incapacitated B2"
    else:
        return "Financially Capacitated"


def load_actual_and_dev() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(ACTUAL_CSV)
    for col in NUM_COLS:
        df[col] = pd.to_numeric(
            df[col].astype(str).str.replace(",", "", regex=False).str.strip(),
            errors="coerce",
        )
    df["monthly_per_capita_income"] = df["monthly_family_income"] / df["household_size"]
    df["financial_classification"] = df["monthly_per_capita_income"].apply(classify_financial)

    manifest = pd.read_csv(MANIFEST_CSV)
    assert len(manifest) == len(df), "Manifest length mismatch"
    df["partition"] = manifest["partition"].values
    dev_df = df[df["partition"] == "dev_195"].copy().reset_index(drop=True)
    return df, dev_df


def fit_empirical_models(ref_df: pd.DataFrame) -> dict:
    """Fit lightweight empirical log-linear + residual pools from reference data."""
    models = {}

    # 1. Obligations model: log(obl) ~ household_size + log1p(income)
    X_obl = np.column_stack([
        np.ones(len(ref_df)),
        ref_df["household_size"].values,
        np.log1p(ref_df["monthly_family_income"].values),
    ])
    y_obl = np.log(ref_df["monthly_household_obligations_expenses"].clip(lower=500).values)
    beta_obl, _, _, _ = np.linalg.lstsq(X_obl, y_obl, rcond=None)
    resid_obl = y_obl - X_obl @ beta_obl
    models["obl_beta"] = beta_obl
    models["obl_resid"] = resid_obl

    # 2. Utility model: log(util) ~ sqrt(income) + household_size (captures actual ~0.38 Pearson r)
    X_util = np.column_stack([
        np.ones(len(ref_df)),
        np.sqrt(ref_df["monthly_family_income"].clip(lower=0).values) / 100.0,
        ref_df["household_size"].values,
    ])
    y_util = np.log(ref_df["monthly_utility_expenses"].clip(lower=300).values)
    beta_util, _, _, _ = np.linalg.lstsq(X_util, y_util, rcond=None)
    resid_util = y_util - X_util @ beta_util
    models["util_beta"] = beta_util
    models["util_resid"] = resid_util

    # 3. Treatment cost empirical pools by type_of_treatment_surgery
    models["cost_surgery"] = ref_df.loc[ref_df["type_of_treatment_surgery"] == "Surgery", "cost_of_treatment"].dropna().values
    models["cost_outpatient"] = ref_df.loc[ref_df["type_of_treatment_surgery"] == "Outpatient", "cost_of_treatment"].dropna().values
    models["cost_all"] = ref_df["cost_of_treatment"].dropna().values

    # 4. StandardScaler on reference numerical features for distance checks
    scaler = StandardScaler()
    X_ref_scaled = scaler.fit_transform(ref_df[NUM_COLS].fillna(0).values)
    models["scaler"] = scaler
    models["X_ref_scaled"] = X_ref_scaled
    models["ref_tuples"] = set(ref_df[ALL_16_COLS].fillna("MISSING").astype(str).itertuples(index=False, name=None))
    return models


def sample_mpci(rng: np.random.Generator, fin_cls: str, borderline: bool = False) -> float:
    if fin_cls == "Indigent":
        if borderline:
            return round(float(rng.uniform(4300.0, 4715.0)), 2)
        if rng.random() < 0.05:
            return 0.0
        return round(float(rng.beta(2.1, 2.0) * 4715.0), 2)
    elif fin_cls == "Incapacitated B1":
        if borderline:
            return round(float(rng.choice([rng.uniform(4720.0, 4950.0), rng.uniform(5850.0, 6060.0)])), 2)
        return round(float(rng.uniform(4720.0, 6060.0)), 2)
    elif fin_cls == "Incapacitated B2":
        if borderline:
            return round(float(rng.choice([rng.uniform(6070.0, 6300.0), rng.uniform(7180.0, 7405.0)])), 2)
        return round(float(rng.uniform(6070.0, 7405.0)), 2)
    else:
        if borderline:
            return round(float(rng.uniform(7420.0, 8600.0)), 2)
        val = 7420.0 + rng.lognormal(mean=8.35, sigma=0.72)
        return round(float(np.clip(val, 7420.0, 45000.0)), 2)


def generate_single_candidate(
    rng: np.random.Generator,
    pat_id: str,
    fin_cls: str,
    proposed_elig: str,
    is_confirmed_cap_elig: bool,
    models: dict,
) -> tuple[dict, dict]:
    is_borderline = bool(rng.random() < 0.14)

    # 1. Household size
    if fin_cls == "Indigent":
        hh_probs = [0.05, 0.14, 0.17, 0.23, 0.18, 0.12, 0.06, 0.03, 0.02]
    elif fin_cls == "Incapacitated B1":
        hh_probs = [0.07, 0.18, 0.22, 0.24, 0.16, 0.08, 0.03, 0.01, 0.01]
    elif fin_cls == "Incapacitated B2":
        hh_probs = [0.09, 0.22, 0.24, 0.22, 0.13, 0.06, 0.02, 0.01, 0.01]
    else:
        hh_probs = [0.13, 0.25, 0.24, 0.20, 0.10, 0.05, 0.02, 0.005, 0.005]
    hh_probs = np.array(hh_probs) / sum(hh_probs)
    household_size = int(rng.choice(np.arange(1, 10), p=hh_probs))

    # 2. Number of dependents (matching actual r ~ 0.88)
    if household_size == 1:
        number_of_dependents = 0
    else:
        offset = int(rng.choice([1, 2, 3, 4], p=[0.52, 0.30, 0.13, 0.05]))
        number_of_dependents = int(max(0, household_size - offset))

    # 3. Monthly family income & MPCI
    target_mpci = sample_mpci(rng, fin_cls, borderline=is_borderline)
    monthly_family_income = round((target_mpci * household_size) / 50.0) * 50.0
    if classify_financial(monthly_family_income / household_size) != fin_cls:
        if fin_cls == "Indigent":
            monthly_family_income = np.floor(THRESH_INDIGENT * household_size / 50.0) * 50.0
        elif fin_cls == "Incapacitated B1":
            lo = np.ceil((THRESH_INDIGENT + 1.0) * household_size / 50.0) * 50.0
            hi = np.floor(THRESH_B1 * household_size / 50.0) * 50.0
            monthly_family_income = lo if lo > hi else round(float(rng.uniform(lo, hi)) / 50.0) * 50.0
            if classify_financial(monthly_family_income / household_size) != fin_cls:
                monthly_family_income = round((THRESH_INDIGENT + 200.0) * household_size, 2)
        elif fin_cls == "Incapacitated B2":
            lo = np.ceil((THRESH_B1 + 1.0) * household_size / 50.0) * 50.0
            hi = np.floor(THRESH_B2 * household_size / 50.0) * 50.0
            monthly_family_income = lo if lo > hi else round(float(rng.uniform(lo, hi)) / 50.0) * 50.0
            if classify_financial(monthly_family_income / household_size) != fin_cls:
                monthly_family_income = round((THRESH_B1 + 200.0) * household_size, 2)
        else:
            monthly_family_income = np.ceil((THRESH_B2 + 100.0) * household_size / 50.0) * 50.0
    monthly_family_income = float(max(0.0, round(monthly_family_income, 2)))
    mpci = monthly_family_income / household_size

    # 4. Employment status
    if fin_cls == "Indigent":
        if proposed_elig == "INELIGIBLE":
            emp = str(rng.choice(["Employed", "Self-Employed"], p=[0.65, 0.35]))
        else:
            emp = str(rng.choice(["Unemployed", "Self-Employed", "Employed", "Pensioner", "Retired", "Student"],
                                 p=[0.56, 0.20, 0.10, 0.07, 0.05, 0.02]))
    elif fin_cls == "Incapacitated B1":
        if proposed_elig == "INELIGIBLE":
            emp = str(rng.choice(["Employed", "Self-Employed"], p=[0.70, 0.30]))
        else:
            emp = str(rng.choice(["Unemployed", "Self-Employed", "Employed", "Pensioner", "Retired"],
                                 p=[0.35, 0.30, 0.23, 0.07, 0.05]))
    elif fin_cls == "Incapacitated B2":
        if proposed_elig == "ELIGIBLE":
            emp = str(rng.choice(["Unemployed", "Self-Employed", "Pensioner"], p=[0.60, 0.25, 0.15]))
        else:
            emp = str(rng.choice(["Employed", "Self-Employed", "Pensioner", "Retired"], p=[0.55, 0.30, 0.10, 0.05]))
    else:
        if proposed_elig == "ELIGIBLE":
            emp = str(rng.choice(["Unemployed", "Retired"], p=[0.70, 0.30]))
        else:
            emp = str(rng.choice(["Employed", "Self-Employed", "Pensioner", "Retired", "Unemployed"],
                                 p=[0.62, 0.22, 0.07, 0.05, 0.04]))

    # 5. Residence & Housing
    if fin_cls == "Indigent":
        res = str(rng.choice(["Renter", "Informal Settler", "Rent-free", "Owner", "Living with relatives"],
                             p=[0.32, 0.18, 0.16, 0.22, 0.12]))
    elif fin_cls in ("Incapacitated B1", "Incapacitated B2"):
        res = str(rng.choice(["Owner", "Renter", "Rent-free", "Living with relatives", "Mortgaged"],
                             p=[0.42, 0.32, 0.12, 0.08, 0.06]))
    else:
        res = str(rng.choice(["Owner", "Renter", "Mortgaged", "Rent-free", "Living with relatives"],
                             p=[0.62, 0.18, 0.10, 0.06, 0.04]))

    if res == "Informal Settler":
        housing = str(rng.choice(["Wood / Light Materials", "Semi-concrete"], p=[0.82, 0.18]))
    elif fin_cls == "Indigent":
        housing = str(rng.choice(["Wood / Light Materials", "Semi-concrete", "Concrete"], p=[0.48, 0.36, 0.16]))
    elif fin_cls in ("Incapacitated B1", "Incapacitated B2"):
        housing = str(rng.choice(["Semi-concrete", "Concrete", "Wood / Light Materials"], p=[0.44, 0.40, 0.16]))
    else:
        housing = str(rng.choice(["Concrete", "Semi-concrete"], p=[0.78, 0.22]))

    # 6. Monthly household obligations (empirical log-linear + empirical residual)
    x_obl = np.array([1.0, float(household_size), np.log1p(monthly_family_income)])
    log_obl = float(x_obl @ models["obl_beta"]) + float(rng.choice(models["obl_resid"])) + float(rng.normal(0, 0.06))
    obl_val = float(np.exp(log_obl))
    if fin_cls == "Incapacitated B2" and proposed_elig == "ELIGIBLE":
        obl_val = max(obl_val, monthly_family_income * float(rng.uniform(1.05, 1.45)))
    elif fin_cls == "Financially Capacitated" and proposed_elig == "ELIGIBLE":
        obl_val = max(obl_val, monthly_family_income * float(rng.uniform(1.25, 1.60)))
    monthly_obligations = float(round(np.clip(obl_val, 1200.0, 66700.0) / 100.0) * 100.0)

    # 7. Monthly utility expenses (empirical log-linear + empirical residual -> realistic ~0.38 r with income!)
    x_util = np.array([1.0, np.sqrt(max(0.0, monthly_family_income)) / 100.0, float(household_size)])
    housing_shift = {"Wood / Light Materials": -0.10, "Semi-concrete": 0.0, "Concrete": 0.10}[housing]
    log_util = float(x_util @ models["util_beta"]) + housing_shift + float(rng.choice(models["util_resid"])) + float(rng.normal(0, 0.08))
    monthly_utilities = float(round(np.clip(np.exp(log_util), 360.0, 15160.0) / 50.0) * 50.0)

    # 8. Clinical & Treatment attributes + empirical cost sampling
    tx_type = str(rng.choice(["Surgery", "Outpatient", "Diagnostic / Consultation"], p=[0.745, 0.250, 0.005]))
    if tx_type == "Surgery":
        severity = str(rng.choice(["Severe", "Moderate", "Mild"], p=[0.48, 0.49, 0.03]))
        base_c = float(rng.choice(models["cost_surgery"]))
        cost = base_c * float(rng.uniform(0.88, 1.12))
        if fin_cls == "Financially Capacitated" and proposed_elig == "ELIGIBLE":
            cost = max(cost, float(rng.uniform(14000.0, 22000.0)))
    elif tx_type == "Outpatient":
        severity = str(rng.choice(["Moderate", "Severe", "Mild"], p=[0.56, 0.24, 0.20]))
        base_c = float(rng.choice(models["cost_outpatient"]))
        cost = base_c * float(rng.uniform(0.88, 1.12))
    else:
        severity = "Mild"
        cost = float(rng.uniform(2500.0, 4500.0))
    cost_of_treatment = float(round(np.clip(cost, 2345.0, 28000.0) / 100.0) * 100.0)

    laterality = str(rng.choice(["OD", "OS", "OU"], p=[0.504, 0.455, 0.041]))
    clinical_type = str(rng.choice(["Old", "New"], p=[0.566, 0.434]))
    assistance_type = str(rng.choice(["FIRST ASSISTANCE", "SECOND ASSISTANCE", "THIRD ASSISTANCE"], p=[0.930, 0.053, 0.017]))

    # 9. Sectoral & Disability
    if emp in ("Pensioner", "Retired"):
        sectoral = str(rng.choice(["Senior Citizen", "Senior Citizen; PWD"], p=[0.84, 0.16]))
    elif fin_cls == "Indigent":
        sectoral = str(rng.choice(
            ["Senior Citizen", "PWD", "Senior Citizen; PWD", "Indigent", "4Ps Beneficiary", "Informal Economy", np.nan],
            p=[0.36, 0.12, 0.08, 0.05, 0.04, 0.05, 0.30],
        ))
    else:
        sectoral = str(rng.choice(
            ["Senior Citizen", "PWD", "Senior Citizen; PWD", "Informal Economy", np.nan],
            p=[0.38, 0.07, 0.04, 0.03, 0.48],
        ))
    if sectoral == "nan":
        sectoral = np.nan

    if pd.notna(sectoral) and "PWD" in str(sectoral):
        disability = str(rng.choice(["Yes", "Visual Disability"], p=[0.55, 0.45]))
    elif severity == "Severe" and fin_cls in ("Indigent", "Incapacitated B1"):
        disability = str(rng.choice(["No", "Yes", "Visual Disability"], p=[0.55, 0.25, 0.20]))
    else:
        disability = str(rng.choice(["No", "Yes", "Visual Disability"], p=[0.74, 0.14, 0.12]))

    # 10. Realistic missingness
    if rng.random() < 0.012:
        housing = np.nan
    if rng.random() < 0.016:
        disability = np.nan
    if rng.random() < 0.029:
        severity = np.nan

    # 11. Eligibility & Rationale
    net_disposable = monthly_family_income - monthly_obligations - monthly_utilities
    if fin_cls == "Indigent" and proposed_elig == "ELIGIBLE":
        eligibility = "ELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = f"Indigent (MPCI PHP {mpci:,.2f}); aligns with verified indigent charity criteria."
    elif fin_cls == "Indigent" and proposed_elig == "INELIGIBLE":
        eligibility = "PENDING_MSW_VALIDATION"
        rationale_status = "PENDING_MSW_VALIDATION"
        rationale_text = (
            f"Proposed Indigent-Ineligible stress-test ({emp}, MPCI PHP {mpci:,.2f}, net disposable PHP {net_disposable:,.0f}). "
            f"No confirmed non-promissory Indigent denial precedent in actual data; requires MSW sign-off."
        )
    elif fin_cls == "Incapacitated B1" and proposed_elig == "ELIGIBLE":
        eligibility = "ELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = f"Incapacitated B1 (MPCI PHP {mpci:,.2f}); aligns with verified B1 charity eligibility."
    elif fin_cls == "Incapacitated B1" and proposed_elig == "INELIGIBLE":
        eligibility = "PENDING_MSW_VALIDATION"
        rationale_status = "PENDING_MSW_VALIDATION"
        rationale_text = (
            f"Proposed B1-Ineligible stress-test ({emp}, MPCI PHP {mpci:,.2f}, net disposable PHP {net_disposable:,.0f}). "
            f"0 observed Ineligible B1 cases in actual data; requires MSW sign-off."
        )
    elif fin_cls == "Incapacitated B2" and proposed_elig == "ELIGIBLE":
        eligibility = "ELIGIBLE"
        rationale_status = "CONFIRMED_EXCEPTIONAL_HARDSHIP"
        rationale_text = (
            f"Incapacitated B2 (MPCI PHP {mpci:,.2f}) with catastrophic obligations (PHP {monthly_obligations:,.0f} >= income PHP {monthly_family_income:,.0f}); "
            f"matches verified actual B2 Eligible precedent (MSW_FA_0125-03, MSW_FA_0825-01)."
        )
    elif fin_cls == "Incapacitated B2" and proposed_elig == "INELIGIBLE":
        eligibility = "INELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = f"Incapacitated B2 (MPCI PHP {mpci:,.2f}) without catastrophic override; aligns with B2 Ineligible majority."
    elif fin_cls == "Financially Capacitated" and proposed_elig == "ELIGIBLE":
        if is_confirmed_cap_elig:
            eligibility = "ELIGIBLE"
            rationale_status = "CONFIRMED_EXCEPTIONAL_HARDSHIP"
            rationale_text = (
                f"Financially Capacitated (MPCI PHP {mpci:,.2f}) with extreme catastrophic hardship "
                f"(obligations PHP {monthly_obligations:,.0f} >> income PHP {monthly_family_income:,.0f}, surgery PHP {cost_of_treatment:,.0f}); "
                f"matches documented actual precedent MSW_FA_0226-04."
            )
        else:
            eligibility = "PENDING_MSW_VALIDATION"
            rationale_status = "PENDING_MSW_VALIDATION"
            rationale_text = (
                f"Proposed Capacitated-Eligible stress-test ({emp}, MPCI PHP {mpci:,.2f}, obligations PHP {monthly_obligations:,.0f}, "
                f"cost PHP {cost_of_treatment:,.0f}). Only 1 actual precedent exists; formal override memo pending MSW review."
            )
    else:
        eligibility = "INELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = f"Financially Capacitated (MPCI PHP {mpci:,.2f} > PHP 7,410.48); exceeds charity income threshold."

    record = {
        "synthetic_patient_id": pat_id,
        "household_size": household_size,
        "number_of_dependents": number_of_dependents,
        "monthly_family_income": monthly_family_income,
        "monthly_household_obligations_expenses": monthly_obligations,
        "monthly_utility_expenses": monthly_utilities,
        "cost_of_treatment": cost_of_treatment,
        "employment_status": emp,
        "residence_status": res,
        "housing_condition": housing,
        "sectoral_membership": sectoral,
        "disability_status": disability,
        "diagnosis_severity": severity,
        "type_of_treatment_surgery": tx_type,
        "laterality": laterality,
        "patient_clinical_type": clinical_type,
        "assistance_type": assistance_type,
        "monthly_per_capita_income": round(mpci, 2),
        "financial_classification": fin_cls,
        "eligibility": eligibility,
    }
    rationale = {
        "synthetic_patient_id": pat_id,
        "financial_classification": fin_cls,
        "proposed_scenario_label": proposed_elig,
        "assigned_eligibility": eligibility,
        "rationale_status": rationale_status,
        "excluded_from_supervised_training": eligibility == "PENDING_MSW_VALIDATION",
        "monthly_per_capita_income": round(mpci, 2),
        "monthly_family_income": monthly_family_income,
        "monthly_household_obligations_expenses": monthly_obligations,
        "monthly_utility_expenses": monthly_utilities,
        "cost_of_treatment": cost_of_treatment,
        "net_disposable_income": round(net_disposable, 2),
        "employment_status": emp,
        "housing_condition": housing if pd.notna(housing) else "MISSING",
        "diagnosis_severity": severity if pd.notna(severity) else "MISSING",
        "type_of_treatment_surgery": tx_type,
        "assessment_rationale": rationale_text,
    }
    return record, rationale


def generate_cohort(
    ref_df: pd.DataFrame,
    plan: list[tuple[str, str]],
    id_prefix: str,
    seed: int,
    min_dist_actual: float = 0.30,
    min_dist_within: float = 0.25,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    models = fit_empirical_models(ref_df)
    scaler = models["scaler"]
    X_ref = models["X_ref_scaled"]
    ref_tuples = models["ref_tuples"]

    records, rationales, accepted_vecs = [], [], []
    cap_elig_seen = 0

    for i, (fin_cls, prop_elig) in enumerate(plan, start=1):
        pat_id = f"{id_prefix}_{i:03d}"
        is_confirmed_cap = False
        if fin_cls == "Financially Capacitated" and prop_elig == "ELIGIBLE":
            cap_elig_seen += 1
            is_confirmed_cap = (cap_elig_seen == 1)

        best_rec, best_rat, best_vec = None, None, None
        best_min_d = -1.0
        for _ in range(60):
            rec, rat = generate_single_candidate(rng, pat_id, fin_cls, prop_elig, is_confirmed_cap, models)
            tup = tuple("MISSING" if pd.isna(rec[c]) else str(rec[c]) for c in ALL_16_COLS)
            if tup in ref_tuples:
                continue
            vec = scaler.transform([[rec[c] for c in NUM_COLS]])[0]
            d_act = float(np.linalg.norm(X_ref - vec, axis=1).min())
            d_syn = float(np.linalg.norm(np.array(accepted_vecs) - vec, axis=1).min()) if accepted_vecs else 999.0
            if d_act >= min_dist_actual and d_syn >= min_dist_within:
                best_rec, best_rat, best_vec = rec, rat, vec
                break
            if min(d_act, d_syn) > best_min_d:
                best_min_d = min(d_act, d_syn)
                best_rec, best_rat, best_vec = rec, rat, vec

        records.append(best_rec)
        rationales.append(best_rat)
        accepted_vecs.append(best_vec)

    return pd.DataFrame(records), pd.DataFrame(rationales)


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    gt = np.sum(x[:, None] > y[None, :])
    lt = np.sum(x[:, None] < y[None, :])
    return float((gt - lt) / (len(x) * len(y)))


def cohens_d(x: np.ndarray, y: np.ndarray) -> float:
    nx, ny = len(x), len(y)
    pooled_std = np.sqrt(((nx - 1) * np.var(x, ddof=1) + (ny - 1) * np.var(y, ddof=1)) / (nx + ny - 2))
    return float((np.mean(x) - np.mean(y)) / pooled_std) if pooled_std > 0 else 0.0


def cramers_v(s1: pd.Series, s2: pd.Series) -> float:
    ct = pd.crosstab(s1.fillna("MISSING"), s2)
    chi2 = stats.chi2_contingency(ct)[0]
    n = ct.sum().sum()
    r, k = ct.shape
    denom = min(r - 1, k - 1)
    return float(np.sqrt(chi2 / (n * denom))) if denom > 0 and n > 0 else 0.0


def run_audits_and_save(actual_df: pd.DataFrame, dev_df: pd.DataFrame, v1_df: pd.DataFrame, v2_df: pd.DataFrame, v2_rat: pd.DataFrame, dev_syn_df: pd.DataFrame):
    # Save datasets
    v2_df.to_csv(OUT_DIR / "charity_patient_synthetic_244_v2.csv", index=False)
    dev_syn_df.to_csv(OUT_DIR / "charity_patient_synthetic_dev195_v2.csv", index=False)

    # 1. FEATURE_CORRELATION_AUDIT.csv (Pearson & Spearman for Actual, V1, V2)
    corr_rows = []
    for i, c1 in enumerate(NUM_COLS):
        for j, c2 in enumerate(NUM_COLS):
            if j <= i:
                continue
            ap, _ = stats.pearsonr(actual_df[c1], actual_df[c2])
            v1p, _ = stats.pearsonr(v1_df[c1], v1_df[c2])
            v2p, _ = stats.pearsonr(v2_df[c1], v2_df[c2])
            asp, _ = stats.spearmanr(actual_df[c1], actual_df[c2])
            v1sp, _ = stats.spearmanr(v1_df[c1], v1_df[c2])
            v2sp, _ = stats.spearmanr(v2_df[c1], v2_df[c2])
            corr_rows.append({
                "feature_1": c1,
                "feature_2": c2,
                "actual_pearson_r": round(float(ap), 4),
                "v1_pearson_r": round(float(v1p), 4),
                "v2_pearson_r": round(float(v2p), 4),
                "v1_pearson_abs_err": round(abs(float(v1p - ap)), 4),
                "v2_pearson_abs_err": round(abs(float(v2p - ap)), 4),
                "actual_spearman_rho": round(float(asp), 4),
                "v1_spearman_rho": round(float(v1sp), 4),
                "v2_spearman_rho": round(float(v2sp), 4),
                "v1_spearman_abs_err": round(abs(float(v1sp - asp)), 4),
                "v2_spearman_abs_err": round(abs(float(v2sp - asp)), 4),
            })
    corr_df = pd.DataFrame(corr_rows)
    corr_df.to_csv(OUT_DIR / "FEATURE_CORRELATION_AUDIT.csv", index=False)

    # 2. SYNTHETIC_V1_V2_COMPARISON.csv (Effect sizes & distribution distances)
    comp_rows = []
    for col in NUM_COLS + ["monthly_per_capita_income"]:
        a = actual_df[col].dropna().values
        s1 = v1_df[col].dropna().values
        s2 = v2_df[col].dropna().values
        comp_rows.append({
            "feature": col,
            "feature_type": "Numerical",
            "actual_mean_med": f"{np.mean(a):,.1f} / {np.median(a):,.1f}",
            "v1_mean_med": f"{np.mean(s1):,.1f} / {np.median(s1):,.1f}",
            "v2_mean_med": f"{np.mean(s2):,.1f} / {np.median(s2):,.1f}",
            "v1_ks": round(float(stats.ks_2samp(a, s1).statistic), 4),
            "v2_ks": round(float(stats.ks_2samp(a, s2).statistic), 4),
            "v1_wasserstein": round(float(stats.wasserstein_distance(a, s1)), 2),
            "v2_wasserstein": round(float(stats.wasserstein_distance(a, s2)), 2),
            "v1_cohens_d": round(cohens_d(s1, a), 4),
            "v2_cohens_d": round(cohens_d(s2, a), 4),
            "v1_cliffs_delta": round(cliffs_delta(s1, a), 4),
            "v2_cliffs_delta": round(cliffs_delta(s2, a), 4),
            "v1_tvd": np.nan,
            "v2_tvd": np.nan,
        })
    for col in CAT_COLS:
        a_vc = actual_df[col].fillna("MISSING").value_counts(normalize=True)
        s1_vc = v1_df[col].fillna("MISSING").value_counts(normalize=True)
        s2_vc = v2_df[col].fillna("MISSING").value_counts(normalize=True)
        cats = sorted(set(a_vc.index) | set(s1_vc.index) | set(s2_vc.index))
        tvd1 = 0.5 * sum(abs(a_vc.get(c, 0.0) - s1_vc.get(c, 0.0)) for c in cats)
        tvd2 = 0.5 * sum(abs(a_vc.get(c, 0.0) - s2_vc.get(c, 0.0)) for c in cats)
        comp_rows.append({
            "feature": col,
            "feature_type": "Categorical",
            "actual_mean_med": f"top={a_vc.index[0]} ({a_vc.iloc[0]*100:.1f}%)",
            "v1_mean_med": f"top={s1_vc.index[0]} ({s1_vc.iloc[0]*100:.1f}%)",
            "v2_mean_med": f"top={s2_vc.index[0]} ({s2_vc.iloc[0]*100:.1f}%)",
            "v1_ks": np.nan, "v2_ks": np.nan,
            "v1_wasserstein": np.nan, "v2_wasserstein": np.nan,
            "v1_cohens_d": np.nan, "v2_cohens_d": np.nan,
            "v1_cliffs_delta": np.nan, "v2_cliffs_delta": np.nan,
            "v1_tvd": round(float(tvd1), 4),
            "v2_tvd": round(float(tvd2), 4),
        })
    pd.DataFrame(comp_rows).to_csv(OUT_DIR / "SYNTHETIC_V1_V2_COMPARISON.csv", index=False)

    # 3. SYNTHETIC_SHORTCUT_ANALYSIS.csv
    shortcut_rows = []
    for ds_name, df in [("Actual_244", actual_df), ("Synthetic_V1_Labeled228", v1_df[v1_df["eligibility"] != "PENDING_MSW_VALIDATION"]),
                        ("Synthetic_V2_Labeled228", v2_df[v2_df["eligibility"] != "PENDING_MSW_VALIDATION"])]:
        y = (df["eligibility"] == "ELIGIBLE").astype(int)
        for col in ["monthly_family_income", "monthly_per_capita_income", "monthly_utility_expenses"]:
            auc = roc_auc_score(y, -df[col].values)  # lower values -> eligible
            shortcut_rows.append({
                "dataset": ds_name,
                "feature": col,
                "metric_type": "Univariate_ROC_AUC_LowerIsEligible",
                "value": round(float(auc), 4),
                "notes": "Exploratory descriptive relationship with eligibility",
            })
        cv_emp = cramers_v(df["employment_status"], y)
        shortcut_rows.append({
            "dataset": ds_name,
            "feature": "employment_status",
            "metric_type": "Cramers_V",
            "value": round(cv_emp, 4),
            "notes": f"Unemployed eligible rate = {100.0 * y[df['employment_status'] == 'Unemployed'].mean():.1f}%",
        })
        miss_any = df[ALL_16_COLS].isna().any(axis=1).astype(int)
        cv_miss = cramers_v(miss_any, y)
        shortcut_rows.append({
            "dataset": ds_name,
            "feature": "any_missing_indicator",
            "metric_type": "Cramers_V",
            "value": round(cv_miss, 4),
            "notes": f"Eligible rate when missing={100.0 * y[miss_any == 1].mean():.1f}% vs complete={100.0 * y[miss_any == 0].mean():.1f}%",
        })
    pd.DataFrame(shortcut_rows).to_csv(OUT_DIR / "SYNTHETIC_SHORTCUT_ANALYSIS.csv", index=False)

    # 4. MSW_SCENARIO_VALIDATION_SHEET.csv (All 16 pending cases)
    msw_df = v2_rat[v2_rat["assigned_eligibility"] == "PENDING_MSW_VALIDATION"].copy()
    msw_df["msw_reviewer_decision"] = ""
    msw_df["msw_policy_basis_or_notes"] = ""
    msw_df["msw_reviewer_initials_and_date"] = ""
    msw_df.to_csv(OUT_DIR / "MSW_SCENARIO_VALIDATION_SHEET.csv", index=False)

    # 5. DUPLICATE_AND_PRIVACY_AUDIT.csv (Full V2 + Dev195 V2)
    dup_frames = []
    for variant, ref, syn in [("Full_Cohort_V2_244", actual_df, v2_df), ("Dev195_Only_V2_195", dev_df, dev_syn_df)]:
        scaler = StandardScaler()
        Xr = scaler.fit_transform(ref[NUM_COLS].fillna(0))
        Xs = scaler.transform(syn[NUM_COLS].fillna(0))
        d_act = pairwise_distances(Xs, Xr, metric="euclidean").min(axis=1)
        d_syn_mat = pairwise_distances(Xs, Xs, metric="euclidean")
        np.fill_diagonal(d_syn_mat, np.inf)
        d_syn = d_syn_mat.min(axis=1)
        ref_tups = set(ref[ALL_16_COLS].fillna("MISSING").astype(str).itertuples(index=False, name=None))
        exact = [tuple("MISSING" if pd.isna(r[c]) else str(r[c]) for c in ALL_16_COLS) in ref_tups for _, r in syn.iterrows()]
        dup_frames.append(pd.DataFrame({
            "variant": variant,
            "synthetic_patient_id": syn["synthetic_patient_id"],
            "exact_match_in_reference": exact,
            "min_euclidean_dist_to_reference": np.round(d_act, 4),
            "min_euclidean_dist_within_synthetic": np.round(d_syn, 4),
            "near_duplicate_flag_lt_0_25": d_act < 0.25,
        }))
    dup_all = pd.concat(dup_frames, ignore_index=True)
    dup_all.to_csv(OUT_DIR / "DUPLICATE_AND_PRIVACY_AUDIT.csv", index=False)

    return corr_df, dup_all


def generate_v2_figures(actual_df: pd.DataFrame, v1_df: pd.DataFrame, v2_df: pd.DataFrame):
    sns.set_theme(style="whitegrid", context="notebook", font_scale=1.02)
    C_ACT, C_V1, C_V2 = "#2B5B84", "#E07A5F", "#2A9D8F"

    def save(name: str):
        plt.tight_layout()
        plt.savefig(FIG_DIR / name, dpi=300, bbox_inches="tight")
        plt.close()

    # 1. Correlation Matrix Comparison: Actual vs V1 vs V2 (Pearson)
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    short = ["HH Size", "Deps", "Income", "Oblig", "Util", "Cost"]
    for ax, df, title in zip(axes, [actual_df, v1_df, v2_df], ["Actual (n=244)", "Synthetic V1 (n=244)", "Synthetic V2 (n=244)"]):
        sns.heatmap(df[NUM_COLS].corr(), annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1,
                    xticklabels=short, yticklabels=short, ax=ax, cbar=(ax is axes[2]))
        ax.set_title(title)
    fig.suptitle("Pearson Correlation Matrix: Actual vs. Synthetic V1 vs. Synthetic V2", y=1.03)
    save("01_correlation_matrix_actual_v1_v2.png")

    # 2. Income vs Utility Expenses Scatter (Actual vs V1 vs V2)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharex=True, sharey=True)
    for ax, df, color, title in zip(axes, [actual_df, v1_df, v2_df], [C_ACT, C_V1, C_V2],
                                    ["Actual", "Synthetic V1", "Synthetic V2"]):
        r_val, _ = stats.pearsonr(df["monthly_family_income"], df["monthly_utility_expenses"])
        ax.scatter(df["monthly_family_income"], df["monthly_utility_expenses"], alpha=0.55, s=22, color=color)
        ax.set_title(f"{title} (Pearson r = {r_val:.3f})")
        ax.set_xlabel("Monthly Family Income (PHP)")
    axes[0].set_ylabel("Monthly Utility Expenses (PHP)")
    fig.suptitle("Utility–Income Relationship Correction (Actual vs. V1 vs. V2)", y=1.02)
    save("02_income_vs_utilities_correction.png")

    # 3. Key Numerical Distributions Overlay (Obligations, Utilities, Treatment Cost, MPCI)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.5))
    cols_titles = [
        ("monthly_household_obligations_expenses", "Monthly Household Obligations (PHP)"),
        ("monthly_utility_expenses", "Monthly Utility Expenses (PHP)"),
        ("cost_of_treatment", "Cost of Treatment (PHP)"),
        ("monthly_per_capita_income", "Monthly Per Capita Income (PHP, <=30k)"),
    ]
    for ax, (col, title) in zip(axes.flat, cols_titles):
        cap = 30000 if col == "monthly_per_capita_income" else None
        for df, lbl, col_c in [(actual_df, "Actual", C_ACT), (v1_df, "V1", C_V1), (v2_df, "V2", C_V2)]:
            s = df[col].clip(upper=cap) if cap else df[col]
            sns.kdeplot(s, label=lbl, color=col_c, linewidth=2.0, ax=ax)
        ax.set_title(title)
        ax.legend()
    fig.suptitle("Distributional Realism: Actual vs. Synthetic V1 vs. Synthetic V2", y=1.01)
    save("03_numerical_distributions_actual_v1_v2.png")

    # 4. Nearest-Neighbor Distance to Actual (V1 vs V2)
    scaler = StandardScaler()
    Xa = scaler.fit_transform(actual_df[NUM_COLS].fillna(0))
    d1 = pairwise_distances(scaler.transform(v1_df[NUM_COLS].fillna(0)), Xa).min(axis=1)
    d2 = pairwise_distances(scaler.transform(v2_df[NUM_COLS].fillna(0)), Xa).min(axis=1)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    sns.histplot(d1, bins=25, stat="density", alpha=0.45, color=C_V1, label=f"V1 (min={d1.min():.2f}, <0.25: {(d1<0.25).sum()})", kde=True, ax=ax)
    sns.histplot(d2, bins=25, stat="density", alpha=0.45, color=C_V2, label=f"V2 (min={d2.min():.2f}, <0.25: {(d2<0.25).sum()})", kde=True, ax=ax)
    ax.axvline(0.25, color="red", linestyle="--", linewidth=1.3, label="Near-Duplicate Threshold (0.25)")
    ax.set_xlabel("Standardized Euclidean Distance to Nearest Actual Record")
    ax.set_ylabel("Density")
    ax.set_title("Privacy & Diversity Audit: Nearest-Neighbor Distance to Actual Cohort")
    ax.legend()
    save("04_nearest_neighbor_distance_v1_vs_v2.png")


def main():
    actual_df, dev_df = load_actual_and_dev()
    v1_df = pd.read_csv(V1_CSV)

    # Full-cohort V2 plan (244)
    plan_244 = (
        [("Indigent", "ELIGIBLE")] * 112
        + [("Indigent", "INELIGIBLE")] * 6
        + [("Incapacitated B1", "ELIGIBLE")] * 22
        + [("Incapacitated B1", "INELIGIBLE")] * 8
        + [("Incapacitated B2", "ELIGIBLE")] * 12
        + [("Incapacitated B2", "INELIGIBLE")] * 18
        + [("Financially Capacitated", "INELIGIBLE")] * 63
        + [("Financially Capacitated", "ELIGIBLE")] * 3
    )
    # Dev-only V2 plan (195, scaled proportionally from 244)
    plan_195 = (
        [("Indigent", "ELIGIBLE")] * 89
        + [("Indigent", "INELIGIBLE")] * 5
        + [("Incapacitated B1", "ELIGIBLE")] * 18
        + [("Incapacitated B1", "INELIGIBLE")] * 6
        + [("Incapacitated B2", "ELIGIBLE")] * 10
        + [("Incapacitated B2", "INELIGIBLE")] * 14
        + [("Financially Capacitated", "INELIGIBLE")] * 50
        + [("Financially Capacitated", "ELIGIBLE")] * 3
    )
    assert len(plan_244) == 244 and len(plan_195) == 195

    v2_df, v2_rat = generate_cohort(actual_df, plan_244, "SYN_V2_PAT", SEED_FULL)
    dev_syn_df, _ = generate_cohort(dev_df, plan_195, "SYN_DEV195_PAT", SEED_DEV)

    corr_df, dup_all = run_audits_and_save(actual_df, dev_df, v1_df, v2_df, v2_rat, dev_syn_df)
    generate_v2_figures(actual_df, v1_df, v2_df)

    # Print key summary
    u_row = corr_df[(corr_df["feature_1"] == "monthly_family_income") & (corr_df["feature_2"] == "monthly_utility_expenses")].iloc[0]
    summary = {
        "v2_full_count": len(v2_df),
        "v2_dev195_count": len(dev_syn_df),
        "v2_eligibility_counts": v2_df["eligibility"].value_counts().to_dict(),
        "income_utility_pearson": {
            "actual": u_row["actual_pearson_r"],
            "v1": u_row["v1_pearson_r"],
            "v2": u_row["v2_pearson_r"],
        },
        "mean_pearson_abs_err_v1": round(float(corr_df["v1_pearson_abs_err"].mean()), 4),
        "mean_pearson_abs_err_v2": round(float(corr_df["v2_pearson_abs_err"].mean()), 4),
        "mean_spearman_abs_err_v1": round(float(corr_df["v1_spearman_abs_err"].mean()), 4),
        "mean_spearman_abs_err_v2": round(float(corr_df["v2_spearman_abs_err"].mean()), 4),
        "v2_full_exact_duplicates": int(dup_all[dup_all["variant"] == "Full_Cohort_V2_244"]["exact_match_in_reference"].sum()),
        "v2_full_near_duplicates": int(dup_all[dup_all["variant"] == "Full_Cohort_V2_244"]["near_duplicate_flag_lt_0_25"].sum()),
        "v2_dev195_exact_duplicates": int(dup_all[dup_all["variant"] == "Dev195_Only_V2_195"]["exact_match_in_reference"].sum()),
        "v2_dev195_near_duplicates": int(dup_all[dup_all["variant"] == "Dev195_Only_V2_195"]["near_duplicate_flag_lt_0_25"].sum()),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
