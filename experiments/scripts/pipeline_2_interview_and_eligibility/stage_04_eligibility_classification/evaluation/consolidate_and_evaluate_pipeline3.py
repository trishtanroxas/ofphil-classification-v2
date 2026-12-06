"""
Pipeline 3 — Consolidated Primary Experiment:
Synthetic-Augmented Machine Learning Model Evaluation

Strict safeguards:
- Preserves all original datasets, checkpoints, and historical reports.
- Deduplicates exact synthetic duplicates within training-eligible synthetic pool only.
- Verifies strict patient-group containment across all 10 StratifiedGroupKFold folds
  and the 24 authentic-only held-out test patients.
- Verifies CatBoost & EBM checkpoint provenance and schema compatibility.
- Does NOT retrain models or fabricate metrics.
- Reports CV/OOF results and Authentic-Only Held-Out Test results strictly separately.
"""
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    average_precision_score,
    roc_auc_score,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
AUTH_CSV = PROJECT_ROOT / "data" / "processed" / "tabular" / "ofphil_authentic_patients.csv"
SYN_CSV = PROJECT_ROOT / "data" / "processed" / "tabular" / "ofphil_synthetic_augmentation.csv"
SYN_DEDUP_CSV = PROJECT_ROOT / "data" / "processed" / "tabular" / "ofphil_synthetic_train_eligible_dedup.csv"
SPLIT_JSON = PROJECT_ROOT / "models" / "phase_05" / "phase05_split_and_schema.json"

CB_CKPT = PROJECT_ROOT / "models" / "trained" / "gradient_boosting" / "catboost_model.joblib"
EBM_CKPT = PROJECT_ROOT / "models" / "trained" / "interpretable" / "ebm_model.joblib"
CB_OOF = PROJECT_ROOT / "models" / "phase_05" / "cb_oof_probs.npy"
EBM_OOF = PROJECT_ROOT / "models" / "phase_05" / "ebm_oof_probs.npy"

OUT_DIR = PROJECT_ROOT / "experiments" / "reports" / "pipeline_3"
ARCHIVE_DIR = OUT_DIR / "archive_historical_tracks"
OUT_DIR.mkdir(parents=True, exist_ok=True)
ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            acc = y_true[mask].mean()
            conf = y_prob[mask].mean()
            ece += (mask.sum() / n) * abs(acc - conf)
    return round(float(ece), 4)


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    rep = classification_report(y_true, y_pred, labels=[0, 1], target_names=["INELIGIBLE", "ELIGIBLE"], output_dict=True, zero_division=0)
    auc = round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else None
    ap = round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else None
    return {
        "n_samples": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "roc_auc": auc,
        "pr_auc": ap,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece_10bin": compute_ece(y_true, y_prob, n_bins=10),
        "confusion_matrix_labels": ["INELIGIBLE (0)", "ELIGIBLE (1)"],
        "confusion_matrix": cm.tolist(),
        "class_metrics": {
            "INELIGIBLE": {
                "precision": round(float(rep["INELIGIBLE"]["precision"]), 4),
                "recall": round(float(rep["INELIGIBLE"]["recall"]), 4),
                "f1": round(float(rep["INELIGIBLE"]["f1-score"]), 4),
                "support": int(rep["INELIGIBLE"]["support"]),
            },
            "ELIGIBLE": {
                "precision": round(float(rep["ELIGIBLE"]["precision"]), 4),
                "recall": round(float(rep["ELIGIBLE"]["recall"]), 4),
                "f1": round(float(rep["ELIGIBLE"]["f1-score"]), 4),
                "support": int(rep["ELIGIBLE"]["support"]),
            },
        },
    }


