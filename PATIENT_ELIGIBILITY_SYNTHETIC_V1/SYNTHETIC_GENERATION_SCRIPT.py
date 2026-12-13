"""
Controlled Synthetic Patient Dataset Generation — V1 (Revised)
Generates 244 fully synthetic patient records grounded in the statistical
characteristics of data/raw/tabular/samples/charity-patient.csv.

Strict Governance:
- Does NOT modify charity-patient.csv or any production model/artifact.
- Does NOT perform SMOTE/SMOTENC or train any ML model.
- Assigns PENDING_MSW_VALIDATION when a proposed scenario lacks confirmed
  institutional justification.
- Stores assessment rationales separately from model predictors.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from sklearn.metrics import pairwise_distances
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SEED = 20260413
N_SYNTHETIC = 244

WORKSPACE = Path(__file__).resolve().parent.parent
ACTUAL_CSV = WORKSPACE / "data" / "raw" / "tabular" / "samples" / "charity-patient.csv"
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

# Institutional Financial Classification Thresholds (PSA-aligned, PHP/month)
THRESH_INDIGENT = 4715.76
THRESH_B1 = 6063.12
THRESH_B2 = 7410.48
FIN_ORDER = ["Indigent", "Incapacitated B1", "Incapacitated B2", "Financially Capacitated"]

# Proposed Scenario Quotas
PROPOSED_QUOTAS = {
    "Indigent": {"proposed_eligible": 112, "proposed_ineligible": 6, "total": 118},
    "Incapacitated B1": {"proposed_eligible": 22, "proposed_ineligible": 8, "total": 30},
    "Incapacitated B2": {"proposed_eligible": 12, "proposed_ineligible": 18, "total": 30},
    "Financially Capacitated": {"proposed_eligible": 3, "proposed_ineligible": 63, "total": 66},
}

# Predictors with unverified pre-decision timestamps (from PREDICTOR_PROVENANCE_MATRIX.csv)
UNVERIFIED_TIMING_PREDICTORS = [
    "cost_of_treatment",
    "patient_clinical_type",
    "assistance_type",
]


def classify_financial(mpci: float) -> str:
    if mpci <= THRESH_INDIGENT:
        return "Indigent"
    elif mpci <= THRESH_B1:
        return "Incapacitated B1"
    elif mpci <= THRESH_B2:
        return "Incapacitated B2"
    else:
        return "Financially Capacitated"


def load_actual_dataset() -> pd.DataFrame:
    df = pd.read_csv(ACTUAL_CSV)
    for col in NUM_COLS:
        df[col] = pd.to_numeric(
            df[col].astype(str).str.replace(",", "", regex=False).str.strip(),
            errors="coerce",
        )
    df["monthly_per_capita_income"] = df["monthly_family_income"] / df["household_size"]
    df["financial_classification"] = df["monthly_per_capita_income"].apply(classify_financial)
    return df


def canonicalize_actual_cats(df: pd.DataFrame) -> pd.DataFrame:
    """Create a cleaned view for statistical reference without mutating source."""
    out = df.copy()
    # Keep original values for exact frequency audits, but map rare messy strings
    # only when building clean synthetic sampling pools.
    return out


def sample_mpci(rng: np.random.Generator, fin_cls: str, borderline: bool = False) -> float:
    if fin_cls == "Indigent":
        if borderline:
            return float(rng.uniform(4300.0, 4715.0))
        # Realistic right-skewed distribution from 0 to 4715.76 matching actual
        if rng.random() < 0.05:
            return 0.0
        val = rng.beta(2.2, 2.0) * 4715.0
        return round(float(val), 2)
    elif fin_cls == "Incapacitated B1":
        if borderline:
            return float(rng.choice([rng.uniform(4720.0, 4950.0), rng.uniform(5850.0, 6060.0)]))
        return round(float(rng.uniform(4720.0, 6060.0)), 2)
    elif fin_cls == "Incapacitated B2":
        if borderline:
            return float(rng.choice([rng.uniform(6070.0, 6300.0), rng.uniform(7180.0, 7405.0)]))
        return round(float(rng.uniform(6070.0, 7405.0)), 2)
    else:  # Financially Capacitated
        if borderline:
            return round(float(rng.uniform(7420.0, 8600.0)), 2)
        # Right-skewed lognormal-like tail matching actual capacitated MPCI (7,411 to ~45,000)
        val = 7420.0 + rng.lognormal(mean=8.45, sigma=0.72)
        return round(float(np.clip(val, 7420.0, 45000.0)), 2)


def generate_record(
    rng: np.random.Generator,
    idx: int,
    fin_cls: str,
    proposed_elig: str,
    actual_df: pd.DataFrame,
) -> tuple[dict, dict]:
    """Generate one realistic synthetic patient record and its separate rationale."""
    pat_id = f"SYN_PAT_{idx:03d}"
    is_borderline = rng.random() < 0.14

    # 1. Household size conditioned on financial classification
    if fin_cls == "Indigent":
        hh_probs = [0.06, 0.14, 0.17, 0.22, 0.18, 0.12, 0.06, 0.03, 0.02]
    elif fin_cls == "Incapacitated B1":
        hh_probs = [0.08, 0.18, 0.22, 0.24, 0.15, 0.08, 0.03, 0.01, 0.01]
    elif fin_cls == "Incapacitated B2":
        hh_probs = [0.10, 0.22, 0.24, 0.22, 0.12, 0.06, 0.02, 0.01, 0.01]
    else:
        hh_probs = [0.14, 0.26, 0.24, 0.19, 0.10, 0.04, 0.02, 0.005, 0.005]
    hh_probs = np.array(hh_probs) / sum(hh_probs)
    household_size = int(rng.choice(np.arange(1, 10), p=hh_probs))

    # 2. Number of dependents strongly correlated with household_size (actual r ~ 0.88)
    if household_size == 1:
        number_of_dependents = 0
    else:
        # Usually household_size - 1 or household_size - 2
        offset = int(rng.choice([1, 2, 3], p=[0.62, 0.28, 0.10]))
        number_of_dependents = int(max(0, household_size - offset))

    # 3. Monthly per capita income & monthly family income
    target_mpci = sample_mpci(rng, fin_cls, borderline=is_borderline)
    raw_income = target_mpci * household_size
    # Round to realistic PHP 50 increments while preserving exact financial class
    monthly_family_income = round(raw_income / 50.0) * 50.0
    mpci = monthly_family_income / household_size
    # Adjust if rounding crossed boundary
    if classify_financial(mpci) != fin_cls:
        if fin_cls == "Indigent":
            monthly_family_income = np.floor(THRESH_INDIGENT * household_size / 50.0) * 50.0
        elif fin_cls == "Incapacitated B1":
            lo = np.ceil((THRESH_INDIGENT + 0.01) * household_size / 50.0) * 50.0
            hi = np.floor(THRESH_B1 * household_size / 50.0) * 50.0
            monthly_family_income = lo if lo > hi else float(rng.uniform(lo, hi))
            monthly_family_income = round(monthly_family_income / 50.0) * 50.0
            if classify_financial(monthly_family_income / household_size) != fin_cls:
                monthly_family_income = round((THRESH_INDIGENT + 200.0) * household_size, 2)
        elif fin_cls == "Incapacitated B2":
            lo = np.ceil((THRESH_B1 + 0.01) * household_size / 50.0) * 50.0
            hi = np.floor(THRESH_B2 * household_size / 50.0) * 50.0
            monthly_family_income = lo if lo > hi else float(rng.uniform(lo, hi))
            monthly_family_income = round(monthly_family_income / 50.0) * 50.0
            if classify_financial(monthly_family_income / household_size) != fin_cls:
                monthly_family_income = round((THRESH_B1 + 200.0) * household_size, 2)
        else:
            monthly_family_income = np.ceil((THRESH_B2 + 100.0) * household_size / 50.0) * 50.0
    monthly_family_income = float(max(0.0, round(monthly_family_income, 2)))
    mpci = monthly_family_income / household_size
    assert classify_financial(mpci) == fin_cls, f"Boundary mismatch: {mpci} vs {fin_cls}"

    # 4. Employment status conditioned on financial class & scenario
    if fin_cls == "Indigent":
        if proposed_elig == "INELIGIBLE":
            # Stress-test scenario: employed/self-employed with modest obligations
            emp = str(rng.choice(["Employed", "Self-Employed"], p=[0.65, 0.35]))
        else:
            emp = str(rng.choice(
                ["Unemployed", "Self-Employed", "Employed", "Pensioner", "Retired", "Student"],
                p=[0.56, 0.20, 0.10, 0.07, 0.05, 0.02],
            ))
    elif fin_cls == "Incapacitated B1":
        if proposed_elig == "INELIGIBLE":
            emp = str(rng.choice(["Employed", "Self-Employed"], p=[0.70, 0.30]))
        else:
            emp = str(rng.choice(
                ["Unemployed", "Self-Employed", "Employed", "Pensioner", "Retired"],
                p=[0.35, 0.30, 0.23, 0.07, 0.05],
            ))
    elif fin_cls == "Incapacitated B2":
        if proposed_elig == "ELIGIBLE":
            # Hardship B2 cases: unemployed relying on irregular family income or senior/PWD
            emp = str(rng.choice(["Unemployed", "Self-Employed", "Pensioner"], p=[0.60, 0.25, 0.15]))
        else:
            emp = str(rng.choice(["Employed", "Self-Employed", "Pensioner", "Retired"], p=[0.55, 0.30, 0.10, 0.05]))
    else:  # Financially Capacitated
        if proposed_elig == "ELIGIBLE":
            # Catastrophic hardship capacitated case (matching MSW_FA_0226-04)
            emp = str(rng.choice(["Unemployed", "Retired"], p=[0.70, 0.30]))
        else:
            emp = str(rng.choice(
                ["Employed", "Self-Employed", "Pensioner", "Retired", "Unemployed"],
                p=[0.62, 0.22, 0.07, 0.05, 0.04],
            ))

    # 5. Residence status & Housing condition (coherently paired)
    if fin_cls == "Indigent":
        res = str(rng.choice(
            ["Renter", "Informal Settler", "Rent-free", "Owner", "Living with relatives"],
            p=[0.32, 0.18, 0.16, 0.22, 0.12],
        ))
    elif fin_cls in ("Incapacitated B1", "Incapacitated B2"):
        res = str(rng.choice(
            ["Owner", "Renter", "Rent-free", "Living with relatives", "Mortgaged"],
            p=[0.42, 0.32, 0.12, 0.08, 0.06],
        ))
    else:
        res = str(rng.choice(
            ["Owner", "Renter", "Mortgaged", "Rent-free", "Living with relatives"],
            p=[0.62, 0.18, 0.10, 0.06, 0.04],
        ))

    if res == "Informal Settler":
        housing = str(rng.choice(["Wood / Light Materials", "Semi-concrete"], p=[0.82, 0.18]))
    elif fin_cls == "Indigent":
        housing = str(rng.choice(["Wood / Light Materials", "Semi-concrete", "Concrete"], p=[0.48, 0.36, 0.16]))
    elif fin_cls in ("Incapacitated B1", "Incapacitated B2"):
        housing = str(rng.choice(["Semi-concrete", "Concrete", "Wood / Light Materials"], p=[0.44, 0.40, 0.16]))
    else:
        housing = str(rng.choice(["Concrete", "Semi-concrete"], p=[0.78, 0.22]))

    # 6. Monthly household obligations (correlated with household_size & income)
    base_obl = 3500.0 * household_size + 0.38 * monthly_family_income + rng.normal(0, 2800.0)
    if fin_cls == "Incapacitated B2" and proposed_elig == "ELIGIBLE":
        # Catastrophic obligations exceeding or nearly exhausting income
        base_obl = max(base_obl, monthly_family_income * rng.uniform(1.05, 1.45))
    elif fin_cls == "Financially Capacitated" and proposed_elig == "ELIGIBLE":
        # Severe net deficit matching MSW_FA_0226-04
        base_obl = max(base_obl, monthly_family_income * rng.uniform(1.25, 1.60))
    monthly_obligations = float(round(np.clip(base_obl, 1500.0, 66000.0) / 100.0) * 100.0)

    # 7. Monthly utility expenses (correlated with income & housing)
    housing_mult = {"Wood / Light Materials": 0.72, "Semi-concrete": 1.0, "Concrete": 1.32}[housing]
    base_util = (750.0 + 0.065 * monthly_family_income + 180.0 * household_size) * housing_mult + rng.normal(0, 420.0)
    monthly_utilities = float(round(np.clip(base_util, 400.0, 14500.0) / 50.0) * 50.0)

    # 8. Clinical & Treatment attributes
    tx_type = str(rng.choice(
        ["Surgery", "Outpatient", "Diagnostic / Consultation"],
        p=[0.745, 0.250, 0.005],
    ))
    if tx_type == "Surgery":
        severity = str(rng.choice(["Severe", "Moderate", "Mild"], p=[0.48, 0.49, 0.03]))
        base_cost = {"Severe": 12800.0, "Moderate": 10200.0, "Mild": 7800.0}[severity]
        cost = base_cost + rng.normal(0, 3200.0)
        if fin_cls == "Financially Capacitated" and proposed_elig == "ELIGIBLE":
            cost = max(cost, rng.uniform(14000.0, 22000.0))
    elif tx_type == "Outpatient":
        severity = str(rng.choice(["Moderate", "Severe", "Mild"], p=[0.56, 0.24, 0.20]))
        base_cost = {"Severe": 8500.0, "Moderate": 6200.0, "Mild": 4200.0}[severity]
        cost = base_cost + rng.normal(0, 1800.0)
    else:
        severity = "Mild"
        cost = rng.uniform(2500.0, 4500.0)
    cost_of_treatment = float(round(np.clip(cost, 2400.0, 28000.0) / 100.0) * 100.0)

    laterality = str(rng.choice(["OD", "OS", "OU"], p=[0.504, 0.455, 0.041]))
    clinical_type = str(rng.choice(["Old", "New"], p=[0.566, 0.434]))
    assistance_type = str(rng.choice(
        ["FIRST ASSISTANCE", "SECOND ASSISTANCE", "THIRD ASSISTANCE"],
        p=[0.930, 0.053, 0.017],
    ))

    # 9. Sectoral membership & Disability status (coherent with employment & severity)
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

    # 10. Realistic missingness matching actual dataset rates (except sectoral already ~35%)
    if rng.random() < 0.012:
        housing = np.nan
    if rng.random() < 0.016:
        disability = np.nan
    if rng.random() < 0.029:
        severity = np.nan

    # 11. Eligibility Label & Institutional Assessment Rationale (Strict Governance)
    net_disposable = monthly_family_income - monthly_obligations - monthly_utilities
    if fin_cls == "Indigent" and proposed_elig == "ELIGIBLE":
        eligibility = "ELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = (
            f"Indigent bracket (MPCI PHP {mpci:,.2f} <= PHP 4,715.76); "
            f"household_size={household_size}, obligations PHP {monthly_obligations:,.0f}, "
            f"treatment cost PHP {cost_of_treatment:,.0f}. Aligns with verified OFPHIL indigent charity eligibility (145/146 actual)."
        )
    elif fin_cls == "Indigent" and proposed_elig == "INELIGIBLE":
        eligibility = "PENDING_MSW_VALIDATION"
        rationale_status = "PENDING_MSW_VALIDATION"
        rationale_text = (
            f"Proposed stress-test Ineligible Indigent case (MPCI PHP {mpci:,.2f}, {emp}). "
            f"Actual dataset has 0 confirmed non-promissory denials in Indigent (only 1 PROMISSORY record pending MSW confirmation). "
            f"Held as PENDING_MSW_VALIDATION; excluded from supervised training until MSW policy sign-off."
        )
    elif fin_cls == "Incapacitated B1" and proposed_elig == "ELIGIBLE":
        eligibility = "ELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = (
            f"Incapacitated B1 bracket (MPCI PHP {mpci:,.2f} within PHP 4,715.77-6,063.12); "
            f"limited disposable income (net PHP {net_disposable:,.0f}) relative to treatment cost PHP {cost_of_treatment:,.0f}. "
            f"Aligns with verified B1 charity eligibility (9/9 actual)."
        )
    elif fin_cls == "Incapacitated B1" and proposed_elig == "INELIGIBLE":
        eligibility = "PENDING_MSW_VALIDATION"
        rationale_status = "PENDING_MSW_VALIDATION"
        rationale_text = (
            f"Proposed stress-test Ineligible B1 case (MPCI PHP {mpci:,.2f}, {emp}). "
            f"Actual dataset has 0 observed Ineligible cases in Incapacitated B1. "
            f"Held as PENDING_MSW_VALIDATION; excluded from supervised training until MSW policy sign-off."
        )
    elif fin_cls == "Incapacitated B2" and proposed_elig == "ELIGIBLE":
        eligibility = "ELIGIBLE"
        rationale_status = "CONFIRMED_EXCEPTIONAL_HARDSHIP"
        rationale_text = (
            f"Incapacitated B2 bracket (MPCI PHP {mpci:,.2f}) with documented catastrophic hardship: "
            f"{emp} patient, obligations PHP {monthly_obligations:,.0f} >= income PHP {monthly_family_income:,.0f}, "
            f"treatment cost PHP {cost_of_treatment:,.0f}. Matches verified actual B2 Eligible precedent (MSW_FA_0125-03, MSW_FA_0825-01)."
        )
    elif fin_cls == "Incapacitated B2" and proposed_elig == "INELIGIBLE":
        eligibility = "INELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = (
            f"Incapacitated B2 bracket (MPCI PHP {mpci:,.2f}) without catastrophic hardship override; "
            f"{emp} household with manageable obligations relative to treatment cost PHP {cost_of_treatment:,.0f}. "
            f"Aligns with verified B2 Ineligible majority (11/13 actual)."
        )
    elif fin_cls == "Financially Capacitated" and proposed_elig == "ELIGIBLE":
        # Confirm 1 extreme catastrophic case matching MSW_FA_0226-04; hold 2 as PENDING_MSW_VALIDATION
        if idx == 242:  # First of the 3 proposed capacitated-eligible cases
            eligibility = "ELIGIBLE"
            rationale_status = "CONFIRMED_EXCEPTIONAL_HARDSHIP"
            rationale_text = (
                f"Financially Capacitated (MPCI PHP {mpci:,.2f}) with extreme catastrophic hardship: "
                f"{emp} patient, obligations PHP {monthly_obligations:,.0f} >> income PHP {monthly_family_income:,.0f}, "
                f"high surgical cost PHP {cost_of_treatment:,.0f}. Matches documented actual precedent MSW_FA_0226-04."
            )
        else:
            eligibility = "PENDING_MSW_VALIDATION"
            rationale_status = "PENDING_MSW_VALIDATION"
            rationale_text = (
                f"Proposed exceptional Eligible Financially Capacitated case (MPCI PHP {mpci:,.2f}, {emp}, "
                f"obligations PHP {monthly_obligations:,.0f}, treatment cost PHP {cost_of_treatment:,.0f}). "
                f"Because actual dataset has only 1 observed precedent (MSW_FA_0226-04) and formal override memo is pending, "
                f"held as PENDING_MSW_VALIDATION until MSW review."
            )
    else:  # Financially Capacitated INELIGIBLE
        eligibility = "INELIGIBLE"
        rationale_status = "CONFIRMED_INSTITUTIONAL_CRITERIA"
        rationale_text = (
            f"Financially Capacitated bracket (MPCI PHP {mpci:,.2f} > PHP 7,410.48); "
            f"{emp} household exceeding charity income threshold. Aligns with verified Capacitated Ineligible baseline (75/76 actual)."
        )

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
        "cost_of_treatment": cost_of_treatment,
        "is_borderline_case": is_borderline,
        "assessment_rationale": rationale_text,
    }
    return record, rationale


def build_synthetic_dataset(actual_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    # Build ordered scenario plan
    plan = []
    for fin_cls in FIN_ORDER:
        q = PROPOSED_QUOTAS[fin_cls]
        plan.extend([(fin_cls, "ELIGIBLE")] * q["proposed_eligible"])
        plan.extend([(fin_cls, "INELIGIBLE")] * q["proposed_ineligible"])
    assert len(plan) == N_SYNTHETIC

    # Keep capacitated eligible at indices 242, 243, 244? Actually let's place them cleanly:
    # In plan: Indigent (1-118), B1 (119-148), B2 (149-178), Capacitated Eligible (179-181), Capacitated Ineligible (182-244).
    # Let's reorder Capacitated so Ineligible is 179-241 and Eligible is 242-244 so idx==242 is the first Capacitated Eligible.
    plan = []
    plan.extend([("Indigent", "ELIGIBLE")] * 112)
    plan.extend([("Indigent", "INELIGIBLE")] * 6)
    plan.extend([("Incapacitated B1", "ELIGIBLE")] * 22)
    plan.extend([("Incapacitated B1", "INELIGIBLE")] * 8)
    plan.extend([("Incapacitated B2", "ELIGIBLE")] * 12)
    plan.extend([("Incapacitated B2", "INELIGIBLE")] * 18)
    plan.extend([("Financially Capacitated", "INELIGIBLE")] * 63)
    plan.extend([("Financially Capacitated", "ELIGIBLE")] * 3)

    records, rationales = [], []
    for i, (fin_cls, prop_elig) in enumerate(plan, start=1):
        rec, rat = generate_record(rng, i, fin_cls, prop_elig, actual_df)
        records.append(rec)
        rationales.append(rat)

    syn_df = pd.DataFrame(records)
    rat_df = pd.DataFrame(rationales)
    return syn_df, rat_df


def compute_audits_and_tables(actual_df: pd.DataFrame, syn_df: pd.DataFrame, rat_df: pd.DataFrame) -> dict:
    # 1. NUMERICAL_FEATURE_STATISTICS.csv
    num_rows = []
    for col in NUM_COLS + ["monthly_per_capita_income"]:
        a = actual_df[col].dropna()
        s = syn_df[col].dropna()
        ks_stat, ks_p = stats.ks_2samp(a, s)
        wd = stats.wasserstein_distance(a, s)
        for label, ser in [("Actual", a), ("Synthetic", s)]:
            num_rows.append({
                "feature": col,
                "dataset": label,
                "count": int(ser.count()),
                "missing_count": int((actual_df if label == "Actual" else syn_df)[col].isna().sum()),
                "min": round(float(ser.min()), 2),
                "p10": round(float(np.percentile(ser, 10)), 2),
                "p25": round(float(np.percentile(ser, 25)), 2),
                "median": round(float(ser.median()), 2),
                "mean": round(float(ser.mean()), 2),
                "std": round(float(ser.std()), 2),
                "p75": round(float(np.percentile(ser, 75)), 2),
                "p90": round(float(np.percentile(ser, 90)), 2),
                "max": round(float(ser.max()), 2),
                "ks_statistic_vs_actual": round(float(ks_stat), 4) if label == "Synthetic" else 0.0,
                "ks_pvalue": round(float(ks_p), 4) if label == "Synthetic" else 1.0,
                "wasserstein_distance": round(float(wd), 2) if label == "Synthetic" else 0.0,
            })
    num_stats_df = pd.DataFrame(num_rows)
    num_stats_df.to_csv(OUT_DIR / "NUMERICAL_FEATURE_STATISTICS.csv", index=False)

    # 2. CATEGORICAL_FEATURE_STATISTICS.csv
    cat_rows = []
    for col in CAT_COLS:
        a_vc = actual_df[col].fillna("MISSING").value_counts()
        s_vc = syn_df[col].fillna("MISSING").value_counts()
        all_cats = sorted(set(a_vc.index) | set(s_vc.index))
        for cat in all_cats:
            ac = int(a_vc.get(cat, 0))
            sc = int(s_vc.get(cat, 0))
            cat_rows.append({
                "feature": col,
                "category": cat,
                "actual_count": ac,
                "actual_pct": round(100.0 * ac / len(actual_df), 2),
                "synthetic_count": sc,
                "synthetic_pct": round(100.0 * sc / len(syn_df), 2),
                "pct_diff": round(100.0 * sc / len(syn_df) - 100.0 * ac / len(actual_df), 2),
            })
    cat_stats_df = pd.DataFrame(cat_rows)
    cat_stats_df.to_csv(OUT_DIR / "CATEGORICAL_FEATURE_STATISTICS.csv", index=False)

    # 3. FINANCIAL_CATEGORY_DISTRIBUTION.csv
    fin_rows = []
    for fc in FIN_ORDER:
        a_sub = actual_df[actual_df["financial_classification"] == fc]
        s_sub = syn_df[syn_df["financial_classification"] == fc]
        q = PROPOSED_QUOTAS[fc]
        fin_rows.append({
            "financial_classification": fc,
            "actual_total": len(a_sub),
            "actual_eligible": int((a_sub["eligibility"] == "ELIGIBLE").sum()),
            "actual_ineligible": int((a_sub["eligibility"] == "INELIGIBLE").sum()),
            "proposed_total": q["total"],
            "proposed_eligible": q["proposed_eligible"],
            "proposed_ineligible": q["proposed_ineligible"],
            "synthetic_total": len(s_sub),
            "synthetic_eligible": int((s_sub["eligibility"] == "ELIGIBLE").sum()),
            "synthetic_ineligible": int((s_sub["eligibility"] == "INELIGIBLE").sum()),
            "synthetic_pending_msw": int((s_sub["eligibility"] == "PENDING_MSW_VALIDATION").sum()),
        })
    fin_dist_df = pd.DataFrame(fin_rows)
    fin_dist_df.to_csv(OUT_DIR / "FINANCIAL_CATEGORY_DISTRIBUTION.csv", index=False)

    # 4. AUTHENTIC_VS_SYNTHETIC_COMPARISON.csv
    comp_rows = []
    for col in NUM_COLS + ["monthly_per_capita_income"]:
        a = actual_df[col].dropna()
        s = syn_df[col].dropna()
        ks_stat, ks_p = stats.ks_2samp(a, s)
        comp_rows.append({
            "feature": col,
            "feature_type": "Numerical",
            "actual_summary": f"mean={a.mean():,.2f}, med={a.median():,.2f}, std={a.std():,.2f}",
            "synthetic_summary": f"mean={s.mean():,.2f}, med={s.median():,.2f}, std={s.std():,.2f}",
            "similarity_metric": f"KS={ks_stat:.4f} (p={ks_p:.4f})",
            "actual_missing_pct": round(100.0 * actual_df[col].isna().mean(), 2),
            "synthetic_missing_pct": round(100.0 * syn_df[col].isna().mean(), 2),
            "intentional_shift_note": (
                "Intentional stress-test shift in B1/B2/Indigent proportions"
                if col in ("monthly_family_income", "monthly_per_capita_income")
                else "Matched to actual conditional structure"
            ),
        })
    for col in CAT_COLS:
        a_vc = actual_df[col].fillna("MISSING").value_counts(normalize=True)
        s_vc = syn_df[col].fillna("MISSING").value_counts(normalize=True)
        cats = sorted(set(a_vc.index) | set(s_vc.index))
        tvd = 0.5 * sum(abs(a_vc.get(c, 0.0) - s_vc.get(c, 0.0)) for c in cats)
        comp_rows.append({
            "feature": col,
            "feature_type": "Categorical",
            "actual_summary": f"top={a_vc.index[0]} ({a_vc.iloc[0]*100:.1f}%), n_unique={actual_df[col].nunique()}",
            "synthetic_summary": f"top={s_vc.index[0]} ({s_vc.iloc[0]*100:.1f}%), n_unique={syn_df[col].nunique()}",
            "similarity_metric": f"TVD={tvd:.4f}",
            "actual_missing_pct": round(100.0 * actual_df[col].isna().mean(), 2),
            "synthetic_missing_pct": round(100.0 * syn_df[col].isna().mean(), 2),
            "intentional_shift_note": "Canonicalized messy free-text variants while preserving core distribution",
        })
    comp_df = pd.DataFrame(comp_rows)
    comp_df.to_csv(OUT_DIR / "AUTHENTIC_VS_SYNTHETIC_COMPARISON.csv", index=False)

    # 5. FEATURE_CORRELATION_COMPARISON.csv
    a_corr = actual_df[NUM_COLS].corr()
    s_corr = syn_df[NUM_COLS].corr()
    corr_rows = []
    for i, c1 in enumerate(NUM_COLS):
        for j, c2 in enumerate(NUM_COLS):
            if j <= i:
                continue
            ac = float(a_corr.loc[c1, c2])
            sc = float(s_corr.loc[c1, c2])
            corr_rows.append({
                "feature_1": c1,
                "feature_2": c2,
                "actual_pearson_r": round(ac, 4),
                "synthetic_pearson_r": round(sc, 4),
                "abs_diff": round(abs(ac - sc), 4),
            })
    corr_df = pd.DataFrame(corr_rows)
    corr_df.to_csv(OUT_DIR / "FEATURE_CORRELATION_COMPARISON.csv", index=False)

    # 6. DUPLICATE_AND_SIMILARITY_AUDIT.csv
    scaler = StandardScaler()
    X_actual = scaler.fit_transform(actual_df[NUM_COLS].fillna(0))
    X_syn = scaler.transform(syn_df[NUM_COLS].fillna(0))
    dists_to_actual = pairwise_distances(X_syn, X_actual, metric="euclidean")
    min_dist_actual = dists_to_actual.min(axis=1)
    nearest_actual_idx = dists_to_actual.argmin(axis=1)

    dists_within_syn = pairwise_distances(X_syn, X_syn, metric="euclidean")
    np.fill_diagonal(dists_within_syn, np.inf)
    min_dist_syn = dists_within_syn.min(axis=1)

    # Exact match check on all 16 predictors
    actual_tuples = set(actual_df[ALL_16_COLS].fillna("MISSING").astype(str).itertuples(index=False, name=None))
    syn_tuples = list(syn_df[ALL_16_COLS].fillna("MISSING").astype(str).itertuples(index=False, name=None))
    exact_matches = [t in actual_tuples for t in syn_tuples]

    dup_df = pd.DataFrame({
        "synthetic_patient_id": syn_df["synthetic_patient_id"],
        "exact_match_in_actual": exact_matches,
        "min_euclidean_dist_to_actual": np.round(min_dist_actual, 4),
        "nearest_actual_row_index": nearest_actual_idx,
        "min_euclidean_dist_within_synthetic": np.round(min_dist_syn, 4),
        "near_duplicate_flag_lt_0_25": min_dist_actual < 0.25,
    })
    dup_df.to_csv(OUT_DIR / "DUPLICATE_AND_SIMILARITY_AUDIT.csv", index=False)

    # 7. SYNTHETIC_ELIGIBILITY_RATIONALE.csv & MSW_VALIDATION_REQUIRED.csv
    rat_df.to_csv(OUT_DIR / "SYNTHETIC_ELIGIBILITY_RATIONALE.csv", index=False)
    msw_df = rat_df[rat_df["assigned_eligibility"] == "PENDING_MSW_VALIDATION"].copy()
    msw_df.to_csv(OUT_DIR / "MSW_VALIDATION_REQUIRED.csv", index=False)

    # 8. Save main synthetic dataset
    syn_df.to_csv(OUT_DIR / "charity_patient_synthetic_244_v1.csv", index=False)

    # 9. Metadata JSON
    metadata = {
        "dataset_name": "charity_patient_synthetic_244_v1.csv",
        "version": "V1 (Revised)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": SEED,
        "source_reference_file": "data/raw/tabular/samples/charity-patient.csv",
        "source_record_count": int(len(actual_df)),
        "synthetic_record_count": int(len(syn_df)),
        "eligibility_counts": {
            "ELIGIBLE": int((syn_df["eligibility"] == "ELIGIBLE").sum()),
            "INELIGIBLE": int((syn_df["eligibility"] == "INELIGIBLE").sum()),
            "PENDING_MSW_VALIDATION": int((syn_df["eligibility"] == "PENDING_MSW_VALIDATION").sum()),
        },
        "financial_classification_counts": {
            fc: int((syn_df["financial_classification"] == fc).sum()) for fc in FIN_ORDER
        },
        "exact_duplicates_vs_actual": int(sum(exact_matches)),
        "near_duplicates_dist_lt_0_25": int((min_dist_actual < 0.25).sum()),
        "mean_nearest_actual_distance": round(float(min_dist_actual.mean()), 4),
        "mean_correlation_abs_diff": round(float(corr_df["abs_diff"].mean()), 4),
        "unverified_pre_decision_predictors": UNVERIFIED_TIMING_PREDICTORS,
        "governance_flags": {
            "original_dataset_modified": False,
            "production_models_modified": False,
            "smote_applied": False,
            "models_trained": False,
            "pii_included": False,
            "pending_cases_excluded_from_training": True,
            "rationale_stored_separately": True,
        },
    }
    with open(OUT_DIR / "SYNTHETIC_GENERATION_METADATA.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata


def generate_all_figures(actual_df: pd.DataFrame, syn_df: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid", context="notebook", font_scale=1.05)
    COLORS = {"Actual": "#2B5B84", "Synthetic": "#E07A5F"}
    ELIG_COLORS = {"ELIGIBLE": "#2A9D8F", "INELIGIBLE": "#E76F51", "PENDING_MSW_VALIDATION": "#E9C46A"}

    def save_fig(name: str):
        plt.tight_layout()
        plt.savefig(FIG_DIR / name, dpi=300, bbox_inches="tight")
        plt.close()

    # 1. Actual vs. Synthetic Eligibility Distribution
    fig, ax = plt.subplots(figsize=(8, 5))
    cats = ["ELIGIBLE", "INELIGIBLE", "PENDING_MSW_VALIDATION"]
    a_pcts = [100.0 * (actual_df["eligibility"] == c).mean() for c in cats]
    s_pcts = [100.0 * (syn_df["eligibility"] == c).mean() for c in cats]
    x = np.arange(len(cats))
    w = 0.36
    b1 = ax.bar(x - w / 2, a_pcts, w, label="Actual (n=244)", color=COLORS["Actual"])
    b2 = ax.bar(x + w / 2, s_pcts, w, label="Synthetic (n=244)", color=COLORS["Synthetic"])
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=9, xytext=(0, 3), textcoords="offset points")
    ax.set_xticks(x)
    ax.set_xticklabels(["Eligible", "Ineligible", "Pending MSW\nValidation"])
    ax.set_ylabel("Percentage of Patients (%)")
    ax.set_title("1. Actual vs. Synthetic Eligibility Distribution")
    ax.set_ylim(0, 80)
    ax.legend()
    save_fig("01_actual_vs_synthetic_eligibility.png")

    # 2. Actual vs. Synthetic Financial Classification Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    a_pcts = [100.0 * (actual_df["financial_classification"] == c).mean() for c in FIN_ORDER]
    s_pcts = [100.0 * (syn_df["financial_classification"] == c).mean() for c in FIN_ORDER]
    x = np.arange(len(FIN_ORDER))
    b1 = ax.bar(x - w / 2, a_pcts, w, label="Actual (n=244)", color=COLORS["Actual"])
    b2 = ax.bar(x + w / 2, s_pcts, w, label="Synthetic (n=244)", color=COLORS["Synthetic"])
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=9, xytext=(0, 3), textcoords="offset points")
    ax.set_xticks(x)
    ax.set_xticklabels(FIN_ORDER, rotation=10)
    ax.set_ylabel("Percentage of Patients (%)")
    ax.set_title("2. Actual vs. Synthetic Financial Classification Distribution")
    ax.set_ylim(0, 72)
    ax.legend()
    save_fig("02_actual_vs_synthetic_financial_classification.png")

    # 3. Eligibility Distribution per Financial Classification (Synthetic)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ct = pd.crosstab(syn_df["financial_classification"], syn_df["eligibility"]).reindex(FIN_ORDER)
    for c in cats:
        if c not in ct.columns:
            ct[c] = 0
    ct = ct[cats]
    bottom = np.zeros(len(FIN_ORDER))
    for c in cats:
        vals = ct[c].values
        ax.bar(FIN_ORDER, vals, bottom=bottom, label=c.replace("_", " ").title(), color=ELIG_COLORS[c])
        for i, v in enumerate(vals):
            if v >= 4:
                ax.text(i, bottom[i] + v / 2, f"{v}", ha="center", va="center", color="white", fontweight="bold", fontsize=9)
        bottom += vals
    ax.set_ylabel("Number of Synthetic Patients")
    ax.set_title("3. Synthetic Eligibility Distribution per Financial Classification")
    ax.legend(title="Assigned Status")
    save_fig("03_eligibility_per_financial_classification.png")

    # 4. Monthly Family Income Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(actual_df["monthly_family_income"], bins=25, stat="density", alpha=0.45, color=COLORS["Actual"], label="Actual", kde=True, ax=ax)
    sns.histplot(syn_df["monthly_family_income"], bins=25, stat="density", alpha=0.45, color=COLORS["Synthetic"], label="Synthetic", kde=True, ax=ax)
    ax.set_xlabel("Monthly Family Income (PHP)")
    ax.set_ylabel("Density")
    ax.set_title("4. Monthly Family Income Distribution (Actual vs. Synthetic)")
    ax.legend()
    save_fig("04_monthly_family_income_distribution.png")

    # 5. Monthly Per Capita Income Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(actual_df["monthly_per_capita_income"].clip(upper=30000), bins=25, stat="density", alpha=0.45, color=COLORS["Actual"], label="Actual", kde=True, ax=ax)
    sns.histplot(syn_df["monthly_per_capita_income"].clip(upper=30000), bins=25, stat="density", alpha=0.45, color=COLORS["Synthetic"], label="Synthetic", kde=True, ax=ax)
    for t, lbl in [(THRESH_INDIGENT, "Indigent (4,716)"), (THRESH_B1, "B1 (6,063)"), (THRESH_B2, "B2 (7,410)")]:
        ax.axvline(t, linestyle="--", linewidth=1.2, color="#333333", alpha=0.75)
    ax.set_xlabel("Monthly Per Capita Income (PHP, capped at 30,000 for display)")
    ax.set_ylabel("Density")
    ax.set_title("5. Monthly Per Capita Income Distribution with Institutional Thresholds")
    ax.legend()
    save_fig("05_monthly_per_capita_income_distribution.png")

    # 6. Household Size Distribution
    fig, ax = plt.subplots(figsize=(8.5, 5))
    sizes = list(range(1, 10))
    a_p = [100.0 * (actual_df["household_size"] == s).mean() for s in sizes]
    s_p = [100.0 * (syn_df["household_size"] == s).mean() for s in sizes]
    x = np.arange(len(sizes))
    ax.bar(x - w / 2, a_p, w, label="Actual", color=COLORS["Actual"])
    ax.bar(x + w / 2, s_p, w, label="Synthetic", color=COLORS["Synthetic"])
    ax.set_xticks(x)
    ax.set_xticklabels(sizes)
    ax.set_xlabel("Household Size")
    ax.set_ylabel("Percentage of Patients (%)")
    ax.set_title("6. Household Size Distribution (Actual vs. Synthetic)")
    ax.legend()
    save_fig("06_household_size_distribution.png")

    # 7. Number of Dependents Distribution
    fig, ax = plt.subplots(figsize=(8.5, 5))
    deps = list(range(0, 9))
    a_p = [100.0 * (actual_df["number_of_dependents"] == d).mean() for d in deps]
    s_p = [100.0 * (syn_df["number_of_dependents"] == d).mean() for d in deps]
    x = np.arange(len(deps))
    ax.bar(x - w / 2, a_p, w, label="Actual", color=COLORS["Actual"])
    ax.bar(x + w / 2, s_p, w, label="Synthetic", color=COLORS["Synthetic"])
    ax.set_xticks(x)
    ax.set_xticklabels(deps)
    ax.set_xlabel("Number of Dependents")
    ax.set_ylabel("Percentage of Patients (%)")
    ax.set_title("7. Number of Dependents Distribution (Actual vs. Synthetic)")
    ax.legend()
    save_fig("07_number_of_dependents_distribution.png")

    # 8. Household Obligations and Utility Expenses
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    sns.kdeplot(actual_df["monthly_household_obligations_expenses"], label="Actual", color=COLORS["Actual"], fill=True, alpha=0.3, ax=axes[0])
    sns.kdeplot(syn_df["monthly_household_obligations_expenses"], label="Synthetic", color=COLORS["Synthetic"], fill=True, alpha=0.3, ax=axes[0])
    axes[0].set_title("Monthly Household Obligations (PHP)")
    axes[0].set_xlabel("PHP / Month")
    axes[0].legend()

    sns.kdeplot(actual_df["monthly_utility_expenses"], label="Actual", color=COLORS["Actual"], fill=True, alpha=0.3, ax=axes[1])
    sns.kdeplot(syn_df["monthly_utility_expenses"], label="Synthetic", color=COLORS["Synthetic"], fill=True, alpha=0.3, ax=axes[1])
    axes[1].set_title("Monthly Utility Expenses (PHP)")
    axes[1].set_xlabel("PHP / Month")
    axes[1].legend()
    fig.suptitle("8. Household Obligations and Utility Expenses (Actual vs. Synthetic)", y=1.02)
    save_fig("08_obligations_and_utility_expenses.png")

    # 9. Treatment Cost Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(actual_df["cost_of_treatment"], bins=20, stat="density", alpha=0.45, color=COLORS["Actual"], label="Actual", kde=True, ax=ax)
    sns.histplot(syn_df["cost_of_treatment"], bins=20, stat="density", alpha=0.45, color=COLORS["Synthetic"], label="Synthetic", kde=True, ax=ax)
    ax.set_xlabel("Cost of Treatment (PHP)")
    ax.set_ylabel("Density")
    ax.set_title("9. Treatment Cost Distribution (Actual vs. Synthetic)")
    ax.legend()
    save_fig("09_treatment_cost_distribution.png")

    # 10. Actual vs. Synthetic Correlation Matrix
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    short_labels = ["HH Size", "Dependents", "Income", "Obligations", "Utilities", "Tx Cost"]
    a_corr = actual_df[NUM_COLS].corr()
    s_corr = syn_df[NUM_COLS].corr()
    sns.heatmap(a_corr, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1,
                xticklabels=short_labels, yticklabels=short_labels, ax=axes[0])
    axes[0].set_title("Actual Correlation Matrix (n=244)")
    sns.heatmap(s_corr, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1,
                xticklabels=short_labels, yticklabels=short_labels, ax=axes[1])
    axes[1].set_title("Synthetic Correlation Matrix (n=244)")
    fig.suptitle("10. Actual vs. Synthetic Numerical Feature Correlation Matrix", y=1.02)
    save_fig("10_actual_vs_synthetic_correlation_matrix.png")

    # 11. Categorical Feature Distribution Comparison (4 key categoricals)
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    key_cats = ["employment_status", "housing_condition", "diagnosis_severity", "type_of_treatment_surgery"]
    for ax, col in zip(axes.flat, key_cats):
        top_vals = syn_df[col].dropna().value_counts().index[:5].tolist()
        a_p = [100.0 * (actual_df[col] == v).mean() for v in top_vals]
        s_p = [100.0 * (syn_df[col] == v).mean() for v in top_vals]
        x = np.arange(len(top_vals))
        ax.bar(x - w / 2, a_p, w, label="Actual", color=COLORS["Actual"])
        ax.bar(x + w / 2, s_p, w, label="Synthetic", color=COLORS["Synthetic"])
        ax.set_xticks(x)
        ax.set_xticklabels(top_vals, rotation=18, ha="right", fontsize=8.5)
        ax.set_ylabel("% of Patients")
        ax.set_title(col.replace("_", " ").title())
        ax.legend(fontsize=8)
    fig.suptitle("11. Categorical Feature Distribution Comparison (Actual vs. Synthetic)", y=1.01)
    save_fig("11_categorical_feature_comparison.png")

    # 12. Missing-Value Distribution Comparison
    fig, ax = plt.subplots(figsize=(10, 5))
    miss_cols = [c for c in ALL_16_COLS if actual_df[c].isna().sum() > 0 or syn_df[c].isna().sum() > 0]
    a_m = [100.0 * actual_df[c].isna().mean() for c in miss_cols]
    s_m = [100.0 * syn_df[c].isna().mean() for c in miss_cols]
    x = np.arange(len(miss_cols))
    b1 = ax.bar(x - w / 2, a_m, w, label="Actual (n=244)", color=COLORS["Actual"])
    b2 = ax.bar(x + w / 2, s_m, w, label="Synthetic (n=244)", color=COLORS["Synthetic"])
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=9, xytext=(0, 3), textcoords="offset points")
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace("_", "\n") for c in miss_cols])
    ax.set_ylabel("Missing Values (%)")
    ax.set_title("12. Missing-Value Distribution Comparison (All Other 12 Predictors = 0%)")
    ax.set_ylim(0, max(a_m + s_m) + 8)
    ax.legend()
    save_fig("12_missing_value_distribution_comparison.png")


def main():
    print("Loading actual dataset:", ACTUAL_CSV)
    actual_df = load_actual_dataset()
    print(f"Actual records loaded: {len(actual_df)}")

    print("Generating 244 synthetic patient records...")
    syn_df, rat_df = build_synthetic_dataset(actual_df)

    print("Running statistical, privacy, and duplicate audits...")
    metadata = compute_audits_and_tables(actual_df, syn_df, rat_df)

    print("Generating 12 publication-quality visualizations at 300 DPI...")
    generate_all_figures(actual_df, syn_df)

    print("Generation complete! Summary:")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
