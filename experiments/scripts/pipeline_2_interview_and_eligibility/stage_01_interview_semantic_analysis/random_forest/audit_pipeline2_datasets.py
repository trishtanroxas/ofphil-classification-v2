"""
Pipeline 2 Comprehensive Dataset Inventory, Ground-Truth Label Verification,
and Data Leakage / Synthetic Template Audit.
"""
import glob
import json
import os
import hashlib
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = ROOT / "experiments" / "reports" / "pipeline_2" / "sbert_rf"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def check_packages():
    pkgs = {}
    for pkg in [
        "sklearn",
        "sentence_transformers",
        "torch",
        "shap",
        "matplotlib",
        "seaborn",
        "nbformat",
        "nbconvert",
        "joblib",
        "scipy",
    ]:
        try:
            m = __import__(pkg)
            pkgs[pkg] = getattr(m, "__version__", "installed")
        except Exception as e:
            pkgs[pkg] = f"MISSING: {e}"
    return pkgs


def inspect_csv(path: Path):
    df = pd.read_csv(path)
    info = {
        "file": str(path.relative_to(ROOT)),
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_cells": int(df.isna().sum().sum()),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "value_counts": {},
    }
    for col in df.columns:
        nunique = int(df[col].nunique(dropna=False))
        if nunique <= 15:
            info["value_counts"][col] = {
                str(k): int(v) for k, v in df[col].value_counts(dropna=False).items()
            }
        else:
            info["value_counts"][col] = f"{nunique} unique values"
    return df, info


def normalize_text(s):
    if pd.isna(s):
        return ""
    return " ".join(str(s).strip().lower().split())


def main():
    pkgs = check_packages()
    print("=== PYTHON ENVIRONMENT ===")
    for k, v in pkgs.items():
        print(f"  {k}: {v}")

    inventory = {"environment": pkgs, "datasets": {}}

    # 1. Inspect all CSVs in data/processed/pipeline_2_sbert
    sbert_dfs = {}
    print("\n=== data/processed/pipeline_2_sbert ===")
    for p in sorted((ROOT / "data" / "processed" / "pipeline_2_sbert").glob("*.csv")):
        df, info = inspect_csv(p)
        sbert_dfs[p.name] = df
        inventory["datasets"][p.name] = info
        print(f"\n[{p.name}] rows={info['rows']}, dup={info['exact_duplicate_rows']}, cols={info['columns']}")
        for col, vc in info["value_counts"].items():
            if isinstance(vc, dict):
                print(f"  {col}: {vc}")
            else:
                print(f"  {col}: {vc}")

    # 2. Inspect data/processed/pipeline_2_interview_llm CSVs and raw CSV
    print("\n=== data/processed/pipeline_2_interview_llm & raw ===")
    other_paths = [
        ROOT / "data" / "processed" / "pipeline_2_interview_llm" / "interview_qna_benchmark_v2.csv",
        ROOT / "data" / "processed" / "pipeline_2_interview_llm" / "interview_qna_benchmark_grouped.csv",
        ROOT / "data" / "processed" / "pipeline_2_interview_llm" / "ofphil_interview_pii_masked.csv",
        ROOT / "data" / "raw" / "tabular" / "samples" / "interview-qna-dataset.csv",
    ]
    for p in other_paths:
        if p.exists():
            df, info = inspect_csv(p)
            inventory["datasets"][p.name] = info
            print(f"\n[{p.name}] rows={info['rows']}, dup={info['exact_duplicate_rows']}, cols={info['columns']}")
            for col, vc in info["value_counts"].items():
                if isinstance(vc, dict) and len(vc) <= 10:
                    print(f"  {col}: {vc}")

    # 3. Leakage & overlap check across train_v3_balanced, val_v3_balanced_48, locked_eval_balanced_108, task_a_relevance
    print("\n=== LEAKAGE & OVERLAP AUDIT ===")
    splits = {}
    for name in ["train_v3_balanced.csv", "val_v3_balanced_48.csv", "locked_eval_balanced_108.csv", "task_a_relevance.csv"]:
        if name in sbert_dfs:
            df = sbert_dfs[name]
            ans_col = "answer" if "answer" in df.columns else ("response" if "response" in df.columns else None)
            q_col = "question" if "question" in df.columns else None
            if ans_col:
                ans_set = set(df[ans_col].map(normalize_text)) - {""}
                pair_set = set(zip(df[q_col].map(normalize_text), df[ans_col].map(normalize_text))) if q_col else set()
                splits[name] = {
                    "rows": len(df),
                    "unique_answers": len(ans_set),
                    "ans_set": ans_set,
                    "pair_set": pair_set,
                }
                print(f"  {name}: rows={len(df)}, unique_answers={len(ans_set)}, unique_pairs={len(pair_set)}")

    overlap_report = {}
    names = list(splits.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            ans_ov = len(splits[a]["ans_set"] & splits[b]["ans_set"])
            pair_ov = len(splits[a]["pair_set"] & splits[b]["pair_set"])
            key = f"{a} vs {b}"
            overlap_report[key] = {"answer_overlap": ans_ov, "pair_overlap": pair_ov}
            print(f"  OVERLAP {key}: answers={ans_ov}, pairs={pair_ov}")

    inventory["leakage_audit"] = overlap_report

    out_path = OUT_DIR / "dataset_inventory_and_audit.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(inventory, f, indent=2)
    print(f"\nSaved audit JSON to {out_path}")


if __name__ == "__main__":
    main()
