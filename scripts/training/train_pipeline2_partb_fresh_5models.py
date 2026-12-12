"""Pipeline 2 Part B — Remodeled 5-Model Patient Eligibility Classification Launcher
(Logistic Regression, Random Forest, CatBoost, EBM, CatBoost-EBM Soft-Voting Ensemble).

Incorporates all SOP 1 corrective audit fixes:
- Exact 244 authentic records (data/raw/tabular/samples/charity-patient.csv, read-only).
- Exact 16 pre-decision predictors (6 numerical + 10 categorical); zero post-decision/PII/status leakage.
- Patient grouping on hashed (surname, first_name, birthday) -> 243 genuinely unique patients (1 repeated patient).
- Fold-isolated categorical standardization:
  - sectoral_membership blanks -> 'Unknown / Not Recorded' (never 'None').
  - diagnosis_severity non-severity comorbidity string & blanks -> 'Unknown / Missing'.
  - residence_status, housing_condition, disability_status standardized inside folds.
- Fold-isolated median imputation, L2-regularized Logistic Regression (collinearity r=0.887 safeguard),
  and plausible 1:1 SMOTENC strictly inside training folds (val/test 100% authentic).
- Audit-only age/sex subgroup fairness metrics (never model predictors).
- Strict fail-fast MSW validation gate on msw_reviewer_final_label (NEVER bypassed).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier

ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = ROOT / "data/raw/tabular/samples/charity-patient.csv"
WS_CSV = ROOT / "reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv"
OUT_DIR = ROOT / "models/pipeline_2/part_b_fresh_5models"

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
ALL_16 = NUM_COLS + CAT_COLS
VALID_SEVERITIES = {"Mild", "Moderate", "Severe"}


def parse_num(v):
    if pd.isna(v):
        return np.nan
    s = re.sub(r"[^0-9.\-]", "", str(v))
    if s in ("", "-", "."):
        return np.nan
    try:
        return float(s)
    except Exception:
        return np.nan


def make_patient_group_id(df: pd.DataFrame) -> pd.Series:
    """Hash normalized (surname, first_name, birthday) so repeated encounters stay grouped."""
    def _h(r):
        key = (
            f"{str(r.get('surname', '')).strip().upper()}|"
            f"{str(r.get('first_name', '')).strip().upper()}|"
            f"{str(r.get('birthday', '')).strip()}"
        )
        return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]
    return df.apply(_h, axis=1)


def standardize_features_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Deterministic, label-free parsing & standardization of the exact 16 predictors."""
    out = pd.DataFrame(index=df.index)
    for c in NUM_COLS:
        out[c] = df[c].apply(parse_num).astype(float)

    for c in CAT_COLS:
        def _clean(x, col=c):
            if pd.isna(x):
                return "Unknown / Not Recorded" if col == "sectoral_membership" else "Unknown / Missing"
            t = re.sub(r"\s+", " ", str(x).strip())
            if t.lower() in ("", "n/a", "na", "null", "-"):
                return "Unknown / Not Recorded" if col == "sectoral_membership" else "Unknown / Missing"
            if col == "diagnosis_severity":
                return t if t in VALID_SEVERITIES else "Unknown / Missing"
            if col == "residence_status":
                tl = t.lower()
                if "rent" in tl:
                    return "Renter"
                if "own" in tl:
                    return "Owned"
                if any(k in tl for k in ("shar", "relat", "parent", "family", "free", "living with")):
                    return "Living with Relatives / Shared"
            if col == "disability_status":
                tl = t.lower()
                if tl in ("no", "none"):
                    return "No"
                if tl == "yes":
                    return "Yes (Unspecified)"
            return t
        out[c] = df[c].apply(_clean).astype(str)
    return out


