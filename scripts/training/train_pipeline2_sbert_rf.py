"""
OFPHIL Pipeline 2 Part A — Official Leakage-Corrected SBERT + Random Forest Training Script.

- Dataset: part_a_interview_v2_dedup (1,266 deduplicated Q&A pairs, 265 template families,
  0 exact/normalized/near-duplicate template overlap across dev=1,013 and locked_test=253)
- Base SBERT: paraphrase-multilingual-MiniLM-L12-v2 (384-dim), 3 epochs, bs=8, lr=2e-5, max_len=128, seed=42
- Leakage prevention: Fine-tunes SBERT independently inside each CV fold; logs train & val loss per epoch
- RF features: [u, v, |u - v|, u * v, cosine_sim(u, v)] (1,537-dim)
- Saves checkpoints, OOF predictions, locked test predictions (with indicator_group & language), and training_summary.json.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Tuple

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sentence_transformers import SentenceTransformer
from sklearn.ensemble import RandomForestClassifier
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

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup"
DEFAULT_OUT = PROJECT_ROOT / "models/pipeline_2/staging/part_a_sbert_rf_v2"


def build_pair_features(model: SentenceTransformer, questions: list[str], responses: list[str], batch_size: int = 32) -> np.ndarray:
    u = model.encode(questions, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
    v = model.encode(responses, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
    cos = np.sum(u * v, axis=1, keepdims=True)
    return np.hstack([u, v, np.abs(u - v), u * v, cos]).astype(np.float32)


def eval_cosine_loss(model: SentenceTransformer, df: pd.DataFrame, batch_size: int = 32) -> float:
    model.eval()
    device = next(model.parameters()).device
    qs = df["question_clean"].tolist()
    rs = df["response_clean"].tolist()
    ys = df["label_binary"].to_numpy(dtype=np.float32)
    losses = []
    with torch.no_grad():
        for start in range(0, len(ys), batch_size):
            q_b = qs[start : start + batch_size]
            r_b = rs[start : start + batch_size]
            y_b = torch.tensor(ys[start : start + batch_size], dtype=torch.float32, device=device)
            u = model.encode(q_b, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False)
            v = model.encode(r_b, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False)
            cos = F.cosine_similarity(u, v)
            losses.append(float(F.mse_loss(cos, y_b).item()))
    return float(np.mean(losses)) if losses else 0.0


def train_sbert_fold(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame | None,
    base_model: str,
    epochs: int,
    batch_size: int,
    lr: float,
    max_seq_length: int,
    save_dir: Path | None,
    seed: int = 42,
) -> Tuple[SentenceTransformer, float, float, list[dict]]:
    torch.manual_seed(seed)
    np.random.seed(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()

    model = SentenceTransformer(base_model, device=device)
    model.max_seq_length = max_seq_length

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))

    questions = train_df["question_clean"].tolist()
    responses = train_df["response_clean"].tolist()
    labels = train_df["label_binary"].to_numpy(dtype=np.float32)
    n = len(labels)
    history = []

    for ep in range(1, epochs + 1):
        model.train()
        perm = np.random.permutation(n)
        ep_losses = []
        for start in range(0, n, batch_size):
            idx = perm[start : start + batch_size]
            q_batch = [questions[i] for i in idx]
            r_batch = [responses[i] for i in idx]
            y_batch = torch.tensor(labels[idx], dtype=torch.float32, device=device)

            q_tok = model.tokenize(q_batch)
            r_tok = model.tokenize(r_batch)
            q_tok = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in q_tok.items()}
            r_tok = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in r_tok.items()}

            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                u = model(q_tok)["sentence_embedding"]
                v = model(r_tok)["sentence_embedding"]
                cos = F.cosine_similarity(u, v)
                loss = F.mse_loss(cos, y_batch)
            if not torch.isfinite(loss):
                raise RuntimeError("Non-finite loss encountered during SBERT training")
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            ep_losses.append(float(loss.item()))

        rec = {"epoch": ep, "train_loss": round(float(np.mean(ep_losses)), 5)}
        if val_df is not None:
            rec["val_loss"] = round(eval_cosine_loss(model, val_df), 5)
        history.append(rec)

    model.eval()
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)
        model.save(str(save_dir))

    elapsed = time.perf_counter() - t0
    peak_mb = torch.cuda.max_memory_allocated() / (1024 ** 2) if device == "cuda" else 0.0
    return model, elapsed, peak_mb, history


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
    parser = argparse.ArgumentParser(description="OFPHIL Pipeline 2 Part A (Leakage-Corrected): SBERT + Random Forest")
    parser.add_argument("--base-model", default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--max-seq-length", type=int, default=128)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    t0 = time.perf_counter()
    dev_df = pd.read_csv(DATA_DIR / "interview_dev_10fold_v2.csv")
    test_df = pd.read_csv(DATA_DIR / "interview_locked_test_v2.csv")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    oof_probs = np.zeros(len(dev_df), dtype=float)
    fold_metrics = []
    all_histories = []

    for fold in sorted(dev_df["cv_fold"].unique()):
        tr_idx = dev_df.index[dev_df["cv_fold"] != fold].to_numpy()
        va_idx = dev_df.index[dev_df["cv_fold"] == fold].to_numpy()
        tr = dev_df.loc[tr_idx].reset_index(drop=True)
        va = dev_df.loc[va_idx].reset_index(drop=True)

        model, elapsed, peak_mb, hist = train_sbert_fold(
            tr, va, args.base_model, args.epochs, args.batch_size, args.lr, args.max_seq_length,
            save_dir=None, seed=args.seed + int(fold),
        )
        X_tr = build_pair_features(model, tr["question_clean"].tolist(), tr["response_clean"].tolist())
        X_va = build_pair_features(model, va["question_clean"].tolist(), va["response_clean"].tolist())
        rf = RandomForestClassifier(
            n_estimators=200, max_depth=8, min_samples_split=10, min_samples_leaf=5,
            class_weight="balanced", random_state=args.seed, n_jobs=-1,
        )
        rf.fit(X_tr, tr["label_binary"].to_numpy())
        probs = rf.predict_proba(X_va)[:, 1]
        oof_probs[va_idx] = probs

        m = full_metrics(va["label_binary"].to_numpy(), probs)
        m["fold"] = int(fold)
        m["elapsed_sec"] = round(elapsed, 2)
        m["peak_vram_mb"] = round(peak_mb, 2)
        fold_metrics.append(m)
        for h in hist:
            all_histories.append({"fold": int(fold), **h})
        print(f"Part A Fold {fold} done ({elapsed:.1f}s) | Acc={m['accuracy']} F1={m['f1_binary']} AUC={m['roc_auc']}", flush=True)
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    pd.DataFrame({
        "case_id": dev_df["case_id"],
        "template_family_id": dev_df["template_family_id"],
        "indicator_group": dev_df["indicator_group"],
        "language": dev_df["language"],
        "cv_fold": dev_df["cv_fold"],
        "y_true": dev_df["label_binary"],
        "y_prob": oof_probs,
        "y_pred": (oof_probs >= 0.5).astype(int),
    }).to_csv(args.output_dir / "cv_oof_predictions.csv", index=False)
    pd.DataFrame(all_histories).to_csv(args.output_dir / "sbert_cv_loss_history.csv", index=False)

    # Fit final SBERT + RF on full dev_df and evaluate once on locked_test_v2
    final_sbert, final_elapsed, final_vram, final_hist = train_sbert_fold(
        dev_df, None, args.base_model, args.epochs, args.batch_size, args.lr, args.max_seq_length,
        save_dir=args.output_dir / "sbert_final", seed=args.seed,
    )
    X_dev = build_pair_features(final_sbert, dev_df["question_clean"].tolist(), dev_df["response_clean"].tolist())

    t_inf = time.perf_counter()
    X_test = build_pair_features(final_sbert, test_df["question_clean"].tolist(), test_df["response_clean"].tolist())
    sbert_ms = (time.perf_counter() - t_inf) * 1000.0 / len(test_df)

    final_rf = RandomForestClassifier(
        n_estimators=200, max_depth=8, min_samples_split=10, min_samples_leaf=5,
        class_weight="balanced", random_state=args.seed, n_jobs=-1,
    )
    final_rf.fit(X_dev, dev_df["label_binary"].to_numpy())
    joblib.dump(final_rf, args.output_dir / "rf_final.joblib")

    t_rf = time.perf_counter()
    test_probs = final_rf.predict_proba(X_test)[:, 1]
    rf_ms = (time.perf_counter() - t_rf) * 1000.0 / len(test_df)

    pd.DataFrame({
        "case_id": test_df["case_id"],
        "template_family_id": test_df["template_family_id"],
        "question_category": test_df["question_category"],
        "indicator_group": test_df["indicator_group"],
        "language": test_df["language"],
        "y_true": test_df["label_binary"],
        "y_prob": test_probs,
        "y_pred": (test_probs >= 0.5).astype(int),
    }).to_csv(args.output_dir / "locked_test_predictions.csv", index=False)

    metric_keys = ["accuracy", "balanced_accuracy", "precision", "recall", "f1_binary", "f1_macro", "f1_weighted", "sensitivity", "specificity", "fpr", "fnr", "roc_auc", "pr_auc"]
    cv_summary = {
        k: {
            "mean": round(float(np.mean([f[k] for f in fold_metrics])), 4),
            "std": round(float(np.std([f[k] for f in fold_metrics], ddof=1)), 4),
        }
        for k in metric_keys
    }

    summary = {
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "total_elapsed_sec": round(time.perf_counter() - t0, 2),
        "final_sbert_elapsed_sec": round(final_elapsed, 2),
        "peak_vram_mb": round(max([f["peak_vram_mb"] for f in fold_metrics] + [final_vram]), 2),
        "inference_latency_ms_per_sample": {
            "sbert_encode": round(sbert_ms, 4),
            "rf_predict": round(rf_ms, 4),
            "total": round(sbert_ms + rf_ms, 4),
        },
        "cv_summary": cv_summary,
        "cv_oof_overall": full_metrics(dev_df["label_binary"].to_numpy(), oof_probs),
        "locked_test": full_metrics(test_df["label_binary"].to_numpy(), test_probs),
        "cv_folds": fold_metrics,
        "final_train_loss_history": final_hist,
    }
    with (args.output_dir / "training_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({"total_elapsed_sec": summary["total_elapsed_sec"], "locked_test": summary["locked_test"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
