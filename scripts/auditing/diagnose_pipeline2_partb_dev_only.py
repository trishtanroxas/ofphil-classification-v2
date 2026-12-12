"""Pipeline 2 Part B — Development-Only Diagnostic Suite (Locked 20% Test Untouched).

Uses the exact same patient-grouped 80% dev split (seed=42) and 10-fold StratifiedGroupKFold
as train_pipeline2_partb_fresh_5models.py to diagnose the 97-99% OOF performance:
  1. Fold-level patient & identical-profile overlap audit.
  2. Train vs. validation gaps + 10-fold mean +/- std for all 5 models.
  3. Feature ablation: full 16 vs -income vs -utility vs -(income+utility).
  4. SMOTENC vs no-SMOTENC comparison.
  5. Label permutation sanity test (expected ROC-AUC ~ 0.50 if zero leakage).
  6. Conservative hyperparameters for all 5 models.

Locked 20% test set is NEVER touched or evaluated.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/training"))
from train_pipeline2_partb_fresh_5models import (  # noqa: E402
    ALL_16,
    CAT_COLS,
    NUM_COLS,
    RAW_CSV,
    WS_CSV,
    apply_plausible_smotenc,
    make_patient_group_id,
    standardize_features_frame,
)


def run_cv10(
    X_dev: pd.DataFrame,
    y_dev: np.ndarray,
    g_dev: pd.Series,
    use_smotenc: bool,
    conservative: bool,
    seed: int,
) -> dict:
    from catboost import CatBoostClassifier
    from interpret.glassbox import ExplainableBoostingClassifier

    num_c = [c for c in NUM_COLS if c in X_dev.columns]
    cat_c = [c for c in CAT_COLS if c in X_dev.columns]
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=seed)

    models = ["LogisticRegression_L2", "RandomForest", "CatBoost", "EBM", "CatBoost_EBM_SoftVoting"]
    fold_val = {m: {"acc": [], "bal": [], "f1": [], "auc": []} for m in models}
    fold_tr = {m: {"acc": [], "auc": []} for m in models}

    for tr_i, va_i in sgkf.split(X_dev, y_dev, g_dev):
        X_tr_raw, y_tr_raw = X_dev.iloc[tr_i], y_dev[tr_i]
        X_va, y_va = X_dev.iloc[va_i], y_dev[va_i]

        if use_smotenc and len(num_c) == len(NUM_COLS):
            X_tr, y_tr = apply_plausible_smotenc(X_tr_raw, y_tr_raw, seed)
        elif use_smotenc:
            from imblearn.over_sampling import SMOTENC
            X_w = X_tr_raw.copy()
            for c in num_c:
                X_w[c] = X_w[c].fillna(float(X_w[c].median()))
            cat_idx = [X_w.columns.get_loc(c) for c in cat_c]
            sm = SMOTENC(categorical_features=cat_idx, sampling_strategy=1.0, random_state=seed)
            Xr, yr = sm.fit_resample(X_w, y_tr_raw)
            X_tr = pd.DataFrame(Xr, columns=X_w.columns)
            for c in cat_c:
                X_tr[c] = X_tr[c].astype(str)
            y_tr = np.asarray(yr, dtype=int)
        else:
            X_tr, y_tr = X_tr_raw.copy(), y_tr_raw.copy()

        lr_c = 0.1 if conservative else 1.0
        rf_kw = {"n_estimators": 200, "max_depth": 4, "min_samples_leaf": 5, "random_state": seed, "n_jobs": -1} if conservative else {"n_estimators": 300, "max_depth": 8, "random_state": seed, "n_jobs": -1}
        cb_kw = {"iterations": 150, "depth": 3, "l2_leaf_reg": 10.0, "learning_rate": 0.03, "random_seed": seed, "verbose": 0} if conservative else {"iterations": 400, "depth": 5, "learning_rate": 0.04, "random_seed": seed, "verbose": 0}
        ebm_kw = {"random_state": seed, "interactions": 0, "max_bins": 32} if conservative else {"random_state": seed, "interactions": 5}

        lr_pipe = Pipeline([
            ("prep", ColumnTransformer([
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_c),
                ("cat", OneHotEncoder(handle_unknown="ignore"), cat_c),
            ])),
            ("clf", LogisticRegression(C=lr_c, max_iter=1000, random_state=seed)),
        ])
        lr_pipe.fit(X_tr, y_tr)

        rf_pipe = Pipeline([
            ("prep", ColumnTransformer([
                ("num", SimpleImputer(strategy="median"), num_c),
                ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), cat_c),
            ])),
            ("clf", RandomForestClassifier(**rf_kw)),
        ])
        rf_pipe.fit(X_tr, y_tr)

        cb = CatBoostClassifier(**cb_kw)
        cb.fit(X_tr, y_tr, cat_features=cat_c)

        ebm = ExplainableBoostingClassifier(**ebm_kw)
        ebm.fit(X_tr, y_tr)

        probs_va = {
            "LogisticRegression_L2": lr_pipe.predict_proba(X_va)[:, 1],
            "RandomForest": rf_pipe.predict_proba(X_va)[:, 1],
            "CatBoost": cb.predict_proba(X_va)[:, 1],
            "EBM": ebm.predict_proba(X_va)[:, 1],
        }
        probs_va["CatBoost_EBM_SoftVoting"] = 0.5 * (probs_va["CatBoost"] + probs_va["EBM"])

        probs_tr = {
            "LogisticRegression_L2": lr_pipe.predict_proba(X_tr_raw)[:, 1],
            "RandomForest": rf_pipe.predict_proba(X_tr_raw)[:, 1],
            "CatBoost": cb.predict_proba(X_tr_raw)[:, 1],
            "EBM": ebm.predict_proba(X_tr_raw)[:, 1],
        }
        probs_tr["CatBoost_EBM_SoftVoting"] = 0.5 * (probs_tr["CatBoost"] + probs_tr["EBM"])

        for m in models:
            p_v, p_t = probs_va[m], probs_tr[m]
            fold_val[m]["acc"].append(accuracy_score(y_va, (p_v >= 0.5).astype(int)))
            fold_val[m]["bal"].append(balanced_accuracy_score(y_va, (p_v >= 0.5).astype(int)))
            fold_val[m]["f1"].append(f1_score(y_va, (p_v >= 0.5).astype(int), zero_division=0))
            fold_val[m]["auc"].append(roc_auc_score(y_va, p_v))
            fold_tr[m]["acc"].append(accuracy_score(y_tr_raw, (p_t >= 0.5).astype(int)))
            fold_tr[m]["auc"].append(roc_auc_score(y_tr_raw, p_t))

    out = {}
    for m in models:
        tr_acc = float(np.mean(fold_tr[m]["acc"]))
        va_acc = float(np.mean(fold_val[m]["acc"]))
        out[m] = {
            "val_acc_mean_std": f"{va_acc:.4f} +/- {np.std(fold_val[m]['acc']):.4f}",
            "val_bal_mean_std": f"{np.mean(fold_val[m]['bal']):.4f} +/- {np.std(fold_val[m]['bal']):.4f}",
            "val_f1_mean_std": f"{np.mean(fold_val[m]['f1']):.4f} +/- {np.std(fold_val[m]['f1']):.4f}",
            "val_auc_mean_std": f"{np.mean(fold_val[m]['auc']):.4f} +/- {np.std(fold_val[m]['auc']):.4f}",
            "train_acc_mean": round(tr_acc, 4),
            "train_val_acc_gap": round(tr_acc - va_acc, 4),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Audit fold/profile overlap only; zero model fitting.")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    raw = pd.read_csv(RAW_CSV)
    ws = pd.read_csv(WS_CSV)
    groups = make_patient_group_id(raw)
    X_all = standardize_features_frame(raw)
    y_all = (ws["msw_reviewer_final_label"].astype(str).str.strip().str.upper() == "ELIGIBLE").astype(int).to_numpy()

    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=args.seed)
    dev_idx, _test_idx = next(gss.split(X_all, y_all, groups))
    X_dev = X_all.iloc[dev_idx].reset_index(drop=True)
    y_dev = y_all[dev_idx]
    g_dev = groups.iloc[dev_idx].reset_index(drop=True)

    # Fold-level overlap audit (zero training)
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=args.seed)
    pid_overlaps = 0
    prof_overlaps = 0
    prof_keys = X_dev.astype(str).agg("|".join, axis=1)
    for tr_i, va_i in sgkf.split(X_dev, y_dev, g_dev):
        pid_overlaps += len(set(g_dev.iloc[tr_i]) & set(g_dev.iloc[va_i]))
        prof_overlaps += len(set(prof_keys.iloc[tr_i]) & set(prof_keys.iloc[va_i]))

    audit = {
        "dev_rows": int(len(X_dev)),
        "dev_unique_patients": int(g_dev.nunique()),
        "locked_test_touched": False,
        "cv10_patient_overlap_across_all_folds": int(pid_overlaps),
        "cv10_identical_16_profile_overlap_across_folds": int(prof_overlaps),
    }
    print("FOLD_LEAKAGE_AUDIT:", json.dumps(audit, indent=2))
    if args.dry_run:
        print("[DRY-RUN OK] Zero model fitting executed.")
        return

    rng = np.random.default_rng(args.seed)
    y_perm = rng.permutation(y_dev)

    results = {
        "fold_leakage_audit": audit,
        "1_baseline_16_smotenc": run_cv10(X_dev, y_dev, g_dev, use_smotenc=True, conservative=False, seed=args.seed),
        "2_baseline_16_no_smotenc": run_cv10(X_dev, y_dev, g_dev, use_smotenc=False, conservative=False, seed=args.seed),
        "3_ablation_no_income": run_cv10(X_dev.drop(columns=["monthly_family_income"]), y_dev, g_dev, use_smotenc=True, conservative=False, seed=args.seed),
        "4_ablation_no_utility": run_cv10(X_dev.drop(columns=["monthly_utility_expenses"]), y_dev, g_dev, use_smotenc=True, conservative=False, seed=args.seed),
        "5_ablation_no_income_no_utility": run_cv10(X_dev.drop(columns=["monthly_family_income", "monthly_utility_expenses"]), y_dev, g_dev, use_smotenc=True, conservative=False, seed=args.seed),
        "6_conservative_hyperparams_16": run_cv10(X_dev, y_dev, g_dev, use_smotenc=True, conservative=True, seed=args.seed),
        "7_label_permutation_sanity": run_cv10(X_dev, y_perm, g_dev, use_smotenc=False, conservative=True, seed=args.seed),
    }
    out_path = ROOT / "models/pipeline_2/part_b_fresh_5models/partb_dev_only_diagnostics.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("DEV_DIAGNOSTICS_SAVED:", str(out_path))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
