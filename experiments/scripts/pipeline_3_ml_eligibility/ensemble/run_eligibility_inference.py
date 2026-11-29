"""
Pipeline 3 — ML Eligibility Inference CLI (LR + CatBoost + EBM + Equal Soft Voting Ensemble).
Loads saved joblib checkpoints and runs inference on a sample row from ofphil_authentic_patients.csv.

Usage:
  python experiments/scripts/pipeline_3_ml_eligibility/ensemble/run_eligibility_inference.py --row-index 0
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline 3 Eligibility Ensemble Inference CLI")
    parser.add_argument("--row-index", type=int, default=0, help="Row index in ofphil_authentic_patients.csv")
    args = parser.parse_args()

    schema = json.loads((ROOT / "models/phase_05/phase05_split_and_schema.json").read_text(encoding="utf-8"))
    feature_cols = schema["feature_cols"]
    df = pd.read_csv(ROOT / "data/processed/tabular/ofphil_authentic_patients.csv")
    row_df = df.iloc[[args.row_index]][feature_cols]

    models_map = {
        "CatBoost": ROOT / "models/trained/gradient_boosting/catboost_model.joblib",
        "EBM": ROOT / "models/trained/interpretable/ebm_model.joblib",
    }

    probs = {}
    for name, path in models_map.items():
        clf = joblib.load(path)
        probs[name] = round(float(clf.predict_proba(row_df)[0, 1]), 4)

    ens_prob = round(float(np.mean(list(probs.values()))), 4)
    result = {
        "row_index": args.row_index,
        "n_predictors": len(feature_cols),
        "model_probabilities": probs,
        "equal_soft_voting_probability": ens_prob,
        "predicted_class": "ELIGIBLE" if ens_prob >= 0.5 else "INELIGIBLE",
        "note": "Decision support only; final determination requires licensed MSW review.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
