"""
OFPHIL — EfficientNetV2-S Manipulation Detection Training & Evaluation
Trains a single ImageNet-pretrained EfficientNetV2-S (384x384, batch=2, FP16 AMP,
AdamW, BCEWithLogitsLoss, max 50 epochs, early stopping patience=10) on the locked
dataset containing both Government IDs and Supporting Documents.

Does NOT activate the checkpoint in production.
"""
import csv
import io
import json
import os
import random
import time
from pathlib import Path
from collections import defaultdict

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    roc_curve,
)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "data" / "processed" / "authenticity" / "efficientnetv2s_stage4a_jpeg95_v1" / "manifest_locked.csv"
MODEL_OUT_DIR = ROOT / "models" / "pipeline_1" / "stage_04_authenticity" / "efficientnetv2_s_v4_jpeg95"
REPORT_OUT_DIR = ROOT / "reports" / "pipeline_1" / "efficientnetv2_s_v4_jpeg95"
MODEL_OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_OUT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_SIZE = 384
BATCH_SIZE = 2
MAX_EPOCHS = 50
PATIENCE = 10
LR = 1e-4
WEIGHT_DECAY = 1e-4


def seed_everything(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class DocumentDataset(Dataset):
    def __init__(self, rows, transform=None):
        self.rows = rows
        self.transform = transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        r = self.rows[idx]
        p = Path(r["image_path"])
        if not p.is_absolute():
            p = ROOT / p
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            if self.transform:
                im = self.transform(im)
        return im, torch.tensor(float(r["label"]), dtype=torch.float32), idx


class RandomJPEGRecompression:
    """Symmetric training-only JPEG recompression (quality 40-95) to eliminate JPEG vs PNG shortcuts."""
    def __init__(self, quality_min=40, quality_max=95, p=0.65):
        self.quality_min = quality_min
        self.quality_max = quality_max
        self.p = p

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() > self.p:
            return img
        q = random.randint(self.quality_min, self.quality_max)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        buf.seek(0)
        return Image.open(buf).convert("RGB")


class RandomResolutionDegradation:
    """Mild symmetric downscale-upscale to reduce camera-vs-digital sharpness/resolution shortcuts."""
    def __init__(self, scale_min=0.50, scale_max=0.85, p=0.35):
        self.scale_min = scale_min
        self.scale_max = scale_max
        self.p = p

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() > self.p:
            return img
        w, h = img.size
        s = random.uniform(self.scale_min, self.scale_max)
        nw, nh = max(64, int(w * s)), max(64, int(h * s))
        return img.resize((nw, nh), Image.Resampling.BILINEAR).resize((w, h), Image.Resampling.BILINEAR)


class RandomGaussianNoise:
    """Mild symmetric additive Gaussian noise on [0, 1] tensors."""
    def __init__(self, std_min=0.008, std_max=0.025, p=0.25):
        self.std_min = std_min
        self.std_max = std_max
        self.p = p

    def __call__(self, tensor: torch.Tensor) -> torch.Tensor:
        if random.random() > self.p:
            return tensor
        std = random.uniform(self.std_min, self.std_max)
        return torch.clamp(tensor + torch.randn_like(tensor) * std, 0.0, 1.0)


def get_transforms():
    # Symmetric, label-preserving training-only augmentation applied identically to Authentic and Synthetic
    # to mitigate JPEG/PNG format, resolution, sharpness, noise, and photocopy/grayscale shortcuts.
    train_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        RandomResolutionDegradation(scale_min=0.50, scale_max=0.85, p=0.35),
        RandomJPEGRecompression(quality_min=40, quality_max=95, p=0.65),
        transforms.RandomApply([transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 1.0))], p=0.25),
        transforms.RandomGrayscale(p=0.25),
        transforms.ColorJitter(brightness=0.20, contrast=0.25, saturation=0.20, hue=0.02),
        transforms.RandomPerspective(distortion_scale=0.08, p=0.25),
        transforms.RandomRotation(degrees=5),
        transforms.ToTensor(),
        RandomGaussianNoise(std_min=0.008, std_max=0.025, p=0.25),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return train_tf, eval_tf


