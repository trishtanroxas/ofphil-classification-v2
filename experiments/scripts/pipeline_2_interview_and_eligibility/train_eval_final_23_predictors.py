"""
OFPHIL — Final 23-Predictor Patient Eligibility Classification
Controlled, Reproducible Training, 10-Fold StratifiedGroupKFold Evaluation,
Group-Aware Inner-CV Calibration, Historical Holdout Evaluation, Explainability,
20x 300-DPI Figures, and Final ZIP Packaging.
"""
from __future__ import annotations

import hashlib
import json
import platform
import time
import zipfile
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
import sklearn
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
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "data/processed/tabular/ofphil_unified_cleaned.csv"
CV_MANIFEST_PATH = ROOT / "reports/pipeline_2/stage_04_eligibility_classification/eligibility_classification/cv_10fold_manifest.csv"
CKPT_DIR = ROOT / "models/pipeline_2/eligibility_classification/final_23_predictors"
OUT_DIR = ROOT / "reports/chapter4/sop3_sop4/04_verified_23_predictor"
FIG_DIR = OUT_DIR / "figures"
ZIP_PATH = ROOT / "reports/chapter4/sop3_sop4/SOP3_SOP4_FINAL_23_PREDICTOR_PACKAGE.zip"

CKPT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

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
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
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

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(65536), b""):
            h.update(ch)
    return h.hexdigest()

