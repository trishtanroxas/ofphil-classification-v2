"""
Pipeline 3 — Brier Score & Calibration Curve Evaluation (OOF Authentic Cohort).

Computes fair-comparison probabilistic & classification metrics across:
  - Logistic Regression
  - CatBoost
  - Explainable Boosting Machine (EBM)
  - Equal Soft Voting Ensemble

Uses saved 10-fold StratifiedGroupKFold OOF probabilities (models/phase_05/*_oof_probs.npy)
on the exact same evaluation observations without touching the held-out test set.

Outputs:
  - experiments/reports/evaluation/pipeline3_brier_calibration_summary.json
  - experiments/reports/evaluation/pipeline3_brier_calibration_table.csv
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def find_project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "data").is_dir() and (parent / "models").is_dir():
            return parent
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
OUT_DIR = ROOT / "experiments" / "reports" / "evaluation"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    return float(np.mean((y_prob - y_true) ** 2))


def main() -> None:
    schema_path = ROOT / "models" / "phase_05" / "phase05_split_and_schema.json"
    auth_csv = ROOT / "data" / "processed" / "tabular" / "ofphil_authentic_patients.csv"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    train_idx = schema["auth_train_indices"]
    auth_df = pd.read_csv(auth_csv).iloc[train_idx].reset_index(drop=True)
    target_col = next((c for c in ("eligibility_target", "eligibility", "target", "is_eligible") if c in auth_df.columns), auth_df.columns[-1])
    y_raw = auth_df[target_col]
    if pd.api.types.is_string_dtype(y_raw) or y_raw.dtype == object:
        y_true = (y_raw.astype(str).str.upper().str.strip().isin(["ELIGIBLE", "1", "TRUE", "YES"])).astype(int).to_numpy()
    else:
        y_true = y_raw.astype(int).to_numpy()

    cb_probs = np.asarray(np.load(ROOT / "models/phase_05/cb_oof_probs.npy"), dtype=float).ravel()
    ebm_probs = np.asarray(np.load(ROOT / "models/phase_05/ebm_oof_probs.npy"), dtype=float).ravel()
    ens_probs = 0.5 * (cb_probs + ebm_probs)

    prob_arrays = {
        "CatBoost": cb_probs,
        "EBM": ebm_probs,
        "Equal Soft Voting Ensemble (CatBoost + EBM)": ens_probs,
    }

    rows: List[Dict[str, Any]] = []
    calibration_curves: Dict[str, Any] = {}

    for model_name, probs in prob_arrays.items():
        if len(probs) != len(y_true):
            raise ValueError(f"Length mismatch for {model_name}: probs={len(probs)} vs y_true={len(y_true)}")
        preds = (probs >= 0.5).astype(int)
        bs = brier_score(y_true, probs)
        prob_true, prob_pred = calibration_curve(y_true, probs, n_bins=5, strategy="quantile")
        calibration_curves[model_name] = {
            "bin_mean_predicted_prob": [round(float(x), 4) for x in prob_pred],
            "bin_fraction_of_positives": [round(float(x), 4) for x in prob_true],
        }
        rows.append({
            "model": model_name,
            "n_samples": int(len(y_true)),
            "accuracy": round(float(accuracy_score(y_true, preds)), 4),
            "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
            "f1": round(float(f1_score(y_true, preds, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
            "pr_auc": round(float(average_precision_score(y_true, probs)), 4),
            "brier_score": round(bs, 6),
            "confusion_matrix": confusion_matrix(y_true, preds).tolist(),
        })

    out_csv = OUT_DIR / "pipeline3_brier_calibration_table.csv"
    out_json = OUT_DIR / "pipeline3_brier_calibration_summary.json"
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    payload = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "evaluation_set": "10-Fold StratifiedGroupKFold OOF (Authentic Train/Dev Cohort; Held-out Test Untouched)",
        "brier_formula": "mean((predicted_probability - actual_label) ** 2)",
        "metrics": rows,
        "calibration_curves": calibration_curves,
    }
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(pd.DataFrame(rows).drop(columns=["confusion_matrix"]).to_string(index=False))
    print(f"\n[OK] Saved Brier & calibration reports to:\n  - {out_csv}\n  - {out_json}")


if __name__ == "__main__":
    main()
