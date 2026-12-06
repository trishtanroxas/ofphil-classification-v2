"""
Pipeline 3 — Reproducible 10-Fold Stratified Group CV Training Script.
Models: CatBoost, Explainable Boosting Machine (EBM), Equal Soft Voting Ensemble.

NOTE: This script is provided for controlled, explicitly approved retraining only.
      It NEVER overwrites existing checkpoints unless --output-dir is explicitly specified.
"""
import argparse
import json
from datetime import datetime
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from common import (
    PROJECT_ROOT,
    compute_classification_metrics,
    encode_eligibility,
    get_logger,
    load_config,
    set_deterministic_seed,
    timed_stage,
    validate_feature_schema,
    verify_group_containment,
)

logger = get_logger("pipeline_3.train_cv")


def build_preprocessor(num_cols, cat_cols) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
            ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cat_cols),
        ],
        remainder="drop",
    )


def build_catboost(cfg: dict, seed: int, num_cols, cat_cols) -> Pipeline:
    cb_cfg = cfg["active_models"]["catboost"]
    clf = CatBoostClassifier(
        iterations=cb_cfg["iterations"],
        depth=cb_cfg["depth"],
        learning_rate=cb_cfg["learning_rate"],
        l2_leaf_reg=cb_cfg["l2_leaf_reg"],
        auto_class_weights=cb_cfg["auto_class_weights"],
        random_seed=seed,
        verbose=0,
    )
    return Pipeline([("prep", build_preprocessor(num_cols, cat_cols)), ("clf", clf)])


def build_ebm(cfg: dict, seed: int, num_cols, cat_cols) -> Pipeline:
    ebm_cfg = cfg["active_models"]["ebm"]
    clf = ExplainableBoostingClassifier(
        learning_rate=ebm_cfg["learning_rate"],
        max_leaves=ebm_cfg["max_leaves"],
        interactions=ebm_cfg["interactions"],
        outer_bags=ebm_cfg["outer_bags"],
        early_stopping_rounds=ebm_cfg["early_stopping_rounds"],
        random_state=seed,
    )
    return Pipeline([("prep", build_preprocessor(num_cols, cat_cols)), ("clf", clf)])


def run_cv_training(output_dir: Path) -> None:
    cfg = load_config()
    seed = int(cfg["data"]["random_seed"])
    set_deterministic_seed(seed)

    auth = pd.read_csv(PROJECT_ROOT / cfg["data"]["authentic_patients_csv"])
    syn_dedup = pd.read_csv(PROJECT_ROOT / cfg["data"]["synthetic_train_eligible_dedup_csv"])
    meta = json.loads((PROJECT_ROOT / cfg["data"]["split_and_schema_json"]).read_text(encoding="utf-8"))

    feature_cols, num_cols, cat_cols = meta["feature_cols"], meta["num_cols"], meta["cat_cols"]
    validate_feature_schema(auth, feature_cols, "Authentic")
    validate_feature_schema(syn_dedup, feature_cols, "SyntheticDedup")

    auth_train = auth.iloc[meta["auth_train_indices"]].copy().reset_index(drop=True)
    auth_test = auth.iloc[meta["auth_test_indices"]].copy().reset_index(drop=True)
    containment = verify_group_containment(auth_train, auth_test, syn_dedup, meta["cv_folds"])
    if not containment["strict_containment_verified"]:
        raise RuntimeError("Containment check failed; aborting training.")

    y_train_dev = encode_eligibility(auth_train["eligibility"])
    test_pids = set(auth_test["charity_patient_no"].dropna().astype(str))

    cb_oof = np.zeros(len(auth_train), dtype=float)
    ebm_oof = np.zeros(len(auth_train), dtype=float)

    with timed_stage(logger, "10-Fold StratifiedGroupKFold training"):
        for fold in meta["cv_folds"]:
            tr_idx, va_idx = fold["train_indices"], fold["val_indices"]
            va_pids = set(auth_train.iloc[va_idx]["charity_patient_no"].dropna().astype(str))
            syn_fold = syn_dedup[~syn_dedup["charity_patient_no"].astype(str).isin(va_pids | test_pids)]

            X_tr = pd.concat([auth_train.iloc[tr_idx][feature_cols], syn_fold[feature_cols]], ignore_index=True)
            y_tr = np.concatenate([y_train_dev[tr_idx], encode_eligibility(syn_fold["eligibility"])])
            X_va = auth_train.iloc[va_idx][feature_cols]

            cb = build_catboost(cfg, seed, num_cols, cat_cols)
            cb.fit(X_tr, y_tr)
            cb_oof[va_idx] = cb.predict_proba(X_va)[:, 1]

            ebm = build_ebm(cfg, seed, num_cols, cat_cols)
            ebm.fit(X_tr, y_tr)
            ebm_oof[va_idx] = ebm.predict_proba(X_va)[:, 1]

    output_dir.mkdir(parents=True, exist_ok=True)
    np.save(output_dir / "cb_oof_probs.npy", cb_oof)
    np.save(output_dir / "ebm_oof_probs.npy", ebm_oof)

    # Fit full synthetic-augmented training models (strictly excluding held-out test patients)
    X_full = pd.concat([auth_train[feature_cols], syn_dedup[feature_cols]], ignore_index=True)
    y_full = np.concatenate([y_train_dev, encode_eligibility(syn_dedup["eligibility"])])

    cb_full = build_catboost(cfg, seed, num_cols, cat_cols).fit(X_full, y_full)
    ebm_full = build_ebm(cfg, seed, num_cols, cat_cols).fit(X_full, y_full)

    joblib.dump(cb_full, output_dir / "catboost_model.joblib")
    joblib.dump(ebm_full, output_dir / "ebm_model.joblib")

    provenance = {
        "timestamp": datetime.now().isoformat(),
        "seed": seed,
        "n_auth_train": int(len(auth_train)),
        "n_syn_train_dedup": int(len(syn_dedup)),
        "n_features": int(len(feature_cols)),
        "oof_ensemble_metrics": compute_classification_metrics(y_train_dev, 0.5 * cb_oof + 0.5 * ebm_oof),
    }
    (output_dir / "checkpoint_provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    logger.info(f"Saved new checkpoints & provenance to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline 3 Controlled CV Training")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory for new checkpoints (never overwrites existing)")
    args = parser.parse_args()
    run_cv_training(args.output_dir)