def build_model():
    weights = models.EfficientNet_V2_S_Weights.IMAGENET1K_V1
    model = models.efficientnet_v2_s(weights=weights)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, 1)
    return model


@torch.no_grad()
def evaluate_loader(model, loader, criterion, device, threshold=0.5):
    model.eval()
    total_loss = 0.0
    all_logits = []
    all_labels = []
    for imgs, labels, _ in loader:
        imgs = imgs.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            logits = model(imgs).squeeze(-1)
            loss = criterion(logits, labels)
        total_loss += loss.item() * imgs.size(0)
        all_logits.extend(logits.float().cpu().numpy().tolist())
        all_labels.extend(labels.cpu().numpy().tolist())

    logits_np = np.array(all_logits, dtype=np.float64)
    probs_np = 1.0 / (1.0 + np.exp(-np.clip(logits_np, -50, 50)))
    labels_np = np.array(all_labels, dtype=np.int32)
    preds_np = (probs_np >= threshold).astype(np.int32)

    avg_loss = total_loss / max(1, len(labels_np))
    acc = float(accuracy_score(labels_np, preds_np))
    prec = float(precision_score(labels_np, preds_np, zero_division=0))
    rec = float(recall_score(labels_np, preds_np, zero_division=0))
    f1 = float(f1_score(labels_np, preds_np, zero_division=0))
    auc = float(roc_auc_score(labels_np, probs_np)) if len(np.unique(labels_np)) > 1 else 0.0
    return {
        "loss": round(avg_loss, 5),
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "roc_auc": round(auc, 4),
        "logits": logits_np,
        "probs": probs_np,
        "labels": labels_np,
        "preds": preds_np,
    }


def select_validation_threshold(probs, labels):
    best_t, best_f1 = 0.50, -1.0
    for t in np.linspace(0.05, 0.95, 91):
        preds = (probs >= t).astype(np.int32)
        f1 = f1_score(labels, preds, zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(round(t, 3))
    return best_t, round(float(best_f1), 4)


def compute_group_metrics(rows, probs, labels, threshold):
    out = {}
    by_cat = defaultdict(list)
    by_fam = defaultdict(list)
    for i, r in enumerate(rows):
        by_cat[r["document_category"]].append(i)
        by_fam[r["document_family"]].append(i)

    def _calc(idxs):
        y = labels[idxs]
        p = probs[idxs]
        yhat = (p >= threshold).astype(np.int32)
        return {
            "n": int(len(idxs)),
            "authentic": int((y == 0).sum()),
            "synthetic": int((y == 1).sum()),
            "accuracy": round(float(accuracy_score(y, yhat)), 4),
            "precision": round(float(precision_score(y, yhat, zero_division=0)), 4),
            "recall": round(float(recall_score(y, yhat, zero_division=0)), 4),
            "f1": round(float(f1_score(y, yhat, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y, p)), 4) if len(np.unique(y)) > 1 else None,
        }

    out["by_family"] = {k: _calc(v) for k, v in sorted(by_fam.items())}
    out["by_category"] = {k: _calc(v) for k, v in sorted(by_cat.items())}
    return out


def save_plots(history, test_labels, test_probs, test_preds, threshold):
    epochs = [h["epoch"] for h in history]
    # 1. Training curves
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    axes[0].plot(epochs, [h["train_loss"] for h in history], label="Train Loss")
    axes[0].plot(epochs, [h["val_loss"] for h in history], label="Val Loss")
    axes[0].set_title("EfficientNetV2-S Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(epochs, [h["val_roc_auc"] for h in history], label="Val ROC-AUC", color="tab:green")
    axes[1].plot(epochs, [h["val_f1"] for h in history], label="Val F1", color="tab:orange")
    axes[1].set_title("Validation ROC-AUC & F1")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    axes[2].plot(epochs, [h["val_accuracy"] for h in history], label="Val Accuracy", color="tab:blue")
    axes[2].set_title("Validation Accuracy")
    axes[2].set_xlabel("Epoch")
    axes[2].legend()
    axes[2].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(REPORT_OUT_DIR / "training_curves.png", dpi=150)
    plt.close()

    # 2. Confusion Matrix
    cm = confusion_matrix(test_labels, test_preds)
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Authentic (0)", "Synthetic (1)"])
    ax.set_yticklabels(["Authentic (0)", "Synthetic (1)"])
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(f"EfficientNetV2-S Locked Test Confusion Matrix (t={threshold})")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=13, fontweight="bold")
    plt.colorbar(im, ax=ax)
    plt.tight_layout()
    plt.savefig(REPORT_OUT_DIR / "confusion_matrix_test.png", dpi=150)
    plt.close()

    # 3. ROC Curve
    fpr, tpr, _ = roc_curve(test_labels, test_probs)
    auc = roc_auc_score(test_labels, test_probs)
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    ax.plot(fpr, tpr, label=f"EfficientNetV2-S (AUC = {auc:.4f})", lw=2)
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("EfficientNetV2-S Locked Test ROC Curve")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(REPORT_OUT_DIR / "roc_curve_test.png", dpi=150)
    plt.close()


def save_notebook():
    nb = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# OFPHIL — EfficientNetV2-S Manipulation Detection Evaluation\n",
                    "Evaluates the locked EfficientNetV2-S checkpoint on the combined Government ID + Supporting Document test set."
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "import json\n",
                    "from pathlib import Path\n",
                    "res = json.loads(Path('evaluation_results.json').read_text(encoding='utf-8'))\n",
                    "print('Model:', res['model_name'])\n",
                    "print('Best Epoch:', res['best_epoch'], '| Threshold (val):', res['calibrated_threshold'])\n",
                    "print('Locked Test Overall:', res['test_overall'])\n",
                    "print('By Family:', res['test_breakdown']['by_family'])\n",
                    "print('By Category:', res['test_breakdown']['by_category'])\n",
                ],
            },
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    (REPORT_OUT_DIR / "EfficientNetV2S_Evaluation.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")


