"""
OFPHIL — Controlled 27-vs.-24 Predictor Feature Ablation & Demographic Fairness Audit.
Strictly uses Development Cohort ONLY (n=733, 104 independent patient groups).
NEVER touches the 183-record held-out cohort, active checkpoints, or production registry.
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from catboost import CatBoostClassifier, Pool
from interpret.glassbox import ExplainableBoostingClassifier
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
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
DATA_U = ROOT / "data" / "processed" / "tabular" / "ofphil_unified_cleaned.csv"
OOF_V1_REF = ROOT / "reports" / "pipeline_2" / "eligibility_classification" / "oof_predictions_10fold.csv"
OUT_DIR = ROOT / "reports" / "pipeline_2" / "eligibility_classification"
FIG_DIR = OUT_DIR / "figures"
EXP_MODEL_DIR = ROOT / "models" / "pipeline_2" / "eligibility_classification" / "experimental_24_predictors"

EXP_MODEL_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

NUM_27 = [
    "age", "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
]
CAT_27 = [
    "sex", "marital_status", "employment_status", "residence_status",
    "educational_attainment", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery",
    "laterality", "patient_clinical_type", "assistance_type",
    "certificate_of_indigency", "proof_of_income_employment", "government_id",
    "utility_bill_document", "referral_letter", "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
EXCLUDED_DEMO = {"age", "sex", "marital_status"}
NUM_24 = [c for c in NUM_27 if c not in EXCLUDED_DEMO]
CAT_24 = [c for c in CAT_27 if c not in EXCLUDED_DEMO]


class FoldSafePreprocessor:
    def __init__(self, num_cols: List[str], cat_cols: List[str]):
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.medians_: Dict[str, float] = {}
        self.encoder_: OrdinalEncoder | None = None

    def fit(self, df: pd.DataFrame) -> "FoldSafePreprocessor":
        for col in self.num_cols:
            vals = pd.to_numeric(df[col], errors="coerce")
            self.medians_[col] = float(vals.median()) if not vals.isna().all() else 0.0
        self.encoder_ = OrdinalEncoder(
            handle_unknown="use_encoded_value", unknown_value=-1, encoded_missing_value=-1
        )
        cat_clean = df[self.cat_cols].fillna("Missing").astype(str).apply(lambda s: s.str.strip().replace("", "Missing"))
        self.encoder_.fit(cat_clean)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df[self.num_cols + self.cat_cols].copy()
        for col in self.num_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(self.medians_.get(col, 0.0))
        cat_clean = out[self.cat_cols].fillna("Missing").astype(str).apply(lambda s: s.str.strip().replace("", "Missing"))
        out[self.cat_cols] = self.encoder_.transform(cat_clean)
        return out

    def transform_cb(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df[self.num_cols + self.cat_cols].copy()
        for col in self.num_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(self.medians_.get(col, 0.0))
        for col in self.cat_cols:
            out[col] = out[col].fillna("Missing").astype(str).str.strip().replace("", "Missing")
        return out

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)


class PlattLogitCalibrator:
    def __init__(self) -> None:
        self.lr_ = LogisticRegression(C=1.0, solver="lbfgs")

    @staticmethod
    def _to_logit(p: np.ndarray) -> np.ndarray:
        p_clip = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
        return np.log(p_clip / (1.0 - p_clip)).reshape(-1, 1)

    def fit(self, probs: np.ndarray, y: np.ndarray) -> "PlattLogitCalibrator":
        self.lr_.fit(self._to_logit(probs), np.asarray(y, dtype=int))
        return self

    def predict_proba(self, probs: np.ndarray) -> np.ndarray:
        return self.lr_.predict_proba(self._to_logit(probs))[:, 1]


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    if n == 0:
        return 0.0
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob <= bins[i + 1] if i == n_bins - 1 else y_prob < bins[i + 1])
        cnt = int(mask.sum())
        if cnt > 0:
            ece += (cnt / n) * abs(float(y_true[mask].mean()) - float(y_prob[mask].mean()))
    return float(ece)


def calib_slope_intercept(y_true: np.ndarray, y_prob: np.ndarray) -> Tuple[float, float]:
    if len(np.unique(y_true)) < 2:
        return float("nan"), float("nan")
    p = np.clip(y_prob, 1e-6, 1.0 - 1e-6)
    logit = np.log(p / (1.0 - p)).reshape(-1, 1)
    lr = LogisticRegression(C=1e6, solver="lbfgs")
    lr.fit(logit, y_true)
    return float(lr.coef_[0, 0]), float(lr.intercept_[0])


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, thr: float = 0.50) -> Dict[str, Any]:
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    slope, interc = calib_slope_intercept(y_true, y_prob)
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else None,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else None,
        "log_loss": round(float(log_loss(y_true, np.clip(y_prob, 1e-6, 1.0 - 1e-6), labels=[0, 1])), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(compute_ece(y_true, y_prob), 4),
        "cal_slope": round(slope, 4) if not np.isnan(slope) else None,
        "cal_intercept": round(interc, 4) if not np.isnan(interc) else None,
        "saturation_rate": round(float(((y_prob <= 0.05) | (y_prob >= 0.95)).mean()), 4),
        "confusion_matrix": {"TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)},
    }


def make_cb(version: str) -> CatBoostClassifier:
    if version == "v1":
        return CatBoostClassifier(iterations=400, depth=6, learning_rate=0.05, l2_leaf_reg=3, loss_function="Logloss", random_seed=42, verbose=0)
    return CatBoostClassifier(iterations=300, depth=5, learning_rate=0.03, l2_leaf_reg=8, random_strength=1, loss_function="Logloss", random_seed=42, verbose=0)


def make_ebm(version: str) -> ExplainableBoostingClassifier:
    if version == "v1":
        return ExplainableBoostingClassifier(max_rounds=1500, learning_rate=0.05, max_bins=64, interactions=5, min_samples_leaf=4, early_stopping_rounds=100, early_stopping_tolerance=1e-5, outer_bags=14, inner_bags=0, validation_size=0.15, random_state=42, n_jobs=1)
    return ExplainableBoostingClassifier(max_rounds=300, learning_rate=0.01, max_bins=16, interactions=0, min_samples_leaf=15, early_stopping_rounds=50, outer_bags=14, inner_bags=0, random_state=42, n_jobs=1)


def run_10fold_cv(df_dev: pd.DataFrame, num_cols: List[str], cat_cols: List[str], version: str, calibrate: bool) -> Dict[str, Any]:
    y_dev = df_dev["target"].values.astype(int)
    g_dev = df_dev["patient_group"].values
    auth_mask = (df_dev["data_source_norm"] == "AUTHENTIC").values
    sgkf10 = StratifiedGroupKFold(n_splits=10)

    oof_cb = np.zeros(len(df_dev))
    oof_ebm = np.zeros(len(df_dev))
    oof_ens = np.zeros(len(df_dev))
    tr_f1 = {"CatBoost": [], "EBM": [], "Ensemble": []}
    tr_acc = {"CatBoost": [], "EBM": [], "Ensemble": []}
    va_fold = {"CatBoost": [], "EBM": [], "Ensemble": []}

    for tr_idx, va_idx in sgkf10.split(df_dev, y_dev, g_dev):
        tr_df = df_dev.iloc[tr_idx].reset_index(drop=True)
        va_df = df_dev.iloc[va_idx].reset_index(drop=True)
        y_tr, y_va = y_dev[tr_idx], y_dev[va_idx]
        g_tr = g_dev[tr_idx]

        cal_cb = cal_ebm = None
        if calibrate:
            in_cb = np.zeros(len(tr_df))
            in_ebm = np.zeros(len(tr_df))
            for itr, iva in StratifiedGroupKFold(n_splits=5).split(tr_df, y_tr, g_tr):
                ip = FoldSafePreprocessor(num_cols, cat_cols)
                Xitr = ip.fit_transform(tr_df.iloc[itr])
                Xiva = ip.transform(tr_df.iloc[iva])
                Xitr_cb = ip.transform_cb(tr_df.iloc[itr])
                Xiva_cb = ip.transform_cb(tr_df.iloc[iva])
                in_cb[iva] = make_cb(version).fit(Xitr_cb, y_tr[itr], cat_features=cat_cols).predict_proba(Xiva_cb)[:, 1]
                in_ebm[iva] = make_ebm(version).fit(Xitr, y_tr[itr]).predict_proba(Xiva)[:, 1]
            cal_cb = PlattLogitCalibrator().fit(in_cb, y_tr)
            cal_ebm = PlattLogitCalibrator().fit(in_ebm, y_tr)

        prep = FoldSafePreprocessor(num_cols, cat_cols)
        X_tr = prep.fit_transform(tr_df)
        X_va = prep.transform(va_df)
        X_tr_cb = prep.transform_cb(tr_df)
        X_va_cb = prep.transform_cb(va_df)

        cb = make_cb(version).fit(X_tr_cb, y_tr, cat_features=cat_cols)
        ebm = make_ebm(version).fit(X_tr, y_tr)

        pcb_va = cb.predict_proba(X_va_cb)[:, 1]
        pebm_va = ebm.predict_proba(X_va)[:, 1]
        pcb_tr = cb.predict_proba(X_tr_cb)[:, 1]
        pebm_tr = ebm.predict_proba(X_tr)[:, 1]
        if calibrate and cal_cb is not None and cal_ebm is not None:
            pcb_va = cal_cb.predict_proba(pcb_va)
            pebm_va = cal_ebm.predict_proba(pebm_va)
            pcb_tr = cal_cb.predict_proba(pcb_tr)
            pebm_tr = cal_ebm.predict_proba(pebm_tr)

        pens_va = 0.50 * pcb_va + 0.50 * pebm_va
        pens_tr = 0.50 * pcb_tr + 0.50 * pebm_tr

        oof_cb[va_idx] = pcb_va
        oof_ebm[va_idx] = pebm_va
        oof_ens[va_idx] = pens_va

        for m, ptr, pva in [("CatBoost", pcb_tr, pcb_va), ("EBM", pebm_tr, pebm_va), ("Ensemble", pens_tr, pens_va)]:
            tr_f1[m].append(f1_score(y_tr, (ptr >= 0.50).astype(int)))
            tr_acc[m].append(accuracy_score(y_tr, (ptr >= 0.50).astype(int)))
            va_fold[m].append(compute_metrics(y_va, pva, 0.50))

    res = {}
    for m, oof_p in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]:
        cv_mean_f1 = float(np.mean([x["f1_score"] for x in va_fold[m]]))
        cv_std_f1 = float(np.std([x["f1_score"] for x in va_fold[m]]))
        cv_mean_acc = float(np.mean([x["accuracy"] for x in va_fold[m]]))
        cv_std_acc = float(np.std([x["accuracy"] for x in va_fold[m]]))
        tr_mean_f1 = float(np.mean(tr_f1[m]))
        res[m] = {
            "train_acc_mean": round(float(np.mean(tr_acc[m])), 4),
            "train_f1_mean": round(tr_mean_f1, 4),
            "cv_acc_mean_std": f"{cv_mean_acc:.4f} +/- {cv_std_acc:.4f}",
            "cv_f1_mean_std": f"{cv_mean_f1:.4f} +/- {cv_std_f1:.4f}",
            "gen_gap_f1": round(tr_mean_f1 - cv_mean_f1, 4),
            "pooled_oof": compute_metrics(y_dev, oof_p, 0.50),
            "authentic_dev_oof": compute_metrics(y_dev[auth_mask], oof_p[auth_mask], 0.50),
            "oof_probs": oof_p,
        }
    return res


def compute_fairness(df_sub: pd.DataFrame, probs: np.ndarray, group_col: str) -> Dict[str, Any]:
    y_true = df_sub["target"].values.astype(int)
    y_pred = (probs >= 0.50).astype(int)
    groups = df_sub[group_col].fillna("Missing").astype(str).values
    sub_stats = {}
    pos_rates, tprs = [], []
    for g in sorted(np.unique(groups)):
        mask = groups == g
        n = int(mask.sum())
        if n < 5:
            sub_stats[g] = {"n": n, "note": "Insufficient sample size (n<5)"}
            continue
        yt, yp = y_true[mask], y_pred[mask]
        tn, fp, fn, tp = confusion_matrix(yt, yp, labels=[0, 1]).ravel()
        tpr = float(tp / (tp + fn)) if (tp + fn) > 0 else float("nan")
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else float("nan")
        fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else float("nan")
        pos_rate = float(yp.mean())
        bal_acc = float(balanced_accuracy_score(yt, yp)) if len(np.unique(yt)) == 2 else float("nan")
        sub_stats[g] = {
            "n": n, "pos_rate": round(pos_rate, 4),
            "tpr": round(tpr, 4) if not np.isnan(tpr) else None,
            "fpr": round(fpr, 4) if not np.isnan(fpr) else None,
            "fnr": round(fnr, 4) if not np.isnan(fnr) else None,
            "balanced_accuracy": round(bal_acc, 4) if not np.isnan(bal_acc) else None,
        }
        pos_rates.append(pos_rate)
        if not np.isnan(tpr):
            tprs.append(tpr)
    return {
        "subgroups": sub_stats,
        "demographic_parity_diff": round(max(pos_rates) - min(pos_rates), 4) if len(pos_rates) >= 2 else None,
        "equal_opportunity_diff": round(max(tprs) - min(tprs), 4) if len(tprs) >= 2 else None,
    }


def main() -> None:
    print("=== OFPHIL Controlled 27-vs.-24 Predictor Ablation (Dev Only, n=733) ===", flush=True)
    df_u = pd.read_csv(DATA_U)
    oof_ref = pd.read_csv(OOF_V1_REF)
    dev_groups = set(oof_ref["patient_group"].unique())
    df_dev = df_u[df_u["patient_group"].isin(dev_groups)].copy().reset_index(drop=True)
    assert len(df_dev) == 733 and df_dev["patient_group"].nunique() == 104

    # 1. Verify assistance_type and patient_clinical_type distributions vs target
    print("\n=== PREDICTOR RELEVANCE CHECK (Dev n=733) ===", flush=True)
    for col in ["assistance_type", "patient_clinical_type"]:
        ct = pd.crosstab(df_dev[col].fillna("Missing"), df_dev["target"], margins=True)
        print(f"\n[{col}]\n{ct}", flush=True)

    # 2. Run 10-Fold CV for V1 (27 vs 24) and V2 (27 vs 24)
    print("\nRunning V1 (27 predictors)...", flush=True)
    v1_27 = run_10fold_cv(df_dev, NUM_27, CAT_27, version="v1", calibrate=False)
    print("Running V1 (24 predictors)...", flush=True)
    v1_24 = run_10fold_cv(df_dev, NUM_24, CAT_24, version="v1", calibrate=False)
    print("Running V2 (27 predictors, Platt-calibrated)...", flush=True)
    v2_27 = run_10fold_cv(df_dev, NUM_27, CAT_27, version="v2", calibrate=True)
    print("Running V2 (24 predictors, Platt-calibrated)...", flush=True)
    v2_24 = run_10fold_cv(df_dev, NUM_24, CAT_24, version="v2", calibrate=True)

    # 3. Demographic Fairness Assessment (Authentic Dev n=109 & Full Dev n=733)
    df_dev["age_band"] = pd.cut(pd.to_numeric(df_dev["age"], errors="coerce"), bins=[0, 39, 59, 120], labels=["<40", "40-59", "60+"]).astype(str)
    auth_mask = (df_dev["data_source_norm"] == "AUTHENTIC").values
    df_auth_dev = df_dev[auth_mask].reset_index(drop=True)

    fairness = {}
    for label, res_dict in [("V1_27", v1_27), ("V1_24", v1_24), ("V2_27", v2_27), ("V2_24", v2_24)]:
        fairness[label] = {}
        for gcol in ["sex", "age_band", "marital_status"]:
            fairness[label][f"auth_{gcol}"] = compute_fairness(df_auth_dev, res_dict["Ensemble"]["oof_probs"][auth_mask], gcol)
            fairness[label][f"all_{gcol}"] = compute_fairness(df_dev, res_dict["Ensemble"]["oof_probs"], gcol)

    # Save versioned experimental 24-predictor models on Dev (n=733) — NOT activated!
    prep24 = FoldSafePreprocessor(NUM_24, CAT_24)
    X_dev24 = prep24.fit_transform(df_dev)
    X_dev24_cb = prep24.transform_cb(df_dev)
    y_dev = df_dev["target"].values.astype(int)
    cb_v2_24 = make_cb("v2").fit(X_dev24_cb, y_dev, cat_features=CAT_24)
    ebm_v2_24 = make_ebm("v2").fit(X_dev24, y_dev)
    cb_v2_24.save_model(str(EXP_MODEL_DIR / "catboost_exp_24.cbm"))
    joblib.dump(ebm_v2_24, EXP_MODEL_DIR / "ebm_exp_24.joblib")
    joblib.dump(prep24, EXP_MODEL_DIR / "preprocessor_exp_24.joblib")

    # Save raw OOF predictions for 24-predictor ablation
    pd.DataFrame({
        "patient_group": df_dev["patient_group"],
        "data_source": df_dev["data_source_norm"],
        "y_true": y_dev,
        "v1_24_cb": v1_24["CatBoost"]["oof_probs"],
        "v1_24_ebm": v1_24["EBM"]["oof_probs"],
        "v1_24_ens": v1_24["Ensemble"]["oof_probs"],
        "v2_24_cb": v2_24["CatBoost"]["oof_probs"],
        "v2_24_ebm": v2_24["EBM"]["oof_probs"],
        "v2_24_ens": v2_24["Ensemble"]["oof_probs"],
    }).to_csv(OUT_DIR / "oof_predictions_10fold_ablation_24.csv", index=False)

    # Strip numpy arrays before JSON dump
    def clean(d: Dict[str, Any]) -> Dict[str, Any]:
        return {m: {k: v for k, v in md.items() if k != "oof_probs"} for m, md in d.items()}

    out_json = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "cohort": "Development Only (n=733, 104 independent patient groups; 109 authentic, 624 synthetic)",
        "excluded_demographics": sorted(list(EXCLUDED_DEMO)),
        "v1_27": clean(v1_27),
        "v1_24": clean(v1_24),
        "v2_27": clean(v2_27),
        "v2_24": clean(v2_24),
        "fairness": fairness,
    }
    (OUT_DIR / "ablation_27_vs_24_results.json").write_text(json.dumps(out_json, indent=2), encoding="utf-8")

    # Generate 300-DPI Comparison Figure
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=300)
    models = ["CatBoost", "EBM", "Ensemble"]
    x = np.arange(len(models))
    for ax, (title, d27, d24) in zip(axes, [
        ("Unified V1 — 27 vs. 24 Predictors (Dev OOF F1)", v1_27, v1_24),
        ("Unified V2 Calibrated — 27 vs. 24 Predictors (Dev OOF F1)", v2_27, v2_24),
    ]):
        f27 = [d27[m]["pooled_oof"]["f1_score"] for m in models]
        f24 = [d24[m]["pooled_oof"]["f1_score"] for m in models]
        ax.bar(x - 0.18, f27, 0.35, label="27 Predictors (Baseline)", color="#1f77b4", alpha=0.88)
        ax.bar(x + 0.18, f24, 0.35, label="24 Predictors (No age/sex/marital)", color="#2ca02c", alpha=0.88)
        ax.set_xticks(x)
        ax.set_xticklabels(models)
        ax.set_ylim(0.85, 1.00)
        ax.set_ylabel("Pooled OOF F1-Score")
        ax.set_title(title)
        ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig18_ablation_27_vs_24_comparison.png", dpi=300)
    plt.close(fig)

    print("DONE! Saved ablation_27_vs_24_results.json and fig18.", flush=True)


if __name__ == "__main__":
    main()
