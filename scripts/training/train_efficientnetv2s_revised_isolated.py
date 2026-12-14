"""Isolated Revised EfficientNetV2-S Training & Evaluation (Authentic vs. Synthetic).

- Strictly isolated under experiments/efficientnetv2s_revised_dataset/training_run/
- Does NOT modify production checkpoints, SOP 1, or any other Pipeline 1 component
- Uniform 384x384 input resolution + equivalent training-only augmentations on BOTH classes
- Validation-based best checkpoint selection + early stopping (patience=5)
- Exports all metrics, individual 300-DPI figures, and EFFICIENTNETV2S_REVISED_TRAINING_RESULTS.zip
"""
from __future__ import annotations

import json
import random
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    auc,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
DS_DIR = ROOT / "experiments/efficientnetv2s_revised_dataset"
MANIFEST = DS_DIR / "revised_dataset_manifest.csv"
RUN_DIR = DS_DIR / "training_run"
FIG_DIR = RUN_DIR / "figures"
ZIP_PATH = ROOT / "EFFICIENTNETV2S_REVISED_TRAINING_RESULTS.zip"

NAVY, TEAL, CORAL, SAGE, SLATE = "#1B365D", "#2E86AB", "#C85A53", "#3D7A5A", "#5C768D"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})


def seed_all(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class AddGaussianNoise:
    def __init__(self, std: float = 0.02, p: float = 0.35):
        self.std = std
        self.p = p

    def __call__(self, tensor: torch.Tensor) -> torch.Tensor:
        if random.random() < self.p:
            return torch.clamp(tensor + torch.randn_like(tensor) * self.std, 0.0, 1.0)
        return tensor


class DocDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        img = Image.open(ROOT / row["proc_rel_path"]).convert("RGB")
        return self.tfm(img), int(row["label"]), str(row["sample_id"]), str(row["category"])


def plot_line(x, y, xlabel, ylabel, title, color, out_path: Path, best_x=None):
    fig, ax = plt.subplots(figsize=(7.0, 4.3), dpi=300)
    ax.plot(x, y, marker="o", markersize=4, lw=2, color=color, label=ylabel)
    if best_x is not None and best_x in x:
        ax.axvline(best_x, color=CORAL, linestyle="--", lw=1.2, label=f"Best Epoch ({best_x})")
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    seed_all(42)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(MANIFEST)

    # Phase 2: Recompute 384x384 uniform-resolution shortcut AUC on dev only (no width/height/aspect)
    dev_df = df[df["split"].isin(["train", "val"])].reset_index(drop=True)
    feats_384 = []
    for p_rel in dev_df["proc_rel_path"]:
        im = cv2.imread(str(ROOT / p_rel))
        im384 = cv2.resize(im, (384, 384), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(im384, cv2.COLOR_BGR2GRAY)
        feats_384.append([float(np.mean(g)), float(np.std(g)), float(cv2.Laplacian(g, cv2.CV_64F).var())])
    X384 = np.array(feats_384)
    y_dev = dev_df["label"].values
    g_dev = dev_df["template_cluster_id"].values
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    sc_aucs = []
    for tr_i, va_i in sgkf.split(X384, y_dev, g_dev):
        rf = RandomForestClassifier(n_estimators=150, max_depth=5, random_state=42)
        rf.fit(X384[tr_i], y_dev[tr_i])
        sc_aucs.append(round(float(roc_auc_score(y_dev[va_i], rf.predict_proba(X384[va_i])[:, 1])), 4))
    sc384_mean = round(float(np.mean(sc_aucs)), 4)
    print(f"[Phase 2] Uniform 384x384 3-feature shortcut 5-fold CV AUC: {sc384_mean} (folds: {sc_aucs})")

    # Phase 3: Controlled EfficientNetV2-S Training
    train_tfm = transforms.Compose([
        transforms.RandomResizedCrop(384, scale=(0.85, 1.0)),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.RandomPerspective(distortion_scale=0.15, p=0.4),
        transforms.RandomApply([transforms.GaussianBlur(kernel_size=3)], p=0.3),
        transforms.ToTensor(),
        AddGaussianNoise(std=0.02, p=0.35),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_df = df[df["split"] == "train"].reset_index(drop=True)
    va_df = df[df["split"] == "val"].reset_index(drop=True)
    te_df = df[df["split"] == "test"].reset_index(drop=True)

    tr_loader = DataLoader(DocDataset(tr_df, train_tfm), batch_size=8, shuffle=True, num_workers=0)
    va_loader = DataLoader(DocDataset(va_df, eval_tfm), batch_size=8, shuffle=False, num_workers=0)
    te_loader = DataLoader(DocDataset(te_df, eval_tfm), batch_size=8, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    in_f = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=0.4, inplace=True), nn.Linear(in_f, 2))
    model.to(device)

    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-4)
    max_epochs, patience = 15, 5
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max_epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_val_loss = float("inf")
    best_ep = 1
    no_improve = 0
    history: List[Dict[str, Any]] = []
    ckpt_path = RUN_DIR / "best_efficientnetv2s_revised.pt"

    t0 = time.perf_counter()
    for ep in range(1, max_epochs + 1):
        model.train()
        tr_loss_sum, tr_correct, tr_n = 0.0, 0, 0
        for x, y, _, _ in tr_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = criterion(logits, y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            tr_loss_sum += float(loss.item()) * len(y)
            tr_correct += int((logits.argmax(1) == y).sum().item())
            tr_n += len(y)
        scheduler.step()

        model.eval()
        va_loss_sum, va_correct, va_n = 0.0, 0, 0
        with torch.inference_mode():
            for x, y, _, _ in va_loader:
                x, y = x.to(device), y.to(device)
                logits = model(x)
                loss = criterion(logits, y)
                va_loss_sum += float(loss.item()) * len(y)
                va_correct += int((logits.argmax(1) == y).sum().item())
                va_n += len(y)

        tr_loss, tr_acc = tr_loss_sum / tr_n, tr_correct / tr_n
        va_loss, va_acc = va_loss_sum / va_n, va_correct / va_n
        history.append({"epoch": ep, "train_loss": round(tr_loss, 5), "val_loss": round(va_loss, 5),
                        "train_acc": round(tr_acc, 5), "val_acc": round(va_acc, 5)})
        print(f"Epoch {ep:02d}/{max_epochs} | tr_loss={tr_loss:.4f} tr_acc={tr_acc:.4f} | va_loss={va_loss:.4f} va_acc={va_acc:.4f}")

        if va_loss < best_val_loss:
            best_val_loss = va_loss
            best_ep = ep
            no_improve = 0
            torch.save(model.state_dict(), ckpt_path)
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"Early stopping triggered at epoch {ep} (best_epoch={best_ep})")
                break

    train_sec = round(time.perf_counter() - t0, 1)
    hist_df = pd.DataFrame(history)
    hist_df.to_csv(RUN_DIR / "training_history.csv", index=False)

    # Phase 4: Evaluate Best Validation Checkpoint on Test Split
    model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))
    model.eval()
    y_true, y_prob, sids, cats_te = [], [], [], []
    with torch.inference_mode():
        for x, y, sid, cat in te_loader:
            logits = model(x.to(device))
            probs = torch.softmax(logits, dim=1)[:, 1].cpu().numpy()
            y_true.extend(y.numpy().tolist())
            y_prob.extend(probs.tolist())
            sids.extend(sid)
            cats_te.extend(cat)

    y_true = np.array(y_true)
    y_prob = np.array(y_prob)
    y_pred = (y_prob >= 0.5).astype(int)
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()

    pred_df = pd.DataFrame({"sample_id": sids, "category": cats_te, "y_true": y_true, "y_prob": np.round(y_prob, 5), "y_pred": y_pred})
    pred_df.to_csv(RUN_DIR / "test_predictions_anonymized.csv", index=False)

    per_cat = {}
    for c in sorted(set(cats_te)):
        sub = pred_df[pred_df["category"] == c]
        per_cat[c] = {
            "n": int(len(sub)),
            "accuracy": round(float(accuracy_score(sub["y_true"], sub["y_pred"])), 4),
            "f1": round(float(f1_score(sub["y_true"], sub["y_pred"], zero_division=0)), 4),
        }

    metrics = {
        "experiment_type": "authentic_vs_synthetic_document_classification",
        "device": str(device),
        "train_seconds": train_sec,
        "completed_epochs": int(len(history)),
        "best_epoch": int(best_ep),
        "uniform_384_shortcut_cv_auc": sc384_mean,
        "test_n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "per_category": per_cat,
    }
    (RUN_DIR / "evaluation_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Individual 300-DPI Figures
    eps = hist_df["epoch"].tolist()
    plot_line(eps, hist_df["train_loss"].tolist(), "Epoch", "Training Loss", "EfficientNetV2-S Training Loss", NAVY, FIG_DIR / "training_loss.png", best_ep)
    plot_line(eps, hist_df["val_loss"].tolist(), "Epoch", "Validation Loss", "EfficientNetV2-S Validation Loss", CORAL, FIG_DIR / "validation_loss.png", best_ep)
    plot_line(eps, (hist_df["train_acc"] * 100).tolist(), "Epoch", "Training Accuracy (%)", "EfficientNetV2-S Training Accuracy", TEAL, FIG_DIR / "training_accuracy.png", best_ep)
    plot_line(eps, (hist_df["val_acc"] * 100).tolist(), "Epoch", "Validation Accuracy (%)", "EfficientNetV2-S Validation Accuracy", SAGE, FIG_DIR / "validation_accuracy.png", best_ep)

    # Confusion Matrix
    fig, ax = plt.subplots(figsize=(6.0, 5.0), dpi=300)
    im = ax.imshow(cm, cmap="Blues")
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Authentic", "Synthetic"], yticklabels=["Authentic", "Synthetic"],
           xlabel="Predicted Class", ylabel="Actual Class", title=f"EfficientNetV2-S Confusion Matrix (Test n = {len(y_true)})")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{int(cm[i, j])}", ha="center", va="center", color="white" if cm[i, j] > cm.max()/2 else NAVY, fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "confusion_matrix.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ROC & PR
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=300)
    ax.plot(fpr, tpr, color=NAVY, lw=2.2, label=f"ROC (AUC = {auc(fpr, tpr):.4f})")
    ax.plot([0, 1], [0, 1], color=SLATE, linestyle="--", lw=1.2)
    ax.set(title=f"EfficientNetV2-S ROC Curve (Test n = {len(y_true)})", xlabel="False Positive Rate", ylabel="True Positive Rate")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "roc_curve.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    pr_p, pr_r, _ = precision_recall_curve(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=300)
    ax.plot(pr_r, pr_p, color=TEAL, lw=2.2, label=f"PR (AUC = {auc(pr_r, pr_p):.4f})")
    ax.set(title=f"EfficientNetV2-S Precision-Recall Curve (Test n = {len(y_true)})", xlabel="Recall", ylabel="Precision")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower left")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "pr_curve.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Report & Package ZIP (exclude large .pt weights from ZIP? Keep reports + CSVs + figures clean)
    (RUN_DIR / "FINAL_EVALUATION_REPORT.md").write_text(
        f"# Revised EfficientNetV2-S Training & Evaluation Report\n\n"
        f"**Scope:** Authentic-versus-Synthetic Document Classification (isolated experiment; production checkpoints unchanged).\n"
        f"- **Dataset:** `993` eligible images (`train={len(tr_df)}`, `val={len(va_df)}`, `test={len(te_df)}`), `0` cross-split group/SHA-256 overlap.\n"
        f"- **Uniform 384×384 3-Feature Shortcut CV AUC (Dev Only):** `{sc384_mean:.4f}`\n"
        f"- **Training:** `EfficientNetV2-S` (`IMAGENET1K_V1`), `384×384`, `batch=8`, `AdamW(lr=1e-4, wd=1e-4)`, `dropout=0.4`, `best_epoch={best_ep}/{len(history)}`, `{train_sec}s` on `{device}`.\n\n"
        f"## Test Set Performance (`n = {len(y_true)}`)\n"
        f"- **Accuracy:** `{metrics['accuracy']*100:.2f}%` | **Balanced Accuracy:** `{metrics['balanced_accuracy']*100:.2f}%`\n"
        f"- **Precision:** `{metrics['precision']*100:.2f}%` | **Recall:** `{metrics['recall']*100:.2f}%` | **F1-Score:** `{metrics['f1_score']*100:.2f}%` | **ROC-AUC:** `{metrics['roc_auc']:.4f}`\n"
        f"- **Confusion Matrix:** `TN={tn}, FP={fp}, FN={fn}, TP={tp}`\n",
        encoding="utf-8",
    )

    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RUN_DIR.rglob("*")):
            if p.is_file() and p.suffix != ".pt":
                zf.write(p, str(p.relative_to(DS_DIR)))
        for extra in ["revised_dataset_manifest.csv", "SHORTCUT_REAUDIT_RESULTS.json", "TRAINING_READINESS_REPORT.md", "dataset_distribution.png"]:
            ep_file = DS_DIR / extra
            if ep_file.exists():
                zf.write(ep_file, extra)

    print("DONE:", json.dumps(metrics))


if __name__ == "__main__":
    main()
