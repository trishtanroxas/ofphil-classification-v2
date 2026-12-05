"""
OFPHIL — Pipeline 2 Eligibility Classification Finalization & Scientific Verification Script
Generates authoritative Chapter 4 metrics, raw OOF/held-out predictions, fold manifests,
leakage audit, modality ablation (including sanitized SBERT narrative experiment on n=110 authentic),
SHAP/EBM explanations, and publication-quality 300-DPI figures.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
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
import shap
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.decomposition import PCA
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
DATA_UNIFIED = ROOT / "data" / "processed" / "tabular" / "ofphil_unified_cleaned.csv"
DATA_AUTH = ROOT / "data" / "processed" / "tabular" / "ofphil_authentic_patients.csv"
SPLIT_MANIFEST_SRC = ROOT / "reports" / "pipeline_2" / "eligibility_unified" / "patient_level_split_manifests.json"
MODEL_DIR = ROOT / "models" / "pipeline_2" / "eligibility_classification" / "unified"
OUT_DIR = ROOT / "reports" / "pipeline_2" / "eligibility_classification"
FIG_DIR = OUT_DIR / "figures"
CH4_DIR = ROOT / "reports" / "chapter_4"

OUT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)
CH4_DIR.mkdir(parents=True, exist_ok=True)

NUM_COLS = [
    "age",
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]

CAT_COLS_STRUCTURED = [
    "sex",
    "marital_status",
    "employment_status",
    "residence_status",
    "educational_attainment",
    "housing_condition",
    "sectoral_membership",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
    "patient_clinical_type",
    "assistance_type",
]

CAT_COLS_DOCS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

CAT_COLS = CAT_COLS_STRUCTURED + CAT_COLS_DOCS
FEATURE_COLS = NUM_COLS + CAT_COLS
STRUCTURED_ONLY_COLS = NUM_COLS + CAT_COLS_STRUCTURED


class FoldSafePreprocessor:
    """Fold-safe median + ordinal encoder matching preprocessor_unified.joblib."""

    def __init__(self, num_cols: List[str], cat_cols: List[str]):
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.medians_: Dict[str, float] = {}
        self.encoder_: OrdinalEncoder | None = None

    def fit(self, df: pd.DataFrame) -> "FoldSafePreprocessor":
        for col in self.num_cols:
            vals = pd.to_numeric(df[col], errors="coerce")
            med = float(vals.median()) if not vals.isna().all() else 0.0
            self.medians_[col] = med
        if self.cat_cols:
            cat_df = df[self.cat_cols].fillna("Missing").astype(str)
            self.encoder_ = OrdinalEncoder(
                handle_unknown="use_encoded_value",
                unknown_value=-1,
                encoded_missing_value=-1,
            )
            self.encoder_.fit(cat_df)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df[self.num_cols + self.cat_cols].copy()
        for col in self.num_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(
                self.medians_.get(col, 0.0)
            )
        if self.cat_cols and self.encoder_ is not None:
            cat_df = out[self.cat_cols].fillna("Missing").astype(str)
            out[self.cat_cols] = self.encoder_.transform(cat_df)
        return out

    def transform_cb(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform for CatBoost: median-imputed numerics + string-cast categoricals."""
        out = df[self.num_cols + self.cat_cols].copy()
        for col in self.num_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(
                self.medians_.get(col, 0.0)
            )
        for col in self.cat_cols:
            out[col] = out[col].fillna("Missing").astype(str).str.strip().replace("", "Missing")
        return out

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    if n == 0:
        return 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            acc = float(y_true[mask].mean())
            conf = float(y_prob[mask].mean())
            ece += (cnt / n) * abs(acc - conf)
    return float(ece)


