"""
OFPHIL — Pipeline 2 Controlled Regularization, Sample Weighting, and Calibration Optimization.
Preserves unified_v1 untouched. Saves versioned unified_v2_optimized candidates.
Uses development data (n=733, 104 patient groups) EXCLUSIVELY for all tuning, weighting,
calibration, and threshold selection. Evaluates held-out (n=183, 24 groups) ONCE at the end.
"""
from __future__ import annotations

import hashlib
import json
import sys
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
import seaborn as sns
from catboost import CatBoostClassifier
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
HO_V1_REF = ROOT / "reports" / "pipeline_2" / "eligibility_classification" / "heldout_predictions.csv"
V1_METRICS_PATH = ROOT / "reports" / "pipeline_2" / "eligibility_classification" / "final_evaluation_metrics.json"
V1_MODEL_DIR = ROOT / "models" / "pipeline_2" / "eligibility_classification" / "unified"
V2_MODEL_DIR = ROOT / "models" / "pipeline_2" / "eligibility_classification" / "unified_v2_optimized"
OUT_DIR = ROOT / "reports" / "pipeline_2" / "eligibility_classification"
FIG_DIR = OUT_DIR / "figures"

V2_MODEL_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

NUM_COLS = [
    "age", "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
]
CAT_COLS = [
    "sex", "marital_status", "employment_status", "residence_status",
    "educational_attainment", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery",
    "laterality", "patient_clinical_type", "assistance_type",
    "certificate_of_indigency", "proof_of_income_employment", "government_id",
    "utility_bill_document", "referral_letter", "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
FEATURE_COLS = NUM_COLS + CAT_COLS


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
        self.encoder_.fit(df[self.cat_cols].fillna("Missing").astype(str).apply(lambda s: s.str.strip().replace("", "Missing")))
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
    """Low-complexity 2-parameter Platt/Sigmoid calibrator on model logits."""

    def __init__(self) -> None:
        self.lr_ = LogisticRegression(C=1.0, solver="lbfgs")

    @staticmethod
    def _to_logit(p: np.ndarray) -> np.ndarray:
        p_clip = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
        return np.log(p_clip / (1.0 - p_clip)).reshape(-1, 1)

    def fit(self, probs: np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None = None) -> "PlattLogitCalibrator":
        self.lr_.fit(self._to_logit(probs), np.asarray(y, dtype=int), sample_weight=sample_weight)
        return self

    def predict_proba(self, probs: np.ndarray) -> np.ndarray:
        return self.lr_.predict_proba(self._to_logit(probs))[:, 1]


def compute_sample_weights(df_sub: pd.DataFrame, strategy: str) -> np.ndarray:
    n = len(df_sub)
    if strategy == "equal":
        w = np.ones(n, dtype=float)
    elif strategy == "group_balanced":
        counts = df_sub["patient_group"].map(df_sub["patient_group"].value_counts()).values.astype(float)
        w = 1.0 / np.maximum(counts, 1.0)
    elif strategy.startswith("syn_"):
        syn_w = float(strategy.split("_")[1])
        is_auth = (df_sub["data_source_norm"] == "AUTHENTIC").values
        w = np.where(is_auth, 1.0, syn_w)
    elif strategy.startswith("group_x_syn_"):
        syn_w = float(strategy.split("_")[-1])
        counts = df_sub["patient_group"].map(df_sub["patient_group"].value_counts()).values.astype(float)
        is_auth = (df_sub["data_source_norm"] == "AUTHENTIC").values
        w = (1.0 / np.maximum(counts, 1.0)) * np.where(is_auth, 1.0, syn_w)
    else:
        raise ValueError(f"Unknown weighting strategy: {strategy}")
    return w * (n / np.sum(w))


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
    sat_rate = float(((y_prob <= 0.05) | (y_prob >= 0.95)).mean())
    return {
        "n": int(len(y_true)),
        "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "sensitivity": round(float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0, 4),
        "specificity": round(float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0, 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else None,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else None,
        "log_loss": round(float(log_loss(y_true, np.clip(y_prob, 1e-6, 1.0 - 1e-6), labels=[0, 1])), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(compute_ece(y_true, y_prob), 4),
        "cal_slope": round(slope, 4) if not np.isnan(slope) else None,
        "cal_intercept": round(interc, 4) if not np.isnan(interc) else None,
        "saturation_rate": round(sat_rate, 4),
        "confusion_matrix": {"TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)},
    }


def cluster_bootstrap_ci(
    y_true: np.ndarray, y_prob: np.ndarray, groups: np.ndarray, thr: float = 0.50, n_boot: int = 1000, seed: int = 42
) -> Dict[str, List[float]]:
    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    g_to_idx = {g: np.where(groups == g)[0] for g in uniq_g}
    f1s, aucs, briers = [], [], []
    for _ in range(n_boot):
        sg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idx = np.concatenate([g_to_idx[g] for g in sg])
        yt, yp = y_true[idx], y_prob[idx]
        if len(np.unique(yt)) < 2:
            continue
        f1s.append(f1_score(yt, (yp >= thr).astype(int), zero_division=0))
        aucs.append(roc_auc_score(yt, yp))
        briers.append(brier_score_loss(yt, yp))
    return {
        "f1_cluster_95ci": [round(float(np.percentile(f1s, 2.5)), 4), round(float(np.percentile(f1s, 97.5)), 4)],
        "roc_auc_cluster_95ci": [round(float(np.percentile(aucs, 2.5)), 4), round(float(np.percentile(aucs, 97.5)), 4)],
        "brier_cluster_95ci": [round(float(np.percentile(briers, 2.5)), 4), round(float(np.percentile(briers, 97.5)), 4)],
    }


def select_nested_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Predefined institutional criterion: maximize 0.5*F1 + 0.5*BalancedAccuracy on inner OOF."""
    best_thr, best_score = 0.50, -1.0
    for thr in np.linspace(0.35, 0.65, 31):
        yp = (y_prob >= thr).astype(int)
        sc = 0.5 * f1_score(y_true, yp, zero_division=0) + 0.5 * balanced_accuracy_score(y_true, yp)
        if sc > best_score:
            best_score = sc
            best_thr = float(thr)
    return round(best_thr, 2)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    print("=== OFPHIL Pipeline 2 Controlled Optimization (Dev-Only) ===", flush=True)
    df_u = pd.read_csv(DATA_U)
    oof_v1 = pd.read_csv(OOF_V1_REF)
    ho_v1 = pd.read_csv(HO_V1_REF)

    dev_groups = set(oof_v1["patient_group"].unique())
    test_groups = set(ho_v1["patient_group"].unique())
    assert len(dev_groups & test_groups) == 0

    df_dev = df_u[df_u["patient_group"].isin(dev_groups)].copy().reset_index(drop=True)
    df_test = df_u[df_u["patient_group"].isin(test_groups)].copy().reset_index(drop=True)
    y_dev = df_dev["target"].values.astype(int)
    g_dev = df_dev["patient_group"].values
    auth_dev = (df_dev["data_source_norm"] == "AUTHENTIC").values
    y_test = df_test["target"].values.astype(int)
    g_test = df_test["patient_group"].values
    auth_test = (df_test["data_source_norm"] == "AUTHENTIC").values

    # ------------------------------------------------------------------
    # STEP 1: Development-Only Sample Weighting Comparison (5-Fold Group CV)
    # ------------------------------------------------------------------
    print("Step 1: Evaluating sample weighting strategies on Dev (5-Fold Group CV)...", flush=True)
    sgkf5 = StratifiedGroupKFold(n_splits=5)
    weight_strategies = ["equal", "group_balanced", "syn_0.75", "syn_0.50", "syn_0.25", "group_x_syn_0.50"]
    weighting_results = {}
    for ws in weight_strategies:
        p_cb = np.zeros(len(df_dev))
        p_ebm = np.zeros(len(df_dev))
        for tr_i, va_i in sgkf5.split(df_dev, y_dev, g_dev):
            prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
            Xtr = prep.fit_transform(df_dev.iloc[tr_i])
            Xva = prep.transform(df_dev.iloc[va_i])
            Xtr_cb = prep.transform_cb(df_dev.iloc[tr_i])
            Xva_cb = prep.transform_cb(df_dev.iloc[va_i])
            w_tr = compute_sample_weights(df_dev.iloc[tr_i], ws)

            cb = CatBoostClassifier(iterations=150, depth=4, learning_rate=0.03, l2_leaf_reg=12, random_strength=2, random_seed=42, verbose=0)
            cb.fit(Xtr_cb, y_dev[tr_i], cat_features=CAT_COLS, sample_weight=w_tr)
            p_cb[va_i] = cb.predict_proba(Xva_cb)[:, 1]

            ebm = ExplainableBoostingClassifier(
                max_rounds=450, max_bins=24, interactions=1, min_samples_leaf=12,
                learning_rate=0.015, outer_bags=14, inner_bags=0, early_stopping_rounds=50,
                random_state=42, n_jobs=1,
            )
            ebm.fit(Xtr, y_dev[tr_i], sample_weight=w_tr)
            p_ebm[va_i] = ebm.predict_proba(Xva)[:, 1]

        p_ens = 0.50 * p_cb + 0.50 * p_ebm
        m_all = compute_metrics(y_dev, p_ens, 0.50)
        m_auth = compute_metrics(y_dev[auth_dev], p_ens[auth_dev], 0.50)
        weighting_results[ws] = {"all_dev": m_all, "authentic_dev": m_auth}
        print(f"  Weight={ws:18s} | All F1={m_all['f1_score']:.4f} LL={m_all['log_loss']:.4f} Brier={m_all['brier_score']:.4f} | "
              f"Auth F1={m_auth['f1_score']:.4f} LL={m_auth['log_loss']:.4f}", flush=True)

    # Select best weighting strictly on dev (minimize authentic_dev log_loss + all_dev log_loss)
    best_weight_strategy = min(
        weight_strategies,
        key=lambda ws: 0.5 * weighting_results[ws]["authentic_dev"]["log_loss"] + 0.5 * weighting_results[ws]["all_dev"]["log_loss"],
    )
    print(f"  -> Selected dev-only weighting strategy: {best_weight_strategy}", flush=True)

    # ------------------------------------------------------------------
    # STEP 2: Bounded Development-Only Hyperparameter Search (5-Fold Group CV)
    # ------------------------------------------------------------------
    print("Step 2: Bounded hyperparameter search for EBM & CatBoost on Dev (5-Fold Group CV)...", flush=True)
    ebm_grid = [
        {"max_rounds": 300, "max_bins": 16, "interactions": 0, "min_samples_leaf": 15, "learning_rate": 0.01},
        {"max_rounds": 450, "max_bins": 24, "interactions": 1, "min_samples_leaf": 12, "learning_rate": 0.015},
        {"max_rounds": 600, "max_bins": 32, "interactions": 2, "min_samples_leaf": 10, "learning_rate": 0.02},
        {"max_rounds": 450, "max_bins": 16, "interactions": 0, "min_samples_leaf": 12, "learning_rate": 0.02},
    ]
    ebm_search_results = []
    for cfg in ebm_grid:
        p_va = np.zeros(len(df_dev))
        tr_f1s = []
        for tr_i, va_i in sgkf5.split(df_dev, y_dev, g_dev):
            prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
            Xtr = prep.fit_transform(df_dev.iloc[tr_i])
            Xva = prep.transform(df_dev.iloc[va_i])
            w_tr = compute_sample_weights(df_dev.iloc[tr_i], best_weight_strategy)
            m = ExplainableBoostingClassifier(
                **cfg, outer_bags=14, inner_bags=0, early_stopping_rounds=50, random_state=42, n_jobs=1
            )
            m.fit(Xtr, y_dev[tr_i], sample_weight=w_tr)
            p_va[va_i] = m.predict_proba(Xva)[:, 1]
            tr_f1s.append(f1_score(y_dev[tr_i], (m.predict_proba(Xtr)[:, 1] >= 0.50).astype(int)))
        met = compute_metrics(y_dev, p_va, 0.50)
        met["train_f1_mean"] = round(float(np.mean(tr_f1s)), 4)
        met["gap_f1"] = round(met["train_f1_mean"] - met["f1_score"], 4)
        ebm_search_results.append({"params": cfg, "metrics": met})
        print(f"  EBM {cfg} -> Val F1={met['f1_score']:.4f} LL={met['log_loss']:.4f} Brier={met['brier_score']:.4f} Sat={met['saturation_rate']:.2%} Gap={met['gap_f1']:.4f}", flush=True)

    best_ebm_cfg = min(ebm_search_results, key=lambda r: r["metrics"]["log_loss"] + r["metrics"]["brier_score"])["params"]
    print(f"  -> Selected EBM config: {best_ebm_cfg}", flush=True)

    cb_grid = [
        {"iterations": 100, "depth": 3, "learning_rate": 0.03, "l2_leaf_reg": 12, "random_strength": 3},
        {"iterations": 150, "depth": 4, "learning_rate": 0.03, "l2_leaf_reg": 12, "random_strength": 2},
        {"iterations": 200, "depth": 4, "learning_rate": 0.02, "l2_leaf_reg": 15, "random_strength": 3},
        {"iterations": 300, "depth": 5, "learning_rate": 0.03, "l2_leaf_reg": 8, "random_strength": 1},
    ]
    cb_search_results = []
    for cfg in cb_grid:
        p_va = np.zeros(len(df_dev))
        tr_f1s = []
        for tr_i, va_i in sgkf5.split(df_dev, y_dev, g_dev):
            prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
            prep.fit(df_dev.iloc[tr_i])
            Xtr_cb = prep.transform_cb(df_dev.iloc[tr_i])
            Xva_cb = prep.transform_cb(df_dev.iloc[va_i])
            w_tr = compute_sample_weights(df_dev.iloc[tr_i], best_weight_strategy)
            m = CatBoostClassifier(**cfg, loss_function="Logloss", random_seed=42, verbose=0)
            m.fit(Xtr_cb, y_dev[tr_i], cat_features=CAT_COLS, sample_weight=w_tr)
            p_va[va_i] = m.predict_proba(Xva_cb)[:, 1]
            tr_f1s.append(f1_score(y_dev[tr_i], (m.predict_proba(Xtr_cb)[:, 1] >= 0.50).astype(int)))
        met = compute_metrics(y_dev, p_va, 0.50)
        met["train_f1_mean"] = round(float(np.mean(tr_f1s)), 4)
        met["gap_f1"] = round(met["train_f1_mean"] - met["f1_score"], 4)
        cb_search_results.append({"params": cfg, "metrics": met})
        print(f"  CB  {cfg} -> Val F1={met['f1_score']:.4f} LL={met['log_loss']:.4f} Brier={met['brier_score']:.4f} Sat={met['saturation_rate']:.2%} Gap={met['gap_f1']:.4f}", flush=True)

    best_cb_cfg = min(cb_search_results, key=lambda r: r["metrics"]["log_loss"] + r["metrics"]["brier_score"])["params"]
    print(f"  -> Selected CatBoost config: {best_cb_cfg}", flush=True)

    # ------------------------------------------------------------------
    # STEP 3: Nested 10-Fold Outer Patient-Level CV (with Inner Platt Calibration)
    # ------------------------------------------------------------------
    print("Step 3: Running Nested 10-Fold Outer Patient-Level CV (Uncalibrated vs Platt-Calibrated)...", flush=True)
    sgkf10 = StratifiedGroupKFold(n_splits=10)
    oof_cb_raw = np.zeros(len(df_dev))
    oof_ebm_raw = np.zeros(len(df_dev))
    oof_cb_cal = np.zeros(len(df_dev))
    oof_ebm_cal = np.zeros(len(df_dev))
    oof_ens_raw = np.zeros(len(df_dev))
    oof_ens_cal = np.zeros(len(df_dev))
    oof_pred_nested_thr_ens = np.zeros(len(df_dev), dtype=int)
    fold_ids = np.zeros(len(df_dev), dtype=int)

    outer_fold_records = []
    nested_thresholds = {"CatBoost": [], "EBM": [], "Ensemble": []}
    cb_train_times, ebm_train_times = [], []

    for fold_idx, (tr_idx, va_idx) in enumerate(sgkf10.split(df_dev, y_dev, g_dev), start=1):
        tr_df = df_dev.iloc[tr_idx].reset_index(drop=True)
        va_df = df_dev.iloc[va_idx].reset_index(drop=True)
        y_tr, y_va = y_dev[tr_idx], y_dev[va_idx]
        g_tr = g_dev[tr_idx]

        # Inner 5-fold group CV strictly inside outer training fold for Platt calibration + nested threshold
        inner_sgkf = StratifiedGroupKFold(n_splits=5)
        in_cb = np.zeros(len(tr_df))
        in_ebm = np.zeros(len(tr_df))
        for itr, iva in inner_sgkf.split(tr_df, y_tr, g_tr):
            iprep = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
            X_itr = iprep.fit_transform(tr_df.iloc[itr])
            X_iva = iprep.transform(tr_df.iloc[iva])
            X_itr_cb = iprep.transform_cb(tr_df.iloc[itr])
            X_iva_cb = iprep.transform_cb(tr_df.iloc[iva])
            iw = compute_sample_weights(tr_df.iloc[itr], best_weight_strategy)

            icb = CatBoostClassifier(**best_cb_cfg, loss_function="Logloss", random_seed=42, verbose=0)
            icb.fit(X_itr_cb, y_tr[itr], cat_features=CAT_COLS, sample_weight=iw)
            in_cb[iva] = icb.predict_proba(X_iva_cb)[:, 1]

            iebm = ExplainableBoostingClassifier(
                **best_ebm_cfg, outer_bags=14, inner_bags=0, early_stopping_rounds=50, random_state=42, n_jobs=1
            )
            iebm.fit(X_itr, y_tr[itr], sample_weight=iw)
            in_ebm[iva] = iebm.predict_proba(X_iva)[:, 1]

        cal_cb = PlattLogitCalibrator().fit(in_cb, y_tr)
        cal_ebm = PlattLogitCalibrator().fit(in_ebm, y_tr)
        in_cb_cal = cal_cb.predict_proba(in_cb)
        in_ebm_cal = cal_ebm.predict_proba(in_ebm)
        in_ens_cal = 0.50 * in_cb_cal + 0.50 * in_ebm_cal

        thr_cb_f = select_nested_threshold(y_tr, in_cb_cal)
        thr_ebm_f = select_nested_threshold(y_tr, in_ebm_cal)
        thr_ens_f = select_nested_threshold(y_tr, in_ens_cal)
        nested_thresholds["CatBoost"].append(thr_cb_f)
        nested_thresholds["EBM"].append(thr_ebm_f)
        nested_thresholds["Ensemble"].append(thr_ens_f)

        # Fit outer-fold models on full outer training fold
        prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
        X_tr = prep.fit_transform(tr_df)
        X_va = prep.transform(va_df)
        X_tr_cb = prep.transform_cb(tr_df)
        X_va_cb = prep.transform_cb(va_df)
        w_tr = compute_sample_weights(tr_df, best_weight_strategy)

        t0 = time.perf_counter()
        cb = CatBoostClassifier(**best_cb_cfg, loss_function="Logloss", random_seed=42, verbose=0)
        cb.fit(X_tr_cb, y_tr, cat_features=CAT_COLS, sample_weight=w_tr)
        cb_train_times.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        ebm = ExplainableBoostingClassifier(
            **best_ebm_cfg, outer_bags=14, inner_bags=0, early_stopping_rounds=50, random_state=42, n_jobs=1
        )
        ebm.fit(X_tr, y_tr, sample_weight=w_tr)
        ebm_train_times.append(time.perf_counter() - t0)

        p_cb_va_raw = cb.predict_proba(X_va_cb)[:, 1]
        p_ebm_va_raw = ebm.predict_proba(X_va)[:, 1]
        p_cb_va_cal = cal_cb.predict_proba(p_cb_va_raw)
        p_ebm_va_cal = cal_ebm.predict_proba(p_ebm_va_raw)
        p_ens_va_raw = 0.50 * p_cb_va_raw + 0.50 * p_ebm_va_raw
        p_ens_va_cal = 0.50 * p_cb_va_cal + 0.50 * p_ebm_va_cal

        p_cb_tr_cal = cal_cb.predict_proba(cb.predict_proba(X_tr_cb)[:, 1])
        p_ebm_tr_cal = cal_ebm.predict_proba(ebm.predict_proba(X_tr)[:, 1])
        p_ens_tr_cal = 0.50 * p_cb_tr_cal + 0.50 * p_ebm_tr_cal

        oof_cb_raw[va_idx] = p_cb_va_raw
        oof_ebm_raw[va_idx] = p_ebm_va_raw
        oof_cb_cal[va_idx] = p_cb_va_cal
        oof_ebm_cal[va_idx] = p_ebm_va_cal
        oof_ens_raw[va_idx] = p_ens_va_raw
        oof_ens_cal[va_idx] = p_ens_va_cal
        oof_pred_nested_thr_ens[va_idx] = (p_ens_va_cal >= thr_ens_f).astype(int)
        fold_ids[va_idx] = fold_idx

        outer_fold_records.append({
            "fold": fold_idx,
            "train_n": int(len(tr_idx)),
            "val_n": int(len(va_idx)),
            "catboost_val_cal": compute_metrics(y_va, p_cb_va_cal, 0.50),
            "ebm_val_cal": compute_metrics(y_va, p_ebm_va_cal, 0.50),
            "ensemble_val_cal": compute_metrics(y_va, p_ens_va_cal, 0.50),
            "catboost_train_cal": compute_metrics(y_tr, p_cb_tr_cal, 0.50),
            "ebm_train_cal": compute_metrics(y_tr, p_ebm_tr_cal, 0.50),
            "ensemble_train_cal": compute_metrics(y_tr, p_ens_tr_cal, 0.50),
        })

    # Mean +/- SD across 10 outer folds (Calibrated, thr=0.50)
    cv_v2_val_mean_std, cv_v2_tr_mean_std = {}, {}
    for m_name, pref in [("CatBoost", "catboost"), ("EBM", "ebm"), ("Ensemble", "ensemble")]:
        cv_v2_val_mean_std[m_name] = {}
        cv_v2_tr_mean_std[m_name] = {}
        for mk in ["accuracy", "precision", "recall", "f1_score", "macro_f1", "balanced_accuracy", "roc_auc", "pr_auc", "log_loss", "brier_score", "ece", "saturation_rate"]:
            vs = [f[f"{pref}_val_cal"][mk] for f in outer_fold_records if f[f"{pref}_val_cal"][mk] is not None]
            ts = [f[f"{pref}_train_cal"][mk] for f in outer_fold_records if f[f"{pref}_train_cal"][mk] is not None]
            cv_v2_val_mean_std[m_name][mk] = {"mean": round(float(np.mean(vs)), 4), "std": round(float(np.std(vs, ddof=0)), 4)}
            cv_v2_tr_mean_std[m_name][mk] = {"mean": round(float(np.mean(ts)), 4), "std": round(float(np.std(ts, ddof=0)), 4)}

    # Save v2 OOF predictions
    pd.DataFrame({
        "patient_group": df_dev["patient_group"],
        "data_source": df_dev["data_source_norm"],
        "cv_fold": fold_ids,
        "y_true": y_dev,
        "p_cb_raw": oof_cb_raw,
        "p_ebm_raw": oof_ebm_raw,
        "p_ens_raw": oof_ens_raw,
        "p_cb_cal": oof_cb_cal,
        "p_ebm_cal": oof_ebm_cal,
        "p_ens_cal": oof_ens_cal,
    }).to_csv(OUT_DIR / "oof_predictions_10fold_v2_optimized.csv", index=False)

    # ------------------------------------------------------------------
    # STEP 4: Freeze Final v2 Checkpoints on Full Dev (n=733) + Platt Calibrators
    # ------------------------------------------------------------------
    print("Step 4: Freezing unified_v2_optimized checkpoints on full Dev (n=733)...", flush=True)
    prep_v2 = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
    X_dev_v2 = prep_v2.fit_transform(df_dev)
    X_dev_cb_v2 = prep_v2.transform_cb(df_dev)
    w_dev = compute_sample_weights(df_dev, best_weight_strategy)

    cb_v2 = CatBoostClassifier(**best_cb_cfg, loss_function="Logloss", random_seed=42, verbose=0)
    cb_v2.fit(X_dev_cb_v2, y_dev, cat_features=CAT_COLS, sample_weight=w_dev)

    ebm_v2 = ExplainableBoostingClassifier(
        **best_ebm_cfg, outer_bags=14, inner_bags=0, early_stopping_rounds=50, random_state=42, n_jobs=1
    )
    ebm_v2.fit(X_dev_v2, y_dev, sample_weight=w_dev)

    # Fit final Platt calibrators on the 10-fold outer OOF raw predictions (dev-only)
    cal_cb_v2 = PlattLogitCalibrator().fit(oof_cb_raw, y_dev)
    cal_ebm_v2 = PlattLogitCalibrator().fit(oof_ebm_raw, y_dev)

    cb_v2.save_model(str(V2_MODEL_DIR / "catboost_unified_v2.cbm"))
    joblib.dump(ebm_v2, V2_MODEL_DIR / "ebm_unified_v2.joblib")
    joblib.dump(prep_v2, V2_MODEL_DIR / "preprocessor_unified_v2.joblib")
    joblib.dump({"catboost": cal_cb_v2, "ebm": cal_ebm_v2}, V2_MODEL_DIR / "platt_calibrators_v2.joblib")

    v2_config = {
        "version": "unified_v2_optimized",
        "weighting_strategy": best_weight_strategy,
        "catboost_params": best_cb_cfg,
        "ebm_params": best_ebm_cfg,
        "calibration": "PlattLogitCalibrator (fit on dev-only 10-fold OOF logits)",
        "voting_weights": {"CatBoost": 0.50, "EBM": 0.50},
        "default_threshold": 0.50,
        "nested_median_thresholds": {
            "CatBoost": round(float(np.median(nested_thresholds["CatBoost"])), 2),
            "EBM": round(float(np.median(nested_thresholds["EBM"])), 2),
            "Ensemble": round(float(np.median(nested_thresholds["Ensemble"])), 2),
        },
        "feature_cols": FEATURE_COLS,
        "num_cols": NUM_COLS,
        "cat_cols": CAT_COLS,
        "checkpoints": {
            "catboost": "models/pipeline_2/eligibility_classification/unified_v2_optimized/catboost_unified_v2.cbm",
            "ebm": "models/pipeline_2/eligibility_classification/unified_v2_optimized/ebm_unified_v2.joblib",
            "preprocessor": "models/pipeline_2/eligibility_classification/unified_v2_optimized/preprocessor_unified_v2.joblib",
            "calibrators": "models/pipeline_2/eligibility_classification/unified_v2_optimized/platt_calibrators_v2.joblib",
        },
    }
    (V2_MODEL_DIR / "ensemble_config_v2.json").write_text(json.dumps(v2_config, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # STEP 5: One Final Held-Out Comparison (n=183 Combined, n=24 Auth, n=159 Syn)
    # ------------------------------------------------------------------
    print("Step 5: Running single final comparison on held-out cohort (n=183)...", flush=True)
    X_te_v2 = prep_v2.transform(df_test)
    X_te_cb_v2 = prep_v2.transform_cb(df_test)

    t0 = time.perf_counter()
    p_cb_te_raw = cb_v2.predict_proba(X_te_cb_v2)[:, 1]
    p_cb_te_cal = cal_cb_v2.predict_proba(p_cb_te_raw)
    cb_v2_lat = (time.perf_counter() - t0) / len(df_test) * 1000.0

    t0 = time.perf_counter()
    p_ebm_te_raw = ebm_v2.predict_proba(X_te_v2)[:, 1]
    p_ebm_te_cal = cal_ebm_v2.predict_proba(p_ebm_te_raw)
    ebm_v2_lat = (time.perf_counter() - t0) / len(df_test) * 1000.0

    p_ens_te_raw = 0.50 * p_cb_te_raw + 0.50 * p_ebm_te_raw
    p_ens_te_cal = 0.50 * p_cb_te_cal + 0.50 * p_ebm_te_cal

    pd.DataFrame({
        "patient_group": df_test["patient_group"],
        "data_source": df_test["data_source_norm"],
        "y_true": y_test,
        "p_cb_raw": p_cb_te_raw,
        "p_ebm_raw": p_ebm_te_raw,
        "p_ens_raw": p_ens_te_raw,
        "p_cb_cal": p_cb_te_cal,
        "p_ebm_cal": p_ebm_te_cal,
        "p_ens_cal": p_ens_te_cal,
    }).to_csv(OUT_DIR / "heldout_predictions_v2_optimized.csv", index=False)

    # EBM feature contribution magnitude comparison (v1 vs v2)
    ebm_v1 = joblib.load(V1_MODEL_DIR / "ebm_unified.joblib")
    ebm_v1_top = sorted(zip(ebm_v1.explain_global().data()["names"], ebm_v1.explain_global().data()["scores"]), key=lambda x: -x[1])[:8]
    ebm_v2_top = sorted(zip(ebm_v2.explain_global().data()["names"], ebm_v2.explain_global().data()["scores"]), key=lambda x: -x[1])[:8]

    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "selected_config": v2_config,
        "weighting_experiment": weighting_results,
        "ebm_search_results": ebm_search_results,
        "cb_search_results": cb_search_results,
        "v2_cv_10fold_val_mean_std": cv_v2_val_mean_std,
        "v2_cv_10fold_train_mean_std": cv_v2_tr_mean_std,
        "v2_pooled_oof_cal_050": {
            "CatBoost": compute_metrics(y_dev, oof_cb_cal, 0.50),
            "EBM": compute_metrics(y_dev, oof_ebm_cal, 0.50),
            "Ensemble": compute_metrics(y_dev, oof_ens_cal, 0.50),
        },
        "v2_pooled_oof_raw_050": {
            "CatBoost": compute_metrics(y_dev, oof_cb_raw, 0.50),
            "EBM": compute_metrics(y_dev, oof_ebm_raw, 0.50),
            "Ensemble": compute_metrics(y_dev, oof_ens_raw, 0.50),
        },
        "v2_pooled_oof_authentic_cal_050": {
            "CatBoost": compute_metrics(y_dev[auth_dev], oof_cb_cal[auth_dev], 0.50),
            "EBM": compute_metrics(y_dev[auth_dev], oof_ebm_cal[auth_dev], 0.50),
            "Ensemble": compute_metrics(y_dev[auth_dev], oof_ens_cal[auth_dev], 0.50),
        },
        "v2_heldout_combined_cal_050": {
            "CatBoost": {**compute_metrics(y_test, p_cb_te_cal, 0.50), **cluster_bootstrap_ci(y_test, p_cb_te_cal, g_test, 0.50)},
            "EBM": {**compute_metrics(y_test, p_ebm_te_cal, 0.50), **cluster_bootstrap_ci(y_test, p_ebm_te_cal, g_test, 0.50)},
            "Ensemble": {**compute_metrics(y_test, p_ens_te_cal, 0.50), **cluster_bootstrap_ci(y_test, p_ens_te_cal, g_test, 0.50)},
        },
        "v2_heldout_authentic_cal_050": {
            "CatBoost": compute_metrics(y_test[auth_test], p_cb_te_cal[auth_test], 0.50),
            "EBM": compute_metrics(y_test[auth_test], p_ebm_te_cal[auth_test], 0.50),
            "Ensemble": compute_metrics(y_test[auth_test], p_ens_te_cal[auth_test], 0.50),
        },
        "v2_heldout_synthetic_cal_050": {
            "CatBoost": compute_metrics(y_test[~auth_test], p_cb_te_cal[~auth_test], 0.50),
            "EBM": compute_metrics(y_test[~auth_test], p_ebm_te_cal[~auth_test], 0.50),
            "Ensemble": compute_metrics(y_test[~auth_test], p_ens_te_cal[~auth_test], 0.50),
        },
        "v2_efficiency": {
            "catboost_size_kb": round((V2_MODEL_DIR / "catboost_unified_v2.cbm").stat().st_size / 1024.0, 2),
            "ebm_size_kb": round((V2_MODEL_DIR / "ebm_unified_v2.joblib").stat().st_size / 1024.0, 2),
            "cb_avg_train_sec": round(float(np.mean(cb_train_times)), 3),
            "ebm_avg_train_sec": round(float(np.mean(ebm_train_times)), 3),
            "cb_inf_ms": round(cb_v2_lat, 4),
            "ebm_inf_ms": round(ebm_v2_lat, 4),
            "ens_inf_ms": round(cb_v2_lat + ebm_v2_lat, 4),
            "catboost_sha256": sha256_file(V2_MODEL_DIR / "catboost_unified_v2.cbm"),
            "ebm_sha256": sha256_file(V2_MODEL_DIR / "ebm_unified_v2.joblib"),
        },
        "ebm_top_terms_v1_vs_v2": {
            "v1": [(n, round(float(s), 4)) for n, s in ebm_v1_top],
            "v2": [(n, round(float(s), 4)) for n, s in ebm_v2_top],
        },
    }
    (OUT_DIR / "v2_optimization_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # STEP 6: Generate 300-DPI Before-and-After Figures
    # ------------------------------------------------------------------
    print("Step 6: Generating 300-DPI before-and-after figures...", flush=True)
    v1_ho_m = {
        "CatBoost": compute_metrics(ho_v1["y_true"].values, ho_v1["p_catboost"].values, 0.50),
        "EBM": compute_metrics(ho_v1["y_true"].values, ho_v1["p_ebm"].values, 0.50),
        "Ensemble": compute_metrics(ho_v1["y_true"].values, ho_v1["p_ensemble"].values, 0.50),
    }

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), dpi=300)
    models = ["CatBoost", "EBM", "Ensemble"]
    x = np.arange(len(models))
    for ax, mk, title in zip(
        axes,
        ["f1_score", "brier_score", "ece"],
        ["Held-Out F1-Score (thr=0.50)", "Held-Out Brier Score (Lower=Better)", "Held-Out ECE (Lower=Better)"],
    ):
        v1_vals = [v1_ho_m[m][mk] for m in models]
        v2_vals = [summary["v2_heldout_combined_cal_050"][m][mk] for m in models]
        ax.bar(x - 0.18, v1_vals, 0.35, label="Baseline (v1)", color="#7f7f7f", alpha=0.85)
        ax.bar(x + 0.18, v2_vals, 0.35, label="Optimized+Cal (v2)", color="#1f77b4", alpha=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(models)
        ax.set_title(title)
        ax.legend(fontsize=8)
    plt.suptitle("Before vs. After Controlled Regularization & Calibration (Held-Out Combined n=183)", fontsize=12)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig16_v1_vs_v2_overfitting_and_calibration.png", dpi=300)
    plt.close(fig)

    # Fig 17: EBM Feature Contribution Magnitude Before vs After
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), dpi=300)
    v1_names, v1_scores = zip(*ebm_v1_top[::-1])
    v2_names, v2_scores = zip(*ebm_v2_top[::-1])
    axes[0].barh(v1_names, v1_scores, color="#d62728", alpha=0.85)
    axes[0].set_title("EBM Baseline (v1) — Top 8 Term Magnitudes\n(Severe Logit Saturation)")
    axes[0].set_xlabel("Mean |Log-Odds Contribution|")
    axes[1].barh(v2_names, v2_scores, color="#2ca02c", alpha=0.88)
    axes[1].set_title("EBM Optimized (v2) — Top 8 Term Magnitudes\n(Regularized)")
    axes[1].set_xlabel("Mean |Log-Odds Contribution|")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig17_v1_vs_v2_ebm_feature_contributions.png", dpi=300)
    plt.close(fig)

    print("DONE! v2_optimization_results.json and before-and-after figures saved.", flush=True)


if __name__ == "__main__":
    main()
