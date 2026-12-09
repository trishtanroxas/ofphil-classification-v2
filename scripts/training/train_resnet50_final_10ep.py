"""
OFPHIL — Stage 1 ResNet-50 Final 10-Epoch Training & Complete Evaluation
- Dataset: manifest_resnet50_jpeg95_v2_proposed.csv (838 train / 211 val / 205 locked test)
- Fresh ImageNet pretrained ResNet-50 (ResNet50_Weights.IMAGENET1K_V2)
- Strict max_epochs = 10, batch_size = 8, 224x224, AdamW, FP16 AMP, weighted CrossEntropyLoss(label_smoothing=0.05)
- Best checkpoint selected by Validation Macro F1
- Outputs saved to models/.../final_v6_jpeg95_10ep/ & reports/pipeline_1/resnet50_final_10ep/
  (preserves final_v3, final_v4_jpeg95, final_v5_jpeg95_balanced untouched)
"""
import csv
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv"
OUT_MODEL_DIR = ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v6_jpeg95_10ep"
OUT_REPORT_DIR = ROOT / "reports/pipeline_1/resnet50_final_10ep"
OUT_MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = ["government_id", "certificate_of_indigency", "electricity_bill", "water_bill", "medical_certificate"]
SEED = 42
MAX_EPOCHS = 10
BATCH_SIZE = 8
IMG_SIZE = 224
LR = 1e-4
WEIGHT_DECAY = 1e-4


