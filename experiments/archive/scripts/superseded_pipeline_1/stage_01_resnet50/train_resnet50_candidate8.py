"""
OFPHIL — Pipeline 1 Stage 1 ResNet-50 Candidate 8 Training, Calibration & Verification
Hardware-tuned for NVIDIA RTX 3050 4 GB VRAM (224x224, batch=8, grad_accum=2 -> eff=16, FP16 AMP train, FP32 eval).
Uses EXACT backend class mapping:
  0: government_id, 1: certificate_of_indigency, 2: electricity_bill, 3: water_bill, 4: medical_certificate
"""
from __future__ import annotations

import argparse
import io
import json
import math
import random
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
import torch.nn.functional as F
from PIL import Image, ImageFilter
from scipy.optimize import minimize_scalar
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import label_binarize
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[5]
BACKEND_CLASSES = [
    "government_id",
    "certificate_of_indigency",
    "electricity_bill",
    "water_bill",
    "medical_certificate",
]
NUM_CLASSES = len(BACKEND_CLASSES)
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


class RandomJPEGCompression:
    def __init__(self, p: float = 0.35, quality_range: Tuple[int, int] = (65, 95)):
        self.p = p
        self.quality_range = quality_range

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            q = random.randint(self.quality_range[0], self.quality_range[1])
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=q)
            buf.seek(0)
            return Image.open(buf).convert("RGB")
        return img


class RandomGaussianBlur:
    def __init__(self, p: float = 0.20, sigma_range: Tuple[float, float] = (0.1, 0.8)):
        self.p = p
        self.sigma_range = sigma_range

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            sigma = random.uniform(self.sigma_range[0], self.sigma_range[1])
            return img.filter(ImageFilter.GaussianBlur(radius=sigma))
        return img


class DocDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm: transforms.Compose, ablation: str = "full"):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm
        self.ablation = ablation

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        p = PROJECT_ROOT / str(row["image_path"])
        img = Image.open(p).convert("RGB")
        if self.ablation != "full":
            arr = np.array(img)
            h, w, _ = arr.shape
            if self.ablation == "background_only_70":
                out = arr.copy()
                out[int(h * 0.15) : int(h * 0.85), int(w * 0.15) : int(w * 0.85)] = 0
                img = Image.fromarray(out)
            elif self.ablation == "center_crop_70":
                img = Image.fromarray(arr[int(h * 0.15) : int(h * 0.85), int(w * 0.15) : int(w * 0.85)])
            elif self.ablation == "jpeg50_blur":
                blurred = cv2.GaussianBlur(arr, (5, 5), 1.0)
                buf = io.BytesIO()
                Image.fromarray(blurred).save(buf, format="JPEG", quality=50)
                buf.seek(0)
                img = Image.open(buf).convert("RGB")
        return self.tfm(img), int(row["label"])


def compute_multiclass_ece(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 10) -> float:
    confs = probs.max(axis=1)
    preds = probs.argmax(axis=1)
    accs = (preds == y_true).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (confs >= bins[i]) & (confs < bins[i + 1] if i < n_bins - 1 else confs <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / max(1, n)) * abs(float(accs[mask].mean()) - float(confs[mask].mean()))
    return round(float(ece), 5)


def compute_multiclass_brier(y_true: np.ndarray, probs: np.ndarray) -> float:
    # Standard multiclass Brier score: mean_i sum_k (p_ik - y_ik)^2
    y_oh = np.eye(NUM_CLASSES)[y_true]
    return round(float(np.mean(np.sum((probs - y_oh) ** 2, axis=1))), 5)


