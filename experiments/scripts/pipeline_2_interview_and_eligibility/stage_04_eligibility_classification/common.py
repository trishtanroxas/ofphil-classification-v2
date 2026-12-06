"""
Pipeline 3 — Common Utilities, Validation, Leakage Checks & Metrics.
Primary Experiment: Synthetic-Augmented Machine Learning Model Evaluation.
"""
import json
import logging
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
CONFIG_PATH = PROJECT_ROOT / "experiments" / "configs" / "pipeline_3" / "pipeline_3_config.yaml"
REPORT_DIR = PROJECT_ROOT / "experiments" / "reports" / "pipeline_3"
VIZ_DIR = REPORT_DIR / "visualizations"


def get_logger(name: str = "pipeline_3") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


@contextmanager
def timed_stage(logger: logging.Logger, label: str):
    t0 = time.perf_counter()
    logger.info(f"START: {label}")
    try:
        yield
    finally:
        logger.info(f"END: {label} ({time.perf_counter() - t0:.2f}s)")


def load_config(path: Path = CONFIG_PATH) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def set_deterministic_seed(seed: int = 42) -> None:
    np.random.seed(seed)


def encode_eligibility(series: pd.Series) -> np.ndarray:
    vals = series.astype(str).str.strip().str.upper()
    unknown = set(vals.unique()) - {"ELIGIBLE", "INELIGIBLE"}
    if unknown:
        raise ValueError(f"Unexpected eligibility labels found: {sorted(unknown)}")
    return (vals == "ELIGIBLE").astype(int).values


def validate_feature_schema(df: pd.DataFrame, feature_cols: List[str], dataset_name: str) -> None:
    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        raise ValueError(f"[{dataset_name}] Missing required feature columns: {missing}")


def verify_group_containment(
    auth_train_df: pd.DataFrame,
    auth_test_df: pd.DataFrame,
    syn_train_df: pd.DataFrame,
    cv_folds: List[Dict[str, Any]],
) -> Dict[str, Any]:
    test_pids = set(auth_test_df["charity_patient_no"].dropna().astype(str))
    train_pids = set(auth_train_df["charity_patient_no"].dropna().astype(str))
    syn_pids = set(syn_train_df["charity_patient_no"].dropna().astype(str))

    auth_overlap = len(train_pids & test_pids)
    syn_test_overlap = len(syn_pids & test_pids)

    fold_audit = []
    for i, fold in enumerate(cv_folds):
        tr_idx = fold["train_indices"]
        va_idx = fold["val_indices"]
        tr_p = set(auth_train_df.iloc[tr_idx]["charity_patient_no"].dropna().astype(str))
        va_p = set(auth_train_df.iloc[va_idx]["charity_patient_no"].dropna().astype(str))
        syn_allowed = syn_train_df[~syn_train_df["charity_patient_no"].astype(str).isin(va_p | test_pids)]
        fold_audit.append({
            "fold": i + 1,
            "auth_train_n": int(len(tr_idx)),
            "auth_val_n": int(len(va_idx)),
            "auth_train_val_overlap": int(len(tr_p & va_p)),
            "syn_allowed_train_n": int(len(syn_allowed)),
            "syn_excluded_val_group_n": int(len(syn_train_df) - len(syn_allowed)),
            "test_leakage_n": int(len((tr_p | va_p) & test_pids)),
        })

    ok = (
        auth_overlap == 0
        and syn_test_overlap == 0
        and all(f["auth_train_val_overlap"] == 0 and f["test_leakage_n"] == 0 for f in fold_audit)
    )
    return {
        "auth_train_vs_test_overlap": auth_overlap,
        "syn_vs_test_overlap": syn_test_overlap,
        "strict_containment_verified": ok,
        "folds": fold_audit,
    }


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(y_true[mask].mean() - y_prob[mask].mean())
    return round(float(ece), 4)


def compute_classification_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    rep = classification_report(
        y_true, y_pred, labels=[0, 1], target_names=["INELIGIBLE", "ELIGIBLE"],
        output_dict=True, zero_division=0,
    )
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
        "confusion_matrix_labels": ["INELIGIBLE", "ELIGIBLE"],
        "confusion_matrix": cm.tolist(),
        "class_metrics": {
            cls: {
                "precision": round(float(rep[cls]["precision"]), 4),
                "recall": round(float(rep[cls]["recall"]), 4),
                "f1": round(float(rep[cls]["f1-score"]), 4),
                "support": int(rep[cls]["support"]),
            }
            for cls in ("INELIGIBLE", "ELIGIBLE")
        },
    }
