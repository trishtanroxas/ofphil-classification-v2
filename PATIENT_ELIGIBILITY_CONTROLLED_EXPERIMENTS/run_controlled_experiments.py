"""
Phase 2-5: Controlled Model Training Experiments on dev_195 (Patient-Level StratifiedGroupKFold 10-Fold CV)
- Strictly NEVER accesses or evaluates held_out_49.
- Fits preprocessing, SMOTENC, V2.1 synthetic augmentation, and weighting exclusively inside each training fold.
- Evaluates ONLY on actual patient records in each validation fold.
- Preserves all original datasets and production models.
"""

import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTENC
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

WORKSPACE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE / "PATIENT_ELIGIBILITY_SYNTHETIC_V2_1"))
from run_v2_1_generation import (
    ALL_16_COLS,
    CAT_COLS,
    FIN_ORDER,
    NUM_COLS,
    REDUCED_12_COLS,
    classify_financial,
    generate_v21_cohort,
    load_verified_actual_and_dev,
)

OUT_DIR = Path(__file__).resolve().parent
FIG_DIR = OUT_DIR / "figures"
CKPT_DIR = OUT_DIR / "checkpoints"
FIG_DIR.mkdir(parents=True, exist_ok=True)
CKPT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(y_true[mask].mean() - y_prob[mask].mean())
    return float(ece)


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    y_pred = (y_prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    roc = roc_auc_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else np.nan
    pr = average_precision_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else np.nan
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "specificity": float(spec),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "roc_auc": float(roc),
        "pr_auc": float(pr),
        "brier": float(brier_score_loss(y_true, y_prob)),
        "ece": expected_calibration_error(y_true, y_prob),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def preprocess_fold(tr_df: pd.DataFrame, va_df: pd.DataFrame, num_cols: list[str], cat_cols: list[str]):
    """Inside-fold median imputation + canonicalization + MISSING encoding."""
    tr = tr_df[num_cols + cat_cols].copy()
    va = va_df[num_cols + cat_cols].copy()
    for c in num_cols:
        med = float(tr[c].median())
        tr[c] = tr[c].fillna(med).astype(float)
        va[c] = va[c].fillna(med).astype(float)
    for c in cat_cols:
        tr[c] = tr[c].fillna("MISSING").astype(str).str.strip()
        va[c] = va[c].fillna("MISSING").astype(str).str.strip()
        if c == "residence_status":
            tr[c] = tr[c].replace({"Owned": "Owner", "Renting": "Renter", "Rented": "Renter"})
            va[c] = va[c].replace({"Owned": "Owner", "Renting": "Renter", "Rented": "Renter"})
    return tr, va


def compute_sample_weights(tr_df: pd.DataFrame, y_tr: np.ndarray, mode: str) -> np.ndarray | None:
    if mode == "none":
        return None
    if mode == "balanced":
        n = len(y_tr)
        n_pos = max(1, int((y_tr == 1).sum()))
        n_neg = max(1, int((y_tr == 0).sum()))
        return np.where(y_tr == 1, n / (2.0 * n_pos), n / (2.0 * n_neg))
    if mode == "financial_tier":
        tiers = tr_df["financial_classification"].values
        vc = pd.Series(tiers).value_counts()
        n = len(tiers)
        k = len(vc)
        return np.array([n / (k * vc[t]) for t in tiers], dtype=float)
    return None


def fit_and_predict_models(
    X_tr: pd.DataFrame, y_tr: np.ndarray, X_va: pd.DataFrame,
    num_cols: list[str], cat_cols: list[str], sample_weight: np.ndarray | None,
    include_baselines: bool = True,
) -> dict[str, np.ndarray]:
    preds = {}

    if include_baselines:
        # 1. Per capita income-only baseline
        mpci_tr = (X_tr["monthly_family_income"].values / np.maximum(1.0, X_tr["household_size"].values)).reshape(-1, 1)
        mpci_va = (X_va["monthly_family_income"].values / np.maximum(1.0, X_va["household_size"].values)).reshape(-1, 1)
        lr_mpci = Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=500, random_state=SEED))])
        lr_mpci.fit(mpci_tr, y_tr, clf__sample_weight=sample_weight)
        preds["MPCI_Only_Baseline"] = lr_mpci.predict_proba(mpci_va)[:, 1]

        # 2. Logistic Regression
        pre = ColumnTransformer([
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ])
        lr = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, random_state=SEED))])
        lr.fit(X_tr, y_tr, clf__sample_weight=sample_weight)
        preds["LogisticRegression"] = lr.predict_proba(X_va)[:, 1]

        # 3. Random Forest
        rf = Pipeline([("pre", pre), ("clf", RandomForestClassifier(n_estimators=200, max_depth=8, random_state=SEED))])
        rf.fit(X_tr, y_tr, clf__sample_weight=sample_weight)
        preds["RandomForest"] = rf.predict_proba(X_va)[:, 1]

    # 4. CatBoost
    cb = CatBoostClassifier(
        iterations=220, depth=4, learning_rate=0.05, random_seed=SEED,
        cat_features=cat_cols, verbose=0,
    )
    cb.fit(X_tr, y_tr, sample_weight=sample_weight)
    p_cb = cb.predict_proba(X_va)[:, 1]
    preds["CatBoost"] = p_cb

    # 5. EBM (n_jobs=1 prevents Windows multiprocessing deadlock)
    ebm = ExplainableBoostingClassifier(max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=SEED)
    ebm.fit(X_tr, y_tr, sample_weight=sample_weight)
    p_ebm = ebm.predict_proba(X_va)[:, 1]
    preds["EBM"] = p_ebm

    # 6. Equal Soft-Voting Ensemble (CatBoost + EBM)
    preds["Equal_Soft_Voting_CB_EBM"] = 0.5 * p_cb + 0.5 * p_ebm
    return preds