def compute_metrics(y_true: np.ndarray, probs: np.ndarray) -> Dict[str, Any]:
    y_pred = probs.argmax(axis=1)
    y_oh = label_binarize(y_true, classes=list(range(NUM_CLASSES)))
    try:
        macro_roc = float(roc_auc_score(y_oh, probs, average="macro", multi_class="ovr"))
        weighted_roc = float(roc_auc_score(y_oh, probs, average="weighted", multi_class="ovr"))
        macro_pr = float(average_precision_score(y_oh, probs, average="macro"))
    except Exception:
        macro_roc, weighted_roc, macro_pr = 0.0, 0.0, 0.0

    cm = confusion_matrix(y_true, y_pred, labels=list(range(NUM_CLASSES)))
    rep = classification_report(y_true, y_pred, labels=list(range(NUM_CLASSES)), target_names=BACKEND_CLASSES, output_dict=True, zero_division=0)
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_precision": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "weighted_recall": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "macro_roc_auc_ovr": round(macro_roc, 4),
        "weighted_roc_auc_ovr": round(weighted_roc, 4),
        "macro_pr_auc": round(macro_pr, 4),
        "multiclass_brier_score": compute_multiclass_brier(y_true, probs),
        "ece": compute_multiclass_ece(y_true, probs),
        "confusion_matrix": cm.tolist(),
        "per_class": {c: {k: round(float(v), 4) for k, v in rep[c].items()} for c in BACKEND_CLASSES},
    }


def fit_temperature(val_logits: np.ndarray, val_labels: np.ndarray) -> float:
    lt = torch.tensor(val_logits, dtype=torch.float32)
    yt = torch.tensor(val_labels, dtype=torch.long)

    def nll(T: float) -> float:
        return float(F.cross_entropy(lt / T, yt).item())

    return float(minimize_scalar(nll, bounds=(0.1, 10.0), method="bounded").x)


@torch.no_grad()
def evaluate_loader(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    model.eval()
    crit = nn.CrossEntropyLoss()
    ys, logits_list = [], []
    total_loss, n_samples = 0.0, 0
    t0 = time.perf_counter()
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)
        logits = model(x).float()
        loss = crit(logits, y)
        ys.append(y.cpu().numpy())
        logits_list.append(logits.cpu().numpy())
        total_loss += float(loss.item()) * len(y)
        n_samples += len(y)
    dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, n_samples)
    y_arr = np.concatenate(ys).astype(int)
    l_arr = np.concatenate(logits_list, axis=0)
    p_arr = torch.softmax(torch.tensor(l_arr), dim=1).numpy()
    return y_arr, l_arr, p_arr, total_loss / max(1, n_samples), dt_ms


def set_train_mode_frozen_bn(model: nn.Module, phase: int) -> None:
    model.train()
    if phase == 1:
        for name, mod in model.named_children():
            if name != "fc":
                mod.eval()
    else:
        for name in ["conv1", "bn1", "layer1", "layer2", "layer3"]:
            getattr(model, name).eval()


