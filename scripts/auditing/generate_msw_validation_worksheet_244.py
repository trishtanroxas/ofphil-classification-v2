"""Audit independent MSW evidence in charity-patient.csv (503), generate de-identified 244-row
MSW validation worksheet (independent of administrative 'status'), and verify Part A SBERT+RF readiness.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRE_COLS = [
    "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
    "employment_status", "residence_status", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery", "laterality",
    "patient_clinical_type", "assistance_type",
]


def parse_php(v):
    if pd.isna(v):
        return None
    s = re.sub(r"[^0-9.]", "", str(v))
    try:
        x = float(s)
        return x if x > 0 else None
    except Exception:
        return None


def main() -> None:
    df = pd.read_csv(ROOT / "data/raw/tabular/samples/charity-patient.csv")
    df["disb_php"] = df["approved_financial_assistance"].apply(parse_php)
    txt = (
        df["quotation_remarks"].fillna("")
        + " | "
        + df["relevant_social_worker_findings"].fillna("")
        + " | "
        + df["social_economic_assessment"].fillna("")
    ).str.upper()

    explicit_disapproved = txt.str.contains(
        "NOT QUALIFIED FOR CHARITY|DISAPPROVED DUE TO|APPLICATION DISAPPROVED|PATIENT INELIGIBLE FOR CHARITY",
        regex=True,
    )
    explicit_approved = df["disb_php"].notna() & (~explicit_disapproved)
    ambig = ~(explicit_approved | explicit_disapproved)

    print(
        f"TOTAL_503={len(df)} | DISB_GT_0={int(df['disb_php'].notna().sum())} | "
        f"CORROBORATED_APPROVED={int(explicit_approved.sum())} | "
        f"EXPLICIT_DISAPPROVED_IN_FINDINGS={int(explicit_disapproved.sum())} | "
        f"NEEDS_MSW_ADJUDICATION={int(ambig.sum())}"
    )

    df["completeness"] = df[PRE_COLS].notna().sum(axis=1)
    df["has_indep_ev"] = (explicit_approved | explicit_disapproved).astype(int)
    df["is_app"] = explicit_approved
    df["is_dis"] = explicit_disapproved

    # Objective selection: highest independent evidence & pre-decision completeness (NO 'status' used!)
    cand = df.sort_values(by=["has_indep_ev", "completeness"], ascending=[False, False]).head(244).copy().reset_index(drop=True)

    rows = []
    for i, r in cand.iterrows():
        disb = r["disb_php"]
        if bool(r["is_app"]):
            outcome = "ELIGIBLE_CORROBORATED"
            vstat = "CORROBORATED_BY_DISBURSEMENT"
            ev = f"approved_financial_assistance=PHP {disb:,.2f}"
        elif bool(r["is_dis"]):
            outcome = "INELIGIBLE_CORROBORATED"
            vstat = "EXPLICIT_MSW_FINDING"
            ev = str(r["quotation_remarks"] if pd.notna(r["quotation_remarks"]) else "")[:120]
        else:
            outcome = ""  # Left BLANK where no independent decision is documented
            vstat = "NEEDS_MSW_ADJUDICATION"
            ev = ""
        rows.append({
            "anon_record_id": f"OFPHIL_VAL_{i+1:03d}",
            "completeness_of_16": int(r["completeness"]),
            "household_size": r["household_size"],
            "monthly_family_income": r["monthly_family_income"],
            "cost_of_treatment": r["cost_of_treatment"],
            "employment_status": r["employment_status"],
            "diagnosis_severity": r["diagnosis_severity"],
            "assistance_type": r["assistance_type"],
            "corroborating_disbursement_php": disb if pd.notna(disb) else "",
            "supporting_evidence_excerpt": ev,
            "independent_eligibility_outcome": outcome,
            "validation_status": vstat,
            "msw_reviewer_final_label": "",
            "msw_reviewer_notes": "",
        })

    out_csv = ROOT / "reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv"
    wdf = pd.DataFrame(rows)
    wdf.to_csv(out_csv, index=False)
    print("WORKSHEET:", out_csv.relative_to(ROOT).as_posix(), "rows=", len(wdf), "counts=", wdf["validation_status"].value_counts().to_dict())

    # Verify Part A SBERT + RF checkpoints & datasets
    p2_dir = ROOT / "models/pipeline_2"
    if p2_dir.exists():
        sbert_rf = [str(p.relative_to(ROOT)) for p in p2_dir.rglob("*") if p.is_file() and ("sbert" in str(p).lower() or "rf" in str(p).lower() or "interview" in str(p).lower())][:12]
        print("PART_A_CHECKPOINTS:", sbert_rf)
    for rel in [
        "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_dev_10fold_v2.csv",
        "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_locked_test_v2.csv",
    ]:
        fp = ROOT / rel
        if fp.exists():
            d = pd.read_csv(fp)
            ug = int(d["patient_group_id"].nunique()) if "patient_group_id" in d.columns else "N/A"
            print(f"PART_A_DATA {fp.name}: rows={len(d)}, unique_groups={ug}")


if __name__ == "__main__":
    main()
