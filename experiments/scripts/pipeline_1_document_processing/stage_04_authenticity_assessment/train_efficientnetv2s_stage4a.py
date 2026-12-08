"""Stage 4A — EfficientNetV2-S Document-Level Manipulation Detection Training & Evaluation.

Dataset: Option C2 (`manifest_optionC2_locked.csv`)
  - Train: 758 images (pos_weight = 1.2164)
  - Conservative Validation (`conservative_val_eligible=True`): 158 images
  - Primary Conservative Test (`conservative_eval_eligible=True`): 262 images
  - Supplementary Full Locked Test: 380 images

Config: EfficientNetV2-S (ImageNet pretrained, full backbone fine-tuning, 384x384,
batch_size=2, grad_accum=8, max_epochs=50, patience=10, AdamW, FP16 AMP,
BCEWithLogitsLoss with training-only pos_weight, no horizontal/vertical flips).
Validation-only temperature scaling & threshold selection; frozen before test evaluation.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, Tuple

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
DEFAULT_MANIFEST = PROJECT_ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v4_optionC2/manifest_optionC2_locked.csv"
DEFAULT_OUT_DIR = PROJECT_ROOT / "models/pipeline_1/stage_04_authenticity_assessment/efficientnetv2s_stage4a_optionC2"


def compute_train_pos_weight(train_df: pd.DataFrame) -> float:
    n_neg = int((train_df["label"] == 0).sum())
    n_pos = int((train_df["label"] == 1).sum())
    return round(n_neg / max(1, n_pos), 4)


def build_train_transform() -> transforms.Compose:
    """Symmetric document-appropriate training augmentations (no horizontal/vertical flip)."""
    return transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.RandomRotation(degrees=4),
        transforms.ColorJitter(brightness=0.12, contrast=0.12),
        transforms.RandomApply([transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 1.2))], p=0.25),
        transforms.RandomGrayscale(p=0.10),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


def build_eval_transform() -> transforms.Compose:
    return transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


class DocManipulationDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm: transforms.Compose):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        img = Image.open(PROJECT_ROOT / str(row["image_path"])).convert("RGB")
        return self.tfm(img), torch.tensor(float(row["label"]), dtype=torch.float32)


def build_efficientnetv2s(pretrained: bool = True) -> nn.Module:
    weights = models.EfficientNet_V2_S_Weights.IMAGENET1K_V1 if pretrained else None
    model = models.efficientnet_v2_s(weights=weights)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    return model


@torch.no_grad()
def predict_logits(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[np.ndarray, np.ndarray]:
    model.eval()
    ys, logits_all = [], []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            out = model(x).squeeze(1)
        ys.append(y.numpy())
        logits_all.append(out.float().cpu().numpy())
    return np.concatenate(ys).astype(int), np.concatenate(logits_all).astype(np.float64)


def fit_temperature_on_val(val_logits: np.ndarray, val_labels: np.ndarray) -> float:
    logits_t = torch.tensor(val_logits, dtype=torch.float32)
    labels_t = torch.tensor(val_labels, dtype=torch.float32)
    bce = nn.BCEWithLogitsLoss()
    best_t, best_loss = 1.0, float("inf")
    for t in np.linspace(0.1, 3.0, 59):
        loss = float(bce(logits_t / float(t), labels_t).item())
        if loss < best_loss:
            best_loss = loss
            best_t = float(t)
    return round(best_t, 3)


def select_threshold_on_val(val_probs: np.ndarray, val_labels: np.ndarray) -> float:
    best_thr, best_mf1 = 0.5, -1.0
    for thr in np.linspace(0.15, 0.85, 71):
        preds = (val_probs >= thr).astype(int)
        mf1 = float(f1_score(val_labels, preds, average="macro", zero_division=0))
        if mf1 > best_mf1:
            best_mf1 = mf1
            best_thr = float(thr)
    return round(best_thr, 3)


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    unique_cls = np.unique(y_true)
    if len(unique_cls) < 2:
        return {
            "n": int(len(y_true)),
            "single_class_only": True,
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "roc_auc": None,
            "pr_auc": None,
            "specificity": None,
            "note": "Single-class category; binary ROC-AUC/PR-AUC/specificity unavailable.",
        }
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    spec = float(tn / max(1, tn + fp))
    fpr = float(fp / max(1, fp + tn))
    fnr = float(fn / max(1, fn + tp))
    return {
        "n": int(len(y_true)),
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "specificity": round(spec, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 5),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def save_eval_figure(hist_df: pd.DataFrame, y_test: np.ndarray, p_test: np.ndarray, cm: Dict[str, int], out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 9), dpi=300)
    axes[0, 0].plot(hist_df["epoch"], hist_df["train_loss"], label="Train Loss", color="#2563eb")
    axes[0, 0].plot(hist_df["epoch"], hist_df["val_macro_f1"], label="Cons. Val Macro-F1", color="#16a34a")
    axes[0, 0].set_title("Training Loss & Conservative Val Macro-F1")
    axes[0, 0].legend(fontsize=8)

    fpr, tpr, _ = roc_curve(y_test, p_test)
    prec, rec, _ = precision_recall_curve(y_test, p_test)
    axes[0, 1].plot(fpr, tpr, label=f"ROC (AUC={roc_auc_score(y_test, p_test):.3f})", color="#2563eb")
    axes[0, 1].plot(rec, prec, label=f"PR (AUC={average_precision_score(y_test, p_test):.3f})", color="#16a34a")
    axes[0, 1].set_title("Primary Conservative Test (n=262) ROC & PR")
    axes[0, 1].legend(fontsize=8)

    mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    axes[1, 0].imshow(mat, cmap="Blues")
    for i in range(2):
        for j in range(2):
            axes[1, 0].text(j, i, str(mat[i, j]), ha="center", va="center", fontsize=14, fontweight="bold")
    axes[1, 0].set_xticks([0, 1]); axes[1, 0].set_yticks([0, 1])
    axes[1, 0].set_xticklabels(["Pred Auth", "Pred Manip"])
    axes[1, 0].set_yticklabels(["True Auth", "True Manip"])
    axes[1, 0].set_title("Primary Conservative Test Confusion Matrix")

    bins = np.linspace(0, 1, 11)
    xs, ys = [], []
    for i in range(10):
        m = (p_test >= bins[i]) & (p_test <= bins[i + 1])
        if m.sum() > 0:
            xs.append(float(p_test[m].mean())); ys.append(float(y_test[m].mean()))
    axes[1, 1].plot([0, 1], [0, 1], "k--", alpha=0.4)
    axes[1, 1].plot(xs, ys, "o-", color="#7c3aed")
    axes[1, 1].set_title("Calibrated Reliability Curve")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close(fig)


def train_and_evaluate(args: argparse.Namespace) -> None:
    torch.manual_seed(42)
    np.random.seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.manifest)
    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[(df["split"] == "val") & (df["conservative_val_eligible"] == True)].reset_index(drop=True)
    df_test_primary = df[(df["split"] == "test") & (df["conservative_eval_eligible"] == True)].reset_index(drop=True)
    df_test_full = df[df["split"] == "test"].reset_index(drop=True)

    pos_weight_val = compute_train_pos_weight(df_train)
    print(f"Option C2 Loaded | train={len(df_train)} cons_val={len(df_val)} primary_test={len(df_test_primary)} full_test={len(df_test_full)} pos_weight={pos_weight_val}", flush=True)

    train_loader = DataLoader(DocManipulationDataset(df_train, build_train_transform()), batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(DocManipulationDataset(df_val, build_eval_transform()), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_primary_loader = DataLoader(DocManipulationDataset(df_test_primary, build_eval_transform()), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_full_loader = DataLoader(DocManipulationDataset(df_test_full, build_eval_transform()), batch_size=args.batch_size, shuffle=False, num_workers=0)

    model = build_efficientnetv2s(pretrained=True).to(device)
    crit = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([pos_weight_val], device=device))
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_score, best_epoch, wait = -1.0, 0, 0
    best_ckpt = args.out_dir / "best_model.pt"
    history = []

    for epoch in range(1, args.epochs + 1):
        t0 = time.perf_counter()
        model.train()
        opt.zero_grad(set_to_none=True)
        running_loss, seen = 0.0, 0
        for step, (x, y) in enumerate(train_loader, 1):
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True).unsqueeze(1)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = crit(logits, y) / args.grad_accum
            scaler.scale(loss).backward()
            if step % args.grad_accum == 0 or step == len(train_loader):
                scaler.step(opt)
                scaler.update()
                opt.zero_grad(set_to_none=True)
            running_loss += float(loss.item()) * args.grad_accum * len(y)
            seen += len(y)
        sched.step()
        tr_loss = running_loss / max(1, seen)

        yv, lv = predict_logits(model, val_loader, device)
        pv = 1.0 / (1.0 + np.exp(-np.clip(lv, -30, 30)))
        val_mf1 = float(f1_score(yv, (pv >= 0.5).astype(int), average="macro", zero_division=0))
        val_auc = float(roc_auc_score(yv, pv))
        dt = round(time.perf_counter() - t0, 1)
        history.append({"epoch": epoch, "train_loss": round(tr_loss, 4), "val_macro_f1": round(val_mf1, 4), "val_roc_auc": round(val_auc, 4), "sec": dt})
        print(f"Epoch {epoch:02d}/{args.epochs} | tr_loss={tr_loss:.4f} | cons_val_mf1={val_mf1:.4f} | cons_val_auc={val_auc:.4f} | {dt}s", flush=True)

        if val_mf1 > best_score:
            best_score, best_epoch, wait = val_mf1, epoch, 0
            torch.save(model.state_dict(), best_ckpt)
        else:
            wait += 1
            if wait >= args.patience:
                print(f"Early stopping at epoch {epoch} (best_epoch={best_epoch}, best_val_mf1={best_score:.4f})", flush=True)
                break

    hist_df = pd.DataFrame(history)
    hist_df.to_csv(args.out_dir / "training_metrics.csv", index=False)

    # Load best checkpoint -> validation-only temperature & threshold calibration
    model.load_state_dict(torch.load(best_ckpt, map_location=device, weights_only=False))
    yv, lv = predict_logits(model, val_loader, device)
    opt_temp = fit_temperature_on_val(lv, yv)
    pv_cal = 1.0 / (1.0 + np.exp(-np.clip(lv / opt_temp, -30, 30)))
    opt_thr = select_threshold_on_val(pv_cal, yv)

    # Frozen evaluation on Primary Conservative Test (262) & Supplementary Full Locked Test (380)
    yt_p, lt_p = predict_logits(model, test_primary_loader, device)
    pt_p = 1.0 / (1.0 + np.exp(-np.clip(lt_p / opt_temp, -30, 30)))
    metrics_primary = compute_metrics(yt_p, pt_p, opt_thr)

    per_cat_primary = {}
    for cat, idxs in df_test_primary.groupby("document_category").groups.items():
        idx_arr = np.array(list(idxs))
        per_cat_primary[str(cat)] = compute_metrics(yt_p[idx_arr], pt_p[idx_arr], opt_thr)

    yt_f, lt_f = predict_logits(model, test_full_loader, device)
    pt_f = 1.0 / (1.0 + np.exp(-np.clip(lt_f / opt_temp, -30, 30)))
    metrics_full = compute_metrics(yt_f, pt_f, opt_thr)

    eval_out = {
        "model": "EfficientNetV2-S (Stage 4A — Option C2)",
        "manifest": args.manifest.as_posix(),
        "best_epoch": best_epoch,
        "pos_weight_train": pos_weight_val,
        "optimal_temperature_val": opt_temp,
        "threshold": opt_thr,
        "conservative_val_metrics": compute_metrics(yv, pv_cal, opt_thr),
        "primary_conservative_test_262": metrics_primary,
        "primary_per_category_262": per_cat_primary,
        "supplementary_full_locked_test_380": metrics_full,
    }
    (args.out_dir / "evaluation_metrics.json").write_text(json.dumps(eval_out, indent=2), encoding="utf-8")
    save_eval_figure(hist_df, yt_p, pt_p, metrics_primary["confusion_matrix"], args.out_dir / "stage4a_optionC2_evaluation_300dpi.png")
    print("TRAINING_AND_EVAL_COMPLETE:", json.dumps(metrics_primary, indent=2), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--lr", type=float, default=1e-4)
    args = parser.parse_args()
    train_and_evaluate(args)


if __name__ == "__main__":
    main()