def save_plots(hist_df: pd.DataFrame, y_test: np.ndarray, probs: np.ndarray, out_dir: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 10), dpi=300)

    # 1. Learning curves
    ax = axes[0, 0]
    ax.plot(hist_df["epoch"], hist_df["train_loss"], label="Train Loss", color="#2563eb")
    ax.plot(hist_df["epoch"], hist_df["val_loss"], label="Val Loss", color="#dc2626")
    ax2 = ax.twinx()
    ax2.plot(hist_df["epoch"], hist_df["val_macro_f1"], label="Val Macro F1", color="#16a34a", linestyle="--")
    ax.set_title("ResNet-50 C8 — Learning Curves")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Cross-Entropy Loss")
    ax2.set_ylabel("Val Macro F1")
    ax.legend(loc="upper left", fontsize=8)
    ax2.legend(loc="lower right", fontsize=8)

    # 2. Confusion Matrix
    ax = axes[0, 1]
    cm = confusion_matrix(y_test, probs.argmax(axis=1), labels=list(range(NUM_CLASSES)))
    ax.imshow(cm, cmap="Blues")
    short_names = ["GovID", "Indigency", "ElecBill", "WaterBill", "MedCert"]
    for i in range(NUM_CLASSES):
        for j in range(NUM_CLASSES):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=10, fontweight="bold")
    ax.set_xticks(range(NUM_CLASSES))
    ax.set_yticks(range(NUM_CLASSES))
    ax.set_xticklabels(short_names, rotation=30, ha="right", fontsize=8)
    ax.set_yticklabels(short_names, fontsize=8)
    ax.set_title("Locked Test Confusion Matrix")

    # 3. Multiclass OvR ROC
    ax = axes[1, 0]
    y_oh = label_binarize(y_test, classes=list(range(NUM_CLASSES)))
    for i, sname in enumerate(short_names):
        fpr, tpr, _ = roc_curve(y_oh[:, i], probs[:, i])
        auc_v = roc_auc_score(y_oh[:, i], probs[:, i])
        ax.plot(fpr, tpr, label=f"{sname} (AUC={auc_v:.3f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.3)
    ax.set_title("Multiclass OvR ROC Curves")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(fontsize=8)

    # 4. Calibration / Reliability
    ax = axes[1, 1]
    confs = probs.max(axis=1)
    accs = (probs.argmax(axis=1) == y_test).astype(float)
    bins = np.linspace(0, 1, 11)
    xs, ys_cal = [], []
    for i in range(10):
        m = (confs >= bins[i]) & (confs <= bins[i + 1] if i == 9 else confs < bins[i + 1])
        if m.sum() > 0:
            xs.append(float(confs[m].mean()))
            ys_cal.append(float(accs[m].mean()))
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Perfect")
    ax.plot(xs, ys_cal, "o-", color="#7c3aed", label=f"Calibrated (ECE={compute_multiclass_ece(y_test, probs):.4f})")
    ax.set_title("Multiclass Reliability Diagram")
    ax.set_xlabel("Mean Confidence")
    ax.set_ylabel("Empirical Accuracy")
    ax.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_dir / "resnet50_c8_evaluation_300dpi.png", dpi=300)
    plt.close(fig)


