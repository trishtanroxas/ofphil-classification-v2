"""
OFPHIL Pipeline 2 Part B — Official 16-Predictor CatBoost, EBM, and Soft-Voting Ensemble Training Script.

- Dataset: 415 verified authentic beneficiary records (332 dev / 83 locked test)
- Predictors: 16 pre-decision predictors (6 numerical, 10 categorical; 7 document attachments removed)
- Class Balancing: SMOTENC (1:1 ratio, 10 categorical indices [6..15]) strictly inside each training fold
- No automatic class weighting combined with SMOTENC
- Validation folds and locked test set are NEVER oversampled
- Ensemble: P(Eligible) = 0.5 * P(CatBoost) + 0.5 * P(EBM)
- Saves all checkpoints, OOF predictions, locked test predictions, SMOTENC fold logs, and latency benchmarks to staging.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTENC
from interpret.glassbox import ExplainableBoostingClassifier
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
from sklearn.utils.class_weight import compute_sample_weight

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat"
DEFAULT_OUT = PROJECT_ROOT / "models/pipeline_2/staging/part_b_eligibility_16feat"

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
FEATURE_COLS = NUM_COLS + CAT_COLS
CAT_INDICES = list(range(len(NUM_COLS), len(FEATURE_COLS)))  # [6..15]


def fit_transform_fold(tr_df: pd.DataFrame, va_df: pd.DataFrame):
    medians = {c: float(tr_df[c].median()) if tr_df[c].notna().any() else 0.0 for c in NUM_COLS}
    X_tr = tr_df[FEATURE_COLS].copy()
    X_va = va_df[FEATURE_COLS].copy()
    for c in NUM_COLS:
        X_tr[c] = pd.to_numeric(X_tr[c], errors="coerce").fillna(medians[c]).astype(float)
        X_va[c] = pd.to_numeric(X_va[c], errors="coerce").fillna(medians[c]).astype(float)
    for c in CAT_COLS:
        X_tr[c] = X_tr[c].fillna("MISSING").astype(str)
        X_va[c] = X_va[c].fillna("MISSING").astype(str)
    return X_tr, X_va, medians


def apply_smotenc_fold(X_tr: pd.DataFrame, y_tr: np.ndarray, seed: int = 42):
    n_auth = len(X_tr)
    smote = SMOTENC(
        categorical_features=CAT_INDICES,
        sampling_strategy=1.0,
        k_neighbors=5,
        random_state=seed,
    )
    X_res, y_res = smote.fit_resample(X_tr, y_tr)
    X_res = pd.DataFrame(X_res, columns=FEATURE_COLS)

    for c in NUM_COLS:
        X_res[c] = pd.to_numeric(X_res[c], errors="coerce").clip(lower=0.0)
    X_res["household_size"] = np.round(X_res["household_size"]).clip(lower=1.0)
    X_res["number_of_dependents"] = np.round(X_res["number_of_dependents"]).clip(lower=0.0)
    X_res["number_of_dependents"] = np.minimum(X_res["number_of_dependents"], X_res["household_size"])
    for c in CAT_COLS:
        X_res[c] = X_res[c].astype(str)

    X_syn = X_res.iloc[n_auth:]
    invalid_cat = sum(int((~X_syn[c].isin(set(X_tr[c].unique()))).sum()) for c in CAT_COLS)
    neg_num = int((X_syn[NUM_COLS] < 0).sum().sum())
    dep_gt_hh = int((X_syn["number_of_dependents"] > X_syn["household_size"]).sum())

    counts = {
        "auth_total": int(n_auth),
        "auth_eligible": int((y_tr == 1).sum()),
        "auth_ineligible": int((y_tr == 0).sum()),
        "syn_added": int(len(X_res) - n_auth),
        "after_total": int(len(X_res)),
        "after_eligible": int((y_res == 1).sum()),
        "after_ineligible": int((y_res == 0).sum()),
        "invalid_cat_values": invalid_cat,
        "negative_num_values": neg_num,
        "dep_gt_hh_violations": dep_gt_hh,
    }
    return X_res, y_res, counts


def full_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    y_pred = (y_prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_binary": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "fpr": round(float(1.0 - spec), 4),
        "fnr": round(float(1.0 - sens), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Pipeline 2 Part B (16 Predictors): CatBoost + EBM + Soft-Voting Ensemble")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--iterations", type=int, default=600)
    parser.add_argument("--imbalance-strategy", choices=["smotenc", "class_weighted", "unbalanced"], default="smotenc")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()

    dev_df = pd.read_csv(DATA_DIR / "eligibility_dev_10fold_16feat.csv")
    test_df = pd.read_csv(DATA_DIR / "eligibility_locked_test_16feat.csv")

    t0 = time.perf_counter()
    folds = sorted(dev_df["cv_fold"].unique())
    if args.smoke_test:
        folds = folds[:2]
        cb_iters, ebm_rounds = 50, 100
        out_dir = PROJECT_ROOT / "models/pipeline_2/staging/_smoke_eligibility_16feat"
    else:
        cb_iters, ebm_rounds = args.iterations, 2000
        out_dir = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    oof_cb = np.zeros(len(dev_df), dtype=float)
    oof_ebm = np.zeros(len(dev_df), dtype=float)
    oof_ens = np.zeros(len(dev_df), dtype=float)

    cv_folds = []
    smote_logs = []

    fold_cache_dir = out_dir / "fold_cache"
    fold_cache_dir.mkdir(parents=True, exist_ok=True)

    for fold in folds:
        tr_idx = dev_df.index[dev_df["cv_fold"] != fold].to_numpy()
        va_idx = dev_df.index[dev_df["cv_fold"] == fold].to_numpy()
        fold_cache_file = fold_cache_dir / f"fold_{int(fold)}.json"
        if not args.smoke_test and fold_cache_file.exists():
            cached = json.loads(fold_cache_file.read_text(encoding="utf-8"))
            oof_cb[va_idx] = np.array(cached["p_cb"], dtype=float)
            oof_ebm[va_idx] = np.array(cached["p_ebm"], dtype=float)
            oof_ens[va_idx] = np.array(cached["p_ens"], dtype=float)
            cv_folds.append(cached["metrics"])
            if cached.get("smote_log"):
                smote_logs.append(cached["smote_log"])
            print(f"Part B Fold {fold} resumed from cache | Ens AUC={cached['metrics']['ensemble']['roc_auc']}", flush=True)
            continue

        tr = dev_df.loc[tr_idx].reset_index(drop=True)
        va = dev_df.loc[va_idx].reset_index(drop=True)
        X_tr, X_va, _ = fit_transform_fold(tr, va)
        y_tr, y_va = tr["target"].to_numpy(), va["target"].to_numpy()

        sm_log_entry = None
        if args.imbalance_strategy == "smotenc":
            X_fit, y_fit, sm_counts = apply_smotenc_fold(X_tr, y_tr, seed=args.seed + int(fold))
            cb_weights, ebm_sw = None, None
            sm_log_entry = {"fold": int(fold), "val_total": int(len(va)), "val_eligible": int((y_va == 1).sum()), "val_ineligible": int((y_va == 0).sum()), **sm_counts}
            smote_logs.append(sm_log_entry)
        elif args.imbalance_strategy == "class_weighted":
            X_fit, y_fit = X_tr, y_tr
            cb_weights = "Balanced"
            ebm_sw = compute_sample_weight("balanced", y_fit)
        else:
            X_fit, y_fit = X_tr, y_tr
            cb_weights, ebm_sw = None, None

        cb = CatBoostClassifier(
            iterations=cb_iters, learning_rate=0.02, depth=4, l2_leaf_reg=10.0,
            loss_function="Logloss", eval_metric="AUC", auto_class_weights=cb_weights,
            task_type="GPU", devices="0",
            random_seed=args.seed, verbose=0,
        )
        cb.fit(X_fit, y_fit, cat_features=CAT_COLS, eval_set=(X_va, y_va), early_stopping_rounds=40, verbose=False)

        ebm = ExplainableBoostingClassifier(
            interactions=2, max_bins=64, max_rounds=ebm_rounds, learning_rate=0.01,
            min_samples_leaf=5, random_state=args.seed, n_jobs=-1,
        )
        ebm.fit(X_fit, y_fit, sample_weight=ebm_sw)

        p_cb = cb.predict_proba(X_va)[:, 1]
        p_ebm = ebm.predict_proba(X_va)[:, 1]
        p_ens = 0.5 * p_cb + 0.5 * p_ebm

        oof_cb[va_idx] = p_cb
        oof_ebm[va_idx] = p_ebm
        oof_ens[va_idx] = p_ens

        fold_metric = {
            "fold": int(fold),
            "catboost": full_metrics(y_va, p_cb),
            "ebm": full_metrics(y_va, p_ebm),
            "ensemble": full_metrics(y_va, p_ens),
        }
        cv_folds.append(fold_metric)
        if not args.smoke_test:
            fold_cache_file.write_text(json.dumps({
                "p_cb": p_cb.tolist(),
                "p_ebm": p_ebm.tolist(),
                "p_ens": p_ens.tolist(),
                "metrics": fold_metric,
                "smote_log": sm_log_entry,
            }, indent=2), encoding="utf-8")
        print(f"Part B Fold {fold} done (CatBoost GPU + EBM CPU) | Ens AUC={fold_metric['ensemble']['roc_auc']} Acc={fold_metric['ensemble']['accuracy']}", flush=True)

    if args.smoke_test:
        print(json.dumps({"mode": "smoke_test", "elapsed_sec": round(time.perf_counter() - t0, 2), "folds": cv_folds}, indent=2))
        return

    # Save OOF predictions & SMOTENC fold logs
    pd.DataFrame({
        "record_id": dev_df["record_id"],
        "patient_group_id": dev_df["patient_group_id"],
        "cv_fold": dev_df["cv_fold"],
        "y_true": dev_df["target"],
        "p_catboost": oof_cb,
        "p_ebm": oof_ebm,
        "p_ensemble": oof_ens,
    }).to_csv(out_dir / "cv_oof_predictions.csv", index=False)

    if smote_logs:
        pd.DataFrame(smote_logs).to_csv(out_dir / "smotenc_fold_distributions.csv", index=False)

    # Final fit on full development set & single evaluation on locked_test
    X_dev, X_test, medians = fit_transform_fold(dev_df, test_df)
    y_dev, y_test = dev_df["target"].to_numpy(), test_df["target"].to_numpy()

    final_sm = None
    if args.imbalance_strategy == "smotenc":
        X_dev_fit, y_dev_fit, final_sm = apply_smotenc_fold(X_dev, y_dev, seed=args.seed)
        cb_weights, ebm_sw = None, None
    elif args.imbalance_strategy == "class_weighted":
        X_dev_fit, y_dev_fit = X_dev, y_dev
        cb_weights = "Balanced"
        ebm_sw = compute_sample_weight("balanced", y_dev_fit)
    else:
        X_dev_fit, y_dev_fit = X_dev, y_dev
        cb_weights, ebm_sw = None, None

    cb_final = CatBoostClassifier(
        iterations=cb_iters, learning_rate=0.02, depth=4, l2_leaf_reg=10.0,
        loss_function="Logloss", auto_class_weights=cb_weights,
        task_type="GPU", devices="0",
        random_seed=args.seed, verbose=0,
    )
    cb_final.fit(X_dev_fit, y_dev_fit, cat_features=CAT_COLS)
    cb_final.save_model(str(out_dir / "catboost_official.cbm"))

    ebm_final = ExplainableBoostingClassifier(
        interactions=2, max_bins=64, max_rounds=ebm_rounds, learning_rate=0.01,
        min_samples_leaf=5, random_state=args.seed, n_jobs=-1,
    )
    ebm_final.fit(X_dev_fit, y_dev_fit, sample_weight=ebm_sw)
    joblib.dump(ebm_final, out_dir / "ebm_official.joblib")
    joblib.dump({
        "medians": medians, "num_cols": NUM_COLS, "cat_cols": CAT_COLS,
        "feature_order": FEATURE_COLS, "imbalance_strategy": args.imbalance_strategy,
    }, out_dir / "preprocessor_official.joblib")

    # Measure inference latency on locked test (ms per sample)
    t_cb = time.perf_counter()
    p_cb = cb_final.predict_proba(X_test)[:, 1]
    cb_ms = (time.perf_counter() - t_cb) * 1000.0 / len(X_test)

    t_ebm = time.perf_counter()
    p_ebm = ebm_final.predict_proba(X_test)[:, 1]
    ebm_ms = (time.perf_counter() - t_ebm) * 1000.0 / len(X_test)

    p_ens = 0.5 * p_cb + 0.5 * p_ebm

    pd.DataFrame({
        "record_id": test_df["record_id"],
        "patient_group_id": test_df["patient_group_id"],
        "y_true": y_test,
        "p_catboost": p_cb,
        "p_ebm": p_ebm,
        "p_ensemble": p_ens,
        "pred_catboost": (p_cb >= 0.5).astype(int),
        "pred_ebm": (p_ebm >= 0.5).astype(int),
        "pred_ensemble": (p_ens >= 0.5).astype(int),
    }).to_csv(out_dir / "locked_test_predictions.csv", index=False)

    # Aggregate CV mean/std
    def agg_cv(model_key: str) -> dict:
        keys = ["accuracy", "balanced_accuracy", "precision", "recall", "f1_binary", "f1_macro", "f1_weighted", "sensitivity", "specificity", "fpr", "fnr", "roc_auc", "pr_auc"]
        return {
            k: {
                "mean": round(float(np.mean([f[model_key][k] for f in cv_folds])), 4),
                "std": round(float(np.std([f[model_key][k] for f in cv_folds], ddof=1)), 4),
            }
            for k in keys
        }

    summary = {
        "imbalance_strategy": args.imbalance_strategy,
        "num_features": len(FEATURE_COLS),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "inference_latency_ms_per_sample": {
            "catboost": round(cb_ms, 4),
            "ebm": round(ebm_ms, 4),
            "ensemble": round(cb_ms + ebm_ms, 4),
        },
        "final_dev_smotenc": final_sm,
        "cv_summary": {
            "catboost": agg_cv("catboost"),
            "ebm": agg_cv("ebm"),
            "ensemble": agg_cv("ensemble"),
        },
        "cv_oof_overall": {
            "catboost": full_metrics(dev_df["target"].to_numpy(), oof_cb),
            "ebm": full_metrics(dev_df["target"].to_numpy(), oof_ebm),
            "ensemble": full_metrics(dev_df["target"].to_numpy(), oof_ens),
        },
        "locked_test": {
            "catboost": full_metrics(y_test, p_cb),
            "ebm": full_metrics(y_test, p_ebm),
            "ensemble": full_metrics(y_test, p_ens),
        },
        "cv_folds": cv_folds,
    }
    with (out_dir / "training_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({"elapsed_sec": summary["elapsed_sec"], "locked_test": summary["locked_test"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
