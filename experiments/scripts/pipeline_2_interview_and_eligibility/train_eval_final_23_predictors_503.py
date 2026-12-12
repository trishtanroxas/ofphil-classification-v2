"""
OFPHIL — Pipeline 2 Eligibility Classification (23 Predictors) on charity-patient-final-503.csv
- Excludes PENDING rows (88 review-hold rows) -> 415 binary rows (228 ELIGIBLE, 187 INELIGIBLE)
- Preserves existing final_23_predictors untouched; writes to final_23_predictors_v2_503
- 80/20 Stratified holdout (zero charity_patient_no overlap) + 10-Fold Stratified CV on dev
- Inner 3-fold CV Platt calibration for CatBoost, EBM, and 50/50 Soft-Voting Ensemble
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "charity-patient-final-503.csv"
PROV_PATH = ROOT / "reports/pipeline_2/dataset_expansion/charity_patient_final_503_provenance.csv"
CKPT_DIR = ROOT / "models/pipeline_2/eligibility_classification/final_23_predictors_v2_503"
OUT_DIR = ROOT / "reports/pipeline_2/eligibility_classification/final_23_predictors_v2_503"

CKPT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
THRESHOLD = 0.50

NUM_COLS = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]
DOC_COLS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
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
] + DOC_COLS
FEATURE_COLS = NUM_COLS + CAT_COLS
assert len(FEATURE_COLS) == 23

CB_PARAMS = {
    "iterations": 300,
    "depth": 5,
    "learning_rate": 0.03,
    "l2_leaf_reg": 8,
    "random_strength": 1,
    "random_seed": SEED,
    "verbose": 0,
}
EBM_PARAMS = {
    "max_rounds": 300,
    "max_bins": 16,
    "interactions": 0,
    "min_samples_leaf": 15,
    "learning_rate": 0.01,
    "random_state": SEED,
}


def parse_numeric_col(series: pd.Series) -> pd.Series:
    def _clean(val):
        if pd.isna(val):
            return np.nan
        if isinstance(val, (int, float, np.number)):
            return float(val)
        s = str(val).strip()
        if not s or s.lower() in {"nan", "none", "n/a", "na", "-"}:
            return np.nan
        s = s.replace(",", "").replace("₱", "").replace("PHP", "").replace("php", "").strip()
        # Handle range like "10000 - 15000" by taking midpoint
        nums = re.findall(r"\d+(?:\.\d+)?", s)
        if not nums:
            return np.nan
        if len(nums) >= 2 and ("-" in s or "to" in s.lower()):
            return (float(nums[0]) + float(nums[1])) / 2.0
        return float(nums[0])
    return series.map(_clean).astype(float)


def normalize_doc_presence(series: pd.Series) -> pd.Series:
    def _norm(val):
        if pd.isna(val):
            return "Absent"
        s = str(val).strip().lower()
        if not s or s in {"none", "no", "absent", "missing", "n/a", "na", "0", "false", "not submitted", "not provided", "pending"}:
            return "Absent"
        return "Present"
    return series.map(_norm)


def make_preprocessor() -> ColumnTransformer:
    num_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
    ])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="constant", fill_value="MISSING")),
        ("encoder", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
    ])
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, NUM_COLS),
            ("cat", cat_pipe, CAT_COLS),
        ],
        remainder="drop",
    )


def to_logit(p: np.ndarray) -> np.ndarray:
    pc = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
    return np.log(pc / (1.0 - pc)).reshape(-1, 1)


def fit_platt(p_oof: np.ndarray, y: np.ndarray) -> LogisticRegression:
    lr = LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000)
    lr.fit(to_logit(p_oof), y)
    return lr


def apply_platt(cal: LogisticRegression, p: np.ndarray) -> np.ndarray:
    return cal.predict_proba(to_logit(p))[:, 1]


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        m = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if m.sum() > 0:
            ece += (m.sum() / max(1, n)) * abs(float(y_true[m].mean()) - float(y_prob[m].mean()))
    return round(float(ece), 5)


def calc_metrics(y_true, y_prob, thr: float = THRESHOLD) -> dict:
    yt = np.asarray(y_true, dtype=int)
    yp = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    pred = (yp >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt, pred, labels=[0, 1]).ravel()
    spec = tn / max(1, tn + fp)
    return {
        "n": int(len(yt)),
        "accuracy": round(float(accuracy_score(yt, pred)), 4),
        "precision": round(float(precision_score(yt, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt, pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, pred)), 4),
        "specificity": round(float(spec), 4),
        "roc_auc": round(float(roc_auc_score(yt, yp)) if len(np.unique(yt)) > 1 else 0.0, 4),
        "pr_auc": round(float(average_precision_score(yt, yp)) if len(np.unique(yt)) > 1 else 0.0, 4),
        "brier_score": round(float(brier_score_loss(yt, yp)), 5),
        "ece": compute_ece(yt, yp),
        "log_loss": round(float(log_loss(yt, yp, labels=[0, 1])), 5),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def main() -> None:
    t0 = time.perf_counter()
    raw = pd.read_csv(DATA_PATH, low_memory=False)
    total_rows = len(raw)

    # Merge provenance if available for authentic-only breakdown
    if PROV_PATH.exists():
        prov = pd.read_csv(PROV_PATH, low_memory=False)
        if "charity_patient_no" in prov.columns and len(prov) == len(raw):
            src_col = next((c for c in ["origin", "data_source", "source"] if c in prov.columns), None)
            if src_col:
                raw["_provenance"] = prov[src_col].astype(str).values
    if "_provenance" not in raw.columns:
        raw["_provenance"] = "UNKNOWN"

    # Strictly exclude PENDING rows
    elig_norm = raw["eligibility"].astype(str).str.upper().str.strip()
    pending_count = int((elig_norm == "PENDING").sum())
    df = raw[elig_norm.isin(["ELIGIBLE", "INELIGIBLE"])].copy().reset_index(drop=True)
    df["y"] = (df["eligibility"].astype(str).str.upper().str.strip() == "ELIGIBLE").astype(int)

    # Clean numeric & document columns
    for c in NUM_COLS:
        df[c] = parse_numeric_col(df[c])
    for c in DOC_COLS:
        df[c] = normalize_doc_presence(df[c])
    for c in CAT_COLS:
        if c not in DOC_COLS:
            df[c] = df[c].astype(object).where(df[c].notna(), np.nan)
            df[c] = df[c].map(lambda v: str(v).strip() if pd.notna(v) and str(v).strip() else np.nan)

    # Stratified 80/20 split (stratify by y + provenance if both have >=2 per stratum)
    strat_key = df["y"].astype(str) + "_" + df["_provenance"].astype(str)
    if (strat_key.value_counts() < 2).any():
        strat_key = df["y"]

    dev_idx, ho_idx = train_test_split(
        np.arange(len(df)), test_size=0.20, random_state=SEED, stratify=strat_key
    )
    dev_df = df.iloc[dev_idx].copy().reset_index(drop=True)
    ho_df = df.iloc[ho_idx].copy().reset_index(drop=True)

    # Verify zero charity_patient_no overlap
    id_overlap = len(set(dev_df["charity_patient_no"]) & set(ho_df["charity_patient_no"]))
    assert id_overlap == 0, f"ID leakage: {id_overlap}"

    y_dev = dev_df["y"].values
    y_ho = ho_df["y"].values

    # 10-Fold Stratified CV on dev_df with inner 3-fold Platt calibration
    skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEED)
    oof_cb_raw = np.zeros(len(dev_df))
    oof_ebm_raw = np.zeros(len(dev_df))
    oof_cb_cal = np.zeros(len(dev_df))
    oof_ebm_cal = np.zeros(len(dev_df))

    for fold, (tr_i, va_i) in enumerate(skf.split(dev_df[FEATURE_COLS], y_dev)):
        X_tr_raw = dev_df.iloc[tr_i][FEATURE_COLS]
        y_tr = y_dev[tr_i]
        X_va_raw = dev_df.iloc[va_i][FEATURE_COLS]

        prep = make_preprocessor()
        X_tr = prep.fit_transform(X_tr_raw)
        X_va = prep.transform(X_va_raw)

        # Inner 3-fold CV for leakage-free Platt calibration
        in_skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED + fold)
        in_cb = np.zeros(len(y_tr))
        in_ebm = np.zeros(len(y_tr))
        for itr, iva in in_skf.split(X_tr_raw, y_tr):
            iprep = make_preprocessor()
            Xi_tr = iprep.fit_transform(X_tr_raw.iloc[itr])
            Xi_va = iprep.transform(X_tr_raw.iloc[iva])
            icb = CatBoostClassifier(**CB_PARAMS).fit(Xi_tr, y_tr[itr])
            iebm = ExplainableBoostingClassifier(feature_names=FEATURE_COLS, **EBM_PARAMS).fit(Xi_tr, y_tr[itr])
            in_cb[iva] = icb.predict_proba(Xi_va)[:, 1]
            in_ebm[iva] = iebm.predict_proba(Xi_va)[:, 1]

        cal_cb = fit_platt(in_cb, y_tr)
        cal_ebm = fit_platt(in_ebm, y_tr)

        cb = CatBoostClassifier(**CB_PARAMS).fit(X_tr, y_tr)
        ebm = ExplainableBoostingClassifier(feature_names=FEATURE_COLS, **EBM_PARAMS).fit(X_tr, y_tr)

        p_cb = cb.predict_proba(X_va)[:, 1]
        p_ebm = ebm.predict_proba(X_va)[:, 1]
        oof_cb_raw[va_i] = p_cb
        oof_ebm_raw[va_i] = p_ebm
        oof_cb_cal[va_i] = apply_platt(cal_cb, p_cb)
        oof_ebm_cal[va_i] = apply_platt(cal_ebm, p_ebm)

    oof_ens_raw = 0.5 * oof_cb_raw + 0.5 * oof_ebm_raw
    oof_ens_cal = 0.5 * oof_cb_cal + 0.5 * oof_ebm_cal

    # Fit final models on full dev_df + inner 5-fold Platt calibrators -> evaluate on locked holdout ho_df
    final_prep = make_preprocessor()
    X_dev_full = final_prep.fit_transform(dev_df[FEATURE_COLS])
    X_ho_full = final_prep.transform(ho_df[FEATURE_COLS])

    cal_cb_final = fit_platt(oof_cb_raw, y_dev)
    cal_ebm_final = fit_platt(oof_ebm_raw, y_dev)

    cb_final = CatBoostClassifier(**CB_PARAMS).fit(X_dev_full, y_dev)
    ebm_final = ExplainableBoostingClassifier(feature_names=FEATURE_COLS, **EBM_PARAMS).fit(X_dev_full, y_dev)

    ho_cb_raw = cb_final.predict_proba(X_ho_full)[:, 1]
    ho_ebm_raw = ebm_final.predict_proba(X_ho_full)[:, 1]
    ho_ens_raw = 0.5 * ho_cb_raw + 0.5 * ho_ebm_raw

    ho_cb_cal = apply_platt(cal_cb_final, ho_cb_raw)
    ho_ebm_cal = apply_platt(cal_ebm_final, ho_ebm_raw)
    ho_ens_cal = 0.5 * ho_cb_cal + 0.5 * ho_ebm_cal

    # Authentic-only breakdown on holdout & OOF
    auth_ho_mask = ho_df["_provenance"].str.upper().str.contains("AUTH").values
    auth_dev_mask = dev_df["_provenance"].str.upper().str.contains("AUTH").values

    metrics = {
        "dataset": str(DATA_PATH.name),
        "total_rows": total_rows,
        "pending_excluded": pending_count,
        "binary_rows": int(len(df)),
        "dev_rows": int(len(dev_df)),
        "holdout_rows": int(len(ho_df)),
        "class_balance_binary": {"ELIGIBLE": int(df["y"].sum()), "INELIGIBLE": int((df["y"] == 0).sum())},
        "id_overlap_dev_holdout": id_overlap,
        "cv10_oof_raw": {
            "catboost": calc_metrics(y_dev, oof_cb_raw),
            "ebm": calc_metrics(y_dev, oof_ebm_raw),
            "ensemble": calc_metrics(y_dev, oof_ens_raw),
        },
        "cv10_oof_calibrated": {
            "catboost": calc_metrics(y_dev, oof_cb_cal),
            "ebm": calc_metrics(y_dev, oof_ebm_cal),
            "ensemble": calc_metrics(y_dev, oof_ens_cal),
        },
        "holdout_raw": {
            "catboost": calc_metrics(y_ho, ho_cb_raw),
            "ebm": calc_metrics(y_ho, ho_ebm_raw),
            "ensemble": calc_metrics(y_ho, ho_ens_raw),
        },
        "holdout_calibrated": {
            "catboost": calc_metrics(y_ho, ho_cb_cal),
            "ebm": calc_metrics(y_ho, ho_ebm_cal),
            "ensemble": calc_metrics(y_ho, ho_ens_cal),
        },
        "authentic_only_oof_calibrated": (
            {
                "catboost": calc_metrics(y_dev[auth_dev_mask], oof_cb_cal[auth_dev_mask]),
                "ebm": calc_metrics(y_dev[auth_dev_mask], oof_ebm_cal[auth_dev_mask]),
                "ensemble": calc_metrics(y_dev[auth_dev_mask], oof_ens_cal[auth_dev_mask]),
            }
            if auth_dev_mask.sum() > 0 else {}
        ),
        "authentic_only_holdout_calibrated": (
            {
                "catboost": calc_metrics(y_ho[auth_ho_mask], ho_cb_cal[auth_ho_mask]),
                "ebm": calc_metrics(y_ho[auth_ho_mask], ho_ebm_cal[auth_ho_mask]),
                "ensemble": calc_metrics(y_ho[auth_ho_mask], ho_ens_cal[auth_ho_mask]),
            }
            if auth_ho_mask.sum() > 0 else {}
        ),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }

    # Save artifacts in exact final_23_predictors format
    cb_final.save_model(str(CKPT_DIR / "catboost_23.cbm"))
    joblib.dump(ebm_final, CKPT_DIR / "ebm_23.joblib")
    joblib.dump(final_prep, CKPT_DIR / "preprocessor_23.joblib")
    joblib.dump({"catboost": cal_cb_final, "ebm": cal_ebm_final}, CKPT_DIR / "platt_calibrators_23.joblib")
    cfg = {
        "version": "final_23_predictors_v2_503",
        "dataset": "charity-patient-final-503.csv (PENDING excluded)",
        "num_cols": NUM_COLS,
        "cat_cols": CAT_COLS,
        "feature_cols": FEATURE_COLS,
        "weights": {"catboost": 0.5, "ebm": 0.5},
        "threshold": THRESHOLD,
    }
    (CKPT_DIR / "ensemble_config_23.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    (OUT_DIR / "evaluation_metrics_503.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
