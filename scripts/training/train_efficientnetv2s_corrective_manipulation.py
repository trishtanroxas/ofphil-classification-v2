r"""Optimized Corrective Fine-Tuning Script for EfficientNetV2-S (Matched-Pair Manipulation).

Scientific optimizations (zero leakage, zero locked-test tuning):
- Preserves localized tampered regions during training (scale=(0.96, 1.0), gentle ±2 deg rotation)
- 2-epoch linear warmup + CosineAnnealingLR (lr=1.5e-4 -> 1e-6), AdamW(wd=1e-4), dropout=0.3
- No early stopping by default (--epochs 25, runs all epochs to completion)
- Selects best checkpoint strictly by validation ROC-AUC (tie-break: val_loss)
- Selects optimal decision threshold strictly on validation probabilities (max val F1)
- Evaluates once on the 66 locked matched test pairs (132 images)

Run manually:
  .\venv312\Scripts\python.exe scripts\training\train_efficientnetv2s_corrective_manipulation.py --epochs 25 --batch-size 8 --lr 0.00015 --seed 42
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "experiments/efficientnetv2s_corrective_manipulation"
MANIFEST = OUT_DIR / "corrective_manifest.csv"


class PairDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        r = self.df.iloc[idx]
        img = Image.open(ROOT / r["img_rel_path"]).convert("RGB")
        return self.tfm(img), int(r["label"]), str(r["sample_id"])


def select_best_val_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    best_thr, best_f1 = 0.50, -1.0
    for thr in np.linspace(0.20, 0.80, 61):
        f1 = f1_score(y_true, (y_prob >= thr).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1, best_thr = f1, float(thr)
    return round(best_thr, 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1.5e-4)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    df = pd.read_csv(MANIFEST)
    tr_df = df[df["split"] == "train"].reset_index(drop=True)
    va_df = df[df["split"] == "val"].reset_index(drop=True)
    te_df = df[df["split"] == "test"].reset_index(drop=True)

    train_tfm = transforms.Compose([
        transforms.RandomResizedCrop(384, scale=(0.96, 1.0)),
        transforms.RandomRotation(degrees=2),
        transforms.ColorJitter(brightness=0.12, contrast=0.12),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(PairDataset(tr_df, train_tfm), batch_size=args.batch_size, shuffle=True, num_workers=0)
    va_loader = DataLoader(PairDataset(va_df, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)
    te_loader = DataLoader(PairDataset(te_df, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    model.classifier = nn.Sequential(nn.Dropout(p=0.3, inplace=True), nn.Linear(model.classifier[1].in_features, 2))
    model.to(device)

    criterion = nn.CrossEntropyLoss(label_smoothing=0.03)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    warmup = torch.optim.lr_scheduler.LinearLR(opt, start_factor=0.2, total_iters=2)
    cosine = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, args.epochs - 2), eta_min=1e-6)
    sched = torch.optim.lr_scheduler.SequentialLR(opt, schedulers=[warmup, cosine], milestones=[2])
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_val_auc, best_val_loss, best_ep = -1.0, float("inf"), 1
    best_val_thr = 0.50
    ckpt = OUT_DIR / "best_corrective_efficientnetv2s_opt.pt"
    t0 = time.perf_counter()

    for ep in range(1, args.epochs + 1):
        model.train()
        tr_l, tr_c, tr_n = 0.0, 0, 0
        for x, y, _ in tr_loader:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = criterion(logits, y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_l += float(loss.item()) * len(y)
            tr_c += int((logits.argmax(1) == y).sum().item())
            tr_n += len(y)
        sched.step()

        model.eval()
        va_l, va_n = 0.0, 0
        va_yt, va_yp = [], []
        with torch.inference_mode():
            for x, y, _ in va_loader:
                x, y = x.to(device), y.to(device)
                logits = model(x)
                va_l += float(criterion(logits, y).item()) * len(y)
                va_n += len(y)
                va_yt.extend(y.cpu().numpy().tolist())
                va_yp.extend(torch.softmax(logits, dim=1)[:, 1].cpu().numpy().tolist())
        va_yt_a, va_yp_a = np.array(va_yt), np.array(va_yp)
        va_loss = va_l / va_n
        va_acc = float(accuracy_score(va_yt_a, (va_yp_a >= 0.5).astype(int)))
        va_auc = float(roc_auc_score(va_yt_a, va_yp_a))
        print(f"Epoch {ep:02d}/{args.epochs} | tr_loss={tr_l/tr_n:.4f} tr_acc={tr_c/tr_n:.4f} | va_loss={va_loss:.4f} va_acc={va_acc:.4f} va_auc={va_auc:.4f}", flush=True)

        if va_auc > best_val_auc or (abs(va_auc - best_val_auc) < 1e-4 and va_loss < best_val_loss):
            best_val_auc, best_val_loss, best_ep = va_auc, va_loss, ep
            best_val_thr = select_best_val_threshold(va_yt_a, va_yp_a)
            torch.save(model.state_dict(), ckpt)

    model.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    model.eval()
    yt, yp = [], []
    with torch.inference_mode():
        for x, y, _ in te_loader:
            probs = torch.softmax(model(x.to(device)), dim=1)[:, 1].cpu().numpy()
            yt.extend(y.numpy().tolist())
            yp.extend(probs.tolist())
    yt_a, yp_a = np.array(yt), np.array(yp)
    pred_a = (yp_a >= best_val_thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt_a, pred_a).ravel()
    res = {
        "best_epoch": best_ep,
        "best_val_auc": round(best_val_auc, 4),
        "val_selected_threshold": best_val_thr,
        "train_seconds": round(time.perf_counter() - t0, 1),
        "locked_test_n": len(yt_a),
        "accuracy": round(float(accuracy_score(yt_a, pred_a)), 4),
        "precision": round(float(precision_score(yt_a, pred_a, zero_division=0)), 4),
        "recall": round(float(recall_score(yt_a, pred_a, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt_a, pred_a, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(yt_a, yp_a)), 4),
        "fpr": round(float(fp / max(1, fp + tn)), 4),
        "fnr": round(float(fn / max(1, fn + tp)), 4),
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
    (OUT_DIR / "corrective_test_metrics_opt.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("LOCKED_TEST_RESULT:", json.dumps(res, indent=2), flush=True)


if __name__ == "__main__":
    main()