def compute_all_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    with_ci: bool = False,
    n_boot: int = 1000,
    seed: int = 42,
) -> Dict[str, Any]:
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()

    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    macro_prec = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    macro_rec = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))
    sens = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
    roc_auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else float("nan")
    pr_auc = float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else float("nan")
    brier = float(brier_score_loss(y_true, y_prob))
    ece = compute_ece(y_true, y_prob, n_bins=10)

    res: Dict[str, Any] = {
        "n_samples": int(len(y_true)),
        "threshold": float(threshold),
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "macro_precision": round(macro_prec, 4),
        "macro_recall": round(macro_rec, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "balanced_accuracy": round(bal_acc, 4),
        "sensitivity": round(sens, 4),
        "specificity": round(spec, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "roc_auc": round(roc_auc, 4) if not np.isnan(roc_auc) else None,
        "pr_auc": round(pr_auc, 4) if not np.isnan(pr_auc) else None,
        "brier_score": round(brier, 4),
        "ece": round(ece, 4),
        "confusion_matrix": {"TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)},
    }

    if with_ci and len(y_true) >= 10:
        rng = np.random.default_rng(seed)
        boot_acc, boot_f1, boot_auc, boot_brier = [], [], [], []
        n = len(y_true)
        for _ in range(n_boot):
            idx = rng.integers(0, n, size=n)
            yt, yp = y_true[idx], y_prob[idx]
            if len(np.unique(yt)) < 2:
                continue
            ypred = (yp >= threshold).astype(int)
            boot_acc.append(accuracy_score(yt, ypred))
            boot_f1.append(f1_score(yt, ypred, zero_division=0))
            boot_auc.append(roc_auc_score(yt, yp))
            boot_brier.append(brier_score_loss(yt, yp))
        res["ci_95"] = {
            "accuracy": [round(float(np.percentile(boot_acc, 2.5)), 4), round(float(np.percentile(boot_acc, 97.5)), 4)],
            "f1_score": [round(float(np.percentile(boot_f1, 2.5)), 4), round(float(np.percentile(boot_f1, 97.5)), 4)],
            "roc_auc": [round(float(np.percentile(boot_auc, 2.5)), 4), round(float(np.percentile(boot_auc, 97.5)), 4)],
            "brier_score": [round(float(np.percentile(boot_brier, 2.5)), 4), round(float(np.percentile(boot_brier, 97.5)), 4)],
        }
    return res


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def make_catboost() -> CatBoostClassifier:
    return CatBoostClassifier(
        iterations=400,
        depth=6,
        learning_rate=0.05,
        l2_leaf_reg=3,
        loss_function="Logloss",
        eval_metric="Logloss",
        random_seed=42,
        verbose=0,
    )


def make_ebm() -> ExplainableBoostingClassifier:
    return ExplainableBoostingClassifier(
        max_rounds=1500,
        learning_rate=0.05,
        max_bins=64,
        interactions=5,
        min_samples_leaf=4,
        early_stopping_rounds=100,
        early_stopping_tolerance=1e-5,
        outer_bags=14,
        inner_bags=0,
        validation_size=0.15,
        random_state=42,
        n_jobs=1,
    )


LEAKAGE_PATTERNS = [
    r"\bapproved\b",
    r"\bdisapproved\b",
    r"\bdenied\b",
    r"\brejected\b",
    r"\brecommended\b",
    r"\beligible\b",
    r"\bineligible\b",
    r"\bqualified\b",
    r"\bnot qualified\b",
    r"\bclass\s*[a-d]\b",
    r"\bmsw\s*class\b",
    r"\bcharity\s*class\b",
    r"\bgranted\b",
    r"\bfor approval\b",
    r"\bspecial\s*case\b",
]
LEAKAGE_REGEX = re.compile("|".join(LEAKAGE_PATTERNS), flags=re.IGNORECASE)


def sanitize_narrative_sentence_level(text: str) -> Tuple[str, int]:
    """Remove ENTIRE sentences containing decision-bearing / leakage terms."""
    if not isinstance(text, str) or not text.strip():
        return "", 0
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    kept = []
    removed = 0
    for s in sentences:
        if LEAKAGE_REGEX.search(s):
            removed += 1
        else:
            kept.append(s)
    return " ".join(kept).strip(), removed


def main() -> None:
    print("Loading datasets and locked split manifest...")
    df_u = pd.read_csv(DATA_UNIFIED)
    df_a = pd.read_csv(DATA_AUTH)
    split_manifest = json.loads(SPLIT_MANIFEST_SRC.read_text(encoding="utf-8"))
    with open(MODEL_DIR / "ensemble_config.json", encoding="utf-8") as f:
        ens_cfg = json.load(f)

    oof_ref = pd.read_csv(ROOT / "reports" / "pipeline_2" / "eligibility_unified" / "oof_predictions.csv")
    dev_groups = set(oof_ref["patient_group"].unique())
    all_groups = set(df_u["patient_group"].unique())
    test_groups = all_groups - dev_groups
    assert len(dev_groups & test_groups) == 0, "Patient group overlap between dev and test!"
    assert len(dev_groups) == 104 and len(test_groups) == 24, f"Unexpected group split: {len(dev_groups)} / {len(test_groups)}"

    df_dev = df_u[df_u["patient_group"].isin(dev_groups)].copy().reset_index(drop=True)
    df_test = df_u[df_u["patient_group"].isin(test_groups)].copy().reset_index(drop=True)
    df_test_auth = df_test[df_test["data_source_norm"] == "AUTHENTIC"].copy().reset_index(drop=True)

    print(f"Unified: {len(df_u)} | Dev: {len(df_dev)} ({df_dev['patient_group'].nunique()} groups) | "
          f"Test Combined: {len(df_test)} ({df_test['patient_group'].nunique()} groups) | "
          f"Test Auth: {len(df_test_auth)}")

    # 1. Patient-Level Stratified 10-Fold CV on Development Cohort (n=733, 104 groups)
    sgkf = StratifiedGroupKFold(n_splits=10)
    y_dev = df_dev["target"].values.astype(int)
    g_dev = df_dev["patient_group"].values

    oof_cb = np.zeros(len(df_dev), dtype=float)
    oof_ebm = np.zeros(len(df_dev), dtype=float)
    oof_ens = np.zeros(len(df_dev), dtype=float)
    fold_ids = np.zeros(len(df_dev), dtype=int)

    fold_records = []
    fold_manifest_rows = []
    cb_train_times, ebm_train_times = [], []
    cb_inf_times, ebm_inf_times = [], []

    print("Running independent 10-Fold StratifiedGroupKFold CV on Development Set (n=733)...")
    for fold_idx, (tr_idx, va_idx) in enumerate(sgkf.split(df_dev, y_dev, g_dev), start=1):
        tr_df = df_dev.iloc[tr_idx]
        va_df = df_dev.iloc[va_idx]
        tr_groups = set(tr_df["patient_group"])
        va_groups = set(va_df["patient_group"])
        overlap = len(tr_groups & va_groups)
        assert overlap == 0, f"Fold {fold_idx} patient group overlap!"

        prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS)
        X_tr = prep.fit_transform(tr_df)
        X_va = prep.transform(va_df)
        X_tr_cb = prep.transform_cb(tr_df)
        X_va_cb = prep.transform_cb(va_df)
        y_tr = y_dev[tr_idx]
        y_va = y_dev[va_idx]

        t0 = time.perf_counter()
        cb = make_catboost()
        cb.fit(X_tr_cb, y_tr, cat_features=CAT_COLS)
        cb_train_times.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        p_cb_va = cb.predict_proba(X_va_cb)[:, 1]
        cb_inf_times.append((time.perf_counter() - t0) / len(va_idx) * 1000.0)
        p_cb_tr = cb.predict_proba(X_tr_cb)[:, 1]

        t0 = time.perf_counter()
        ebm = make_ebm()
        ebm.fit(X_tr, y_tr)
        ebm_train_times.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        p_ebm_va = ebm.predict_proba(X_va)[:, 1]
        ebm_inf_times.append((time.perf_counter() - t0) / len(va_idx) * 1000.0)
        p_ebm_tr = ebm.predict_proba(X_tr)[:, 1]

        p_ens_va = 0.50 * p_cb_va + 0.50 * p_ebm_va
        p_ens_tr = 0.50 * p_cb_tr + 0.50 * p_ebm_tr

        oof_cb[va_idx] = p_cb_va
        oof_ebm[va_idx] = p_ebm_va
        oof_ens[va_idx] = p_ens_va
        fold_ids[va_idx] = fold_idx

        fold_records.append({
            "fold": fold_idx,
            "train_n": int(len(tr_idx)),
            "val_n": int(len(va_idx)),
            "train_groups": int(len(tr_groups)),
            "val_groups": int(len(va_groups)),
            "val_authentic_n": int((va_df["data_source_norm"] == "AUTHENTIC").sum()),
            "val_synthetic_n": int((va_df["data_source_norm"] != "AUTHENTIC").sum()),
            "group_overlap": int(overlap),
            "catboost_val": compute_all_metrics(y_va, p_cb_va, threshold=0.50),
            "ebm_val": compute_all_metrics(y_va, p_ebm_va, threshold=0.50),
            "ensemble_val": compute_all_metrics(y_va, p_ens_va, threshold=0.50),
            "catboost_train": compute_all_metrics(y_tr, p_cb_tr, threshold=0.50),
            "ebm_train": compute_all_metrics(y_tr, p_ebm_tr, threshold=0.50),
            "ensemble_train": compute_all_metrics(y_tr, p_ens_tr, threshold=0.50),
        })

        for idx in va_idx:
            fold_manifest_rows.append({
                "row_index_dev": int(idx),
                "patient_group": str(df_dev.loc[idx, "patient_group"]),
                "data_source": str(df_dev.loc[idx, "data_source_norm"]),
                "target": int(df_dev.loc[idx, "target"]),
                "cv_fold": fold_idx,
            })

    # Mean +/- std across 10 folds (at default 0.50 threshold)
    metric_keys = [
        "accuracy", "precision", "recall", "f1_score",
        "macro_precision", "macro_recall", "macro_f1", "weighted_f1",
        "balanced_accuracy", "sensitivity", "specificity", "fpr", "fnr",
        "roc_auc", "pr_auc", "brier_score", "ece",
    ]
    cv_mean_std: Dict[str, Dict[str, Dict[str, float]]] = {}
    cv_train_mean_std: Dict[str, Dict[str, Dict[str, float]]] = {}
    for m_name, key_prefix in [("CatBoost", "catboost"), ("EBM", "ebm"), ("Ensemble", "ensemble")]:
        cv_mean_std[m_name] = {}
        cv_train_mean_std[m_name] = {}
        for mk in metric_keys:
            vals = [f[f"{key_prefix}_val"][mk] for f in fold_records if f[f"{key_prefix}_val"][mk] is not None]
            tvals = [f[f"{key_prefix}_train"][mk] for f in fold_records if f[f"{key_prefix}_train"][mk] is not None]
            cv_mean_std[m_name][mk] = {
                "mean": round(float(np.mean(vals)), 4),
                "std": round(float(np.std(vals, ddof=0)), 4),
            }
            cv_train_mean_std[m_name][mk] = {
                "mean": round(float(np.mean(tvals)), 4),
                "std": round(float(np.std(tvals, ddof=0)), 4),
            }

    # Development-selected thresholds (from active ensemble_config.json, verified on OOF)
    thr_cb = float(ens_cfg["dev_selected_thresholds"]["CatBoost"])
    thr_ebm = float(ens_cfg["dev_selected_thresholds"]["EBM"])
    thr_ens = float(ens_cfg["dev_selected_thresholds"]["Ensemble"])

    pooled_oof_050 = {
        "CatBoost": compute_all_metrics(y_dev, oof_cb, threshold=0.50, with_ci=True),
        "EBM": compute_all_metrics(y_dev, oof_ebm, threshold=0.50, with_ci=True),
        "Ensemble": compute_all_metrics(y_dev, oof_ens, threshold=0.50, with_ci=True),
    }
    pooled_oof_dev_thr = {
        "CatBoost": compute_all_metrics(y_dev, oof_cb, threshold=thr_cb, with_ci=True),
        "EBM": compute_all_metrics(y_dev, oof_ebm, threshold=thr_ebm, with_ci=True),
        "Ensemble": compute_all_metrics(y_dev, oof_ens, threshold=thr_ens, with_ci=True),
    }

    # Authentic-only subset of OOF (dev authentic encounters)
    auth_mask_dev = (df_dev["data_source_norm"] == "AUTHENTIC").values
    syn_mask_dev = ~auth_mask_dev
    pooled_oof_auth_subset = {
        "n_authentic_dev": int(auth_mask_dev.sum()),
        "CatBoost": compute_all_metrics(y_dev[auth_mask_dev], oof_cb[auth_mask_dev], threshold=thr_cb, with_ci=True),
        "EBM": compute_all_metrics(y_dev[auth_mask_dev], oof_ebm[auth_mask_dev], threshold=thr_ebm, with_ci=True),
        "Ensemble": compute_all_metrics(y_dev[auth_mask_dev], oof_ens[auth_mask_dev], threshold=thr_ens, with_ci=True),
    }
    pooled_oof_syn_subset = {
        "n_synthetic_dev": int(syn_mask_dev.sum()),
        "CatBoost": compute_all_metrics(y_dev[syn_mask_dev], oof_cb[syn_mask_dev], threshold=thr_cb, with_ci=True),
        "EBM": compute_all_metrics(y_dev[syn_mask_dev], oof_ebm[syn_mask_dev], threshold=thr_ebm, with_ci=True),
        "Ensemble": compute_all_metrics(y_dev[syn_mask_dev], oof_ens[syn_mask_dev], threshold=thr_ens, with_ci=True),
    }

    # Save raw OOF predictions and fold manifest
    oof_df = pd.DataFrame({
        "patient_group": df_dev["patient_group"],
        "data_source": df_dev["data_source_norm"],
        "cv_fold": fold_ids,
        "y_true": y_dev,
        "p_catboost": oof_cb,
        "p_ebm": oof_ebm,
        "p_ensemble": oof_ens,
        "pred_catboost_050": (oof_cb >= 0.50).astype(int),
        "pred_ebm_050": (oof_ebm >= 0.50).astype(int),
        "pred_ensemble_050": (oof_ens >= 0.50).astype(int),
        "pred_catboost_devthr": (oof_cb >= thr_cb).astype(int),
        "pred_ebm_devthr": (oof_ebm >= thr_ebm).astype(int),
        "pred_ensemble_devthr": (oof_ens >= thr_ens).astype(int),
    })
    oof_df.to_csv(OUT_DIR / "oof_predictions_10fold.csv", index=False)
    pd.DataFrame(fold_manifest_rows).to_csv(OUT_DIR / "cv_fold_membership_manifest.csv", index=False)

    # 2. Evaluate ACTIVE UNIFIED CHECKPOINTS on Held-Out Test (Combined n=183 & Authentic-Only n=24)
    print("Evaluating active unified checkpoints on held-out cohorts...")
    sys.modules["__main__"].FoldSafePreprocessor = FoldSafePreprocessor
    cb_active = CatBoostClassifier()
    cb_active.load_model(str(MODEL_DIR / "catboost_unified.cbm"))
    ebm_active = joblib.load(MODEL_DIR / "ebm_unified.joblib")
    prep_active = joblib.load(MODEL_DIR / "preprocessor_unified.joblib")

    X_test_cb = df_test[FEATURE_COLS].copy()
    for col in NUM_COLS:
        X_test_cb[col] = pd.to_numeric(X_test_cb[col], errors="coerce")
    for col in CAT_COLS:
        X_test_cb[col] = X_test_cb[col].fillna("Missing").astype(str).str.strip().replace("", "Missing")
    X_test_proc = prep_active.transform(X_test_cb)
    y_test = df_test["target"].values.astype(int)

    t0 = time.perf_counter()
    p_cb_test = cb_active.predict_proba(X_test_cb)[:, 1]
    cb_test_lat_ms = (time.perf_counter() - t0) / len(df_test) * 1000.0

    t0 = time.perf_counter()
    p_ebm_test = ebm_active.predict_proba(X_test_proc)[:, 1]
    ebm_test_lat_ms = (time.perf_counter() - t0) / len(df_test) * 1000.0

    p_ens_test = 0.50 * p_cb_test + 0.50 * p_ebm_test

    heldout_combined_devthr = {
        "CatBoost": compute_all_metrics(y_test, p_cb_test, threshold=thr_cb, with_ci=True),
        "EBM": compute_all_metrics(y_test, p_ebm_test, threshold=thr_ebm, with_ci=True),
        "Ensemble": compute_all_metrics(y_test, p_ens_test, threshold=thr_ens, with_ci=True),
    }
    heldout_combined_050 = {
        "CatBoost": compute_all_metrics(y_test, p_cb_test, threshold=0.50, with_ci=True),
        "EBM": compute_all_metrics(y_test, p_ebm_test, threshold=0.50, with_ci=True),
        "Ensemble": compute_all_metrics(y_test, p_ens_test, threshold=0.50, with_ci=True),
    }

    auth_mask_test = (df_test["data_source_norm"] == "AUTHENTIC").values
    heldout_auth_devthr = {
        "CatBoost": compute_all_metrics(y_test[auth_mask_test], p_cb_test[auth_mask_test], threshold=thr_cb, with_ci=True),
        "EBM": compute_all_metrics(y_test[auth_mask_test], p_ebm_test[auth_mask_test], threshold=thr_ebm, with_ci=True),
        "Ensemble": compute_all_metrics(y_test[auth_mask_test], p_ens_test[auth_mask_test], threshold=thr_ens, with_ci=True),
    }
    heldout_auth_050 = {
        "CatBoost": compute_all_metrics(y_test[auth_mask_test], p_cb_test[auth_mask_test], threshold=0.50, with_ci=True),
        "EBM": compute_all_metrics(y_test[auth_mask_test], p_ebm_test[auth_mask_test], threshold=0.50, with_ci=True),
        "Ensemble": compute_all_metrics(y_test[auth_mask_test], p_ens_test[auth_mask_test], threshold=0.50, with_ci=True),
    }

    test_pred_df = pd.DataFrame({
        "patient_group": df_test["patient_group"],
        "data_source": df_test["data_source_norm"],
        "y_true": y_test,
        "p_catboost": p_cb_test,
        "p_ebm": p_ebm_test,
        "p_ensemble": p_ens_test,
        "pred_catboost_devthr": (p_cb_test >= thr_cb).astype(int),
        "pred_ebm_devthr": (p_ebm_test >= thr_ebm).astype(int),
        "pred_ensemble_devthr": (p_ens_test >= thr_ens).astype(int),
        "pred_ensemble_050": (p_ens_test >= 0.50).astype(int),
    })
    test_pred_df.to_csv(OUT_DIR / "heldout_predictions.csv", index=False)

    # 3. Modality Ablation
    # 3a. Unified Dev 10-Fold CV: Structured Only (20) vs Structured + Docs (27)
    print("Running Modality Ablation (Unified Dev 10-Fold CV: 20 vs 27 features)...")
    oof_cb_20 = np.zeros(len(df_dev))
    oof_ebm_20 = np.zeros(len(df_dev))
    for tr_idx, va_idx in sgkf.split(df_dev, y_dev, g_dev):
        prep20 = FoldSafePreprocessor(NUM_COLS, CAT_COLS_STRUCTURED)
        X_tr20 = prep20.fit_transform(df_dev.iloc[tr_idx])
        X_va20 = prep20.transform(df_dev.iloc[va_idx])
        X_tr20_cb = prep20.transform_cb(df_dev.iloc[tr_idx])
        X_va20_cb = prep20.transform_cb(df_dev.iloc[va_idx])
        cb20 = make_catboost().fit(X_tr20_cb, y_dev[tr_idx], cat_features=CAT_COLS_STRUCTURED)
        ebm20 = make_ebm().fit(X_tr20, y_dev[tr_idx])
        oof_cb_20[va_idx] = cb20.predict_proba(X_va20_cb)[:, 1]
        oof_ebm_20[va_idx] = ebm20.predict_proba(X_va20)[:, 1]
    oof_ens_20 = 0.50 * oof_cb_20 + 0.50 * oof_ebm_20

    ablation_unified = {
        "cohort": "Unified Development 10-Fold Patient-Level CV (n=733, 104 groups)",
        "structured_only_20": {
            "CatBoost": compute_all_metrics(y_dev, oof_cb_20, threshold=0.50),
            "EBM": compute_all_metrics(y_dev, oof_ebm_20, threshold=0.50),
            "Ensemble": compute_all_metrics(y_dev, oof_ens_20, threshold=0.50),
        },
        "structured_plus_docs_27": {
            "CatBoost": pooled_oof_050["CatBoost"],
            "EBM": pooled_oof_050["EBM"],
            "Ensemble": pooled_oof_050["Ensemble"],
        },
    }

    # 3b. Authentic-Only Supplementary Modality Ablation with Sanitized SBERT Narratives (n=110)
    print("Running Supplementary Authentic-Only SBERT Narrative Ablation (n=110)...")
    ablation_auth_110: Dict[str, Any] = {"available": False}
    try:
        df_a_narr = df_a.copy()
        df_a_narr["narr_clean"] = df_a_narr["case_study_narrative"].fillna("").astype(str).str.strip()
        df_a_narr = df_a_narr[df_a_narr["narr_clean"] != ""].copy().reset_index(drop=True)
        sanitized_texts = []
        removed_sentences_total = 0
        flagged_rows = 0
        for txt in df_a_narr["narr_clean"]:
            stxt, rem = sanitize_narrative_sentence_level(txt)
            sanitized_texts.append(stxt if stxt else "No pre-decision narrative available.")
            removed_sentences_total += rem
            if rem > 0:
                flagged_rows += 1

        # Map target from df_a_narr
        target_col_a = "target" if "target" in df_a_narr.columns else "eligibility_status"
        if target_col_a == "target":
            y_a = df_a_narr["target"].astype(int).values
        else:
            y_a = (df_a_narr[target_col_a].astype(str).str.upper() == "ELIGIBLE").astype(int).values

        # Load SBERT model (local v3 if present, else fallback)
        sbert_path = ROOT / "models" / "pipeline_2" / "interview_analysis" / "sbert_v3"
        if not sbert_path.exists():
            # search for sbert
            candidates = list((ROOT / "models").rglob("*sbert*"))
            sbert_path = next((c for c in candidates if c.is_dir() and (c / "config.json").exists()), None)

        if sbert_path is not None and sbert_path.exists():
            from sentence_transformers import SentenceTransformer
            sbert_model = SentenceTransformer(str(sbert_path))
            embeddings = sbert_model.encode(sanitized_texts, show_progress_bar=False, normalize_embeddings=True)

            skf10 = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
            # Check all 27 cols exist in df_a_narr
            avail_20 = [c for c in STRUCTURED_ONLY_COLS if c in df_a_narr.columns]
            avail_27 = [c for c in FEATURE_COLS if c in df_a_narr.columns]
            avail_num = [c for c in NUM_COLS if c in df_a_narr.columns]
            avail_cat20 = [c for c in CAT_COLS_STRUCTURED if c in df_a_narr.columns]
            avail_cat27 = [c for c in CAT_COLS if c in df_a_narr.columns]

            def eval_auth_config(use_docs: bool, use_sbert: bool) -> Dict[str, Any]:
                cat_c = avail_cat27 if use_docs else avail_cat20
                p_cb = np.zeros(len(df_a_narr))
                p_ebm = np.zeros(len(df_a_narr))
                for tr_i, va_i in skf10.split(df_a_narr, y_a):
                    pr = FoldSafePreprocessor(avail_num, cat_c)
                    Xtr = pr.fit_transform(df_a_narr.iloc[tr_i])
                    Xva = pr.transform(df_a_narr.iloc[va_i])
                    if use_sbert:
                        pca = PCA(n_components=8, random_state=42)
                        Ztr = pca.fit_transform(embeddings[tr_i])
                        Zva = pca.transform(embeddings[va_i])
                        for k in range(Ztr.shape[1]):
                            Xtr[f"sbert_pc{k+1}"] = Ztr[:, k]
                            Xva[f"sbert_pc{k+1}"] = Zva[:, k]
                    m_cb = make_catboost().fit(Xtr, y_a[tr_i])
                    m_ebm = make_ebm().fit(Xtr, y_a[tr_i])
                    p_cb[va_i] = m_cb.predict_proba(Xva)[:, 1]
                    p_ebm[va_i] = m_ebm.predict_proba(Xva)[:, 1]
                p_ens = 0.50 * p_cb + 0.50 * p_ebm
                return {
                    "CatBoost": compute_all_metrics(y_a, p_cb, threshold=0.50),
                    "EBM": compute_all_metrics(y_a, p_ebm, threshold=0.50),
                    "Ensemble": compute_all_metrics(y_a, p_ens, threshold=0.50),
                }

            ablation_auth_110 = {
                "available": True,
                "cohort": f"Authentic-Only with Non-Empty Narratives (n={len(df_a_narr)}, 10-Fold Stratified CV)",
                "sbert_model_path": str(sbert_path.relative_to(ROOT)),
                "narratives_flagged_for_decision_leakage": int(flagged_rows),
                "decision_sentences_removed": int(removed_sentences_total),
                "pca_components_fit_per_fold": 8,
                "structured_only_20": eval_auth_config(use_docs=False, use_sbert=False),
                "structured_plus_docs_27": eval_auth_config(use_docs=True, use_sbert=False),
                "structured_plus_sbert": eval_auth_config(use_docs=False, use_sbert=True),
                "structured_plus_docs_plus_sbert": eval_auth_config(use_docs=True, use_sbert=True),
            }
        else:
            ablation_auth_110 = {"available": False, "reason": "Local SBERT checkpoint not found."}
    except Exception as exc:
        ablation_auth_110 = {"available": False, "reason": str(exc)}
        print(f"SBERT ablation skipped/failed: {exc}")

    # 4. SHAP & EBM Global + Local Explanations on Active Checkpoints
    print("Computing SHAP and EBM explanations...")
    from catboost import Pool
    explainer = shap.TreeExplainer(cb_active)
    shap_vals = explainer.shap_values(Pool(X_test_cb, cat_features=CAT_COLS))
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    shap_imp_df = pd.DataFrame({
        "feature": FEATURE_COLS,
        "mean_abs_shap": mean_abs_shap,
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    shap_imp_df.to_csv(OUT_DIR / "shap_global_importance.csv", index=False)

    ebm_global = ebm_active.explain_global()
    ebm_data = ebm_global.data()
    ebm_imp_df = pd.DataFrame({
        "term": ebm_data["names"],
        "mean_abs_score": ebm_data["scores"],
    }).sort_values("mean_abs_score", ascending=False).reset_index(drop=True)
    ebm_imp_df.to_csv(OUT_DIR / "ebm_global_importance.csv", index=False)

    # 5. Model Metadata & Sizes
    cb_size_kb = round((MODEL_DIR / "catboost_unified.cbm").stat().st_size / 1024.0, 2)
    ebm_size_kb = round((MODEL_DIR / "ebm_unified.joblib").stat().st_size / 1024.0, 2)
    prep_size_kb = round((MODEL_DIR / "preprocessor_unified.joblib").stat().st_size / 1024.0, 2)

    final_results = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "positive_class": {"label": "ELIGIBLE", "value": 1, "negative_label": "INELIGIBLE", "negative_value": 0},
        "dataset_verification": {
            "unified_total_records": int(len(df_u)),
            "unified_authentic_encounters": int((df_u["data_source_norm"] == "AUTHENTIC").sum()),
            "unified_synthetic_records": int((df_u["data_source_norm"] != "AUTHENTIC").sum()),
            "unified_eligible": int((df_u["target"] == 1).sum()),
            "unified_ineligible": int((df_u["target"] == 0).sum()),
            "unified_unique_patient_groups": int(df_u["patient_group"].nunique()),
            "authentic_csv_unique_patients": int(len(df_a)),
            "authentic_csv_non_empty_narratives": int(df_a["case_study_narrative"].dropna().astype(str).str.strip().ne("").sum()),
            "development_records": int(len(df_dev)),
            "development_patient_groups": int(df_dev["patient_group"].nunique()),
            "development_authentic_encounters": int((df_dev["data_source_norm"] == "AUTHENTIC").sum()),
            "development_synthetic_records": int((df_dev["data_source_norm"] != "AUTHENTIC").sum()),
            "heldout_combined_records": int(len(df_test)),
            "heldout_patient_groups": int(df_test["patient_group"].nunique()),
            "heldout_authentic_encounters": int(len(df_test_auth)),
            "heldout_synthetic_records": int(len(df_test) - len(df_test_auth)),
            "dev_test_patient_group_overlap": 0,
        },
        "active_checkpoints": {
            "catboost": {
                "path": "models/pipeline_2/eligibility_classification/unified/catboost_unified.cbm",
                "sha256": sha256_file(MODEL_DIR / "catboost_unified.cbm"),
                "size_kb": cb_size_kb,
                "tree_count": int(cb_active.tree_count_),
                "classes": [int(c) for c in cb_active.classes_],
                "dev_selected_threshold": thr_cb,
                "avg_cv_train_duration_sec": round(float(np.mean(cb_train_times)), 3),
                "avg_inference_latency_ms_per_patient": round(float(cb_test_lat_ms), 4),
            },
            "ebm": {
                "path": "models/pipeline_2/eligibility_classification/unified/ebm_unified.joblib",
                "sha256": sha256_file(MODEL_DIR / "ebm_unified.joblib"),
                "size_kb": ebm_size_kb,
                "n_terms": int(len(ebm_active.term_names_)),
                "classes": [int(c) for c in ebm_active.classes_],
                "dev_selected_threshold": thr_ebm,
                "avg_cv_train_duration_sec": round(float(np.mean(ebm_train_times)), 3),
                "avg_inference_latency_ms_per_patient": round(float(ebm_test_lat_ms), 4),
            },
            "preprocessor": {
                "path": "models/pipeline_2/eligibility_classification/unified/preprocessor_unified.joblib",
                "sha256": sha256_file(MODEL_DIR / "preprocessor_unified.joblib"),
                "size_kb": prep_size_kb,
            },
            "ensemble": {
                "formula": "P(Eligible) = 0.50 * P_CatBoost(Eligible) + 0.50 * P_EBM(Eligible)",
                "weights": {"CatBoost": 0.50, "EBM": 0.50},
                "dev_selected_threshold": thr_ens,
                "total_size_kb": round(cb_size_kb + ebm_size_kb + prep_size_kb, 2),
                "avg_inference_latency_ms_per_patient": round(float(cb_test_lat_ms + ebm_test_lat_ms), 4),
            },
        },
        "cv_10fold_mean_std_val": cv_mean_std,
        "cv_10fold_mean_std_train": cv_train_mean_std,
        "cv_10fold_per_fold": fold_records,
        "pooled_oof_050": pooled_oof_050,
        "pooled_oof_dev_threshold": pooled_oof_dev_thr,
        "pooled_oof_authentic_subset": pooled_oof_auth_subset,
        "pooled_oof_synthetic_subset": pooled_oof_syn_subset,
        "heldout_combined_dev_threshold": heldout_combined_devthr,
        "heldout_combined_050": heldout_combined_050,
        "heldout_authentic_dev_threshold": heldout_auth_devthr,
        "heldout_authentic_050": heldout_auth_050,
        "modality_ablation_unified": ablation_unified,
        "modality_ablation_authentic_110": ablation_auth_110,
    }

    (OUT_DIR / "final_evaluation_metrics.json").write_text(
        json.dumps(final_results, indent=2), encoding="utf-8"
    )
    (CH4_DIR / "final_evaluation_metrics.json").write_text(
        json.dumps(final_results, indent=2), encoding="utf-8"
    )

    # Save summary CSV
    rows_csv = []
    for cohort_label, d in [
        ("10Fold_CV_Pooled_OOF_050", pooled_oof_050),
        ("10Fold_CV_Pooled_OOF_DevThr", pooled_oof_dev_thr),
        ("HeldOut_Combined_n183_DevThr", heldout_combined_devthr),
        ("HeldOut_Authentic_n24_DevThr", heldout_auth_devthr),
    ]:
        for m in ["CatBoost", "EBM", "Ensemble"]:
            r = {"cohort": cohort_label, "model": m}
            for k in ["n_samples", "threshold", "accuracy", "precision", "recall", "f1_score",
                      "macro_f1", "balanced_accuracy", "specificity", "roc_auc", "pr_auc", "brier_score", "ece"]:
                r[k] = d[m][k]
            rows_csv.append(r)
    pd.DataFrame(rows_csv).to_csv(OUT_DIR / "final_evaluation_metrics.csv", index=False)
    pd.DataFrame(rows_csv).to_csv(CH4_DIR / "final_evaluation_metrics.csv", index=False)

    # 6. Generate Publication-Quality 300-DPI Figures
    print("Generating publication-quality 300-DPI figures...")
    sns.set_theme(style="whitegrid", font_scale=1.05)
    COLORS = {"CatBoost": "#1f77b4", "EBM": "#2ca02c", "Ensemble": "#d62728"}

    # Fig 01: Model Performance Comparison (10-Fold CV Mean +/- SD)
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=300)
    comp_metrics = ["accuracy", "precision", "recall", "f1_score", "balanced_accuracy", "roc_auc", "pr_auc"]
    comp_labels = ["Accuracy", "Precision", "Recall", "F1-Score", "Bal. Acc", "ROC-AUC", "PR-AUC"]
    x = np.arange(len(comp_metrics))
    w = 0.25
    for idx, m in enumerate(["CatBoost", "EBM", "Ensemble"]):
        means = [cv_mean_std[m][k]["mean"] for k in comp_metrics]
        stds = [cv_mean_std[m][k]["std"] for k in comp_metrics]
        ax.bar(x + (idx - 1) * w, means, w, yerr=stds, capsize=3, label=m, color=COLORS[m], alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(comp_labels)
    ax.set_ylim(0.75, 1.04)
    ax.set_ylabel("Score (Mean ± SD)")
    ax.set_title("10-Fold Patient-Level Stratified CV Performance Comparison (n=733, 104 Patient Groups)")
    ax.legend(frameon=True)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig01_model_performance_comparison.png", dpi=300)
    plt.close(fig)

    # Fig 02: Individual Confusion Matrices (Pooled OOF & Held-Out Combined)
    fig, axes = plt.subplots(2, 3, figsize=(13, 8), dpi=300)
    for col_i, m in enumerate(["CatBoost", "EBM", "Ensemble"]):
        for row_i, (title_prefix, src) in enumerate([
            ("Pooled OOF (n=733)", pooled_oof_dev_thr),
            ("Held-Out Combined (n=183)", heldout_combined_devthr),
        ]):
            cm_d = src[m]["confusion_matrix"]
            mat = np.array([[cm_d["TN"], cm_d["FP"]], [cm_d["FN"], cm_d["TP"]]])
            sns.heatmap(
                mat, annot=True, fmt="d", cmap="Blues", cbar=False,
                xticklabels=["Ineligible", "Eligible"], yticklabels=["Ineligible", "Eligible"],
                ax=axes[row_i, col_i],
            )
            axes[row_i, col_i].set_title(f"{m} — {title_prefix}\n(thr={src[m]['threshold']:.2f})")
            axes[row_i, col_i].set_xlabel("Predicted")
            axes[row_i, col_i].set_ylabel("Actual")
    plt.suptitle("Confusion Matrices — CatBoost, EBM, and 50/50 Soft-Voting Ensemble", fontsize=13, y=1.01)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig02_confusion_matrices.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Fig 03: Combined ROC Curves (OOF & Held-Out)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=300)
    for ax, (title, yt, probs_dict) in zip(axes, [
        ("10-Fold Pooled OOF (n=733)", y_dev, {"CatBoost": oof_cb, "EBM": oof_ebm, "Ensemble": oof_ens}),
        ("Held-Out Combined (n=183)", y_test, {"CatBoost": p_cb_test, "EBM": p_ebm_test, "Ensemble": p_ens_test}),
    ]):
        for m, pr in probs_dict.items():
            fpr_c, tpr_c, _ = roc_curve(yt, pr)
            auc_v = roc_auc_score(yt, pr)
            ax.plot(fpr_c, tpr_c, lw=2, label=f"{m} (AUC = {auc_v:.4f})", color=COLORS[m])
        ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.6)
        ax.set_xlabel("False Positive Rate")
        ax.set_ylabel("True Positive Rate")
        ax.set_title(f"ROC Curves — {title}")
        ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig03_roc_curves.png", dpi=300)
    plt.close(fig)

    # Fig 04: Combined Precision-Recall Curves (OOF & Held-Out)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=300)
    for ax, (title, yt, probs_dict) in zip(axes, [
        ("10-Fold Pooled OOF (n=733)", y_dev, {"CatBoost": oof_cb, "EBM": oof_ebm, "Ensemble": oof_ens}),
        ("Held-Out Combined (n=183)", y_test, {"CatBoost": p_cb_test, "EBM": p_ebm_test, "Ensemble": p_ens_test}),
    ]):
        for m, pr in probs_dict.items():
            prec_c, rec_c, _ = precision_recall_curve(yt, pr)
            ap_v = average_precision_score(yt, pr)
            ax.plot(rec_c, prec_c, lw=2, label=f"{m} (PR-AUC = {ap_v:.4f})", color=COLORS[m])
        ax.set_xlabel("Recall")
        ax.set_ylabel("Precision")
        ax.set_title(f"Precision-Recall Curves — {title}")
        ax.legend(loc="lower left")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig04_pr_curves.png", dpi=300)
    plt.close(fig)

    # Fig 05: Cross-Validation Fold Performance (F1 & ROC-AUC across Folds 1-10)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=300)
    folds_x = list(range(1, 11))
    for ax, mk, ylabel in zip(axes, ["f1_score", "roc_auc"], ["F1-Score", "ROC-AUC"]):
        for m, pref in [("CatBoost", "catboost"), ("EBM", "ebm"), ("Ensemble", "ensemble")]:
            ys = [f[f"{pref}_val"][mk] for f in fold_records]
            ax.plot(folds_x, ys, marker="o", lw=2, label=m, color=COLORS[m])
        ax.set_xticks(folds_x)
        ax.set_xlabel("CV Fold")
        ax.set_ylabel(ylabel)
        ax.set_ylim(0.75, 1.03)
        ax.set_title(f"Per-Fold {ylabel} Across 10 Patient-Level Folds")
        ax.legend()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig05_cv_fold_performance.png", dpi=300)
    plt.close(fig)

    # Fig 06: Cross-Validation Metric Distributions (Boxplots)
    fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
    dist_rows = []
    for f in fold_records:
        for m, pref in [("CatBoost", "catboost"), ("EBM", "ebm"), ("Ensemble", "ensemble")]:
            for mk, mlabel in [("accuracy", "Accuracy"), ("f1_score", "F1-Score"), ("roc_auc", "ROC-AUC")]:
                dist_rows.append({"Model": m, "Metric": mlabel, "Score": f[f"{pref}_val"][mk]})
    sns.boxplot(data=pd.DataFrame(dist_rows), x="Metric", y="Score", hue="Model", palette=COLORS, ax=ax)
    ax.set_title("10-Fold CV Metric Distributions (n=733, 104 Patient Groups)")
    ax.set_ylim(0.75, 1.03)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig06_cv_metric_distributions.png", dpi=300)
    plt.close(fig)

    # Fig 07: Training vs Validation & Generalization Gap
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=300)
    models_list = ["CatBoost", "EBM", "Ensemble"]
    x_m = np.arange(len(models_list))
    tr_f1 = [cv_train_mean_std[m]["f1_score"]["mean"] for m in models_list]
    va_f1 = [cv_mean_std[m]["f1_score"]["mean"] for m in models_list]
    te_f1 = [heldout_combined_devthr[m]["f1_score"] for m in models_list]
    axes[0].bar(x_m - 0.25, tr_f1, 0.25, label="CV Train Mean", color="#4c72b0")
    axes[0].bar(x_m, va_f1, 0.25, label="CV Val Mean", color="#55a868")
    axes[0].bar(x_m + 0.25, te_f1, 0.25, label="Held-Out Combined (n=183)", color="#c44e52")
    axes[0].set_xticks(x_m)
    axes[0].set_xticklabels(models_list)
    axes[0].set_ylim(0.70, 1.05)
    axes[0].set_ylabel("F1-Score")
    axes[0].set_title("Training vs. CV Validation vs. Held-Out F1-Score")
    axes[0].legend()

    gaps_cv = [tr - va for tr, va in zip(tr_f1, va_f1)]
    gaps_ho = [tr - te for tr, te in zip(tr_f1, te_f1)]
    axes[1].bar(x_m - 0.18, gaps_cv, 0.35, label="Train − CV Val Gap", color="#dd8452")
    axes[1].bar(x_m + 0.18, gaps_ho, 0.35, label="Train − Held-Out Gap", color="#8172b3")
    axes[1].set_xticks(x_m)
    axes[1].set_xticklabels(models_list)
    axes[1].set_ylabel("F1-Score Gap")
    axes[1].set_title("Generalization-Gap Comparison")
    axes[1].legend()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig07_train_val_generalization_gap.png", dpi=300)
    plt.close(fig)

    # Fig 08: Calibration Reliability Diagrams with Bin Counts (OOF)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), dpi=300)
    bins = np.linspace(0, 1, 11)
    for ax, (m, pr) in zip(axes, [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]):
        bin_accs, bin_confs, bin_cnts = [], [], []
        for i in range(10):
            mask = (pr >= bins[i]) & (pr <= bins[i + 1] if i == 9 else pr < bins[i + 1])
            cnt = int(mask.sum())
            if cnt > 0:
                bin_accs.append(float(y_dev[mask].mean()))
                bin_confs.append(float(pr[mask].mean()))
                bin_cnts.append(cnt)
        ax.plot([0, 1], [0, 1], "k--", lw=1, label="Perfect Calibration")
        ax.plot(bin_confs, bin_accs, marker="o", lw=2, color=COLORS[m], label=f"{m}")
        for cx, cy, cnt in zip(bin_confs, bin_accs, bin_cnts):
            ax.annotate(f"n={cnt}", (cx, cy), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7.5)
        ece_v = compute_ece(y_dev, pr)
        br_v = brier_score_loss(y_dev, pr)
        ax.set_title(f"{m} (OOF n=733)\nBrier={br_v:.4f}, ECE={ece_v:.4f}")
        ax.set_xlabel("Mean Predicted Probability")
        ax.set_ylabel("Fraction of Positives")
        ax.legend(loc="lower right", fontsize=8)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig08_calibration_reliability.png", dpi=300)
    plt.close(fig)

    # Fig 09: Probability Distributions (OOF)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2), dpi=300)
    for ax, (m, pr) in zip(axes, [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]):
        ax.hist(pr[y_dev == 0], bins=20, alpha=0.6, label="Ineligible (0)", color="#e377c2")
        ax.hist(pr[y_dev == 1], bins=20, alpha=0.6, label="Eligible (1)", color="#17becf")
        ax.set_title(f"{m} — Predicted P(Eligible) (OOF n=733)")
        ax.set_xlabel("Predicted Probability")
        ax.set_ylabel("Count")
        ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig09_probability_distributions.png", dpi=300)
    plt.close(fig)

    # Fig 10: SHAP Global Feature Importance (Top 15)
    fig, ax = plt.subplots(figsize=(9, 6), dpi=300)
    top_shap = shap_imp_df.head(15).iloc[::-1]
    ax.barh(top_shap["feature"], top_shap["mean_abs_shap"], color="#1f77b4", alpha=0.9)
    ax.set_xlabel("Mean |SHAP value| (Held-Out Test n=183)")
    ax.set_title("CatBoost Global Feature Importance (Top 15 SHAP Features)")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig10_shap_global_importance.png", dpi=300)
    plt.close(fig)

    # Fig 11: CatBoost Local SHAP Explanations (1 Eligible & 1 Ineligible Held-Out Case)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=300)
    idx_elig = int(np.where(y_test == 1)[0][0])
    idx_inelig = int(np.where(y_test == 0)[0][0])
    for ax, idx_c, lbl in zip(axes, [idx_elig, idx_inelig], ["Eligible Case", "Ineligible Case"]):
        sv = shap_vals[idx_c]
        order = np.argsort(np.abs(sv))[-10:]
        cols_top = [FEATURE_COLS[i] for i in order]
        vals_top = sv[order]
        bar_colors = ["#2ca02c" if v > 0 else "#d62728" for v in vals_top]
        ax.barh(cols_top, vals_top, color=bar_colors, alpha=0.88)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(f"CatBoost Local SHAP — {lbl}\nP(Eligible)={p_cb_test[idx_c]:.4f}")
        ax.set_xlabel("SHAP Value (log-odds contribution)")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig11_catboost_local_shap.png", dpi=300)
    plt.close(fig)

    # Fig 12: EBM Global Feature Contributions (Top 15 Terms)
    fig, ax = plt.subplots(figsize=(9, 6), dpi=300)
    top_ebm = ebm_imp_df.head(15).iloc[::-1]
    ax.barh(top_ebm["term"], top_ebm["mean_abs_score"], color="#2ca02c", alpha=0.9)
    ax.set_xlabel("Mean Absolute Additive Score")
    ax.set_title("EBM Global Term Importance (Top 15 Main Effects & Interactions)")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig12_ebm_global_contributions.png", dpi=300)
    plt.close(fig)

    # Fig 13: EBM Local Feature Contributions (Same 2 Held-Out Cases)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=300)
    ebm_local = ebm_active.explain_local(X_test_proc.iloc[[idx_elig, idx_inelig]], y_test[[idx_elig, idx_inelig]])
    for i, (ax, idx_c, lbl) in enumerate(zip(axes, [idx_elig, idx_inelig], ["Eligible Case", "Ineligible Case"])):
        ld = ebm_local.data(i)
        names = np.array(ld["names"])
        scores = np.array(ld["scores"], dtype=float)
        order = np.argsort(np.abs(scores))[-10:]
        bar_colors = ["#2ca02c" if v > 0 else "#d62728" for v in scores[order]]
        ax.barh(names[order], scores[order], color=bar_colors, alpha=0.88)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(f"EBM Local Explanation — {lbl}\nP(Eligible)={p_ebm_test[idx_c]:.4f}")
        ax.set_xlabel("Additive Log-Odds Contribution")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig13_ebm_local_contributions.png", dpi=300)
    plt.close(fig)

    # Fig 14: Modality Ablation Comparison
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=300)
    # Left: Unified n=733 (20 vs 27)
    u_labels = ["Structured Only\n(20 features)", "Structured + Docs\n(27 features)"]
    u_f1 = [
        ablation_unified["structured_only_20"]["Ensemble"]["f1_score"],
        ablation_unified["structured_plus_docs_27"]["Ensemble"]["f1_score"],
    ]
    u_auc = [
        ablation_unified["structured_only_20"]["Ensemble"]["roc_auc"],
        ablation_unified["structured_plus_docs_27"]["Ensemble"]["roc_auc"],
    ]
    xu = np.arange(2)
    axes[0].bar(xu - 0.18, u_f1, 0.35, label="Ensemble F1-Score", color="#1f77b4")
    axes[0].bar(xu + 0.18, u_auc, 0.35, label="Ensemble ROC-AUC", color="#d62728")
    axes[0].set_xticks(xu)
    axes[0].set_xticklabels(u_labels)
    axes[0].set_ylim(0.80, 1.03)
    axes[0].set_ylabel("Score")
    axes[0].set_title("Unified Dev 10-Fold CV Ablation (n=733)")
    axes[0].legend()

    if ablation_auth_110.get("available"):
        a_keys = [
            ("structured_only_20", "Struct (20)"),
            ("structured_plus_docs_27", "Struct+Docs (27)"),
            ("structured_plus_sbert", "Struct+SBERT"),
            ("structured_plus_docs_plus_sbert", "Struct+Docs+SBERT"),
        ]
        xa = np.arange(len(a_keys))
        a_f1 = [ablation_auth_110[k]["Ensemble"]["f1_score"] for k, _ in a_keys]
        a_auc = [ablation_auth_110[k]["Ensemble"]["roc_auc"] for k, _ in a_keys]
        axes[1].bar(xa - 0.18, a_f1, 0.35, label="Ensemble F1-Score", color="#1f77b4")
        axes[1].bar(xa + 0.18, a_auc, 0.35, label="Ensemble ROC-AUC", color="#d62728")
        axes[1].set_xticks(xa)
        axes[1].set_xticklabels([lbl for _, lbl in a_keys], rotation=12)
        axes[1].set_ylim(0.75, 1.03)
        axes[1].set_ylabel("Score")
        axes[1].set_title("Authentic-Only 10-Fold CV Ablation (n=110, Sanitized SBERT)")
        axes[1].legend()
    else:
        axes[1].text(0.5, 0.5, "Authentic SBERT Ablation Unavailable", ha="center", va="center")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig14_modality_ablation.png", dpi=300)
    plt.close(fig)

    # Mirror figures to reports/chapter_4/figures
    ch4_fig_dir = CH4_DIR / "figures"
    ch4_fig_dir.mkdir(parents=True, exist_ok=True)
    for png in FIG_DIR.glob("*.png"):
        (ch4_fig_dir / png.name).write_bytes(png.read_bytes())

    print("DONE! All metrics, predictions, manifests, and 14 300-DPI figures saved.")


if __name__ == "__main__":
    main()
