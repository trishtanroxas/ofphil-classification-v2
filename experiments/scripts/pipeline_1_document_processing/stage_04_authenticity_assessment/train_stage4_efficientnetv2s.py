"""
OFPHIL — Stage 4A & Stage 4B EfficientNetV2-S Remodeling & Evaluation Pipeline
Hardware-tuned for NVIDIA RTX 3050 4 GB VRAM (384x384, batch=4, grad_accum=4, FP16 AMP).
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[4]


class AuthenticityDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm: transforms.Compose):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        p = PROJECT_ROOT / str(row["image_path"])
        img = Image.open(p).convert("RGB")
        return self.tfm(img), torch.tensor(float(row["label"]), dtype=torch.float32)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            acc = float(y_true[mask].mean())
            conf = float(y_prob[mask].mean())
            ece += (mask.sum() / max(1, n)) * abs(acc - conf)
    return round(float(ece), 5)


def compute_all_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    spec = float(tn / max(1, tn + fp))
    sens = float(tp / max(1, tp + fn))
    return {
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "specificity": round(spec, 4),
        "sensitivity": round(sens, 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0, 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0, 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 5),
        "ece": compute_ece(y_true, y_prob),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def find_best_val_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    best_t, best_f1 = 0.5, -1.0
    for t in np.linspace(0.15, 0.85, 71):
        f1 = f1_score(y_true, (y_prob >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
    return best_t


@torch.no_grad()
def evaluate_loader(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[np.ndarray, np.ndarray, float, float]:
    model.eval()
    crit = nn.BCEWithLogitsLoss()
    ys, probs = [], []
    total_loss = 0.0
    n_samples = 0
    t0 = time.perf_counter()
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True).unsqueeze(1)
        logits = model(x)
        loss = crit(logits, y)
        p = torch.sigmoid(logits).squeeze(1).cpu().numpy()
        p = np.nan_to_num(p, nan=0.5, posinf=1.0, neginf=0.0)
        ys.append(y.squeeze(1).cpu().numpy())
        probs.append(p)
        total_loss += float(loss.item()) * len(y)
        n_samples += len(y)
    dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, n_samples)
    return np.concatenate(ys).astype(int), np.concatenate(probs), total_loss / max(1, n_samples), dt_ms


def save_plots(stage: str, hist_df: pd.DataFrame, y_test: np.ndarray, p_test: np.ndarray, cm: Dict[str, int], out_dir: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 9), dpi=300)

    # 1. Loss & Val PR-AUC
    ax = axes[0, 0]
    ax.plot(hist_df["epoch"], hist_df["train_loss"], label="Train Loss", color="#2563eb")
    ax.plot(hist_df["epoch"], hist_df["val_loss"], label="Val Loss", color="#dc2626")
    ax2 = ax.twinx()
    ax2.plot(hist_df["epoch"], hist_df["val_pr_auc"], label="Val PR-AUC", color="#16a34a", linestyle="--")
    ax.set_title(f"{stage.upper()} — Training Curves")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("BCE Loss")
    ax2.set_ylabel("Val PR-AUC")
    ax.legend(loc="upper left", fontsize=8)
    ax2.legend(loc="lower right", fontsize=8)

    # 2. ROC & PR Curve
    ax = axes[0, 1]
    fpr, tpr, _ = roc_curve(y_test, p_test)
    prec, rec, _ = precision_recall_curve(y_test, p_test)
    ax.plot(fpr, tpr, label=f"ROC (AUC={roc_auc_score(y_test, p_test):.3f})", color="#2563eb")
    ax.plot(rec, prec, label=f"PR (AUC={average_precision_score(y_test, p_test):.3f})", color="#16a34a")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.3)
    ax.set_title("Test ROC & Precision-Recall")
    ax.set_xlabel("FPR / Recall")
    ax.set_ylabel("TPR / Precision")
    ax.legend(fontsize=8)

    # 3. Confusion Matrix
    ax = axes[1, 0]
    mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    ax.imshow(mat, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(mat[i, j]), ha="center", va="center", fontsize=14, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Pred Auth", "Pred Manip"])
    ax.set_yticklabels(["True Auth", "True Manip"])
    ax.set_title("Locked Test Confusion Matrix")

    # 4. Reliability / Calibration Curve
    ax = axes[1, 1]
    bins = np.linspace(0, 1, 11)
    xs, ys_cal = [], []
    for i in range(10):
        m = (p_test >= bins[i]) & (p_test <= bins[i + 1])
        if m.sum() > 0:
            xs.append(float(p_test[m].mean()))
            ys_cal.append(float(y_test[m].mean()))
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Perfect")
    ax.plot(xs, ys_cal, "o-", color="#7c3aed", label="Model")
    ax.set_title("Calibration Curve")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Observed Fraction Positive")
    ax.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_dir / f"{stage}_evaluation_300dpi.png", dpi=300)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["stage4a", "stage4b"], required=True)
    parser.add_argument("--version", choices=["v2", "v3"], default="v2")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--patience", type=int, default=7)
    args = parser.parse_args()

    torch.manual_seed(42)
    np.random.seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    m_name = "manifest_v3_locked.csv" if args.version == "v3" else "manifest_locked.csv"
    manifest_path = PROJECT_ROOT / "data" / "processed" / "authenticity" / f"{args.stage}_{args.version}" / m_name
    out_dir = PROJECT_ROOT / "models" / "phase_04" / f"{args.stage}_efficientnetv2s_{args.version}"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest_path)
    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    train_tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.RandomRotation(degrees=5),
        transforms.ColorJitter(brightness=0.12, contrast=0.12),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    train_loader = DataLoader(AuthenticityDataset(df_train, train_tfm), batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=(device.type == "cuda"))
    val_loader = DataLoader(AuthenticityDataset(df_val, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(AuthenticityDataset(df_test, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)

    # EfficientNetV2-S
    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    in_feats = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_feats, 1)
    model = model.to(device)

    # Positive class weighting for mild imbalance
    n_pos = max(1, int((df_train["label"] == 1).sum()))
    n_neg = max(1, int((df_train["label"] == 0).sum()))
    pos_weight = torch.tensor([n_neg / n_pos], dtype=torch.float32, device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    # Phase 1: Freeze backbone (epochs 1..4)
    for p in model.features.parameters():
        p.requires_grad = False
    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=3e-4, weight_decay=1e-4)

    best_pr_auc = -1.0
    best_epoch = 0
    no_improve = 0
    history: List[Dict[str, Any]] = []

    print(f"=== Training {args.stage.upper()} EfficientNetV2-S on {device} (train={len(df_train)}, val={len(df_val)}, test={len(df_test)}) ===")

    for epoch in range(1, args.epochs + 1):
        # Phase 2: Unfreeze upper backbone blocks at epoch 5
        if epoch == 5:
            for p in model.features[5:].parameters():
                p.requires_grad = True
            optimizer = torch.optim.AdamW([
                {"params": model.classifier.parameters(), "lr": 1e-4},
                {"params": model.features[5:].parameters(), "lr": 2e-5},
            ], weight_decay=1e-4)

        t_ep = time.perf_counter()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()

        model.train()
        optimizer.zero_grad(set_to_none=True)
        tr_loss = 0.0
        n_tr = 0
        for step, (x, y) in enumerate(train_loader, start=1):
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True).unsqueeze(1)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = criterion(logits, y) / args.grad_accum
            scaler.scale(loss).backward()
            if step % args.grad_accum == 0 or step == len(train_loader):
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)
            tr_loss += float(loss.item() * args.grad_accum) * len(y)
            n_tr += len(y)

        # Cosine LR decay in Phase 2
        if epoch >= 5:
            prog = (epoch - 5) / max(1, args.epochs - 5)
            mult = 0.5 * (1.0 + math.cos(math.pi * prog))
            optimizer.param_groups[0]["lr"] = max(1e-6, 1e-4 * mult)
            optimizer.param_groups[1]["lr"] = max(2e-7, 2e-5 * mult)

        y_val, p_val, val_loss, _ = evaluate_loader(model, val_loader, device)
        val_m = compute_all_metrics(y_val, p_val, threshold=0.5)
        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
        dur_s = round(time.perf_counter() - t_ep, 2)

        row_h = {
            "epoch": epoch,
            "train_loss": round(tr_loss / max(1, n_tr), 4),
            "val_loss": round(val_loss, 4),
            "val_acc": val_m["accuracy"],
            "val_f1": val_m["f1"],
            "val_macro_f1": val_m["macro_f1"],
            "val_bal_acc": val_m["balanced_accuracy"],
            "val_roc_auc": val_m["roc_auc"],
            "val_pr_auc": val_m["pr_auc"],
            "lr": optimizer.param_groups[0]["lr"],
            "peak_gpu_mb": peak_mb,
            "duration_s": dur_s,
        }
        history.append(row_h)
        print(f"Ep {epoch:02d}/{args.epochs} | tr_loss={row_h['train_loss']:.4f} val_loss={row_h['val_loss']:.4f} val_pr_auc={row_h['val_pr_auc']:.4f} val_roc={row_h['val_roc_auc']:.4f} val_f1={row_h['val_f1']:.4f} gpu={peak_mb}MB ({dur_s}s)")

        if val_m["pr_auc"] > best_pr_auc + 1e-4:
            best_pr_auc = val_m["pr_auc"]
            best_epoch = epoch
            no_improve = 0
            torch.save(model.state_dict(), out_dir / "best_model.pt")
        else:
            no_improve += 1
            if no_improve >= args.patience and epoch >= 10:
                print(f"Early stopping triggered at epoch {epoch} (best epoch={best_epoch}, best val PR-AUC={best_pr_auc:.4f})")
                break

    hist_df = pd.DataFrame(history)
    hist_df.to_csv(out_dir / "training_metrics.csv", index=False)

    # Load best checkpoint, tune threshold on VAL only, then evaluate locked TEST
    model.load_state_dict(torch.load(out_dir / "best_model.pt", map_location=device, weights_only=True))
    y_val, p_val, _, _ = evaluate_loader(model, val_loader, device)
    best_thr = find_best_val_threshold(y_val, p_val)

    y_test, p_test, test_loss, latency_ms = evaluate_loader(model, test_loader, device)
    test_metrics = compute_all_metrics(y_test, p_test, threshold=best_thr)
    test_metrics["best_epoch"] = best_epoch
    test_metrics["test_loss"] = round(test_loss, 4)
    test_metrics["inference_latency_ms_per_img"] = round(latency_ms, 2)

    # Per-category / per-subtype breakdown
    grp_col = "id_subtype" if args.stage == "stage4a" else "document_category"
    df_test_out = df_test.copy()
    df_test_out["pred_prob"] = p_test
    df_test_out["pred_label"] = (p_test >= best_thr).astype(int)
    df_test_out.to_csv(out_dir / "test_predictions.csv", index=False)

    per_group = {}
    for gval, sub in df_test_out.groupby(grp_col):
        per_group[str(gval)] = compute_all_metrics(sub["label"].values, sub["pred_prob"].values, threshold=best_thr)
    test_metrics["per_group"] = per_group

    (out_dir / "evaluation_metrics.json").write_text(json.dumps(test_metrics, indent=2), encoding="utf-8")
    save_plots(args.stage, hist_df, y_test, p_test, test_metrics["confusion_matrix"], out_dir)
    print(f"=== {args.stage.upper()} COMPLETE ===\n" + json.dumps({k: v for k, v in test_metrics.items() if k != "per_group"}, indent=2))


if __name__ == "__main__":
    main()