def augment_fold_v21(tr_actual_df: pd.DataFrame, ratio: float, fold_idx: int) -> pd.DataFrame:
    """Fit V2.1 synthetic generator strictly inside the training fold and exclude PENDING_MSW_VALIDATION."""
    n_syn = max(20, int(round(len(tr_actual_df) * ratio)))
    fc_counts = {
        "Indigent": int(round(n_syn * 0.484)),
        "Incapacitated B1": int(round(n_syn * 0.123)),
        "Incapacitated B2": int(round(n_syn * 0.123)),
    }
    fc_counts["Financially Capacitated"] = max(4, n_syn - sum(fc_counts.values()))
    syn_df, _, _ = generate_v21_cohort(
        tr_actual_df, fc_counts, f"FOLD{fold_idx}_SYN", seed=SEED + fold_idx * 100 + int(ratio * 100),
        provisional_b2_elig_target=max(1, int(round(fc_counts["Incapacitated B2"] * 0.40))),
        pending_indigent_target=max(1, int(round(fc_counts["Indigent"] * 0.05))),
        pending_b1_target=max(1, int(round(fc_counts["Incapacitated B1"] * 0.25))),
        pending_cap_target=max(1, int(round(fc_counts["Financially Capacitated"] * 0.04))),
    )
    # Exclude PENDING_MSW_VALIDATION from supervised training
    syn_labeled = syn_df[syn_df["eligibility"] != "PENDING_MSW_VALIDATION"].copy()
    return syn_labeled


