"""
OFPHIL Pipeline 2 — Authoritative Chapter 4 Eligibility Classification Evaluation
Finalizes CatBoost, EBM, and 50/50 Soft-Voting Ensemble on the 916-record unified dataset
plus authentic-only (n=119) and sanitized narrative SBERT (n=110) supplementary ablations.
"""
import json
import os
import re
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import shap
from catboost import CatBoostClassifier, Pool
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

warnings.filterwarnings("ignore")

ROOT = Path(r"c:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2")
OUT_DIR = ROOT / "reports" / "pipeline_2" / "eligibility_classification"
FIG_DIR = OUT_DIR / "figures"
CH4_DIR = ROOT / "reports" / "chapter_4"
CH4_FIG_DIR = CH4_DIR / "figures"
MODEL_DIR = ROOT / "models" / "pipeline_2" / "eligibility_classification" / "unified"

for d in [OUT_DIR, FIG_DIR, CH4_DIR, CH4_FIG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

NUM_COLS = [
    "age",
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]
CAT_STRUCT_COLS = [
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
DOC_AVAIL_COLS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
CAT_COLS = CAT_STRUCT_COLS + DOC_AVAIL_COLS
FEATURE_COLS = NUM_COLS + CAT_COLS


class FoldSafePreprocessor:
    """Fold-safe preprocessor matching the active Pipeline 2 unified schema."""

    def __init__(self, num_cols=NUM_COLS, cat_cols=CAT_COLS):
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.medians_ = {}

    def fit(self, df: pd.DataFrame):
        for c in self.num_cols:
            vals = pd.to_numeric(df[c], errors="coerce")
            med = float(vals.median()) if not vals.dropna().empty else 0.0
            self.medians_[c] = med
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for c in self.num_cols:
            vals = pd.to_numeric(df[c], errors="coerce")
            out[c] = vals.fillna(self.medians_.get(c, 0.0)).astype(float)
        for c in self.cat_cols:
            s = df[c].fillna("MISSING").astype(str).str.strip()
            s = s.replace({"": "MISSING", "nan": "MISSING", "None": "MISSING", "NaN": "MISSING"})
            out[c] = s
        return out

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)


def compute_ece(y_true, y_prob, n_bins=10):
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bin_stats = []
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
            ece += (cnt / len(y_true)) * abs(acc - conf)
            bin_stats.append({"bin": i + 1, "lo": round(lo, 2), "hi": round(hi, 2), "count": cnt, "acc": round(acc, 4), "conf": round(conf, 4)})
        else:
            bin_stats.append({"bin": i + 1, "lo": round(lo, 2), "hi": round(hi, 2), "count": 0, "acc": None, "conf": None})
    return float(ece), bin_stats


def compute_all_metrics(y_true, y_prob, threshold=0.5):
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]
    sens = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    ece, bin_stats = compute_ece(y_true, y_prob, n_bins=10)
    try:
        roc = float(roc_auc_score(y_true, y_prob))
    except Exception:
        roc = float("nan")
    try:
        pr = float(average_precision_score(y_true, y_prob))
    except Exception:
        pr = float("nan")
    return {
        "n": int(len(y_true)),
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "fpr": round(float(fpr), 4),
        "fnr": round(float(fnr), 4),
        "roc_auc": round(roc, 4),
        "pr_auc": round(pr, 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(ece, 4),
        "confusion_matrix": {"TN": tn, "FP": fp, "FN": fn, "TP": tp},
        "calibration_bins": bin_stats,
    }


def bootstrap_ci(y_true, y_prob, threshold, metric_fn, n_boot=1000, seed=42):
    rng = np.random.RandomState(seed)
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    n = len(y_true)
    vals = []
    for _ in range(n_boot):
        idx = rng.randint(0, n, size=n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        vals.append(metric_fn(y_true[idx], y_prob[idx], threshold))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def make_catboost():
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


def make_ebm():
    return ExplainableBoostingClassifier(
        max_rounds=1500,
        learning_rate=0.05,
        max_bins=64,
        interactions=5,
        min_samples_leaf=4,
        early_stopping_rounds=100,
        outer_bags=14,
        random_state=42,
        n_jobs=-2,
    )


def main():
    print("=== OFPHIL Pipeline 2: Chapter 4 Finalization ===")
    df_uni = pd.read_csv(ROOT / "data" / "processed" / "tabular" / "ofphil_unified_cleaned.csv")
    df_auth = pd.read_csv(ROOT / "data" / "processed" / "tabular" / "ofphil_authentic_patients.csv")

    # Load authoritative patient-level dev/test split from existing oof_predictions.csv
    oof_ref = pd.read_csv(ROOT / "reports" / "pipeline_2" / "eligibility_unified" / "oof_predictions.csv")
    dev_groups = set(oof_ref["patient_group"].unique())
    test_groups = set(df_uni["patient_group"].unique()) - dev_groups
    assert len(dev_groups & test_groups) == 0, "Dev/Test patient group overlap detected!"

    df_dev = df_uni[df_uni["patient_group"].isin(dev_groups)].copy().reset_index(drop=True)
    df_test = df_uni[df_uni["patient_group"].isin(test_groups)].copy().reset_index(drop=True)
    df_test_auth = df_test[df_test["data_source_norm"] == "AUTHENTIC"].copy().reset_index(drop=True)

    print(f"Unified: n={len(df_uni)}, groups={df_uni['patient_group'].nunique()}")
    print(f"Dev: n={len(df_dev)}, groups={df_dev['patient_group'].nunique()} | Test: n={len(df_test)}, groups={df_test['patient_group'].nunique()} (Auth test: n={len(df_test_auth)})")

    # 1. Patient-Level Stratified 10-Fold CV on Development Cohort (n=733, 104 groups)
    sgkf = StratifiedGroupKFold(n_splits=10)
    y_dev = df_dev["target"].values
    groups_dev = df_dev["patient_group"].values

    oof_cb = np.zeros(len(df_dev))
    oof_ebm = np.zeros(len(df_dev))
    fold_ids = np.zeros(len(df_dev), dtype=int)

    fold_records = []
    fold_manifest_rows = []
    train_metrics_folds = {"CatBoost": [], "EBM": [], "Ensemble": []}
    val_metrics_folds = {"CatBoost": [], "EBM": [], "Ensemble": []}
    cb_train_times, ebm_train_times = [], []

    for fold_idx, (tr_idx, va_idx) in enumerate(sgkf.split(df_dev, y_dev, groups_dev), start=1):
        tr_groups = set(groups_dev[tr_idx])
        va_groups = set(groups_dev[va_idx])
        overlap = len(tr_groups & va_groups)
        assert overlap == 0, f"Fold {fold_idx} has patient group overlap!"

        prep = FoldSafePreprocessor()
        X_tr = prep.fit_transform(df_dev.iloc[tr_idx][FEATURE_COLS])
        X_va = prep.transform(df_dev.iloc[va_idx][FEATURE_COLS])
        y_tr, y_va = y_dev[tr_idx], y_dev[va_idx]

        # CatBoost
        t0 = time.perf_counter()
        cb = make_catboost()
        cb.fit(X_tr, y_tr, cat_features=CAT_COLS)
        cb_train_times.append(time.perf_counter() - t0)
        p_cb_tr = cb.predict_proba(X_tr)[:, 1]
        p_cb_va = cb.predict_proba(X_va)[:, 1]

        # EBM
        t0 = time.perf_counter()
        ebm = make_ebm()
        ebm.fit(X_tr, y_tr)
        ebm_train_times.append(time.perf_counter() - t0)
        p_ebm_tr = ebm.predict_proba(X_tr)[:, 1]
        p_ebm_va = ebm.predict_proba(X_va)[:, 1]

        # 50/50 Soft-Voting Ensemble
        p_ens_tr = 0.5 * p_cb_tr + 0.5 * p_ebm_tr
        p_ens_va = 0.5 * p_cb_va + 0.5 * p_ebm_va

        oof_cb[va_idx] = p_cb_va
        oof_ebm[va_idx] = p_ebm_va
        fold_ids[va_idx] = fold_idx

        m_cb_tr = compute_all_metrics(y_tr, p_cb_tr, 0.5)
        m_ebm_tr = compute_all_metrics(y_tr, p_ebm_tr, 0.5)
        m_ens_tr = compute_all_metrics(y_tr, p_ens_tr, 0.5)

        m_cb_va = compute_all_metrics(y_va, p_cb_va, 0.5)
        m_ebm_va = compute_all_metrics(y_va, p_ebm_va, 0.5)
        m_ens_va = compute_all_metrics(y_va, p_ens_va, 0.5)

        train_metrics_folds["CatBoost"].append(m_cb_tr)
        train_metrics_folds["EBM"].append(m_ebm_tr)
        train_metrics_folds["Ensemble"].append(m_ens_tr)
        val_metrics_folds["CatBoost"].append(m_cb_va)
        val_metrics_folds["EBM"].append(m_ebm_va)
        val_metrics_folds["Ensemble"].append(m_ens_va)

        fold_records.append({
            "fold": fold_idx,
            "train_n": int(len(tr_idx)),
            "val_n": int(len(va_idx)),
            "train_groups": int(len(tr_groups)),
            "val_groups": int(len(va_groups)),
            "group_overlap": overlap,
            "val_eligible": int(y_va.sum()),
            "val_ineligible": int((y_va == 0).sum()),
            "CatBoost": m_cb_va,
            "EBM": m_ebm_va,
            "Ensemble": m_ens_va,
        })
        for idx in va_idx:
            fold_manifest_rows.append({
                "row_idx": int(idx),
                "patient_group": str(groups_dev[idx]),
                "data_source": str(df_dev.iloc[idx]["data_source_norm"]),
                "target": int(y_dev[idx]),
                "fold": fold_idx,
            })

    oof_ens = 0.5 * oof_cb + 0.5 * oof_ebm

    # Development-only threshold selection (F1-maximizing on OOF)
    def select_dev_threshold(y_true, y_prob):
        best_t, best_f1 = 0.5, -1.0
        for t in np.linspace(0.20, 0.80, 61):
            f1 = f1_score(y_true, (y_prob >= t).astype(int), zero_division=0)
            if f1 > best_f1:
                best_f1 = f1
                best_t = float(t)
        return round(best_t, 2)

    dev_thresholds = {
        "CatBoost": select_dev_threshold(y_dev, oof_cb),
        "EBM": select_dev_threshold(y_dev, oof_ebm),
        "Ensemble": select_dev_threshold(y_dev, oof_ens),
    }
    print("Dev-selected thresholds:", dev_thresholds)

    # Aggregate 10-fold CV Mean +/- SD
    metric_keys = [
        "accuracy", "precision", "recall", "f1", "macro_precision", "macro_recall",
        "macro_f1", "weighted_f1", "balanced_accuracy", "sensitivity", "specificity",
        "fpr", "fnr", "roc_auc", "pr_auc", "brier_score", "ece",
    ]
    cv_mean_std = {}
    train_mean_std = {}
    gen_gap = {}
    for mname in ["CatBoost", "EBM", "Ensemble"]:
        cv_mean_std[mname] = {}
        train_mean_std[mname] = {}
        gen_gap[mname] = {}
        for k in metric_keys:
            v_vals = [f[k] for f in val_metrics_folds[mname]]
            t_vals = [f[k] for f in train_metrics_folds[mname]]
            cv_mean_std[mname][k] = {"mean": round(float(np.mean(v_vals)), 4), "std": round(float(np.std(v_vals)), 4)}
            train_mean_std[mname][k] = {"mean": round(float(np.mean(t_vals)), 4), "std": round(float(np.std(t_vals)), 4)}
            gen_gap[mname][k] = round(float(np.mean(t_vals) - np.mean(v_vals)), 4)

    # Pooled OOF metrics (at default 0.50 and dev-selected threshold)
    pooled_oof_050 = {
        "CatBoost": compute_all_metrics(y_dev, oof_cb, 0.50),
        "EBM": compute_all_metrics(y_dev, oof_ebm, 0.50),
        "Ensemble": compute_all_metrics(y_dev, oof_ens, 0.50),
    }
    pooled_oof_opt = {
        "CatBoost": compute_all_metrics(y_dev, oof_cb, dev_thresholds["CatBoost"]),
        "EBM": compute_all_metrics(y_dev, oof_ebm, dev_thresholds["EBM"]),
        "Ensemble": compute_all_metrics(y_dev, oof_ens, dev_thresholds["Ensemble"]),
    }

    # 95% Bootstrap CIs on Pooled OOF (at 0.50)
    ci_95_oof = {}
    for mname, probs in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]:
        ci_95_oof[mname] = {
            "accuracy": bootstrap_ci(y_dev, probs, 0.50, lambda yt, yp, t: accuracy_score(yt, (yp >= t).astype(int))),
            "f1": bootstrap_ci(y_dev, probs, 0.50, lambda yt, yp, t: f1_score(yt, (yp >= t).astype(int), zero_division=0)),
            "roc_auc": bootstrap_ci(y_dev, probs, 0.50, lambda yt, yp, t: roc_auc_score(yt, yp)),
        }

    # 2. Evaluate Active Checkpoints on Held-Out Test Set (n=183 combined, n=24 authentic-only)
    cb_active = CatBoostClassifier()
    cb_active.load_model(str(MODEL_DIR / "catboost_unified.cbm"))
    ebm_active = joblib.load(str(MODEL_DIR / "ebm_unified.joblib"))
    prep_dev = FoldSafePreprocessor().fit(df_dev[FEATURE_COLS])

    X_test_proc = prep_dev.transform(df_test[FEATURE_COLS])
    y_test = df_test["target"].values

    # Measure inference latency (ms/patient)
    t0 = time.perf_counter()
    for _ in range(10):
        p_cb_test = cb_active.predict_proba(X_test_proc)[:, 1]
    cb_lat_ms = (time.perf_counter() - t0) / (10 * len(X_test_proc)) * 1000.0

    t0 = time.perf_counter()
    for _ in range(10):
        p_ebm_test = ebm_active.predict_proba(X_test_proc)[:, 1]
    ebm_lat_ms = (time.perf_counter() - t0) / (10 * len(X_test_proc)) * 1000.0

    p_ens_test = 0.5 * p_cb_test + 0.5 * p_ebm_test

    # Use active ensemble_config thresholds (0.30, 0.55, 0.49) and 0.50
    with open(MODEL_DIR / "ensemble_config.json", "r") as f:
        ens_cfg = json.load(f)
    active_thr = ens_cfg["dev_selected_thresholds"]

    held_out_combined = {
        "CatBoost": compute_all_metrics(y_test, p_cb_test, active_thr["CatBoost"]),
        "EBM": compute_all_metrics(y_test, p_ebm_test, active_thr["EBM"]),
        "Ensemble": compute_all_metrics(y_test, p_ens_test, active_thr["Ensemble"]),
    }

    auth_mask = (df_test["data_source_norm"] == "AUTHENTIC").values
    y_test_auth = y_test[auth_mask]
    held_out_auth = {
        "CatBoost": compute_all_metrics(y_test_auth, p_cb_test[auth_mask], active_thr["CatBoost"]),
        "EBM": compute_all_metrics(y_test_auth, p_ebm_test[auth_mask], active_thr["EBM"]),
        "Ensemble": compute_all_metrics(y_test_auth, p_ens_test[auth_mask], active_thr["Ensemble"]),
    }

    # 3. Supplementary Authentic-Only 10-Fold CV (n=119) + Modality Ablation (n=110 with sanitized SBERT narratives)
    print("Running authentic-only 10-fold CV (n=119) and modality ablation...")
    y_auth = df_auth["target"].values
    skf_auth = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)

    def run_auth_cv(df_sub, num_c, cat_c, extra_X=None):
        y_s = df_sub["target"].values
        skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
        p_cb_oof = np.zeros(len(df_sub))
        p_ebm_oof = np.zeros(len(df_sub))
        for tr, va in skf.split(df_sub, y_s):
            pr = FoldSafePreprocessor(num_cols=num_c, cat_cols=cat_c)
            X_tr = pr.fit_transform(df_sub.iloc[tr][num_c + cat_c])
            X_va = pr.transform(df_sub.iloc[va][num_c + cat_c])
            if extra_X is not None:
                pca = PCA(n_components=min(8, extra_X.shape[1], len(tr) - 1), random_state=42)
                E_tr = pca.fit_transform(extra_X[tr])
                E_va = pca.transform(extra_X[va])
                for j in range(E_tr.shape[1]):
                    X_tr[f"sbert_pc{j+1}"] = E_tr[:, j]
                    X_va[f"sbert_pc{j+1}"] = E_va[:, j]
            cb_m = make_catboost()
            cb_m.fit(X_tr, y_s[tr], cat_features=cat_c)
            p_cb_oof[va] = cb_m.predict_proba(X_va)[:, 1]
            ebm_m = make_ebm()
            ebm_m.fit(X_tr, y_s[tr])
            p_ebm_oof[va] = ebm_m.predict_proba(X_va)[:, 1]
        p_ens_oof = 0.5 * p_cb_oof + 0.5 * p_ebm_oof
        return {
            "CatBoost": compute_all_metrics(y_s, p_cb_oof, 0.50),
            "EBM": compute_all_metrics(y_s, p_ebm_oof, 0.50),
            "Ensemble": compute_all_metrics(y_s, p_ens_oof, 0.50),
        }

    ablation_auth_119_struct20 = run_auth_cv(df_auth, NUM_COLS, CAT_STRUCT_COLS)
    ablation_auth_119_full27 = run_auth_cv(df_auth, NUM_COLS, CAT_COLS)

    # Sanitized SBERT narrative ablation on n=110 authentic patients
    LEAKAGE_PATTERNS = re.compile(
        r"\b(approv\w*|recommend\w*|eligib\w*|ineligib\w*|class\s*[a-d]\b|indigent|subsid\w*|grant\w*|charity\s*class|social\s*worker\s*rating|disapprov\w*|denied)\b",
        re.IGNORECASE,
    )

    def sanitize_narrative(text):
        if not isinstance(text, str) or not text.strip():
            return ""
        # Remove entire sentences containing decision-bearing statements
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        kept = [s for s in sentences if not LEAKAGE_PATTERNS.search(s)]
        return " ".join(kept).strip()

    df_narr = df_auth.copy()
    df_narr["clean_narrative"] = df_narr["case_study_narrative"].apply(sanitize_narrative)
    df_narr_110 = df_narr[df_narr["case_study_narrative"].fillna("").str.strip() != ""].copy().reset_index(drop=True)
    n_sanitized_nonempty = int((df_narr_110["clean_narrative"] != "").sum())
    print(f"Authentic narratives: {len(df_narr_110)}/119 non-empty; {n_sanitized_nonempty}/110 non-empty after sentence-level leakage removal")

    ablation_narr_110 = {}
    try:
        from sentence_transformers import SentenceTransformer
        # Check for local SBERT model first, else all-MiniLM-L6-v2
        sbert_local = ROOT / "models" / "pipeline_2" / "interview_analysis" / "sbert_v3"
        model_name = str(sbert_local) if sbert_local.exists() else "sentence-transformers/all-MiniLM-L6-v2"
        sbert = SentenceTransformer(model_name)
        embs = sbert.encode(df_narr_110["clean_narrative"].tolist(), show_progress_bar=False, normalize_embeddings=True)
        ablation_narr_110 = {
            "n_patients": int(len(df_narr_110)),
            "sbert_model": model_name,
            "structured_20_only": run_auth_cv(df_narr_110, NUM_COLS, CAT_STRUCT_COLS),
            "structured_20_plus_docs_27": run_auth_cv(df_narr_110, NUM_COLS, CAT_COLS),
            "structured_20_plus_sbert": run_auth_cv(df_narr_110, NUM_COLS, CAT_STRUCT_COLS, extra_X=embs),
            "structured_27_plus_sbert": run_auth_cv(df_narr_110, NUM_COLS, CAT_COLS, extra_X=embs),
        }
    except Exception as e:
        print("SBERT ablation skipped due to:", e)
        ablation_narr_110 = {"error": str(e)}

    # 4. Save CSV manifests and predictions
    pd.DataFrame(fold_manifest_rows).to_csv(OUT_DIR / "cv_10fold_manifest.csv", index=False)

    oof_df = pd.DataFrame({
        "patient_group": df_dev["patient_group"].values,
        "data_source": df_dev["data_source_norm"].values,
        "fold": fold_ids,
        "y_true": y_dev,
        "catboost_prob": np.round(oof_cb, 6),
        "ebm_prob": np.round(oof_ebm, 6),
        "ensemble_prob": np.round(oof_ens, 6),
        "catboost_pred_050": (oof_cb >= 0.50).astype(int),
        "ebm_pred_050": (oof_ebm >= 0.50).astype(int),
        "ensemble_pred_050": (oof_ens >= 0.50).astype(int),
    })
    oof_df.to_csv(OUT_DIR / "oof_predictions.csv", index=False)

    test_df = pd.DataFrame({
        "patient_group": df_test["patient_group"].values,
        "data_source": df_test["data_source_norm"].values,
        "y_true": y_test,
        "catboost_prob": np.round(p_cb_test, 6),
        "ebm_prob": np.round(p_ebm_test, 6),
        "ensemble_prob": np.round(p_ens_test, 6),
        "catboost_pred": (p_cb_test >= active_thr["CatBoost"]).astype(int),
        "ebm_pred": (p_ebm_test >= active_thr["EBM"]).astype(int),
        "ensemble_pred": (p_ens_test >= active_thr["Ensemble"]).astype(int),
    })
    test_df.to_csv(OUT_DIR / "held_out_predictions.csv", index=False)

    # 5. SHAP & EBM Global/Local Explanations
    print("Computing SHAP and EBM explanations...")
    X_dev_proc = prep_dev.transform(df_dev[FEATURE_COLS])
    explainer = shap.TreeExplainer(cb_active)
    shap_vals = explainer.shap_values(Pool(X_test_proc, cat_features=CAT_COLS))
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    shap_imp = pd.DataFrame({
        "feature": FEATURE_COLS,
        "mean_abs_shap": np.abs(shap_vals).mean(axis=0),
    }).sort_values("mean_abs_shap", ascending=False)
    shap_imp.to_csv(OUT_DIR / "shap_global_importance.csv", index=False)

    ebm_global = ebm_active.explain_global()
    ebm_data = ebm_global.data()
    ebm_imp = pd.DataFrame({
        "term": ebm_data["names"],
        "importance": ebm_data["scores"],
    }).sort_values("importance", ascending=False)
    ebm_imp.to_csv(OUT_DIR / "ebm_global_importance.csv", index=False)

    # 6. Model metadata & sizes
    cb_size_kb = round((MODEL_DIR / "catboost_unified.cbm").stat().st_size / 1024, 2)
    ebm_size_kb = round((MODEL_DIR / "ebm_unified.joblib").stat().st_size / 1024, 2)
    prep_size_kb = round((MODEL_DIR / "preprocessor_unified.joblib").stat().st_size / 1024, 2)

    final_results = {
        "dataset_summary": {
            "unified_total_records": int(len(df_uni)),
            "unified_authentic_encounters": int((df_uni["data_source_norm"] == "AUTHENTIC").sum()),
            "unified_synthetic_records": int((df_uni["data_source_norm"] == "SYNTHETIC").sum()),
            "unified_unique_patient_groups": int(df_uni["patient_group"].nunique()),
            "unified_eligible": int((df_uni["target"] == 1).sum()),
            "unified_ineligible": int((df_uni["target"] == 0).sum()),
            "authentic_dedup_unique_patients": int(len(df_auth)),
            "authentic_dedup_eligible": int((df_auth["target"] == 1).sum()),
            "authentic_dedup_ineligible": int((df_auth["target"] == 0).sum()),
            "dev_records": int(len(df_dev)),
            "dev_patient_groups": int(df_dev["patient_group"].nunique()),
            "held_out_combined_records": int(len(df_test)),
            "held_out_combined_groups": int(df_test["patient_group"].nunique()),
            "held_out_authentic_records": int(len(df_test_auth)),
            "positive_class": "ELIGIBLE (1)",
        },
        "model_efficiency": {
            "CatBoost": {
                "mean_fold_train_sec": round(float(np.mean(cb_train_times)), 3),
                "inference_ms_per_patient": round(cb_lat_ms, 4),
                "checkpoint_size_kb": cb_size_kb,
            },
            "EBM": {
                "mean_fold_train_sec": round(float(np.mean(ebm_train_times)), 3),
                "inference_ms_per_patient": round(ebm_lat_ms, 4),
                "checkpoint_size_kb": ebm_size_kb,
            },
            "Ensemble": {
                "mean_fold_train_sec": round(float(np.mean(cb_train_times) + np.mean(ebm_train_times)), 3),
                "inference_ms_per_patient": round(cb_lat_ms + ebm_lat_ms, 4),
                "checkpoint_size_kb": round(cb_size_kb + ebm_size_kb + prep_size_kb, 2),
            },
        },
        "dev_selected_thresholds_cv": dev_thresholds,
        "active_checkpoint_thresholds": active_thr,
        "cv_10fold_mean_std": cv_mean_std,
        "cv_10fold_train_mean_std": train_mean_std,
        "generalization_gap_train_minus_val": gen_gap,
        "pooled_oof_at_050": pooled_oof_050,
        "pooled_oof_at_dev_threshold": pooled_oof_opt,
        "pooled_oof_95ci": ci_95_oof,
        "cv_10fold_per_fold": fold_records,
        "held_out_combined_n183": held_out_combined,
        "held_out_authentic_n24": held_out_auth,
        "authentic_only_10fold_cv_n119": {
            "structured_20_only": ablation_auth_119_struct20,
            "structured_plus_docs_27": ablation_auth_119_full27,
        },
        "supplementary_narrative_ablation_n110": ablation_narr_110,
    }

    with open(OUT_DIR / "final_evaluation_metrics.json", "w") as f:
        json.dump(final_results, f, indent=2)
    with open(CH4_DIR / "final_eligibility_evaluation_metrics.json", "w") as f:
        json.dump(final_results, f, indent=2)

    # Flat CSV summary
    csv_rows = []
    for mname in ["CatBoost", "EBM", "Ensemble"]:
        row = {"Model": mname, "Cohort": "10-Fold CV Mean (n=733, 104 groups)"}
        for k in ["accuracy", "precision", "recall", "f1", "balanced_accuracy", "roc_auc", "pr_auc", "brier_score", "ece"]:
            row[k] = cv_mean_std[mname][k]["mean"]
            row[f"{k}_std"] = cv_mean_std[mname][k]["std"]
        csv_rows.append(row)
    pd.DataFrame(csv_rows).to_csv(OUT_DIR / "final_evaluation_metrics.csv", index=False)
    pd.DataFrame(csv_rows).to_csv(CH4_DIR / "final_eligibility_evaluation_metrics.csv", index=False)

    # Update ensemble_config.json with consolidated paths
    ens_cfg["checkpoints"] = {
        "catboost": "models/pipeline_2/eligibility_classification/unified/catboost_unified.cbm",
        "ebm": "models/pipeline_2/eligibility_classification/unified/ebm_unified.joblib",
        "preprocessor": "models/pipeline_2/eligibility_classification/unified/preprocessor_unified.joblib",
    }
    with open(MODEL_DIR / "ensemble_config.json", "w") as f:
        json.dump(ens_cfg, f, indent=2)

    # 7. Generate 300-DPI Publication Figures
    print("Generating 300-DPI publication-quality figures...")
    plt.rcParams.update({"figure.dpi": 300, "savefig.dpi": 300, "font.size": 10})
    colors = {"CatBoost": "#1f77b4", "EBM": "#2ca02c", "Ensemble": "#d62728"}

    # Fig 1: Model Performance Comparison (10-Fold CV Mean +/- SD)
    fig, ax = plt.subplots(figsize=(10, 5))
    plot_metrics = ["accuracy", "precision", "recall", "f1", "balanced_accuracy", "roc_auc", "pr_auc"]
    x = np.arange(len(plot_metrics))
    w = 0.25
    for i, mname in enumerate(["CatBoost", "EBM", "Ensemble"]):
        means = [cv_mean_std[mname][k]["mean"] for k in plot_metrics]
        stds = [cv_mean_std[mname][k]["std"] for k in plot_metrics]
        ax.bar(x + (i - 1) * w, means, w, yerr=stds, capsize=3, label=mname, color=colors[mname], alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(["Acc", "Prec", "Rec", "F1", "Bal Acc", "ROC-AUC", "PR-AUC"])
    ax.set_ylim(0.75, 1.05)
    ax.set_ylabel("Score (Mean ± SD)")
    ax.set_title("Pipeline 2 Eligibility Classification — 10-Fold Patient-Grouped CV (n=733, 104 Groups)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig01_model_performance_comparison.png")
    fig.savefig(CH4_FIG_DIR / "fig01_eligibility_model_performance_comparison.png")
    plt.close(fig)

    # Fig 2: Individual Confusion Matrices (Pooled OOF n=733)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, mname in zip(axes, ["CatBoost", "EBM", "Ensemble"]):
        cm_d = pooled_oof_050[mname]["confusion_matrix"]
        mat = np.array([[cm_d["TN"], cm_d["FP"]], [cm_d["FN"], cm_d["TP"]]])
        sns.heatmap(mat, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                    xticklabels=["Ineligible (0)", "Eligible (1)"],
                    yticklabels=["Ineligible (0)", "Eligible (1)"])
        ax.set_title(f"{mname} (OOF n=733)\nAcc={pooled_oof_050[mname]['accuracy']:.4f}, F1={pooled_oof_050[mname]['f1']:.4f}")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig02_confusion_matrices.png")
    fig.savefig(CH4_FIG_DIR / "fig02_eligibility_confusion_matrices.png")
    plt.close(fig)

    # Fig 3: Combined ROC & PR Curves (Pooled OOF n=733)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    for mname, probs in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]:
        fpr_c, tpr_c, _ = roc_curve(y_dev, probs)
        ax1.plot(fpr_c, tpr_c, label=f"{mname} (AUC={roc_auc_score(y_dev, probs):.4f})", color=colors[mname], lw=2)
        prec_c, rec_c, _ = precision_recall_curve(y_dev, probs)
        ax2.plot(rec_c, prec_c, label=f"{mname} (AP={average_precision_score(y_dev, probs):.4f})", color=colors[mname], lw=2)
    ax1.plot([0, 1], [0, 1], "k--", alpha=0.5)
    ax1.set_title("Combined ROC Curves (10-Fold OOF, n=733)")
    ax1.set_xlabel("False Positive Rate")
    ax1.set_ylabel("True Positive Rate")
    ax1.legend(loc="lower right")
    ax1.grid(alpha=0.3)
    ax2.set_title("Combined Precision-Recall Curves (10-Fold OOF, n=733)")
    ax2.set_xlabel("Recall")
    ax2.set_ylabel("Precision")
    ax2.legend(loc="lower left")
    ax2.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig03_combined_roc_pr_curves.png")
    fig.savefig(CH4_FIG_DIR / "fig03_eligibility_roc_pr_curves.png")
    plt.close(fig)

    # Fig 4: CV Fold Performance & Metric Distributions
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    folds = list(range(1, 11))
    for mname in ["CatBoost", "EBM", "Ensemble"]:
        f1s = [f[mname]["f1"] for f in fold_records]
        ax1.plot(folds, f1s, marker="o", label=mname, color=colors[mname], lw=2)
    ax1.set_xticks(folds)
    ax1.set_ylim(0.75, 1.03)
    ax1.set_xlabel("Fold")
    ax1.set_ylabel("F1-Score")
    ax1.set_title("Per-Fold F1-Score Stability (10-Fold CV)")
    ax1.legend()
    ax1.grid(alpha=0.3)

    box_data = [[f[mname]["f1"] for f in fold_records] for mname in ["CatBoost", "EBM", "Ensemble"]]
    ax2.boxplot(box_data, labels=["CatBoost", "EBM", "Ensemble"])
    ax2.set_ylabel("F1-Score Distribution")
    ax2.set_title("10-Fold F1-Score Distribution Across Models")
    ax2.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig04_cv_fold_performance_and_distributions.png")
    plt.close(fig)

    # Fig 5: Train vs Validation & Generalization Gap
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    models_l = ["CatBoost", "EBM", "Ensemble"]
    tr_f1 = [train_mean_std[m]["f1"]["mean"] for m in models_l]
    va_f1 = [cv_mean_std[m]["f1"]["mean"] for m in models_l]
    gaps = [gen_gap[m]["f1"] for m in models_l]
    x3 = np.arange(3)
    ax1.bar(x3 - 0.18, tr_f1, 0.35, label="Train F1", color="#4c72b0")
    ax1.bar(x3 + 0.18, va_f1, 0.35, label="Validation F1", color="#dd8452")
    ax1.set_xticks(x3)
    ax1.set_xticklabels(models_l)
    ax1.set_ylim(0.85, 1.03)
    ax1.set_title("Training vs. 10-Fold Validation F1-Score")
    ax1.legend()
    ax1.grid(axis="y", alpha=0.3)

    ax2.bar(models_l, gaps, color=[colors[m] for m in models_l], alpha=0.85)
    ax2.set_ylabel("Generalization Gap (Train F1 − Val F1)")
    ax2.set_title("Generalization Gap Comparison")
    ax2.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig05_train_val_generalization_gap.png")
    plt.close(fig)

    # Fig 6: Calibration Reliability Diagrams & Probability Distributions
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    ax1.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")
    for mname, probs in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]:
        ece_v, bstats = compute_ece(y_dev, probs, 10)
        xs = [b["conf"] for b in bstats if b["count"] > 0]
        ys = [b["acc"] for b in bstats if b["count"] > 0]
        ax1.plot(xs, ys, marker="o", label=f"{mname} (ECE={ece_v:.4f}, Brier={brier_score_loss(y_dev, probs):.4f})", color=colors[mname])
    ax1.set_title("Calibration Reliability Diagram (10-Fold OOF, n=733)")
    ax1.set_xlabel("Mean Predicted Probability")
    ax1.set_ylabel("Fraction of Positives")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.grid(alpha=0.3)

    ax2.hist(oof_ens[y_dev == 0], bins=20, alpha=0.6, label="Ineligible (0)", color="#e74c3c")
    ax2.hist(oof_ens[y_dev == 1], bins=20, alpha=0.6, label="Eligible (1)", color="#2ecc71")
    ax2.set_title("50/50 Ensemble Predicted Probability Distribution (OOF)")
    ax2.set_xlabel("P(Eligible)")
    ax2.set_ylabel("Count")
    ax2.legend()
    ax2.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig06_calibration_reliability_and_probabilities.png")
    fig.savefig(CH4_FIG_DIR / "fig04_eligibility_calibration_and_probabilities.png")
    plt.close(fig)

    # Fig 7: SHAP Global & Local (CatBoost)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    top15_shap = shap_imp.head(15).iloc[::-1]
    ax1.barh(top15_shap["feature"], top15_shap["mean_abs_shap"], color="#1f77b4")
    ax1.set_title("CatBoost Global SHAP Importance (Top 15, Held-Out n=183)")
    ax1.set_xlabel("Mean |SHAP Value|")

    # Local SHAP for first positive held-out patient
    local_idx = int(np.where(y_test == 1)[0][0])
    local_s = pd.Series(shap_vals[local_idx], index=FEATURE_COLS)
    top10_loc = local_s.reindex(local_s.abs().sort_values(ascending=False).head(10).index).iloc[::-1]
    ax2.barh(top10_loc.index, top10_loc.values, color=["#2ecc71" if v > 0 else "#e74c3c" for v in top10_loc.values])
    ax2.set_title(f"CatBoost Local SHAP (Patient #{local_idx}, P={p_cb_test[local_idx]:.3f})")
    ax2.set_xlabel("SHAP Contribution (log-odds)")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig07_shap_global_and_local_catboost.png")
    fig.savefig(CH4_FIG_DIR / "fig05_catboost_shap_explanations.png")
    plt.close(fig)

    # Fig 8: EBM Global & Local Contributions
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    top15_ebm = ebm_imp.head(15).iloc[::-1]
    ax1.barh(top15_ebm["term"], top15_ebm["importance"], color="#2ca02c")
    ax1.set_title("EBM Global Feature & Interaction Importance (Top 15)")
    ax1.set_xlabel("Mean Absolute Score")

    ebm_local = ebm_active.explain_local(X_test_proc.iloc[[local_idx]], y_test[[local_idx]])
    ld = ebm_local.data(0)
    loc_ebm_s = pd.Series(ld["scores"], index=ld["names"])
    top10_ebm_loc = loc_ebm_s.reindex(loc_ebm_s.abs().sort_values(ascending=False).head(10).index).iloc[::-1]
    ax2.barh(top10_ebm_loc.index, top10_ebm_loc.values, color=["#2ecc71" if v > 0 else "#e74c3c" for v in top10_ebm_loc.values])
    ax2.set_title(f"EBM Local Feature Contributions (Patient #{local_idx}, P={p_ebm_test[local_idx]:.3f})")
    ax2.set_xlabel("Log-Odds Contribution")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig08_ebm_global_and_local_contributions.png")
    fig.savefig(CH4_FIG_DIR / "fig06_ebm_explanations.png")
    plt.close(fig)

    # Fig 9: Modality Ablation Comparison (Authentic n=110 with narratives)
    if "structured_20_only" in ablation_narr_110:
        fig, ax = plt.subplots(figsize=(10, 5))
        configs = [
            ("Struct Only (20)", "structured_20_only"),
            ("Struct + Docs (27)", "structured_20_plus_docs_27"),
            ("Struct + SBERT", "structured_20_plus_sbert"),
            ("Struct + Docs + SBERT", "structured_27_plus_sbert"),
        ]
        x4 = np.arange(len(configs))
        for i, mname in enumerate(["CatBoost", "EBM", "Ensemble"]):
            vals = [ablation_narr_110[key][mname]["roc_auc"] for _, key in configs]
            ax.bar(x4 + (i - 1) * 0.25, vals, 0.25, label=mname, color=colors[mname], alpha=0.88)
        ax.set_xticks(x4)
        ax.set_xticklabels([c[0] for c in configs])
        ax.set_ylim(0.80, 1.02)
        ax.set_ylabel("ROC-AUC (10-Fold CV)")
        ax.set_title("Supplementary Modality Ablation (Authentic Patients with Sanitized Narratives, n=110)")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        fig.savefig(FIG_DIR / "fig09_modality_ablation_comparison.png")
        plt.close(fig)

    print("ALL EVALUATIONS AND 300-DPI FIGURES COMPLETE!")
    print("10-Fold CV Mean F1:", {m: cv_mean_std[m]["f1"] for m in ["CatBoost", "EBM", "Ensemble"]})
    print("10-Fold CV Mean ROC-AUC:", {m: cv_mean_std[m]["roc_auc"] for m in ["CatBoost", "EBM", "Ensemble"]})
    print("Held-Out Combined (n=183) ROC-AUC:", {m: held_out_combined[m]["roc_auc"] for m in ["CatBoost", "EBM", "Ensemble"]})
    print("Held-Out Authentic (n=24) ROC-AUC:", {m: held_out_auth[m]["roc_auc"] for m in ["CatBoost", "EBM", "Ensemble"]})


if __name__ == "__main__":
    main()