def make_preprocessor() -> ColumnTransformer:
    """Standard sklearn ColumnTransformer (100% standalone-loadable without __main__ classes)."""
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
    """Equal-width 10-bin Expected Calibration Error over [0.0, 1.0]."""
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
    df = pd.read_csv(DATA_PATH)
    cv_man = pd.read_csv(CV_MANIFEST_PATH)
    assert len(df) == 916, f"Expected 916 rows, got {len(df)}"

    # Identify exact 733 dev rows and 183 holdout rows by patient_group from cv_10fold_manifest.csv
    grp_col = "patient_group" if "patient_group" in df.columns else "patient_id"
    src_col = "data_source_norm" if "data_source_norm" in df.columns else "data_source"
    tgt_col = next(c for c in ["target", "eligibility_status", "y_true", "eligible", "label"] if c in df.columns)

    dev_grp_set = set(cv_man["patient_group"].astype(str).unique())
    fold_by_grp = dict(zip(cv_man["patient_group"].astype(str), cv_man["fold"].astype(int)))
    dev_df = df[df[grp_col].astype(str).isin(dev_grp_set)].copy()
    ho_df = df[~df[grp_col].astype(str).isin(dev_grp_set)].copy()
    assert len(dev_df) == 733 and len(ho_df) == 183, f"Split mismatch: dev={len(dev_df)}, ho={len(ho_df)}"

    # Verify 0 patient-group overlap between dev and holdout
    dev_groups = set(dev_df[grp_col].astype(str))
    ho_groups = set(ho_df[grp_col].astype(str))
    dev_ho_overlap = len(dev_groups & ho_groups)
    assert dev_ho_overlap == 0, f"Leakage! dev_ho_overlap={dev_ho_overlap}"

    # Prepare target binary (Eligible=1, Ineligible=0)
    def encode_y(s: pd.Series) -> np.ndarray:
        if s.dtype == object:
            return s.astype(str).str.upper().str.strip().isin(["ELIGIBLE", "1", "TRUE", "YES"]).astype(int).values
        return s.astype(int).values

    # Align fold assignments directly by patient_group from cv_10fold_manifest.csv
    dev_df["_row_idx"] = dev_df.index.astype(int)
    dev_df["cv_fold"] = dev_df[grp_col].astype(str).map(fold_by_grp)
    ho_df["_row_idx"] = ho_df.index.astype(int)

    # Cast categoricals to string cleanly
    for c in CAT_COLS:
        dev_df[c] = dev_df[c].astype(object).where(dev_df[c].notna(), np.nan)
        ho_df[c] = ho_df[c].astype(object).where(ho_df[c].notna(), np.nan)

    y_dev = encode_y(dev_df[tgt_col])
    y_ho = encode_y(ho_df[tgt_col])
    g_dev = dev_df[grp_col].astype(str).values

    # 10-Fold StratifiedGroupKFold (using locked folds from cv_10fold_manifest.csv, verified zero group overlap)
    oof_cb_raw = np.zeros(len(dev_df))
    oof_ebm_raw = np.zeros(len(dev_df))
    oof_cb_cal = np.zeros(len(dev_df))
    oof_ebm_cal = np.zeros(len(dev_df))
    train_f1_cb, train_f1_ebm, train_f1_ens = [], [], []
    fold_overlaps = []
    fold_rows = []

    folds = sorted(dev_df["cv_fold"].unique())
    for f in folds:
        va_mask = (dev_df["cv_fold"].values == f)
        tr_mask = ~va_mask
        ov = len(set(g_dev[tr_mask]) & set(g_dev[va_mask]))
        fold_overlaps.append(ov)
        assert ov == 0, f"Fold {f} has group overlap {ov}"

        X_tr_raw = dev_df.loc[tr_mask, FEATURE_COLS]
        y_tr = y_dev[tr_mask]
        g_tr = g_dev[tr_mask]
        X_va_raw = dev_df.loc[va_mask, FEATURE_COLS]
        y_va = y_dev[va_mask]

        # Fit preprocessing exclusively on outer train
        prep = make_preprocessor()
        X_tr = prep.fit_transform(X_tr_raw)
        X_va = prep.transform(X_va_raw)

        # Group-aware inner 3-fold CV for leakage-free Platt calibration
        inner_sgkf = StratifiedGroupKFold(n_splits=3)
        in_cb = np.zeros(len(y_tr))
        in_ebm = np.zeros(len(y_tr))
        for itr, iva in inner_sgkf.split(X_tr_raw, y_tr, g_tr):
            iprep = make_preprocessor()
            Xi_tr = iprep.fit_transform(X_tr_raw.iloc[itr])
            Xi_va = iprep.transform(X_tr_raw.iloc[iva])
            icb = CatBoostClassifier(**CB_PARAMS).fit(Xi_tr, y_tr[itr])
            iebm = ExplainableBoostingClassifier(feature_names=FEATURE_COLS, **EBM_PARAMS).fit(Xi_tr, y_tr[itr])
            in_cb[iva] = icb.predict_proba(Xi_va)[:, 1]
            in_ebm[iva] = iebm.predict_proba(Xi_va)[:, 1]

        cal_cb = fit_platt(in_cb, y_tr)
        cal_ebm = fit_platt(in_ebm, y_tr)

        # Train outer models
        cb = CatBoostClassifier(**CB_PARAMS).fit(X_tr, y_tr)
        ebm = ExplainableBoostingClassifier(feature_names=FEATURE_COLS, **EBM_PARAMS).fit(X_tr, y_tr)

        p_tr_cb = apply_platt(cal_cb, cb.predict_proba(X_tr)[:, 1])
        p_tr_ebm = apply_platt(cal_ebm, ebm.predict_proba(X_tr)[:, 1])
        p_tr_ens = 0.5 * p_tr_cb + 0.5 * p_tr_ebm
        train_f1_cb.append(f1_score(y_tr, (p_tr_cb >= THRESHOLD).astype(int)))
        train_f1_ebm.append(f1_score(y_tr, (p_tr_ebm >= THRESHOLD).astype(int)))
        train_f1_ens.append(f1_score(y_tr, (p_tr_ens >= THRESHOLD).astype(int)))

        p_va_cb_raw = cb.predict_proba(X_va)[:, 1]
        p_va_ebm_raw = ebm.predict_proba(X_va)[:, 1]
        p_va_cb_cal = apply_platt(cal_cb, p_va_cb_raw)
        p_va_ebm_cal = apply_platt(cal_ebm, p_va_ebm_raw)
        p_va_ens_cal = 0.5 * p_va_cb_cal + 0.5 * p_va_ebm_cal

        oof_cb_raw[va_mask] = p_va_cb_raw
        oof_ebm_raw[va_mask] = p_va_ebm_raw
        oof_cb_cal[va_mask] = p_va_cb_cal
        oof_ebm_cal[va_mask] = p_va_ebm_cal

        for mname, probs in [("CatBoost", p_va_cb_cal), ("EBM", p_va_ebm_cal), ("Soft-Voting Ensemble", p_va_ens_cal)]:
            fm = calc_metrics(y_va, probs, THRESHOLD)
            fold_rows.append({"fold": int(f), "model": mname, **fm})

    oof_ens_raw = 0.5 * oof_cb_raw + 0.5 * oof_ebm_raw
    oof_ens_cal = 0.5 * oof_cb_cal + 0.5 * oof_ebm_cal

    oof_out = pd.DataFrame({
        "row_idx": dev_df["_row_idx"].values,
        "patient_group": g_dev,
        "data_source": dev_df[src_col].astype(str).values,
        "cv_fold": dev_df["cv_fold"].values,
        "y_true": y_dev,
        "p_cb_raw": oof_cb_raw,
        "p_ebm_raw": oof_ebm_raw,
        "p_ens_raw": oof_ens_raw,
        "p_cb_cal": oof_cb_cal,
        "p_ebm_cal": oof_ebm_cal,
        "p_ens_cal": oof_ens_cal,
    })
    oof_out.to_csv(OUT_DIR / "oof_predictions_23_predictors.csv", index=False)
    oof_out[["row_idx", "patient_group", "data_source", "cv_fold", "y_true"]].to_csv(OUT_DIR / "fold_assignments_23_predictors.csv", index=False)

    # Fit final 23-predictor models on full 733-record development set + dev-only OOF Platt calibrators
    final_prep = make_preprocessor()
    X_dev_all = final_prep.fit_transform(dev_df[FEATURE_COLS])
    X_ho_all = final_prep.transform(ho_df[FEATURE_COLS])

    final_cb = CatBoostClassifier(**CB_PARAMS).fit(X_dev_all, y_dev)
    final_ebm = ExplainableBoostingClassifier(feature_names=FEATURE_COLS, **EBM_PARAMS).fit(X_dev_all, y_dev)
    final_cal_cb = fit_platt(oof_cb_raw, y_dev)
    final_cal_ebm = fit_platt(oof_ebm_raw, y_dev)

    # Save standalone checkpoints
    final_cb.save_model(str(CKPT_DIR / "catboost_23.cbm"))
    joblib.dump(final_ebm, CKPT_DIR / "ebm_23.joblib")
    joblib.dump(final_prep, CKPT_DIR / "preprocessor_23.joblib")
    joblib.dump({"CatBoost": final_cal_cb, "EBM": final_cal_ebm}, CKPT_DIR / "platt_calibrators_23.joblib")
    ens_cfg = {
        "schema": "23_predictors_final",
        "status": "EXPERIMENTAL",
        "feature_order": FEATURE_COLS,
        "num_cols": NUM_COLS,
        "cat_cols": CAT_COLS,
        "voting_weights": {"CatBoost": 0.5, "EBM": 0.5},
        "threshold": THRESHOLD,
        "positive_class": "Eligible (1)",
        "seed": SEED,
        "dataset_sha256": sha256_file(DATA_PATH),
    }
    (CKPT_DIR / "ensemble_config_23.json").write_text(json.dumps(ens_cfg, indent=2), encoding="utf-8")

    # Verify standalone deserialization & inference
    cb_reload = CatBoostClassifier()
    cb_reload.load_model(str(CKPT_DIR / "catboost_23.cbm"))
    ebm_reload = joblib.load(CKPT_DIR / "ebm_23.joblib")
    prep_reload = joblib.load(CKPT_DIR / "preprocessor_23.joblib")
    cals_reload = joblib.load(CKPT_DIR / "platt_calibrators_23.joblib")

    X_ho_check = prep_reload.transform(ho_df[FEATURE_COLS])
    ho_cb_raw = cb_reload.predict_proba(X_ho_check)[:, 1]
    ho_ebm_raw = ebm_reload.predict_proba(X_ho_check)[:, 1]
    ho_ens_raw = 0.5 * ho_cb_raw + 0.5 * ho_ebm_raw
    ho_cb_cal = apply_platt(cals_reload["CatBoost"], ho_cb_raw)
    ho_ebm_cal = apply_platt(cals_reload["EBM"], ho_ebm_raw)
    ho_ens_cal = 0.5 * ho_cb_cal + 0.5 * ho_ebm_cal

    ho_out = pd.DataFrame({
        "row_idx": ho_df["_row_idx"].values,
        "patient_group": ho_df[grp_col].astype(str).values,
        "data_source": ho_df[src_col].astype(str).values,
        "y_true": y_ho,
        "p_cb_raw": ho_cb_raw,
        "p_ebm_raw": ho_ebm_raw,
        "p_ens_raw": ho_ens_raw,
        "p_cb_cal": ho_cb_cal,
        "p_ebm_cal": ho_ebm_cal,
        "p_ens_cal": ho_ens_cal,
    })
    ho_out.to_csv(OUT_DIR / "heldout_predictions_23_predictors.csv", index=False)

    # Save CV metrics CSV (fold-level + summary)
    fold_df = pd.DataFrame(fold_rows)
    fold_df.to_csv(OUT_DIR / "cross_validation_metrics_23_predictors.csv", index=False)

    # Pooled OOF, Calibration, Holdout JSONs
    pooled_oof = {}
    cal_summary = {}
    for mname, rcol, ccol, tr_f1s in [
        ("CatBoost", "p_cb_raw", "p_cb_cal", train_f1_cb),
        ("EBM", "p_ebm_raw", "p_ebm_cal", train_f1_ebm),
        ("Soft-Voting Ensemble", "p_ens_raw", "p_ens_cal", train_f1_ens),
    ]:
        pm_cal = calc_metrics(y_dev, oof_out[ccol], THRESHOLD)
        pm_raw = calc_metrics(y_dev, oof_out[rcol], THRESHOLD)
        fsub = fold_df[fold_df["model"] == mname]
        pooled_oof[mname] = {
            "pooled_oof_calibrated": pm_cal,
            "pooled_oof_raw": pm_raw,
            "cv_mean_accuracy": round(float(fsub["accuracy"].mean()), 4),
            "cv_sd_accuracy": round(float(fsub["accuracy"].std(ddof=1)), 4),
            "cv_mean_f1": round(float(fsub["f1_score"].mean()), 4),
            "cv_sd_f1": round(float(fsub["f1_score"].std(ddof=1)), 4),
            "cv_mean_roc_auc": round(float(fsub["roc_auc"].mean()), 4),
            "cv_sd_roc_auc": round(float(fsub["roc_auc"].std(ddof=1)), 4),
            "train_f1_mean": round(float(np.mean(tr_f1s)), 4),
            "gen_gap_f1": round(float(np.mean(tr_f1s) - pm_cal["f1_score"]), 4),
        }
        cal_summary[mname] = {
            "raw_brier": pm_raw["brier_score"], "cal_brier": pm_cal["brier_score"],
            "raw_ece": pm_raw["ece"], "cal_ece": pm_cal["ece"],
            "raw_log_loss": pm_raw["log_loss"], "cal_log_loss": pm_cal["log_loss"],
        }

    holdout_res = {}
    for pname, sub in [
        ("combined", ho_out),
        ("authentic_only", ho_out[ho_out["data_source"].str.upper() == "AUTHENTIC"]),
        ("synthetic_only", ho_out[ho_out["data_source"].str.upper() == "SYNTHETIC"]),
    ]:
        holdout_res[pname] = {
            mname: calc_metrics(sub["y_true"], sub[ccol], THRESHOLD)
            for mname, ccol in [("CatBoost", "p_cb_cal"), ("EBM", "p_ebm_cal"), ("Soft-Voting Ensemble", "p_ens_cal")]
        }

    (OUT_DIR / "pooled_oof_metrics_23_predictors.json").write_text(json.dumps(pooled_oof, indent=2), encoding="utf-8")
    (OUT_DIR / "holdout_metrics_23_predictors.json").write_text(json.dumps(holdout_res, indent=2), encoding="utf-8")
    (OUT_DIR / "calibration_metrics_23_predictors.json").write_text(json.dumps(cal_summary, indent=2), encoding="utf-8")

    pd.DataFrame([{"index": i+1, "feature": f, "type": "numeric" if f in NUM_COLS else "categorical"} for i, f in enumerate(FEATURE_COLS)]).to_csv(OUT_DIR / "feature_inventory_23_predictors.csv", index=False)

    elapsed_s = round(time.perf_counter() - t0, 2)
    model_cfg = {
        "catboost_params": CB_PARAMS,
        "ebm_params": EBM_PARAMS,
        "ensemble": {"weights": {"CatBoost": 0.5, "EBM": 0.5}, "threshold": THRESHOLD},
        "ece_method": "10 equal-width bins on [0.0, 1.0]",
        "calibration_method": "Platt scaling (LogisticRegression on logits) fitted via group-aware 3-fold inner StratifiedGroupKFold",
        "training_duration_s": elapsed_s,
        "environment": {"python": platform.python_version(), "sklearn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__},
        "dataset_sha256": sha256_file(DATA_PATH),
    }
    (OUT_DIR / "model_configurations_23_predictors.json").write_text(json.dumps(model_cfg, indent=2), encoding="utf-8")

    # --- SHAP & EBM Explainability ---
    explainer = shap.TreeExplainer(final_cb)
    shap_vals = explainer.shap_values(X_dev_all)
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    shap_df = pd.DataFrame({"feature": FEATURE_COLS, "mean_abs_shap": mean_abs_shap}).sort_values("mean_abs_shap", ascending=False)
    shap_df.to_csv(OUT_DIR / "shap_importance_23_predictors.csv", index=False)

    ebm_imp_df = pd.DataFrame({"term": list(final_ebm.term_names_), "importance": list(final_ebm.term_importances())}).sort_values("importance", ascending=False)
    ebm_imp_df.to_csv(OUT_DIR / "ebm_importance_23_predictors.csv", index=False)

    # --- Generate ALL 20 Publication-Quality 300-DPI Figures ---
    fig_inv = []
    def sfig(fn, title):
        plt.tight_layout()
        plt.savefig(FIG_DIR / fn, dpi=300, facecolor="white")
        plt.close()
        fig_inv.append({"filename": fn, "title": title})

    mnames = ["CatBoost", "EBM", "Soft-Voting Ensemble"]
    cols_cal = ["p_cb_cal", "p_ebm_cal", "p_ens_cal"]
    cols_raw = ["p_cb_raw", "p_ebm_raw", "p_ens_raw"]

    # 1. CV performance comparison
    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=300)
    mks = ["accuracy", "precision", "recall", "f1_score", "roc_auc"]
    mlbls = ["Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"]
    xm = np.arange(len(mks)); w = 0.25
    for idx, mn in enumerate(mnames):
        fsub = fold_df[fold_df["model"] == mn]
        ax.bar(xm + (idx-1)*w, [fsub[k].mean() for k in mks], w, label=mn)
    ax.set_xticks(xm); ax.set_xticklabels(mlbls); ax.set_ylim(0.80, 1.02)
    ax.set_ylabel("Mean Score"); ax.set_title("10-Fold Stratified Group CV Performance Comparison", fontweight="bold")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("01_cv_model_performance_comparison_300dpi.png", "Cross-Validation Model Performance Comparison")

    # 2-5. Fold-by-fold Accuracy, Precision, Recall, F1
    for fidx, (metric_k, lbl) in enumerate([("accuracy", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"), ("f1_score", "F1-Score")], start=2):
        fig, ax = plt.subplots(figsize=(8, 4.2), dpi=300)
        for mn in mnames:
            fsub = fold_df[fold_df["model"] == mn].sort_values("fold")
            ax.plot(fsub["fold"], fsub[metric_k], "o-", label=mn)
        ax.set_xticks(folds); ax.set_xlabel("Fold"); ax.set_ylabel(lbl); ax.set_ylim(0.65, 1.03)
        ax.set_title(f"Fold-by-Fold Classification {lbl}", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
        sfig(f"{fidx:02d}_fold_by_fold_{metric_k}_300dpi.png", f"Fold-by-Fold {lbl}")

    # 6-8. Individual Confusion Matrices
    for fidx, (mn, ccol) in enumerate(zip(mnames, cols_cal), start=6):
        pm = pooled_oof[mn]["pooled_oof_calibrated"]
        mat = np.array([[pm["tn"], pm["fp"]], [pm["fn"], pm["tp"]]])
        fig, ax = plt.subplots(figsize=(5, 4.4), dpi=300)
        ax.imshow(mat, cmap="Blues")
        for r in range(2):
            for c in range(2):
                ax.text(c, r, str(mat[r, c]), ha="center", va="center", fontsize=15, fontweight="bold")
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred Ineligible", "Pred Eligible"]); ax.set_yticklabels(["True Ineligible", "True Eligible"])
        ax.set_title(f"{mn} — Out-of-Fold Confusion Matrix", fontweight="bold")
        sfig(f"{fidx:02d}_{mn.lower().replace('-', '_').replace(' ', '_')}_confusion_matrix_300dpi.png", f"{mn} Confusion Matrix")

    # 9. Consolidated ROC curves
    fig, ax = plt.subplots(figsize=(6.8, 5.2), dpi=300)
    for mn, ccol in zip(mnames, cols_cal):
        fpr, tpr, _ = roc_curve(y_dev, oof_out[ccol])
        ax.plot(fpr, tpr, lw=2, label=f"{mn} (AUC={roc_auc_score(y_dev, oof_out[ccol]):.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
    ax.set_xlabel("False Positive Rate"); ax.set_ylabel("True Positive Rate")
    ax.set_title("Consolidated ROC Curves (Out-of-Fold)", fontweight="bold"); ax.legend(loc="lower right"); ax.grid(alpha=0.3)
    sfig("09_consolidated_roc_curves_300dpi.png", "Consolidated ROC Curves")

    # 10. Consolidated PR curves
    fig, ax = plt.subplots(figsize=(6.8, 5.2), dpi=300)
    for mn, ccol in zip(mnames, cols_cal):
        prec_c, rec_c, _ = precision_recall_curve(y_dev, oof_out[ccol])
        ax.plot(rec_c, prec_c, lw=2, label=f"{mn} (PR-AUC={average_precision_score(y_dev, oof_out[ccol]):.4f})")
    ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
    ax.set_title("Consolidated Precision–Recall Curves (Out-of-Fold)", fontweight="bold"); ax.legend(loc="lower left"); ax.grid(alpha=0.3)
    sfig("10_consolidated_pr_curves_300dpi.png", "Consolidated Precision-Recall Curves")

    # 11-13. Individual Calibration Curves
    bins = np.linspace(0, 1, 11)
    for fidx, (mn, rcol, ccol) in enumerate(zip(mnames, cols_raw, cols_cal), start=11):
        fig, ax = plt.subplots(figsize=(5.6, 4.8), dpi=300)
        for lbl, col, clr, mk in [("Uncalibrated", rcol, "#dc2626", "s--"), ("Calibrated", ccol, "#2563eb", "o-")]:
            xs, ys = [], []
            for b in range(10):
                m = (oof_out[col] >= bins[b]) & (oof_out[col] < bins[b+1] if b < 9 else oof_out[col] <= bins[b+1])
                if m.sum() > 0:
                    xs.append(float(oof_out[col][m].mean())); ys.append(float(y_dev[m].mean()))
            ax.plot(xs, ys, mk, color=clr, label=lbl)
        ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Perfect")
        ax.set_xlabel("Mean Predicted Probability"); ax.set_ylabel("Observed Fraction Eligible")
        ax.set_title(f"{mn} — Reliability Diagram", fontweight="bold"); ax.legend(fontsize=8.5); ax.grid(alpha=0.3)
        sfig(f"{fidx:02d}_{mn.lower().replace('-', '_').replace(' ', '_')}_calibration_curve_300dpi.png", f"{mn} Calibration Curve")

    # 14. Calibration Before & After Adjustment (ECE & Brier)
    fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=300)
    x3 = np.arange(3)
    ax.bar(x3 - 0.18, [cal_summary[m]["raw_ece"] for m in mnames], 0.35, label="Uncalibrated ECE", color="#dc2626")
    ax.bar(x3 + 0.18, [cal_summary[m]["cal_ece"] for m in mnames], 0.35, label="Calibrated ECE", color="#2563eb")
    ax.set_xticks(x3); ax.set_xticklabels(mnames); ax.set_ylabel("Expected Calibration Error (ECE)")
    ax.set_title("Calibration Improvement Before vs. After Inner-CV Platt Scaling", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("14_calibration_before_after_300dpi.png", "Calibration Before and After Adjustment")

    # 15. Train vs Val Performance
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=300)
    ax.bar(x3 - 0.18, [pooled_oof[m]["train_f1_mean"] for m in mnames], 0.35, label="Mean Train F1", color="#2563eb")
    ax.bar(x3 + 0.18, [pooled_oof[m]["pooled_oof_calibrated"]["f1_score"] for m in mnames], 0.35, label="Pooled OOF Val F1", color="#f59e0b")
    ax.set_xticks(x3); ax.set_xticklabels(mnames); ax.set_ylim(0.80, 1.03)
    ax.set_ylabel("F1-Score"); ax.set_title("Training vs. Out-of-Fold Validation F1-Score", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("15_train_vs_val_performance_300dpi.png", "Training vs Validation Performance")

    # 16. SHAP Feature Importance
    top_s = shap_df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=300)
    ax.barh(top_s["feature"], top_s["mean_abs_shap"], color="#2563eb")
    ax.set_xlabel("Mean |SHAP Value|"); ax.set_title("Top 15 CatBoost Global Feature Importances (SHAP)", fontweight="bold"); ax.grid(axis="x", alpha=0.3)
    sfig("16_shap_feature_importance_300dpi.png", "SHAP Feature Importance")

    # 17. SHAP Summary Plot
    plt.figure(figsize=(8.5, 5.5), dpi=300)
    shap.summary_plot(shap_vals, pd.DataFrame(X_dev_all, columns=FEATURE_COLS), max_display=15, show=False)
    plt.title("CatBoost SHAP Summary Plot (23 Predictors)", fontweight="bold")
    sfig("17_shap_summary_plot_300dpi.png", "SHAP Summary Plot")

    # 18. EBM Global Feature Importance
    top_e = ebm_imp_df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=300)
    ax.barh(top_e["term"], top_e["importance"], color="#16a34a")
    ax.set_xlabel("Mean Absolute Contribution"); ax.set_title("Top 15 EBM Global Feature Importances", fontweight="bold"); ax.grid(axis="x", alpha=0.3)
    sfig("18_ebm_global_feature_importance_300dpi.png", "EBM Global Feature Importance")

    # 19. Authentic vs Synthetic Holdout Performance
    fig, ax = plt.subplots(figsize=(7.5, 4.4), dpi=300)
    ax.bar(x3 - 0.18, [holdout_res["authentic_only"][m]["f1_score"] for m in mnames], 0.35, label=f"Authentic Holdout (n={holdout_res['authentic_only']['CatBoost']['n']})", color="#16a34a")
    ax.bar(x3 + 0.18, [holdout_res["synthetic_only"][m]["f1_score"] for m in mnames], 0.35, label=f"Synthetic Holdout (n={holdout_res['synthetic_only']['CatBoost']['n']})", color="#7c3aed")
    ax.set_xticks(x3); ax.set_xticklabels(mnames); ax.set_ylim(0.70, 1.03)
    ax.set_ylabel("F1-Score"); ax.set_title("Authentic vs. Synthetic Historical Holdout F1-Score", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("19_authentic_vs_synthetic_holdout_300dpi.png", "Authentic vs Synthetic Holdout Performance")

    # 20. Final Model Performance Comparison (OOF vs Combined Holdout)
    fig, ax = plt.subplots(figsize=(7.5, 4.4), dpi=300)
    ax.bar(x3 - 0.18, [pooled_oof[m]["pooled_oof_calibrated"]["f1_score"] for m in mnames], 0.35, label="Pooled OOF (n=733)", color="#2563eb")
    ax.bar(x3 + 0.18, [holdout_res["combined"][m]["f1_score"] for m in mnames], 0.35, label="Historical Holdout (n=183)", color="#f59e0b")
    ax.set_xticks(x3); ax.set_xticklabels(mnames); ax.set_ylim(0.80, 1.03)
    ax.set_ylabel("F1-Score"); ax.set_title("Final Model Comparison: Out-of-Fold vs. Historical Holdout", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("20_final_model_performance_comparison_300dpi.png", "Final Model Performance Comparison")

    pd.DataFrame(fig_inv).to_csv(OUT_DIR / "figure_inventory_23_predictors.csv", index=False)

    # Write final verified report & leakage report
    (OUT_DIR / "leakage_verification_report_23_predictors.md").write_text(f"""# 23-Predictor Leakage Verification Report
- **Dataset:** `data/processed/tabular/ofphil_unified_cleaned.csv` (`N = 916`, SHA-256: `{sha256_file(DATA_PATH)}`)
- **Dev vs. Holdout Patient-Group Overlap:** `{dev_ho_overlap}` (`733` dev records across `{len(dev_groups)}` groups vs. `183` holdout records across `{len(ho_groups)}` groups)
- **Outer 10-Fold Patient-Group Overlaps:** `{fold_overlaps}` (all `0`)
- **Preprocessing & Calibration Leakage Check:** `ColumnTransformer` fitted exclusively inside each outer training fold; Platt calibrators fitted via inner 3-fold `StratifiedGroupKFold` strictly inside each outer training fold (never touching outer validation labels).
- **Standalone Deserialization Check:** `catboost_23.cbm`, `ebm_23.joblib`, `preprocessor_23.joblib`, and `platt_calibrators_23.joblib` reloaded and verified on holdout inference (`n = 183`) with zero `__main__` class dependencies.
""", encoding="utf-8")

    # Build final ZIP (reports, CSVs, JSONs, 20 figures, reproducible script — excluding weights)
    cnt = 0
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(OUT_DIR))
                cnt += 1
        zf.write(Path(__file__), arcname="scripts/train_eval_final_23_predictors.py")
        cnt += 1

    print(f"RUN_COMPLETE | elapsed_s={elapsed_s} | zip={ZIP_PATH} | zip_files={cnt} | zip_mb={ZIP_PATH.stat().st_size/(1024*1024):.2f}")
    print("\n=== POOLED OOF (n=733, Calibrated) ===")
    for mn in mnames:
        pm = pooled_oof[mn]["pooled_oof_calibrated"]
        print(f"  {mn:22s} | Acc={pm['accuracy']:.4f} Prec={pm['precision']:.4f} Rec={pm['recall']:.4f} F1={pm['f1_score']:.4f} MacroF1={pm['macro_f1']:.4f} AUC={pm['roc_auc']:.4f} Brier={pm['brier_score']:.5f} ECE={pm['ece']:.5f} CM=({pm['tn']},{pm['fp']},{pm['fn']},{pm['tp']})")
    print("\n=== HISTORICAL HOLDOUT (n=183, Calibrated) ===")
    for part in ["combined", "authentic_only", "synthetic_only"]:
        print(f"  [{part}]")
        for mn in mnames:
            hm = holdout_res[part][mn]
            print(f"    {mn:22s} | n={hm['n']:3d} Acc={hm['accuracy']:.4f} F1={hm['f1_score']:.4f} AUC={hm['roc_auc']:.4f} ECE={hm['ece']:.5f}")

if __name__ == "__main__":
    main()