def seed_all(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class DocClsDataset(Dataset):
    def __init__(self, rows, tf):
        self.rows = rows
        self.tf = tf

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        r = self.rows[idx]
        p = ROOT / r["file_path"]
        im = Image.open(p).convert("RGB")
        return self.tf(im), int(r["label"])


@torch.no_grad()
def eval_split(model, loader, crit, device):
    model.eval()
    total_loss = 0.0
    y_true, y_pred, probs = [], [], []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            logits = model(x)
            loss = crit(logits, y)
        total_loss += loss.item() * x.size(0)
        p = torch.softmax(logits.float(), dim=1).cpu().numpy()
        probs.append(p)
        y_pred.extend(p.argmax(axis=1).tolist())
        y_true.extend(y.cpu().numpy().tolist())
    probs_np = np.vstack(probs)
    yt = np.array(y_true)
    yp = np.array(y_pred)
    try:
        m_auc = float(roc_auc_score(yt, probs_np, multi_class="ovr", average="macro"))
    except Exception:
        m_auc = 0.0
    return {
        "loss": round(total_loss / max(1, len(yt)), 5),
        "accuracy": round(float(accuracy_score(yt, yp)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, yp)), 4),
        "macro_precision": round(float(precision_score(yt, yp, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(yt, yp, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, yp, average="macro", zero_division=0)), 4),
        "macro_roc_auc": round(m_auc, 4),
        "y_true": yt,
        "y_pred": yp,
        "probs": probs_np,
    }


def save_plots(history, yt, yp):
    eps = [h["epoch"] for h in history]
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    axes[0].plot(eps, [h["train_loss"] for h in history], label="Train Loss", marker="o")
    axes[0].plot(eps, [h["val_loss"] for h in history], label="Val Loss", marker="o")
    axes[0].set_title("ResNet-50 Loss (10 Epochs)")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(eps, [h["train_acc"] for h in history], label="Train Acc", marker="o")
    axes[1].plot(eps, [h["val_acc"] for h in history], label="Val Acc", marker="o")
    axes[1].set_title("ResNet-50 Accuracy")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    axes[2].plot(eps, [h["val_macro_f1"] for h in history], label="Val Macro F1", marker="o", color="tab:green")
    axes[2].plot(eps, [h["val_macro_prec"] for h in history], label="Val Macro Prec", linestyle="--")
    axes[2].plot(eps, [h["val_macro_rec"] for h in history], label="Val Macro Rec", linestyle="--")
    axes[2].set_title("Validation Macro Precision / Recall / F1")
    axes[2].set_xlabel("Epoch")
    axes[2].legend()
    axes[2].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(OUT_REPORT_DIR / "resnet50_10ep_training_curves_300dpi.png", dpi=300)
    plt.close()

    cm = confusion_matrix(yt, yp, labels=list(range(5)))
    cm_norm = cm.astype(float) / np.maximum(1, cm.sum(axis=1, keepdims=True))
    for mat, title, fname, fmt in [
        (cm, "ResNet-50 Locked Test Confusion Matrix (n=205)", "confusion_matrix_test_300dpi.png", "d"),
        (cm_norm, "ResNet-50 Locked Test Normalized Confusion Matrix", "confusion_matrix_test_norm_300dpi.png", ".2f"),
    ]:
        fig, ax = plt.subplots(figsize=(7, 6))
        im = ax.imshow(mat, cmap="Blues")
        ax.set_xticks(range(5))
        ax.set_yticks(range(5))
        ax.set_xticklabels(CLASS_NAMES, rotation=25, ha="right", fontsize=9)
        ax.set_yticklabels(CLASS_NAMES, fontsize=9)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_title(title)
        for i in range(5):
            for j in range(5):
                val = mat[i, j]
                ax.text(j, i, format(val, fmt), ha="center", va="center",
                        color="white" if val > mat.max() / 2 else "black", fontsize=10, fontweight="bold")
        plt.colorbar(im, ax=ax)
        plt.tight_layout()
        plt.savefig(OUT_REPORT_DIR / fname, dpi=300)
        plt.close()


def save_notebook():
    nb = {
        "cells": [
            {"cell_type": "markdown", "metadata": {}, "source": ["# OFPHIL — Stage 1 ResNet-50 Final 10-Epoch Evaluation\n", "Evaluates `final_v6_jpeg95_10ep/best_model.pt` on Validation (n=211) and Locked Test (n=205)."]},
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [
                "import json\nfrom pathlib import Path\n",
                "res = json.loads(Path('evaluation_results.json').read_text(encoding='utf-8'))\n",
                "print('Best Epoch:', res['best_epoch'])\n",
                "print('Val Overall:', res['val_overall'])\n",
                "print('Locked Test Overall (205):', res['test_overall_205'])\n",
                "print('Primary Conservative Test (161):', res['test_conservative_161'])\n",
            ]},
        ],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "version": "3.12"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    (OUT_REPORT_DIR / "ResNet50_Final_10ep_Evaluation.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")


def main():
    seed_all(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[ResNet-50 10ep] Device: {device} ({torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'})", flush=True)

    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    tr_rows = [r for r in rows if r["split"] == "train"]
    va_rows = [r for r in rows if r["split"] == "val"]
    te_rows = [r for r in rows if r["split"] == "test"]
    print(f"[ResNet-50 10ep] Splits — Train: {len(tr_rows)}, Val: {len(va_rows)}, Locked Test: {len(te_rows)}", flush=True)

    train_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.RandomRotation(degrees=5),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(DocClsDataset(tr_rows, train_tf), batch_size=BATCH_SIZE, shuffle=True, num_workers=0, pin_memory=(device.type == "cuda"))
    va_loader = DataLoader(DocClsDataset(va_rows, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))
    te_loader = DataLoader(DocClsDataset(te_rows, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))

    counts = np.bincount([int(r["label"]) for r in tr_rows], minlength=5)
    cls_w = torch.tensor([len(tr_rows) / (5.0 * max(1, c)) for c in counts], dtype=torch.float32, device=device)

    model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.fc.in_features, 5))
    model = model.to(device)

    crit = nn.CrossEntropyLoss(weight=cls_w, label_smoothing=0.05)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=MAX_EPOCHS, eta_min=1e-6)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    history = []
    best_mf1 = -1.0
    best_ep = 0
    best_ckpt = OUT_MODEL_DIR / "best_model.pt"

    for ep in range(1, MAX_EPOCHS + 1):
        t0 = time.time()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        model.train()
        tr_loss = 0.0
        tr_corr = 0
        for x, y in tr_loader:
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = crit(logits, y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_loss += loss.item() * x.size(0)
            tr_corr += int((logits.argmax(dim=1) == y).sum().item())
        sched.step()
        tr_loss /= len(tr_rows)
        tr_acc = tr_corr / len(tr_rows)
        va = eval_split(model, va_loader, crit, device)
        dur = round(time.time() - t0, 2)
        vram = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

        rec = {
            "epoch": ep,
            "train_loss": round(tr_loss, 5),
            "train_acc": round(tr_acc, 4),
            "val_loss": va["loss"],
            "val_acc": va["accuracy"],
            "val_macro_prec": va["macro_precision"],
            "val_macro_rec": va["macro_recall"],
            "val_macro_f1": va["macro_f1"],
            "val_macro_roc_auc": va["macro_roc_auc"],
            "duration_s": dur,
            "gpu_mem_mb": vram,
        }
        history.append(rec)
        print(
            f"Epoch {ep:02d}/{MAX_EPOCHS} | tr_loss={rec['train_loss']:.4f} tr_acc={rec['train_acc']:.4f} "
            f"| val_loss={rec['val_loss']:.4f} val_acc={rec['val_acc']:.4f} macro_f1={rec['val_macro_f1']:.4f} "
            f"auc={rec['val_macro_roc_auc']:.4f} | {dur:.1f}s | {vram:.0f}MB",
            flush=True,
        )
        if va["macro_f1"] > best_mf1:
            best_mf1 = va["macro_f1"]
            best_ep = ep
            torch.save({"best_epoch": ep, "val_macro_f1": best_mf1, "model_state_dict": model.state_dict()}, best_ckpt)

    with (OUT_REPORT_DIR / "training_history.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0].keys()))
        w.writeheader()
        w.writerows(history)

    # Load best checkpoint & evaluate on Val (211) and Locked Test (205 & 161 conservative)
    ckpt = torch.load(best_ckpt, map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state_dict"])
    va_best = eval_split(model, va_loader, crit, device)
    te_all = eval_split(model, te_loader, crit, device)

    cons_idxs = [i for i, r in enumerate(te_rows) if str(r.get("conservative_eval_eligible")).lower() == "true"]
    yt_c = te_all["y_true"][cons_idxs]
    yp_c = te_all["y_pred"][cons_idxs]

    save_plots(history, te_all["y_true"], te_all["y_pred"])
    save_notebook()

    out = {
        "model": "ResNet-50",
        "max_epochs": MAX_EPOCHS,
        "best_epoch": best_ep,
        "checkpoint": str(best_ckpt.relative_to(ROOT)),
        "activated_in_production": False,
        "val_overall": {k: va_best[k] for k in ("loss", "accuracy", "balanced_accuracy", "macro_precision", "macro_recall", "macro_f1", "macro_roc_auc")},
        "test_overall_205": {k: te_all[k] for k in ("loss", "accuracy", "balanced_accuracy", "macro_precision", "macro_recall", "macro_f1", "macro_roc_auc")},
        "test_conservative_161": {
            "n": len(cons_idxs),
            "accuracy": round(float(accuracy_score(yt_c, yp_c)), 4),
            "balanced_accuracy": round(float(balanced_accuracy_score(yt_c, yp_c)), 4),
            "macro_precision": round(float(precision_score(yt_c, yp_c, average="macro", zero_division=0)), 4),
            "macro_recall": round(float(recall_score(yt_c, yp_c, average="macro", zero_division=0)), 4),
            "macro_f1": round(float(f1_score(yt_c, yp_c, average="macro", zero_division=0)), 4),
        },
        "test_per_class_205": classification_report(te_all["y_true"], te_all["y_pred"], target_names=CLASS_NAMES, output_dict=True, zero_division=0),
        "test_confusion_matrix_205": confusion_matrix(te_all["y_true"], te_all["y_pred"], labels=list(range(5))).tolist(),
    }
    (OUT_REPORT_DIR / "evaluation_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("[ResNet-50 10ep] DONE! Best Ep:", best_ep, "| Test-205:", out["test_overall_205"], "| Test-161:", out["test_conservative_161"], flush=True)


if __name__ == "__main__":
    main()
