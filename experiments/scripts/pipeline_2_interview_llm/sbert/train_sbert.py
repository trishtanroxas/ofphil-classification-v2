"""Manual SBERT Fine-Tuning Script for OFPHIL Pipeline 2 (Pure-PyTorch CosineSimilarityLoss, zero extra deps)."""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
import yaml
from sentence_transformers import SentenceTransformer
from sklearn.metrics import accuracy_score, f1_score

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


def _encode_batch(model: SentenceTransformer, texts: list[str], device: str) -> torch.Tensor:
    feats = model.preprocess(texts) if hasattr(model, "preprocess") else model.tokenize(texts)
    feats = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in feats.items()}
    out = model(feats)
    return F.normalize(out["sentence_embedding"], p=2, dim=1)


def main() -> None:
    ap = argparse.ArgumentParser(description="Train SBERT Multilingual MiniLM on OFPHIL Task A Relevance")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_2/sbert_interview_config.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    tcfg = cfg["training"]
    seed = int(tcfg["seed"])
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)

    df = pd.read_csv(ROOT / cfg["dataset"]["output_dir"] / "task_a_relevance.csv", dtype=str).fillna("")
    df_tr = df[df["split"] == "train"].reset_index(drop=True)
    df_va = df[df["split"] == "val"].reset_index(drop=True)

    if args.dry_run:
        print(json.dumps({
            "model_name": cfg["model_name"],
            "train_rows": len(df_tr),
            "val_rows": len(df_va),
            "epochs": tcfg["epochs"],
            "batch_size": tcfg["batch_size"],
            "lr": tcfg["learning_rate"],
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "dry_run": True,
        }, indent=2))
        return

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(cfg["model_name"], device=device)
    model.max_seq_length = int(tcfg["max_seq_length"])

    bs = int(tcfg["batch_size"])
    epochs = int(tcfg["epochs"])
    patience = int(tcfg.get("early_stopping_patience", 2))
    th = float(cfg["thresholds"]["relevance_cosine_min"])
    use_amp = bool(tcfg["mixed_precision"]) and device == "cuda"

    opt = torch.optim.AdamW(model.parameters(), lr=float(tcfg["learning_rate"]), weight_decay=float(tcfg["weight_decay"]))
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
    loss_fn = nn.MSELoss()

    out_dir = ROOT / cfg["outputs"]["checkpoint_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    best_f1 = -1.0; no_imp = 0; history = []
    t_start = time.perf_counter()

    print(f"[SBERT] Device={device} | Train={len(df_tr)} | Val={len(df_va)} | Epochs={epochs} | BS={bs}", flush=True)
    for ep in range(1, epochs + 1):
        ep_t0 = time.perf_counter()
        model.train()
        idxs = list(range(len(df_tr)))
        random.shuffle(idxs)
        tr_losses = []
        for i in range(0, len(idxs), bs):
            batch_idx = idxs[i : i + bs]
            qs = df_tr.iloc[batch_idx]["question"].tolist()
            rs = df_tr.iloc[batch_idx]["response"].tolist()
            ys = torch.tensor(
                [1.0 if df_tr.iloc[j]["relevance_label"] == "RELEVANT" else 0.0 for j in batch_idx],
                dtype=torch.float32,
                device=device,
            )
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                eq = _encode_batch(model, qs, device)
                er = _encode_batch(model, rs, device)
                cos = (eq * er).sum(dim=1)
                loss = loss_fn(cos, ys)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt); scaler.update()
            tr_losses.append(float(loss.item()))

        model.eval()
        with torch.no_grad():
            q_embs = model.encode(df_va["question"].tolist(), normalize_embeddings=True, show_progress_bar=False)
            r_embs = model.encode(df_va["response"].tolist(), normalize_embeddings=True, show_progress_bar=False)
        sims = (q_embs * r_embs).sum(axis=1)
        y_true = [1 if x == "RELEVANT" else 0 for x in df_va["relevance_label"]]
        y_pred = [1 if s >= th else 0 for s in sims]
        val_acc = round(float(accuracy_score(y_true, y_pred)), 4)
        val_f1 = round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4)
        tr_loss = round(float(np.mean(tr_losses)), 4)
        ep_sec = round(time.perf_counter() - ep_t0, 2)
        history.append({"epoch": ep, "train_loss": tr_loss, "val_acc": val_acc, "val_macro_f1": val_f1, "elapsed_s": ep_sec})
        print(f"[SBERT Ep {ep}/{epochs}] train_loss={tr_loss:.4f} | val_acc={val_acc:.4f} | val_macro_f1={val_f1:.4f} ({ep_sec}s)", flush=True)

        if val_f1 > best_f1:
            best_f1 = val_f1; no_imp = 0
            model.save(str(out_dir / "best_model"))
        else:
            no_imp += 1
            if no_imp >= patience:
                print(f"[SBERT EarlyStopping] No val_macro_f1 improvement for {patience} epochs. Stopping.", flush=True)
                break

    summary = {
        "status": "COMPLETED",
        "device": device,
        "epochs_completed": len(history),
        "best_val_macro_f1": best_f1,
        "elapsed_s": round(time.perf_counter() - t_start, 2),
        "checkpoint_dir": str(out_dir / "best_model"),
        "history": history,
    }
    (out_dir / "training_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
