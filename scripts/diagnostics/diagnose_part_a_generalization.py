"""
OFPHIL Pipeline 2 Part A — Focused Generalization, Shortcut-Learning & Regularization Diagnostics.

Runs STRICTLY on development data (part_a_interview_v2_dedup, N=1,013, 10-fold template-family CV):
1. Frozen multilingual SBERT embeddings (fast, zero fine-tuning overfitting)
2. Compares full 1,537-dim pair features [u, v, |u-v|, u*v, cos] vs interaction-only 769-dim [|u-v|, u*v, cos]
3. Stronger Random Forest regularization grid:
   - max_depth in [4, 6, 8]
   - min_samples_leaf in [5, 10, 15]
   - min_samples_split in [10, 20]
   Logs Train Acc, Val Acc, Train-Val Gap, OOF F1, OOF ROC-AUC
4. Question-Answer Relevance Sanity Test: permutes questions on validation folds to test if
   the classifier genuinely uses Q-A alignment vs response-only shortcuts!
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup"
OUT_DIR = PROJECT_ROOT / "reports/OFPHIL_PIPELINE2_FINAL_MODEL_RESULTS/diagnostics"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    dev = pd.read_csv(DATA_DIR / "interview_dev_10fold_v2.csv")
    device = "cuda" if torch.cuda.is_available() else "cpu"

    model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", device=device)
    model.max_seq_length = 128

    u = model.encode(dev["question_clean"].tolist(), batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    v = model.encode(dev["response_clean"].tolist(), batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    cos = np.sum(u * v, axis=1, keepdims=True)
    X_full = np.hstack([u, v, np.abs(u - v), u * v, cos]).astype(np.float32)  # 1,537-dim
    X_inter = np.hstack([np.abs(u - v), u * v, cos]).astype(np.float32)       # 769-dim (no raw v)

    # Mismatched Q-A features (permuted questions) for genuine relevance test
    rng = np.random.default_rng(42)
    u_shuf = u[rng.permutation(len(u))]
    cos_shuf = np.sum(u_shuf * v, axis=1, keepdims=True)
    X_full_shuf = np.hstack([u_shuf, v, np.abs(u_shuf - v), u_shuf * v, cos_shuf]).astype(np.float32)
    X_inter_shuf = np.hstack([np.abs(u_shuf - v), u_shuf * v, cos_shuf]).astype(np.float32)

    y = dev["label_binary"].to_numpy()
    folds = dev["cv_fold"].to_numpy()

    def run_rf_cv(X, X_shuf, max_depth, min_leaf, min_split):
        oof = np.zeros(len(y))
        tr_accs, va_accs = [], []
        rel_drop = []
        for f in sorted(np.unique(folds)):
            tr_i = folds != f
            va_i = folds == f
            rf = RandomForestClassifier(
                n_estimators=200, max_depth=max_depth, min_samples_leaf=min_leaf,
                min_samples_split=min_split, class_weight="balanced", random_state=42, n_jobs=-1,
            )
            rf.fit(X[tr_i], y[tr_i])
            p_tr = rf.predict_proba(X[tr_i])[:, 1]
            p_va = rf.predict_proba(X[va_i])[:, 1]
            oof[va_i] = p_va
            tr_accs.append(accuracy_score(y[tr_i], (p_tr >= 0.5).astype(int)))
            va_accs.append(accuracy_score(y[va_i], (p_va >= 0.5).astype(int)))
            # Check drop in P(Relevant) on true-Relevant rows when question is mismatched
            rel_mask = va_i & (y == 1)
            if rel_mask.any():
                p_orig = rf.predict_proba(X[rel_mask])[:, 1].mean()
                p_mism = rf.predict_proba(X_shuf[rel_mask])[:, 1].mean()
                rel_drop.append(float(p_orig - p_mism))
        return {
            "train_acc": round(float(np.mean(tr_accs)), 4),
            "val_acc": round(float(np.mean(va_accs)), 4),
            "train_val_gap": round(float(np.mean(tr_accs) - np.mean(va_accs)), 4),
            "oof_bal_acc": round(float(balanced_accuracy_score(y, (oof >= 0.5).astype(int))), 4),
            "oof_f1": round(float(f1_score(y, (oof >= 0.5).astype(int))), 4),
            "oof_auc": round(float(roc_auc_score(y, oof)), 4),
            "qa_mismatch_prob_drop": round(float(np.mean(rel_drop)), 4),
        }

    grid_results = {}
    configs = [(4, 15, 20), (4, 10, 10), (6, 10, 20), (6, 5, 10), (8, 10, 20), (8, 5, 10)]
    for feat_name, X_mat, X_s in [("frozen_full_1537d", X_full, X_full_shuf), ("frozen_interaction_769d", X_inter, X_inter_shuf)]:
        for d, leaf, split in configs:
            key = f"{feat_name}_d{d}_l{leaf}_s{split}"
            grid_results[key] = run_rf_cv(X_mat, X_s, d, leaf, split)

    # Also test cosine similarity alone (frozen SBERT)
    cos_auc = float(roc_auc_score(y, cos.ravel()))

    report = {
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "frozen_cosine_only_auc_dev": round(cos_auc, 4),
        "rf_grid": grid_results,
    }
    (OUT_DIR / "part_a_generalization_diagnostics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    # Print compact top summary
    compact = {
        "elapsed_sec": report["elapsed_sec"],
        "frozen_cosine_only_auc_dev": report["frozen_cosine_only_auc_dev"],
        "best_full_1537d": max([(k, v) for k, v in grid_results.items() if "full_1537d" in k], key=lambda x: x[1]["oof_auc"]),
        "best_inter_769d": max([(k, v) for k, v in grid_results.items() if "interaction_769d" in k], key=lambda x: x[1]["oof_auc"]),
        "lowest_gap_full_1537d": min([(k, v) for k, v in grid_results.items() if "full_1537d" in k], key=lambda x: abs(x[1]["train_val_gap"])),
    }
    print(json.dumps(compact, indent=2), flush=True)


if __name__ == "__main__":
    main()