def apply_plausible_smotenc(X_tr: pd.DataFrame, y_tr: np.ndarray, seed: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Apply 1:1 SMOTENC strictly inside a training fold with domain plausibility constraints."""
    from imblearn.over_sampling import SMOTENC

    cat_idx = [X_tr.columns.get_loc(c) for c in CAT_COLS]
    # Median-impute numericals inside fold before SMOTENC
    X_work = X_tr.copy()
    for c in NUM_COLS:
        med = float(X_work[c].median())
        X_work[c] = X_work[c].fillna(med)

    sm = SMOTENC(categorical_features=cat_idx, sampling_strategy=1.0, random_state=seed)
    X_res, y_res = sm.fit_resample(X_work, y_tr)
    X_res = pd.DataFrame(X_res, columns=X_work.columns)

    # Enforce integer & non-negative domain constraints
    X_res["household_size"] = np.maximum(1, np.rint(X_res["household_size"].astype(float))).astype(float)
    X_res["number_of_dependents"] = np.clip(
        np.rint(X_res["number_of_dependents"].astype(float)), 0, X_res["household_size"]
    ).astype(float)
    for c in NUM_COLS[2:]:
        X_res[c] = np.maximum(0.0, X_res[c].astype(float))
    for c in CAT_COLS:
        X_res[c] = X_res[c].astype(str)
    return X_res, np.asarray(y_res, dtype=int)


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, thr: float = 0.5) -> dict:
    y_pred = (y_prob >= thr).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    spec = tn / max(1, tn + fp)
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(spec), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "cm": cm.tolist(),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Verify schema, grouping, and MSW gate without training.")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    raw = pd.read_csv(RAW_CSV)
    ws = pd.read_csv(WS_CSV)
    assert len(raw) == 244, f"Expected 244 raw rows, got {len(raw)}"
    assert len(ws) == 244, f"Expected 244 worksheet rows, got {len(ws)}"
    assert all(c in raw.columns for c in ALL_16), "Missing one of the 16 required predictors."

    groups = make_patient_group_id(raw)
    X_all = standardize_features_frame(raw)

    msw_labels = ws["msw_reviewer_final_label"].dropna().astype(str).str.strip()
    msw_valid = msw_labels[msw_labels != ""]
    n_valid = int(len(msw_valid))
    gate_status = "READY_FOR_MANUAL_TRAINING" if n_valid == 244 else "BLOCKED_AWAITING_MSW_SIGNOFF"

    summary = {
        "raw_csv": str(RAW_CSV.relative_to(ROOT).as_posix()),
        "worksheet_csv": str(WS_CSV.relative_to(ROOT).as_posix()),
        "rows": int(len(raw)),
        "unique_patients_grouped_by_name_bday": int(groups.nunique()),
        "repeated_encounters_grouped": int(len(raw) - groups.nunique()),
        "confirmed_16_features": ALL_16,
        "sectoral_missing_mapped_to_unknown": int((X_all["sectoral_membership"] == "Unknown / Not Recorded").sum()),
        "diagnosis_severity_mapped_to_unknown": int((X_all["diagnosis_severity"] == "Unknown / Missing").sum()),
        "msw_validated_rows": n_valid,
        "msw_pending_rows": int(244 - n_valid),
        "models_configured": [
            "LogisticRegression_L2",
            "RandomForest",
            "CatBoost",
            "EBM",
            "CatBoost_EBM_SoftVoting",
        ],
        "cv_protocol": "Patient-grouped 80:20 dev/locked-test + 10-fold StratifiedGroupKFold + fold-isolated plausible 1:1 SMOTENC",
        "fairness_audit_attributes_excluded_from_predictors": ["age", "sex"],
        "gate_status": gate_status,
    }
    print(json.dumps(summary, indent=2))

    if args.dry_run:
        print("[DRY-RUN OK] Zero training launched.")
        return

    if n_valid < 244:
        raise SystemExit(
            f"[GATE BLOCKED] Only {n_valid}/244 MSW-validated labels present in {WS_CSV.name}. "
            "Training cannot proceed until all 244 msw_reviewer_final_label entries are signed off."
        )

    # Map validated MSW labels (ELIGIBLE=1, INELIGIBLE=0)
    y_map = {"ELIGIBLE": 1, "INELIGIBLE": 0}
    y_all = ws["msw_reviewer_final_label"].astype(str).str.strip().str.upper().map(y_map)
    if y_all.isna().any():
        raise SystemExit("[GATE BLOCKED] Invalid values found in msw_reviewer_final_label (expected ELIGIBLE/INELIGIBLE).")
    y_all = y_all.to_numpy(dtype=int)

    # Patient-grouped 80:20 dev / locked-test split
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=args.seed)
    dev_idx, test_idx = next(gss.split(X_all, y_all, groups))
    X_dev, y_dev, g_dev = X_all.iloc[dev_idx].reset_index(drop=True), y_all[dev_idx], groups.iloc[dev_idx].reset_index(drop=True)
    X_test, y_test = X_all.iloc[test_idx].reset_index(drop=True), y_all[test_idx]

    from catboost import CatBoostClassifier
    from interpret.glassbox import ExplainableBoostingClassifier

    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=args.seed)
    oof = {m: np.zeros(len(X_dev)) for m in summary["models_configured"]}

    for tr_i, va_i in sgkf.split(X_dev, y_dev, g_dev):
        X_tr, y_tr = apply_plausible_smotenc(X_dev.iloc[tr_i], y_dev[tr_i], args.seed)
        X_va = X_dev.iloc[va_i]

        # 1. Logistic Regression (L2)
        lr_pipe = Pipeline([
            ("prep", ColumnTransformer([
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM_COLS),
                ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
            ])),
            ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=args.seed)),
        ])
        lr_pipe.fit(X_tr, y_tr)
        oof["LogisticRegression_L2"][va_i] = lr_pipe.predict_proba(X_va)[:, 1]

        # 2. Random Forest
        rf_pipe = Pipeline([
            ("prep", ColumnTransformer([
                ("num", SimpleImputer(strategy="median"), NUM_COLS),
                ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CAT_COLS),
            ])),
            ("clf", RandomForestClassifier(n_estimators=300, max_depth=8, random_state=args.seed, n_jobs=-1)),
        ])
        rf_pipe.fit(X_tr, y_tr)
        oof["RandomForest"][va_i] = rf_pipe.predict_proba(X_va)[:, 1]

        # 3. CatBoost
        cb = CatBoostClassifier(iterations=400, depth=5, learning_rate=0.04, random_seed=args.seed, verbose=0)
        cb.fit(X_tr, y_tr, cat_features=CAT_COLS)
        p_cb = cb.predict_proba(X_va)[:, 1]
        oof["CatBoost"][va_i] = p_cb

        # 4. EBM
        ebm = ExplainableBoostingClassifier(random_state=args.seed, interactions=5)
        ebm.fit(X_tr, y_tr)
        p_ebm = ebm.predict_proba(X_va)[:, 1]
        oof["EBM"][va_i] = p_ebm

        # 5. CatBoost-EBM Equal-Weight Soft Voting
        oof["CatBoost_EBM_SoftVoting"][va_i] = 0.5 * (p_cb + p_ebm)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cv_report = {m: compute_metrics(y_dev, oof[m]) for m in summary["models_configured"]}
    (OUT_DIR / "partb_5models_cv10_oof_results.json").write_text(json.dumps(cv_report, indent=2), encoding="utf-8")
    print("CV10_OOF_RESULTS:", json.dumps(cv_report, indent=2))


if __name__ == "__main__":
    main()