def main():
    # 1. Archive historical Track A/B report (copy, preserving original)
    hist_src = PROJECT_ROOT / "reports" / "experiments_audit" / "experiments_model_configuration_audit.md"
    if hist_src.exists():
        shutil.copy2(hist_src, ARCHIVE_DIR / hist_src.name)

    # 2. Load datasets and split metadata (read-only)
    auth = pd.read_csv(AUTH_CSV)
    syn = pd.read_csv(SYN_CSV)
    meta = json.loads(SPLIT_JSON.read_text(encoding="utf-8"))

    auth_train_idx = meta["auth_train_indices"]
    auth_test_idx = meta["auth_test_indices"]
    syn_train_idx = meta["syn_train_indices"]
    feature_cols = meta["feature_cols"]
    num_cols = meta["num_cols"]
    cat_cols = meta["cat_cols"]
    cv_folds = meta["cv_folds"]

    auth_train_df = auth.iloc[auth_train_idx].copy()
    auth_test_df = auth.iloc[auth_test_idx].copy()
    syn_train_raw = syn.iloc[syn_train_idx].copy()

    # 3. Deduplicate exact duplicate synthetic records within training-eligible pool
    dup_mask = syn_train_raw.duplicated(keep="first")
    removed_syn_indices = syn_train_raw.index[dup_mask].tolist()
    syn_train_dedup = syn_train_raw[~dup_mask].copy()
    syn_train_dedup.to_csv(SYN_DEDUP_CSV, index=False)

    dedup_log = {
        "original_synthetic_total": int(len(syn)),
        "training_eligible_synthetic_before_dedup": int(len(syn_train_raw)),
        "exact_duplicates_removed": int(len(removed_syn_indices)),
        "training_eligible_synthetic_after_dedup": int(len(syn_train_dedup)),
        "removed_original_row_indices": removed_syn_indices,
        "output_file": "data/processed/tabular/ofphil_synthetic_train_eligible_dedup.csv",
    }
    (OUT_DIR / "synthetic_deduplication_log.json").write_text(json.dumps(dedup_log, indent=2), encoding="utf-8")

    # 4. Strict patient-group containment audit
    test_patient_ids = set(auth_test_df["charity_patient_no"].dropna().astype(str))
    train_patient_ids = set(auth_train_df["charity_patient_no"].dropna().astype(str))
    syn_dedup_patient_ids = set(syn_train_dedup["charity_patient_no"].dropna().astype(str))

    auth_train_test_overlap = len(train_patient_ids & test_patient_ids)
    syn_test_overlap = len(syn_dedup_patient_ids & test_patient_ids)

    fold_containment = []
    for f_idx, fold in enumerate(cv_folds):
        tr_rel = fold["train_indices"] if isinstance(fold, dict) else fold[0]
        va_rel = fold["val_indices"] if isinstance(fold, dict) else fold[1]
        tr_pids = set(auth_train_df.iloc[tr_rel]["charity_patient_no"].dropna().astype(str))
        va_pids = set(auth_train_df.iloc[va_rel]["charity_patient_no"].dropna().astype(str))
        syn_allowed = syn_train_dedup[~syn_train_dedup["charity_patient_no"].astype(str).isin(va_pids | test_patient_ids)]
        syn_excluded_val = len(syn_train_dedup) - len(syn_allowed)
        fold_containment.append({
            "fold": f_idx + 1,
            "auth_train_n": int(len(tr_rel)),
            "auth_val_n": int(len(va_rel)),
            "auth_train_val_patient_overlap": int(len(tr_pids & va_pids)),
            "syn_allowed_train_n": int(len(syn_allowed)),
            "syn_excluded_due_to_val_group": int(syn_excluded_val),
            "test_patient_leakage": int(len((tr_pids | va_pids) & test_patient_ids)),
        })

    integrity_audit = {
        "authentic_total": int(len(auth)),
        "authentic_train_dev": int(len(auth_train_df)),
        "authentic_held_out_test": int(len(auth_test_df)),
        "synthetic_total": int(len(syn)),
        "synthetic_train_eligible_dedup": int(len(syn_train_dedup)),
        "feature_count": int(len(feature_cols)),
        "auth_train_vs_test_patient_overlap": auth_train_test_overlap,
        "syn_dedup_vs_test_patient_overlap": syn_test_overlap,
        "strict_containment_verified": (
            auth_train_test_overlap == 0
            and syn_test_overlap == 0
            and all(fc["auth_train_val_patient_overlap"] == 0 and fc["test_patient_leakage"] == 0 for fc in fold_containment)
        ),
        "fold_containment": fold_containment,
    }
    (OUT_DIR / "data_integrity_and_leakage_audit.json").write_text(json.dumps(integrity_audit, indent=2), encoding="utf-8")

    # 5. Checkpoint provenance & schema verification
    cb_model = joblib.load(CB_CKPT)
    ebm_model = joblib.load(EBM_CKPT)
    cb_oof_probs = np.load(CB_OOF)
    ebm_oof_probs = np.load(EBM_OOF)

    # Check feature names compatibility
    cb_feats = list(getattr(cb_model, "feature_names_", []))
    ebm_feats = list(getattr(ebm_model, "feature_names_in_", []))
    provenance = {
        "catboost": {
            "checkpoint": str(CB_CKPT.relative_to(PROJECT_ROOT)),
            "type": type(cb_model).__name__,
            "oof_shape": list(cb_oof_probs.shape),
            "feature_count_match": (len(cb_feats) == len(feature_cols)) if cb_feats else "UNKNOWN",
            "exact_feature_order_match": (cb_feats == feature_cols) if cb_feats else "UNKNOWN",
        },
        "ebm": {
            "checkpoint": str(EBM_CKPT.relative_to(PROJECT_ROOT)),
            "type": type(ebm_model).__name__,
            "oof_shape": list(ebm_oof_probs.shape),
            "feature_count_match": (len(ebm_feats) == len(feature_cols)) if ebm_feats else "UNKNOWN",
            "exact_feature_order_match": (ebm_feats == feature_cols) if ebm_feats else "UNKNOWN",
        },
    }

    # 6. Stratified Group Cross-Validation (OOF + per-fold) — Authentic-Only Validation
    y_train_dev = (auth_train_df["eligibility"].astype(str).str.upper() == "ELIGIBLE").astype(int).values
    ens_oof_probs = 0.5 * cb_oof_probs + 0.5 * ebm_oof_probs

    oof_results = {
        "CatBoost": compute_metrics(y_train_dev, cb_oof_probs),
        "EBM": compute_metrics(y_train_dev, ebm_oof_probs),
        "Equal_Soft_Voting_Ensemble": compute_metrics(y_train_dev, ens_oof_probs),
    }

    fold_rows = []
    for model_name, probs in [("CatBoost", cb_oof_probs), ("EBM", ebm_oof_probs), ("Equal_Soft_Voting_Ensemble", ens_oof_probs)]:
        for f_idx, fold in enumerate(cv_folds):
            va_rel = fold["val_indices"] if isinstance(fold, dict) else fold[1]
            m = compute_metrics(y_train_dev[va_rel], probs[va_rel])
            fold_rows.append({
                "model": model_name,
                "fold": f_idx + 1,
                "n_val": m["n_samples"],
                "accuracy": m["accuracy"],
                "macro_f1": m["macro_f1"],
                "roc_auc": m["roc_auc"],
                "pr_auc": m["pr_auc"],
                "brier_score": m["brier_score"],
            })
    fold_df = pd.DataFrame(fold_rows)
    fold_df.to_csv(OUT_DIR / "fold_level_performance_summary.csv", index=False)

    cv_mean_std = {}
    for model_name, grp in fold_df.groupby("model"):
        cv_mean_std[model_name] = {
            col: {
                "mean": round(float(grp[col].mean()), 4),
                "std": round(float(grp[col].std(ddof=1)), 4),
            }
            for col in ["accuracy", "macro_f1", "roc_auc", "pr_auc", "brier_score"]
        }

    # 7. Authentic-Only Held-Out Test Evaluation (24 untouched authentic patients)
    # Pass raw feature_cols directly so each fitted Pipeline's internal ColumnTransformer
    # performs the exact same imputation and encoding used during training.
    y_test = (auth_test_df["eligibility"].astype(str).str.upper() == "ELIGIBLE").astype(int).values
    X_test_cb = auth_test_df[feature_cols].copy()

    test_results = {}
    try:
        cb_test_probs = cb_model.predict_proba(X_test_cb)[:, 1]
        test_results["CatBoost"] = compute_metrics(y_test, cb_test_probs)
    except Exception as exc:
        cb_test_probs = None
        test_results["CatBoost"] = {"status": "NOT EVALUATED", "reason": f"{type(exc).__name__}: {exc}"}

    try:
        ebm_test_probs = ebm_model.predict_proba(X_test_cb)[:, 1]
        test_results["EBM"] = compute_metrics(y_test, ebm_test_probs)
    except Exception as exc:
        ebm_test_probs = None
        test_results["EBM"] = {"status": "NOT EVALUATED", "reason": f"{type(exc).__name__}: {exc}"}

    if cb_test_probs is not None and ebm_test_probs is not None:
        ens_test_probs = 0.5 * cb_test_probs + 0.5 * ebm_test_probs
        test_results["Equal_Soft_Voting_Ensemble"] = compute_metrics(y_test, ens_test_probs)
    else:
        test_results["Equal_Soft_Voting_Ensemble"] = {"status": "NOT EVALUATED", "reason": "One or more member models could not be evaluated."}

    full_summary = {
        "experiment_title": "Synthetic-Augmented Machine Learning Model Evaluation",
        "pipeline": "pipeline_3_ml_eligibility",
        "retrained": False,
        "checkpoint_provenance": provenance,
        "data_integrity": integrity_audit,
        "synthetic_deduplication": dedup_log,
        "stratified_group_cv_mean_std": cv_mean_std,
        "stratified_group_cv_oof": oof_results,
        "authentic_only_held_out_test": test_results,
    }
    (OUT_DIR / "synthetic_augmented_ml_evaluation.json").write_text(json.dumps(full_summary, indent=2), encoding="utf-8")

    print("PROVENANCE:", json.dumps(provenance, indent=2))
    print("INTEGRITY:", integrity_audit["strict_containment_verified"], "| dedup removed:", dedup_log["exact_duplicates_removed"])
    print("OOF ENSEMBLE:", json.dumps(oof_results["Equal_Soft_Voting_Ensemble"], indent=2))
    print("TEST ENSEMBLE:", json.dumps(test_results["Equal_Soft_Voting_Ensemble"], indent=2))


if __name__ == "__main__":
    main()
