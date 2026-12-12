"""Pipeline 2 Part B — Final Frozen-Configuration Selection + ONE-TIME Locked-Test Evaluation.

Frozen BEFORE test access, from development diagnostics only
(models/pipeline_2/part_b_fresh_5models/partb_dev_only_diagnostics.json):
  - 244 authentic records, exact 16 predictors, patient-grouped 80:20 split (seed=42, 195 dev / 49 test).
  - SMOTENC: DISABLED (dev: no-SMOTENC >= SMOTENC for CatBoost, EBM, Soft-Voting; imbalance only 1.87:1).
  - Hyperparameters: baseline (conservative set did not improve dev balanced accuracy).
  - Primary model: CatBoost-EBM equal-weight Soft-Voting (thesis-proposed; dev balanced accuracy
    0.9887 +/- 0.0236, within 1 SD of best single model CatBoost 0.9958 +/- 0.0125).
  - Threshold: 0.50 fixed (no tuning).

The test set is evaluated exactly once. A lock file blocks re-runs (no test-based tuning).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score, confusion_matrix,
    f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/training"))
from train_pipeline2_partb_fresh_5models import (  # noqa: E402
    ALL_16, CAT_COLS, NUM_COLS, RAW_CSV, WS_CSV, make_patient_group_id, standardize_features_frame,
)

OUT = ROOT / "models/pipeline_2/part_b_fresh_5models/final_locked_test"
FIG = ROOT / "reports/pipeline_2/partb_final_figures"
LOCK = OUT / "LOCKED_TEST_EVALUATED.lock"
MODELS = ["LogisticRegression_L2", "RandomForest", "CatBoost", "EBM", "CatBoost_EBM_SoftVoting"]
PRIMARY = "CatBoost_EBM_SoftVoting"
SEED = 42
FROZEN = {
    "smotenc": False,
    "threshold": 0.5,
    "LogisticRegression_L2": {"C": 1.0, "max_iter": 1000},
    "RandomForest": {"n_estimators": 300, "max_depth": 8},
    "CatBoost": {"iterations": 400, "depth": 5, "learning_rate": 0.04},
    "EBM": {"interactions": 5},
    "CatBoost_EBM_SoftVoting": {"weights": [0.5, 0.5]},
}
DISCLOSURES = [
    "Selection bias: 244 of 503 records retained via independent evidence (313) and 16-feature completeness; 190 ambiguous/borderline records excluded, so performance likely overestimates real-world borderline cases.",
    "Label provenance: ELIGIBLE = documented approved_financial_assistance > 0 without disapproval remarks; INELIGIBLE = explicit MSW disapproval findings. Researcher-confirmed MSW-validated beneficiary records; administrative status not used.",
    "Potential circularity: MSW decisions likely applied the same income/housing/employment criteria used as predictors; models reproduce institutional decision rules rather than discovering independent eligibility signal.",
    "Limited borderline representation: perfect-category separation (e.g., Unemployed 105/105, Wood/Light Materials 59/59 eligible) and non-overlapping income ranges (ineligible minimum PHP 18,000).",
    "Prior cohort-level exposure: earlier SOP 1 descriptive/association analysis and univariate diagnostics used all 244 records, including aggregate information from the 49 test records. No model/hyperparameter/threshold was selected using test records.",
    "Fairness subgroups (sex, age group) on 49 test records are very small; subgroup metrics are descriptive only and not statistically conclusive.",
]


def pnum(v):
    if pd.isna(v):
        return np.nan
    s = re.sub(r"[^0-9.\-]", "", str(v))
    return float(s) if s not in ("", "-", ".") else np.nan


def build_models():
    from catboost import CatBoostClassifier
    from interpret.glassbox import ExplainableBoostingClassifier
    lr = Pipeline([
        ("prep", ColumnTransformer([
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM_COLS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
        ])),
        ("clf", LogisticRegression(random_state=SEED, **FROZEN["LogisticRegression_L2"])),
    ])
    rf = Pipeline([
        ("prep", ColumnTransformer([
            ("num", SimpleImputer(strategy="median"), NUM_COLS),
            ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CAT_COLS),
        ])),
        ("clf", RandomForestClassifier(random_state=SEED, n_jobs=-1, **FROZEN["RandomForest"])),
    ])
    cb = CatBoostClassifier(random_seed=SEED, verbose=0, **FROZEN["CatBoost"])
    ebm = ExplainableBoostingClassifier(random_state=SEED, **FROZEN["EBM"])
    return lr, rf, cb, ebm


def fit_predict(X_tr, y_tr, X_ev):
    lr, rf, cb, ebm = build_models()
    lr.fit(X_tr, y_tr)
    rf.fit(X_tr, y_tr)
    cb.fit(X_tr, y_tr, cat_features=CAT_COLS)
    ebm.fit(X_tr, y_tr)
    p = {
        "LogisticRegression_L2": lr.predict_proba(X_ev)[:, 1],
        "RandomForest": rf.predict_proba(X_ev)[:, 1],
        "CatBoost": cb.predict_proba(X_ev)[:, 1],
        "EBM": ebm.predict_proba(X_ev)[:, 1],
    }
    p["CatBoost_EBM_SoftVoting"] = 0.5 * p["CatBoost"] + 0.5 * p["EBM"]
    return p, (lr, rf, cb, ebm)


def metrics(y, prob, thr=0.5):
    pred = (prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    both = len(np.unique(y)) == 2
    return {
        "n": int(len(y)),
        "accuracy": round(float(accuracy_score(y, pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y, pred)), 4),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
        "recall_sensitivity": round(float(recall_score(y, pred, zero_division=0)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
        "macro_precision": round(float(precision_score(y, pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y, pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4),
        "fpr": round(float(fp / max(1, fp + tn)), 4),
        "fnr": round(float(fn / max(1, fn + tp)), 4),
        "roc_auc": round(float(roc_auc_score(y, prob)), 4) if both else None,
        "pr_auc": round(float(average_precision_score(y, prob)), 4) if both else None,
        "confusion_matrix_[[TN,FP],[FN,TP]]": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Verify split/config only; test labels not scored.")
    args = ap.parse_args()

    raw = pd.read_csv(RAW_CSV)
    ws = pd.read_csv(WS_CSV)
    assert len(raw) == 244 and len(ws) == 244
    groups = make_patient_group_id(raw)
    X = standardize_features_frame(raw)[ALL_16]
    y = (ws["msw_reviewer_final_label"].astype(str).str.strip().str.upper() == "ELIGIBLE").astype(int).to_numpy()

    dev_i, test_i = next(GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED).split(X, y, groups))
    X_dev, y_dev, g_dev = X.iloc[dev_i].reset_index(drop=True), y[dev_i], groups.iloc[dev_i].reset_index(drop=True)
    X_te, y_te = X.iloc[test_i].reset_index(drop=True), y[test_i]
    overlap = len(set(groups.iloc[dev_i]) & set(groups.iloc[test_i]))

    info = {
        "dev_rows": len(dev_i), "test_rows": len(test_i), "dev_test_patient_overlap": overlap,
        "frozen_config": FROZEN, "primary_model": PRIMARY, "lock_exists": LOCK.exists(),
    }
    print(json.dumps(info, indent=2))
    assert overlap == 0
    if args.dry_run:
        print("[DRY-RUN OK] Test labels not scored; no models fitted.")
        return
    if LOCK.exists():
        raise SystemExit(f"[LOCKED] Test already evaluated ({LOCK}). Re-running is blocked to prevent test-based tuning.")

    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)

    # 1) Development: 10-fold grouped CV (fold mean +/- std + pooled OOF), frozen config
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=SEED)
    oof = {m: np.zeros(len(X_dev)) for m in MODELS}
    folds = {m: [] for m in MODELS}
    for tr, va in sgkf.split(X_dev, y_dev, g_dev):
        p, _ = fit_predict(X_dev.iloc[tr], y_dev[tr], X_dev.iloc[va])
        for m in MODELS:
            oof[m][va] = p[m]
            folds[m].append(metrics(y_dev[va], p[m]))
    dev_cv = {}
    for m in MODELS:
        keys = ["accuracy", "balanced_accuracy", "precision", "recall_sensitivity", "specificity", "f1", "macro_f1", "roc_auc", "pr_auc"]
        dev_cv[m] = {
            "fold_mean_std": {k: f"{np.nanmean([f[k] for f in folds[m] if f[k] is not None]):.4f} +/- {np.nanstd([f[k] for f in folds[m] if f[k] is not None]):.4f}" for k in keys},
            "pooled_oof": metrics(y_dev, oof[m]),
        }

    # 2) Final fit on full dev (195), ONE-TIME locked test (49)
    p_te, (lr, rf, cb, ebm) = fit_predict(X_dev, y_dev, X_te)
    test_res = {m: metrics(y_te, p_te[m]) for m in MODELS}
    LOCK.write_text(datetime.now().isoformat(), encoding="utf-8")

    # 3) Subgroup fairness (audit-only attributes, primary model)
    sex = raw["sex"].iloc[test_i].fillna("Missing").astype(str).str.strip().str.title().reset_index(drop=True)
    age = raw["age"].iloc[test_i].apply(pnum).reset_index(drop=True)
    age_grp = pd.cut(age, [0, 59, 120], labels=["<60", "60+"]).astype(str)
    fairness = {}
    for name, attr in [("sex", sex), ("age_group", age_grp)]:
        fairness[name] = {}
        for g in sorted(attr.unique()):
            mask = (attr == g).to_numpy()
            if mask.sum() >= 1:
                fairness[name][g] = metrics(y_te[mask], p_te[PRIMARY][mask])

    # 4) Figures (300 DPI)
    fig, axes = plt.subplots(1, 5, figsize=(20, 4))
    for ax, m in zip(axes, MODELS):
        cm = np.array(test_res[m]["confusion_matrix_[[TN,FP],[FN,TP]]"])
        ax.imshow(cm, cmap="Blues")
        for (i, j), v in np.ndenumerate(cm):
            ax.text(j, i, str(v), ha="center", va="center", fontsize=14, fontweight="bold")
        ax.set_xticks([0, 1], ["Ineligible", "Eligible"]); ax.set_yticks([0, 1], ["Ineligible", "Eligible"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(m.replace("_", " "), fontsize=9)
    fig.suptitle("Locked Test Confusion Matrices (n = 49, threshold 0.50)", fontweight="bold")
    fig.tight_layout(); fig.savefig(FIG / "test_confusion_matrices.png", dpi=300); plt.close(fig)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5))
    for m in MODELS:
        fpr, tpr, _ = roc_curve(y_te, p_te[m]); a1.plot(fpr, tpr, label=f"{m} (AUC={test_res[m]['roc_auc']})")
        pr, rc, _ = precision_recall_curve(y_te, p_te[m]); a2.plot(rc, pr, label=f"{m} (AP={test_res[m]['pr_auc']})")
    a1.plot([0, 1], [0, 1], "k--", lw=0.8); a1.set_xlabel("FPR"); a1.set_ylabel("TPR"); a1.set_title("ROC — Locked Test"); a1.legend(fontsize=7)
    a2.set_xlabel("Recall"); a2.set_ylabel("Precision"); a2.set_title("Precision–Recall — Locked Test"); a2.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "test_roc_pr_curves.png", dpi=300); plt.close(fig)

    # SHAP (CatBoost, native TreeSHAP)
    import shap
    from catboost import Pool
    sv = cb.get_feature_importance(Pool(X_te, cat_features=CAT_COLS), type="ShapValues")[:, :-1]
    shap.summary_plot(sv, X_te, show=False, plot_type="bar")
    plt.title("CatBoost Mean |SHAP| — Locked Test"); plt.tight_layout()
    plt.savefig(FIG / "catboost_shap_importance.png", dpi=300, bbox_inches="tight"); plt.close("all")
    shap_rank = dict(sorted(zip(ALL_16, np.abs(sv).mean(0).round(4).tolist()), key=lambda t: -t[1]))

    # EBM global explanation
    eg = ebm.explain_global().data()
    ebm_rank = dict(sorted(zip(eg["names"], np.round(eg["scores"], 4).tolist()), key=lambda t: -t[1]))
    top = list(ebm_rank.items())[:16][::-1]
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh([k for k, _ in top], [v for _, v in top], color="#2E86AB")
    ax.set_title("EBM Global Term Importance"); fig.tight_layout()
    fig.savefig(FIG / "ebm_global_importance.png", dpi=300); plt.close(fig)

    result = {
        "evaluated_at": datetime.now().isoformat(),
        "frozen_config": FROZEN, "primary_model": PRIMARY,
        "selection_basis": "Development-only diagnostics (partb_dev_only_diagnostics.json); no test-based tuning.",
        "split": info,
        "development_cv10": dev_cv,
        "locked_test_one_time": test_res,
        "fairness_primary_model_test": fairness,
        "catboost_shap_mean_abs_test": shap_rank,
        "ebm_global_importance": ebm_rank,
        "disclosures": DISCLOSURES,
    }
    (OUT / "partb_final_evaluation_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    pd.DataFrame({"y_true": y_te, **{m: p_te[m].round(4) for m in MODELS}}).to_csv(OUT / "locked_test_predictions_deidentified.csv", index=False)
    print(json.dumps({"locked_test_one_time": test_res, "fairness": fairness}, indent=2))
    print("[DONE] Results:", OUT, "| Figures:", FIG)


if __name__ == "__main__":
    main()