def save_gradcam_grid(model: nn.Module, df_test: pd.DataFrame, eval_tfm: transforms.Compose, device: torch.device, out_dir: Path) -> None:
    target_layer = model.layer4[-1]
    fig, axes = plt.subplots(1, NUM_CLASSES, figsize=(15, 3.2), dpi=300)
    model.eval()
    for c_idx, cname in enumerate(BACKEND_CLASSES):
        sub = df_test[df_test["label"] == c_idx]
        if len(sub) == 0:
            continue
        p = PROJECT_ROOT / str(sub.iloc[0]["image_path"])
        img = Image.open(p).convert("RGB")
        x = eval_tfm(img).unsqueeze(0).to(device)
        x.requires_grad_(True)

        acts, grads = [], []
        h1 = target_layer.register_forward_hook(lambda _, __, o: acts.append(o.detach()))
        h2 = target_layer.register_full_backward_hook(lambda _, __, g: grads.append(g[0].detach()))

        logits = model(x)
        prob = float(torch.softmax(logits, dim=1)[0, c_idx].item())
        model.zero_grad()
        logits[0, c_idx].backward()
        h1.remove()
        h2.remove()

        w = grads[0][0].mean(dim=(1, 2), keepdim=True)
        cam = F.relu((w * acts[0][0]).sum(dim=0)).cpu().numpy()
        cam = cv2.resize(cam, (224, 224))
        if cam.max() > 0:
            cam = (cam - cam.min()) / (cam.max() - cam.min())
        rgb = np.array(img.resize((224, 224)))
        hm = cv2.cvtColor(cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
        overlay = np.uint8(0.6 * rgb + 0.4 * hm)

        axes[c_idx].imshow(overlay)
        axes[c_idx].set_title(f"{cname}\np={prob:.3f}", fontsize=8)
        axes[c_idx].axis("off")

    plt.tight_layout()
    plt.savefig(out_dir / "resnet50_c8_gradcam_300dpi.png", dpi=300)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum", type=int, default=2)
    parser.add_argument("--patience", type=int, default=7)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()

    random.seed(808)
    np.random.seed(808)
    torch.manual_seed(808)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    manifest_path = PROJECT_ROOT / "data/processed/classification/resnet50_candidate8/manifest_candidate8_locked.csv"
    out_dir = PROJECT_ROOT / "models/phase_01/resnet50_candidate8"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest_path)
    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    train_tfm = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomRotation(degrees=5),
        transforms.RandomPerspective(distortion_scale=0.05, p=0.25),
        transforms.ColorJitter(brightness=0.12, contrast=0.12),
        transforms.RandomGrayscale(p=0.15),
        RandomGaussianBlur(p=0.20, sigma_range=(0.1, 0.8)),
        RandomJPEGCompression(p=0.35, quality_range=(65, 95)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    eval_tfm = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])

    train_loader = DataLoader(DocDataset(df_train, train_tfm), batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=(device.type == "cuda"))
    val_loader = DataLoader(DocDataset(df_val, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(DocDataset(df_test, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)

    model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    model.fc = nn.Linear(model.fc.in_features, NUM_CLASSES)
    model = model.to(device)

    # Inverse class frequency weights
    counts = np.bincount(df_train["label"].values, minlength=NUM_CLASSES).astype(np.float32)
    class_weights = counts.sum() / (NUM_CLASSES * np.maximum(counts, 1.0))
    criterion = nn.CrossEntropyLoss(weight=torch.tensor(class_weights, device=device), label_smoothing=0.05)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    if args.smoke_test:
        opt = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-4)
        torch.cuda.reset_peak_memory_stats()
        x, y = next(iter(train_loader))
        x, y = x.to(device), y.to(device)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            loss = criterion(model(x), y)
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1)
        print(f"SMOKE_TEST_OK | device={device} | peak_vram_mb={peak_mb} | loss={loss.item():.4f}")
        return

    config = {
        "architecture": "resnet50",
        "pretrained": "IMAGENET1K_V2",
        "input_size": 224,
        "num_classes": NUM_CLASSES,
        "class_names": BACKEND_CLASSES,
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "grad_accum": args.grad_accum,
        "effective_batch_size": args.batch_size * args.grad_accum,
        "optimizer": "AdamW",
        "weight_decay": 1e-4,
        "label_smoothing": 0.05,
        "class_weights": [round(float(w), 4) for w in class_weights],
        "phase1_epochs": "1-4 (backbone frozen, fc lr=3e-4)",
        "phase2_epochs": "5-30 (layer4+fc unfrozen, 2-ep warmup Ep 5-6, cosine decay, fc=1e-4, layer4=2e-5)",
        "grad_clip": 1.0,
        "patience": args.patience,
        "seed": 808,
    }
    (out_dir / "training_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    # Phase 1: Freeze backbone
    for name, p in model.named_parameters():
        if not name.startswith("fc."):
            p.requires_grad = False
    optimizer = torch.optim.AdamW(model.fc.parameters(), lr=3e-4, weight_decay=1e-4)

    best_f1 = -1.0
    best_val_loss = float("inf")
    best_epoch = 0
    no_improve = 0
    history: List[Dict[str, Any]] = []

    print(f"=== Training ResNet-50 Candidate 8 on {device} (train={len(df_train)}, val={len(df_val)}, test={len(df_test)}) ===")

    for epoch in range(1, args.epochs + 1):
        phase = 1 if epoch <= 4 else 2
        if epoch == 5:
            for p in model.layer4.parameters():
                p.requires_grad = True
            optimizer = torch.optim.AdamW([
                {"params": model.fc.parameters(), "lr": 1e-4},
                {"params": model.layer4.parameters(), "lr": 2e-5},
            ], weight_decay=1e-4)

        if phase == 2:
            if epoch == 5:
                mult = 0.5
            elif epoch == 6:
                mult = 1.0
            else:
                prog = (epoch - 6) / max(1, args.epochs - 6)
                mult = 0.5 * (1.0 + math.cos(math.pi * prog))
            optimizer.param_groups[0]["lr"] = max(1e-6, 1e-4 * mult)
            optimizer.param_groups[1]["lr"] = max(2e-7, 2e-5 * mult)

        t_ep = time.perf_counter()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()

        set_train_mode_frozen_bn(model, phase)
        optimizer.zero_grad(set_to_none=True)
        tr_loss, n_tr = 0.0, 0
        tr_preds_all, tr_labels_all, grad_norms = [], [], []

        for step, (x, y) in enumerate(train_loader, start=1):
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = criterion(logits, y) / args.grad_accum
            scaler.scale(loss).backward()
            if step % args.grad_accum == 0 or step == len(train_loader):
                scaler.unscale_(optimizer)
                gn = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
                if math.isfinite(gn):
                    grad_norms.append(gn)
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)
            tr_loss += float(loss.item() * args.grad_accum) * len(y)
            tr_preds_all.append(logits.detach().argmax(dim=1).cpu().numpy())
            tr_labels_all.append(y.cpu().numpy())
            n_tr += len(y)

        tr_y = np.concatenate(tr_labels_all)
        tr_p = np.concatenate(tr_preds_all)
        tr_acc = float(accuracy_score(tr_y, tr_p))
        tr_f1 = float(f1_score(tr_y, tr_p, average="macro", zero_division=0))

        y_val, l_val, p_val, val_loss, _ = evaluate_loader(model, val_loader, device)
        val_m = compute_metrics(y_val, p_val)
        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
        dur_s = round(time.perf_counter() - t_ep, 2)

        row_h = {
            "epoch": epoch,
            "train_loss": round(tr_loss / max(1, n_tr), 4),
            "train_acc": round(tr_acc, 4),
            "train_macro_f1": round(tr_f1, 4),
            "val_loss": round(val_loss, 4),
            "val_acc": val_m["accuracy"],
            "val_macro_f1": val_m["macro_f1"],
            "val_bal_acc": val_m["balanced_accuracy"],
            "val_roc_auc": val_m["macro_roc_auc_ovr"],
            "lr_fc": optimizer.param_groups[0]["lr"],
            "lr_layer4": optimizer.param_groups[1]["lr"] if len(optimizer.param_groups) > 1 else 0.0,
            "grad_norm_mean": round(float(np.mean(grad_norms)), 4) if grad_norms else 0.0,
            "peak_gpu_mb": peak_mb,
            "duration_s": dur_s,
        }
        history.append(row_h)
        print(
            f"Ep {epoch:02d}/{args.epochs} | tr_loss={row_h['train_loss']:.4f} tr_f1={row_h['train_macro_f1']:.4f} "
            f"val_loss={row_h['val_loss']:.4f} val_f1={row_h['val_macro_f1']:.4f} val_acc={row_h['val_acc']:.4f} "
            f"lr={row_h['lr_fc']:.1e} gpu={peak_mb}MB ({dur_s}s)"
        )

        # Primary: val_macro_f1; Tie-breaker: val_loss
        improved = (val_m["macro_f1"] > best_f1 + 1e-4) or (
            abs(val_m["macro_f1"] - best_f1) <= 1e-4 and val_loss < best_val_loss - 1e-4
        )
        if improved:
            best_f1 = val_m["macro_f1"]
            best_val_loss = val_loss
            best_epoch = epoch
            no_improve = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": BACKEND_CLASSES,
                "best_epoch": best_epoch,
                "val_macro_f1": best_f1,
                "val_loss": best_val_loss,
                "config": config,
            }, out_dir / "best_model.pt")
        else:
            no_improve += 1
            if no_improve >= args.patience and epoch >= 10:
                print(f"Early stopping at epoch {epoch} (best_epoch={best_epoch}, best_f1={best_f1:.4f}, best_val_loss={best_val_loss:.4f})")
                break

    hist_df = pd.DataFrame(history)
    hist_df.to_csv(out_dir / "training_metrics.csv", index=False)

    # Load best checkpoint, calibrate on VAL only, evaluate LOCKED TEST
    ckpt = torch.load(out_dir / "best_model.pt", map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state_dict"])

    y_val, l_val, p_val, _, _ = evaluate_loader(model, val_loader, device)
    T_opt = fit_temperature(l_val, y_val)

    y_test, l_test, p_test_uncal, test_loss, latency_ms = evaluate_loader(model, test_loader, device)
    p_test_cal = torch.softmax(torch.tensor(l_test / T_opt), dim=1).numpy()

    # Save calibrated temperature into checkpoint metadata too
    ckpt["temperature"] = round(T_opt, 4)
    torch.save(ckpt, out_dir / "best_model.pt")

    metrics = compute_metrics(y_test, p_test_cal)
    metrics["uncalibrated_test"] = compute_metrics(y_test, p_test_uncal)
    metrics["optimal_temperature_val"] = round(T_opt, 4)
    metrics["best_epoch"] = best_epoch
    metrics["test_loss_uncal"] = round(test_loss, 4)
    metrics["inference_latency_ms_per_img"] = round(latency_ms, 2)
    metrics["model_size_mb"] = round((out_dir / "best_model.pt").stat().st_size / (1024 * 1024), 2)
    metrics["peak_train_gpu_mb"] = float(hist_df["peak_gpu_mb"].max())

    # Subgroup evaluations (Authentic vs Synthetic, Photocopy vs Physical)
    subgroups = {}
    for col, vals in [
        ("authenticity_label", ["AUTHENTIC", "SYNTHETIC_MANIPULATED"]),
        ("capture_type", ["PHYSICAL_OR_SCAN", "PHOTOCOPY", "SYNTHETIC"]),
    ]:
        subgroups[col] = {}
        for v in vals:
            mask = (df_test[col] == v).values
            if mask.sum() > 0:
                subgroups[col][v] = {
                    "n": int(mask.sum()),
                    "accuracy": round(float(accuracy_score(y_test[mask], p_test_cal[mask].argmax(axis=1))), 4),
                    "macro_f1": round(float(f1_score(y_test[mask], p_test_cal[mask].argmax(axis=1), average="macro", zero_division=0)), 4),
                }
    metrics["subgroups"] = subgroups

    # Shortcut ablations on locked test
    ablations = {}
    for ab in ["background_only_70", "center_crop_70", "jpeg50_blur"]:
        ab_loader = DataLoader(DocDataset(df_test, eval_tfm, ablation=ab), batch_size=args.batch_size, shuffle=False, num_workers=0)
        ya, la, _, _, _ = evaluate_loader(model, ab_loader, device)
        pa_cal = torch.softmax(torch.tensor(la / T_opt), dim=1).numpy()
        ab_m = compute_metrics(ya, pa_cal)
        ablations[ab] = {
            "accuracy": ab_m["accuracy"],
            "macro_f1": ab_m["macro_f1"],
            "macro_roc_auc_ovr": ab_m["macro_roc_auc_ovr"],
        }
    metrics["shortcut_ablations"] = ablations

    # Save raw test predictions
    df_out = df_test.copy()
    for i, cname in enumerate(BACKEND_CLASSES):
        df_out[f"prob_{cname}"] = p_test_cal[:, i]
    df_out["pred_label"] = p_test_cal.argmax(axis=1)
    df_out["pred_category"] = [BACKEND_CLASSES[i] for i in df_out["pred_label"]]
    df_out.to_csv(out_dir / "test_predictions.csv", index=False)

    (out_dir / "evaluation_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    save_plots(hist_df, y_test, p_test_cal, out_dir)
    save_gradcam_grid(model, df_test, eval_tfm, device, out_dir)

    print("=== RESNET-50 CANDIDATE 8 COMPLETE ===")
    print(json.dumps({
        "best_epoch": best_epoch,
        "T_opt": round(T_opt, 4),
        "accuracy": metrics["accuracy"],
        "macro_f1": metrics["macro_f1"],
        "weighted_f1": metrics["weighted_f1"],
        "balanced_accuracy": metrics["balanced_accuracy"],
        "macro_roc_auc_ovr": metrics["macro_roc_auc_ovr"],
        "ece": metrics["ece"],
        "brier": metrics["multiclass_brier_score"],
        "latency_ms": metrics["inference_latency_ms_per_img"],
        "shortcut_ablations": ablations,
    }, indent=2))


if __name__ == "__main__":
    main()
