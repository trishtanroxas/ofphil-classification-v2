"""Validate prepared SBERT datasets (missing values, labels, distributions, PII check)."""
from __future__ import annotations

import json
import re
from pathlib import Path
import pandas as pd

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
DATA_DIR = ROOT / "data/processed/pipeline_2_sbert"
REP_DIR = ROOT / "experiments/reports/pipeline_2/sbert"
REP_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    report = {}
    for fn in ["task_a_relevance.csv", "task_b_categorization.csv", "task_d_extraction.csv"]:
        df = pd.read_csv(DATA_DIR / fn, dtype=str).fillna("")
        empty_resp = int((df["response"].str.strip() == "").sum())
        email_hits = int(df["response"].str.contains(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", regex=True).sum())
        report[fn] = {
            "rows": len(df),
            "empty_responses": empty_resp,
            "splits": df["split"].value_counts().to_dict(),
            "languages": df["language"].value_counts().to_dict(),
            "email_pii_hits": email_hits,
        }
    (REP_DIR / "sbert_dataset_validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
