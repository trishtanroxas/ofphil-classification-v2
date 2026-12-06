"""Evaluate Pretrained or Fine-Tuned SBERT on Task A (Relevance) + Multilingual Breakdown."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, roc_auc_score

from sbert_model import SBERTInterviewEncoder

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate SBERT Pipeline 2 Model")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_2/sbert_interview_config.yaml"))
    ap.add_argument("--model-path", default=None, help="Optional fine-tuned checkpoint path; defaults to pretrained model_name")
    ap.add_argument("--split", default="val", choices=["val", "test"])
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    model_ref = args.model_path or cfg["model_name"]
    enc = SBERTInterviewEncoder(model_ref, device="auto")

    df = pd.read_csv(ROOT / cfg["dataset"]["output_dir"] / "task_a_relevance.csv", dtype=str).fillna("")
    sub = df[df["split"] == args.split].reset_index(drop=True)

    t0 = time.perf_counter()
    q_embs = enc.encode(sub["question"].tolist())
    r_embs = enc.encode(sub["response"].tolist())
    elapsed = time.perf_counter() - t0
    sims = (q_embs * r_embs).sum(axis=1)

    th = float(cfg["thresholds"]["relevance_cosine_min"])
    y_true = [1 if x == "RELEVANT" else 0 for x in sub["relevance_label"]]
    y_pred = [1 if s >= th else 0 for s in sims]

    per_lang = {}
    for lang in sorted(sub["language"].unique()):
        m = sub["language"] == lang
        yt = [y_true[i] for i in range(len(sub)) if m.iloc[i]]
        yp = [y_pred[i] for i in range(len(sub)) if m.iloc[i]]
        per_lang[lang] = {"n": len(yt), "accuracy": round(float(accuracy_score(yt, yp)), 4), "macro_f1": round(float(f1_score(yt, yp, average="macro", zero_division=0)), 4)}

    res = {
        "model": model_ref,
        "split": args.split,
        "n": len(sub),
        "threshold": th,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, sims)), 4) if len(set(y_true)) > 1 else None,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
        "avg_latency_ms": round(elapsed / max(1, len(sub)) * 1000.0, 2),
        "per_language": per_lang,
    }
    rep_dir = ROOT / cfg["outputs"]["report_dir"]
    rep_dir.mkdir(parents=True, exist_ok=True)
    tag = "finetuned" if args.model_path else "pretrained"
    (rep_dir / f"sbert_eval_{tag}_{args.split}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