def run_experiments():
    _, dev_df, verify_info = load_verified_actual_and_dev()
    assert len(dev_df) == 195, f"Expected 195 dev records, got {len(dev_df)}"
    y_dev = (dev_df["eligibility"] == "ELIGIBLE").astype(int).values
    groups_dev = dev_df["anon_group_id"].values

    sgkf = StratifiedGroupKFold(n_splits=10)
    splits = list(sgkf.split(dev_df, y_dev, groups_dev))

    experiments = [
        ("ExpA_Actual_Only_16feat", "none", "none", 0.0, NUM_COLS, CAT_COLS, True),
        ("ExpB_Actual_ClassWeighted", "balanced", "none", 0.0, NUM_COLS, CAT_COLS, False),
        ("ExpC_Actual_FinTierWeighted", "financial_tier", "none", 0.0, NUM_COLS, CAT_COLS, False),
        ("ExpD_Actual_SMOTENC", "none", "smotenc", 0.0, NUM_COLS, CAT_COLS, False),
        ("ExpE1_Actual_SynV21_0.25_Exploratory", "none", "syn_v21", 0.25, NUM_COLS, CAT_COLS, False),
        ("ExpE2_Actual_SynV21_0.50_Exploratory", "none", "syn_v21", 0.50, NUM_COLS, CAT_COLS, False),
        ("ExpE3_Actual_SynV21_1.00_Exploratory", "none", "syn_v21", 1.00, NUM_COLS, CAT_COLS, False),
        ("ExpF_Actual_SynV21_0.50_Weighted_Exploratory", "balanced", "syn_v21", 0.50, NUM_COLS, CAT_COLS, False),
        ("ExpG_Actual_Reduced_12feat", "none", "none", 0.0,
         [c for c in NUM_COLS if c in REDUCED_12_COLS], [c for c in CAT_COLS if c in REDUCED_12_COLS], True),
    ]

    fold_rows = []
    oof_store = {}  # (exp_name, model_name) -> np.ndarray of length 195

    for exp_name, w_mode, aug_mode, syn_ratio, num_c, cat_c, inc_base in experiments:
        print(f"Running {exp_name}...", flush=True)
        for fold_idx, (tr_idx, va_idx) in enumerate(splits, start=1):
            tr_df = dev_df.iloc[tr_idx].copy().reset_index(drop=True)
            va_df = dev_df.iloc[va_idx].copy().reset_index(drop=True)
            y_tr = y_dev[tr_idx]
            y_va = y_dev[va_idx]

            if aug_mode == "syn_v21":
                syn_tr = augment_fold_v21(tr_df, syn_ratio, fold_idx)
                tr_comb = pd.concat([tr_df[num_c + cat_c + ["financial_classification", "eligibility"]],
                                     syn_tr[num_c + cat_c + ["financial_classification", "eligibility"]]], ignore_index=True)
                y_tr_use = (tr_comb["eligibility"] == "ELIGIBLE").astype(int).values
                X_tr_p, X_va_p = preprocess_fold(tr_comb, va_df, num_c, cat_c)
                sw = compute_sample_weights(tr_comb, y_tr_use, w_mode)
            else:
                X_tr_p, X_va_p = preprocess_fold(tr_df, va_df, num_c, cat_c)
                y_tr_use = y_tr
                if aug_mode == "smotenc":
                    cat_indices = [X_tr_p.columns.get_loc(c) for c in cat_c]
                    sm = SMOTENC(categorical_features=cat_indices, random_state=SEED + fold_idx)
                    X_res, y_res = sm.fit_resample(X_tr_p, y_tr_use)
                    X_tr_p = pd.DataFrame(X_res, columns=X_tr_p.columns)
                    for c in num_c:
                        X_tr_p[c] = X_tr_p[c].astype(float)
                    for c in cat_c:
                        X_tr_p[c] = X_tr_p[c].astype(str)
                    y_tr_use = y_res
                    sw = None
                else:
                    sw = compute_sample_weights(tr_df, y_tr_use, w_mode)

            preds = fit_and_predict_models(X_tr_p, y_tr_use, X_va_p, num_c, cat_c, sw, include_baselines=inc_base)
            for m_name, p_va in preds.items():
                key = (exp_name, m_name)
                if key not in oof_store:
                    oof_store[key] = np.zeros(len(dev_df), dtype=float)
                oof_store[key][va_idx] = p_va
                met = compute_metrics(y_va, p_va)
                fold_rows.append({"experiment": exp_name, "model": m_name, "fold": fold_idx, **met})

    fold_df = pd.DataFrame(fold_rows)
    fold_df.to_csv(OUT_DIR / "CROSS_VALIDATION_FOLD_RESULTS.csv", index=False)

    # Aggregate EXPERIMENT_COMPARISON.csv (mean, std, 95% CI across 10 folds)
    metric_cols = ["accuracy", "balanced_accuracy", "precision", "recall", "specificity", "f1", "macro_f1", "roc_auc", "pr_auc", "brier", "ece"]
    comp_rows = []
    for (exp_name, m_name), grp in fold_df.groupby(["experiment", "model"], sort=False):
        row = {"experiment": exp_name, "model": m_name, "n_folds": len(grp)}
        for mc in metric_cols:
            vals = grp[mc].dropna().values
            mean_v = float(np.mean(vals))
            std_v = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
            ci95 = 1.96 * std_v / np.sqrt(max(1, len(vals)))
            row[f"{mc}_mean"] = round(mean_v, 4)
            row[f"{mc}_std"] = round(std_v, 4)
            row[f"{mc}_ci95"] = round(ci95, 4)
        row["oof_tn"] = int(grp["tn"].sum())
        row["oof_fp"] = int(grp["fp"].sum())
        row["oof_fn"] = int(grp["fn"].sum())
        row["oof_tp"] = int(grp["tp"].sum())
        comp_rows.append(row)
    comp_df = pd.DataFrame(comp_rows)
    comp_df.to_csv(OUT_DIR / "EXPERIMENT_COMPARISON.csv", index=False)

    # BASELINE_COMPARISON.csv (ExpA all 6 models)
    comp_df[comp_df["experiment"] == "ExpA_Actual_Only_16feat"].to_csv(OUT_DIR / "BASELINE_COMPARISON.csv", index=False)

    # FEATURE_ABLATION_RESULTS.csv (ExpA 16-feat vs ExpG 12-feat)
    comp_df[comp_df["experiment"].isin(["ExpA_Actual_Only_16feat", "ExpG_Actual_Reduced_12feat"])].to_csv(
        OUT_DIR / "FEATURE_ABLATION_RESULTS.csv", index=False
    )

    # FINANCIAL_SUBGROUP_RESULTS.csv (OOF performance per financial tier + borderline ₱4,200-₱8,000 MPCI)
    sub_rows = []
    for (exp_name, m_name), oof_p in oof_store.items():
        if m_name != "Equal_Soft_Voting_CB_EBM":
            continue
        for fc in FIN_ORDER:
            mask = (dev_df["financial_classification"] == fc).values
            if mask.sum() > 0:
                met = compute_metrics(y_dev[mask], oof_p[mask])
                sub_rows.append({"experiment": exp_name, "model": m_name, "subgroup": fc, "n": int(mask.sum()), **met})
        b_mask = ((dev_df["monthly_per_capita_income"] >= 4200.0) & (dev_df["monthly_per_capita_income"] <= 8000.0)).values
        if b_mask.sum() > 0:
            met = compute_metrics(y_dev[b_mask], oof_p[b_mask])
            sub_rows.append({"experiment": exp_name, "model": m_name, "subgroup": "Borderline_MPCI_4200_8000", "n": int(b_mask.sum()), **met})
    pd.DataFrame(sub_rows).to_csv(OUT_DIR / "FINANCIAL_SUBGROUP_RESULTS.csv", index=False)

    # Save experimental checkpoints on full dev_195 (isolated in checkpoints/, never overwriting production)
    X_dev_p, _ = preprocess_fold(dev_df, dev_df, NUM_COLS, CAT_COLS)
    cb_dev = CatBoostClassifier(iterations=220, depth=4, learning_rate=0.05, random_seed=SEED, cat_features=CAT_COLS, verbose=0)
    cb_dev.fit(X_dev_p, y_dev)
    cb_dev.save_model(str(CKPT_DIR / "catboost_dev195_expA_experimental.cbm"))

    ebm_dev = ExplainableBoostingClassifier(max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=SEED)
    ebm_dev.fit(X_dev_p, y_dev)
    joblib.dump(ebm_dev, CKPT_DIR / "ebm_dev195_expA_experimental.joblib")

    # Generate 300 DPI Evaluation Figures
    sns.set_theme(style="whitegrid", context="notebook", font_scale=1.0)

    # Fig 1: Experiment Comparison (Equal Soft-Voting Ensemble across Exp A-G)
    ens = comp_df[comp_df["model"] == "Equal_Soft_Voting_CB_EBM"].copy()
    fig, ax = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(ens))
    w = 0.25
    ax.bar(x - w, ens["balanced_accuracy_mean"], w, yerr=ens["balanced_accuracy_ci95"], label="Balanced Acc", color="#2B5B84", capsize=3)
    ax.bar(x, ens["macro_f1_mean"], w, yerr=ens["macro_f1_ci95"], label="Macro F1", color="#2A9D8F", capsize=3)
    ax.bar(x + w, ens["roc_auc_mean"], w, yerr=ens["roc_auc_ci95"], label="ROC-AUC", color="#E07A5F", capsize=3)
    ax.set_xticks(x)
    ax.set_xticklabels([e.replace("_Exploratory", "\n(Expl.)").replace("_", "\n") for e in ens["experiment"]], fontsize=8)
    ax.set_ylim(0.5, 1.05)
    ax.set_ylabel("10-Fold CV Score (Mean ± 95% CI)")
    ax.set_title("Controlled Experiments A–G: Equal Soft-Voting (CatBoost + EBM) on dev_195")
    ax.legend()
    plt.tight_layout()
    plt.savefig(FIG_DIR / "01_experiment_comparison_ensemble.png", dpi=300, bbox_inches="tight")
    plt.close()

    # Fig 2: Baseline Model Comparison (ExpA)
    base = comp_df[comp_df["experiment"] == "ExpA_Actual_Only_16feat"].copy()
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(base))
    ax.bar(x - 0.2, base["balanced_accuracy_mean"], 0.2, label="Balanced Acc", color="#2B5B84")
    ax.bar(x, base["roc_auc_mean"], 0.2, label="ROC-AUC", color="#2A9D8F")
    ax.bar(x + 0.2, 1.0 - base["brier_mean"], 0.2, label="1 - Brier (Calibration)", color="#E9C46A")
    ax.set_xticks(x)
    ax.set_xticklabels(base["model"], rotation=15, ha="right", fontsize=9)
    ax.set_ylim(0.5, 1.05)
    ax.set_ylabel("10-Fold CV Score")
    ax.set_title("Model Comparison on Actual dev_195 (16 Predictors vs. MPCI-Only Baseline)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(FIG_DIR / "02_baseline_model_comparison.png", dpi=300, bbox_inches="tight")
    plt.close()

    # Fig 3: Calibration (Brier & ECE) across Experiments
    fig, ax = plt.subplots(figsize=(10.5, 5))
    x = np.arange(len(ens))
    ax.bar(x - 0.18, ens["brier_mean"], 0.35, label="Brier Score (lower is better)", color="#E76F51")
    ax.bar(x + 0.18, ens["ece_mean"], 0.35, label="ECE (lower is better)", color="#457B9D")
    ax.set_xticks(x)
    ax.set_xticklabels([e.replace("_Exploratory", "\n(Expl.)").replace("_", "\n") for e in ens["experiment"]], fontsize=8)
    ax.set_ylabel("Calibration Error")
    ax.set_title("Calibration Comparison (Brier Score & ECE): Equal Soft-Voting Ensemble")
    ax.legend()
    plt.tight_layout()
    plt.savefig(FIG_DIR / "03_calibration_comparison.png", dpi=300, bbox_inches="tight")
    plt.close()

    print("\n=== ENSEMBLE SUMMARY (Equal_Soft_Voting_CB_EBM) ===")
    cols_show = ["experiment", "balanced_accuracy_mean", "macro_f1_mean", "roc_auc_mean", "brier_mean", "ece_mean"]
    print(ens[cols_show].to_string(index=False))


if __name__ == "__main__":
    run_experiments()