def main():
    seed_everything(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[EfficientNetV2-S] Device: {device} | CUDA: {torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'}", flush=True)

    rows = list(csv.DictReader(MANIFEST_PATH.open(encoding="utf-8")))
    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "val"]
    test_rows = [r for r in rows if r["split"] == "test"]
    print(f"[EfficientNetV2-S] Splits — Train: {len(train_rows)}, Val: {len(val_rows)}, Test: {len(test_rows)}", flush=True)

    train_tf, eval_tf = get_transforms()
    train_loader = DataLoader(DocumentDataset(train_rows, train_tf), batch_size=BATCH_SIZE, shuffle=True, drop_last=True, num_workers=0, pin_memory=(device.type == "cuda"))
    val_loader = DataLoader(DocumentDataset(val_rows, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))
    test_loader = DataLoader(DocumentDataset(test_rows, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))

    model = build_model().to(device)
    n_neg = sum(1 for r in train_rows if int(r["label"]) == 0)
    n_pos = sum(1 for r in train_rows if int(r["label"]) == 1)
    pos_weight = torch.tensor([n_neg / max(1, n_pos)], dtype=torch.float32, device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=MAX_EPOCHS, eta_min=1e-6)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    history = []
    best_val_auc = -1.0
    best_epoch = 0
    epochs_no_improve = 0
    best_ckpt_path = MODEL_OUT_DIR / "best_model.pt"

    for epoch in range(1, MAX_EPOCHS + 1):
        t0 = time.time()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()

        model.train()
        running_loss = 0.0
        for imgs, labels, _ in train_loader:
            imgs = imgs.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(imgs).squeeze(-1)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer)
            scaler.update()
            running_loss += loss.item() * imgs.size(0)

        scheduler.step()
        train_loss = running_loss / max(1, len(train_rows))
        val_res = evaluate_loader(model, val_loader, criterion, device, threshold=0.5)
        dur = round(time.time() - t0, 2)
        gpu_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

        rec = {
            "epoch": epoch,
            "train_loss": round(train_loss, 5),
            "val_loss": val_res["loss"],
            "val_accuracy": val_res["accuracy"],
            "val_precision": val_res["precision"],
            "val_recall": val_res["recall"],
            "val_f1": val_res["f1"],
            "val_roc_auc": val_res["roc_auc"],
            "duration_s": dur,
            "gpu_mem_mb": gpu_mb,
        }
        history.append(rec)
        print(
            f"Epoch {epoch:02d}/{MAX_EPOCHS} | tr_loss={rec['train_loss']:.4f} | val_loss={rec['val_loss']:.4f} "
            f"| acc={rec['val_accuracy']:.4f} prec={rec['val_precision']:.4f} rec={rec['val_recall']:.4f} "
            f"f1={rec['val_f1']:.4f} auc={rec['val_roc_auc']:.4f} | {dur:.1f}s | {gpu_mb:.0f}MB",
            flush=True,
        )

        if val_res["roc_auc"] > best_val_auc + 1e-4:
            best_val_auc = val_res["roc_auc"]
            best_epoch = epoch
            epochs_no_improve = 0
            torch.save(
                {
                    "model_name": "EfficientNetV2-S",
                    "epoch": epoch,
                    "val_roc_auc": best_val_auc,
                    "val_f1": val_res["f1"],
                    "img_size": IMG_SIZE,
                    "state_dict": model.state_dict(),
                },
                best_ckpt_path,
            )
        else:
            epochs_no_improve += 1
            if epochs_no_improve >= PATIENCE:
                print(f"[EfficientNetV2-S] Early stopping triggered at epoch {epoch} (best epoch: {best_epoch}, best val AUC: {best_val_auc:.4f})", flush=True)
                break

    # Save training history
    with (REPORT_OUT_DIR / "training_history.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0].keys()))
        w.writeheader()
        w.writerows(history)
    (REPORT_OUT_DIR / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")

    # Reload best checkpoint -> Validation-only threshold calibration -> Locked test evaluation
    ckpt = torch.load(best_ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["state_dict"])

    val_best = evaluate_loader(model, val_loader, criterion, device, threshold=0.5)
    best_thresh, val_cal_f1 = select_validation_threshold(val_best["probs"], val_best["labels"])
    val_at_thresh = evaluate_loader(model, val_loader, criterion, device, threshold=best_thresh)
    test_res = evaluate_loader(model, test_loader, criterion, device, threshold=best_thresh)
    test_breakdown = compute_group_metrics(test_rows, test_res["probs"], test_res["labels"], best_thresh)

    # Update checkpoint metadata with validation-calibrated threshold
    ckpt["calibrated_threshold"] = best_thresh
    torch.save(ckpt, best_ckpt_path)

    save_plots(history, test_res["labels"], test_res["probs"], test_res["preds"], best_thresh)
    save_notebook()

    cm = confusion_matrix(test_res["labels"], test_res["preds"]).tolist()
    eval_summary = {
        "model_name": "EfficientNetV2-S",
        "manifest": str(MANIFEST_PATH.relative_to(ROOT)),
        "checkpoint": str(best_ckpt_path.relative_to(ROOT)),
        "activated_in_production": False,
        "config": {
            "img_size": IMG_SIZE,
            "batch_size": BATCH_SIZE,
            "fp16_amp": True,
            "optimizer": "AdamW",
            "lr": LR,
            "loss": "BCEWithLogitsLoss",
            "max_epochs": MAX_EPOCHS,
            "early_stopping_patience": PATIENCE,
            "symmetric_photocopy_augmentation": True,
        },
        "best_epoch": best_epoch,
        "epochs_completed": len(history),
        "calibrated_threshold": best_thresh,
        "val_overall": {k: val_at_thresh[k] for k in ("loss", "accuracy", "precision", "recall", "f1", "roc_auc")},
        "test_overall": {k: test_res[k] for k in ("loss", "accuracy", "precision", "recall", "f1", "roc_auc")},
        "test_confusion_matrix": {"tn": cm[0][0], "fp": cm[0][1], "fn": cm[1][0], "tp": cm[1][1]},
        "test_breakdown": test_breakdown,
    }
    (REPORT_OUT_DIR / "evaluation_results.json").write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")
    print("[EfficientNetV2-S] DONE! Test Overall:", eval_summary["test_overall"], "CM:", eval_summary["test_confusion_matrix"], flush=True)


if __name__ == "__main__":
    main()
