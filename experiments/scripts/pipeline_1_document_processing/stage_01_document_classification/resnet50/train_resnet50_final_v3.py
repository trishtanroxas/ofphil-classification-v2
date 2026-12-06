"""
OFPHIL — Pipeline 1 Stage 1 ResNet-50 Final V3 Controlled Overfitting & Generalization Experiment
Controlled changes vs. Final V2:
  - max_epochs=20, patience=5
  - Dropout(p=0.3) in classifier head
  - label_smoothing=0.1
  - Scan/border-focused training-only augmentation (RandomResizedCrop 0.88-1.0, RandomGrayscale p=0.25,
    ColorJitter 0.15, RandomPerspective 0.06 p=0.30, GaussianBlur p=0.25, JPEG Q=60-95 p=0.40)
  - Reliability diagram annotated with per-bin sample counts (n=...)
Preserves Final V2 and all previous checkpoints untouched.
Outputs to: models/pipeline_1/stage_01_document_classification/resnet50/final_v3/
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
from PIL import Image, ImageFilter, ImageOps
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

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = PROJECT_ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv"
OUT_DIR = PROJECT_ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v3"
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
    def __init__(self, p: float = 0.40, quality_range: Tuple[int, int] = (60, 95)):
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
    def __init__(self, p: float = 0.25, sigma_range: Tuple[float, float] = (0.1, 0.9)):
        self.p = p
        self.sigma_range = sigma_range

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            sigma = random.uniform(self.sigma_range[0], self.sigma_range[1])
            return img.filter(ImageFilter.GaussianBlur(radius=sigma))
        return img


class DocDatasetV3(Dataset):
    def __init__(self, df: pd.DataFrame, tfm: transforms.Compose, ablation: str = "full"):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm
        self.ablation = ablation

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        p = PROJECT_ROOT / str(row["file_path"])
        with Image.open(p) as raw_im:
            img = ImageOps.exif_transpose(raw_im).convert("RGB")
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
    return float(minimize_scalar(lambda T: float(F.cross_entropy(lt / T, yt).item()), bounds=(0.1, 10.0), method="bounded").x)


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
    short_names = ["GovID", "Indigency", "ElecBill", "WaterBill", "MedCert"]

    ax = axes[0, 0]
    ax.plot(hist_df["epoch"], hist_df["train_loss"], label="Train Loss", color="#2563eb")
    ax.plot(hist_df["epoch"], hist_df["val_loss"], label="Val Loss", color="#dc2626")
    ax2 = ax.twinx()
    ax2.plot(hist_df["epoch"], hist_df["val_macro_f1"], label="Val Macro F1", color="#16a34a", linestyle="--")
    ax.set_title("ResNet-50 Final V3 — Learning Curves (Max 20 Ep)")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Cross-Entropy Loss")
    ax2.set_ylabel("Val Macro F1")
    ax.legend(loc="upper left", fontsize=8)
    ax2.legend(loc="lower right", fontsize=8)

    ax = axes[0, 1]
    cm = confusion_matrix(y_test, probs.argmax(axis=1), labels=list(range(NUM_CLASSES)))
    ax.imshow(cm, cmap="Blues")
    for i in range(NUM_CLASSES):
        for j in range(NUM_CLASSES):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=10, fontweight="bold")
    ax.set_xticks(range(NUM_CLASSES))
    ax.set_yticks(range(NUM_CLASSES))
    ax.set_xticklabels(short_names, rotation=30, ha="right", fontsize=8)
    ax.set_yticklabels(short_names, fontsize=8)
    ax.set_title("Evaluation Confusion Matrix (N=205)")

    ax = axes[1, 0]
    y_oh = label_binarize(y_test, classes=list(range(NUM_CLASSES)))
    for i, sname in enumerate(short_names):
        fpr, tpr, _ = roc_curve(y_oh[:, i], probs[:, i])
        ax.plot(fpr, tpr, label=f"{sname} (AUC={roc_auc_score(y_oh[:, i], probs[:, i]):.3f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.3)
    ax.set_title("Multiclass OvR ROC Curves")
    ax.set_xlabel("FPR")
    ax.set_ylabel("TPR")
    ax.legend(fontsize=8)

    # Reliability Diagram WITH per-bin sample counts (n=...)
    ax = axes[1, 1]
    confs = probs.max(axis=1)
    accs = (probs.argmax(axis=1) == y_test).astype(float)
    bins = np.linspace(0, 1, 11)
    xs, ys_cal, ns = [], [], []
    for i in range(10):
        m = (confs >= bins[i]) & (confs <= bins[i + 1] if i == 9 else confs < bins[i + 1])
        if m.sum() > 0:
            xs.append(float(confs[m].mean()))
            ys_cal.append(float(accs[m].mean()))
            ns.append(int(m.sum()))
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Perfect")
    ax.plot(xs, ys_cal, "o-", color="#7c3aed", label=f"Calibrated (ECE={compute_multiclass_ece(y_test, probs):.4f})")
    for xv, yv, nv in zip(xs, ys_cal, ns):
        ax.annotate(f"n={nv}", (xv, yv), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7)
    ax.set_title("Reliability Diagram (with Bin Counts)")
    ax.set_xlabel("Mean Confidence")
    ax.set_ylabel("Empirical Accuracy")
    ax.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_dir / "resnet50_final_v3_evaluation_300dpi.png", dpi=300)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum", type=int, default=2)
    parser.add_argument("--patience", type=int, default=5)
    args = parser.parse_args()

    random.seed(2027)
    np.random.seed(2027)
    torch.manual_seed(2027)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(MANIFEST_PATH, low_memory=False)
    df_train = df[(df["split"] == "train") & (df["s1_balanced_train_keep"] == True)].reset_index(drop=True)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    train_tfm = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.88, 1.0), ratio=(0.90, 1.10)),
        transforms.RandomRotation(degrees=5),
        transforms.RandomPerspective(distortion_scale=0.06, p=0.30),
        transforms.ColorJitter(brightness=0.15, contrast=0.15),
        transforms.RandomGrayscale(p=0.25),
        RandomGaussianBlur(p=0.25, sigma_range=(0.1, 0.9)),
        RandomJPEGCompression(p=0.40, quality_range=(60, 95)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    eval_tfm = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])

    train_loader = DataLoader(DocDatasetV3(df_train, train_tfm), batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=(device.type == "cuda"))
    val_loader = DataLoader(DocDatasetV3(df_val, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(DocDatasetV3(df_test, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)

    model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    in_f = model.fc.in_features
    model.fc = nn.Sequential(nn.Dropout(p=0.3), nn.Linear(in_f, NUM_CLASSES))
    model = model.to(device)

    counts = np.bincount(df_train["label"].values, minlength=NUM_CLASSES).astype(np.float32)
    class_weights = counts.sum() / (NUM_CLASSES * np.maximum(counts, 1.0))
    criterion = nn.CrossEntropyLoss(weight=torch.tensor(class_weights, device=device), label_smoothing=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    config = {
        "architecture": "resnet50",
        "version": "final_v3",
        "pretrained": "IMAGENET1K_V2",
        "dropout": 0.3,
        "label_smoothing": 0.1,
        "max_epochs": args.epochs,
        "patience": args.patience,
        "batch_size": args.batch_size,
        "grad_accum": args.grad_accum,
        "optimizer": "AdamW",
        "weight_decay": 1e-4,
        "class_names": BACKEND_CLASSES,
        "train_n": len(df_train),
        "val_n": len(df_val),
        "test_n": len(df_test),
        "seed": 2027,
    }
    (OUT_DIR / "training_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    for name, p in model.named_parameters():
        if not name.startswith("fc."):
            p.requires_grad = False
    optimizer = torch.optim.AdamW(model.fc.parameters(), lr=3e-4, weight_decay=1e-4)

    best_f1, best_val_loss, best_epoch, no_improve = -1.0, float("inf"), 0, 0
    history: List[Dict[str, Any]] = []

    print(f"=== Training ResNet-50 Final V3 on {device} (max_ep={args.epochs}, patience={args.patience}, dropout=0.3, ls=0.1) ===", flush=True)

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
        tr_preds_all, tr_labels_all = [], []

        for step, (x, y) in enumerate(train_loader, start=1):
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True)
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
            tr_preds_all.append(logits.detach().argmax(dim=1).cpu().numpy())
            tr_labels_all.append(y.cpu().numpy())
            n_tr += len(y)

        tr_y, tr_p = np.concatenate(tr_labels_all), np.concatenate(tr_preds_all)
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
            "f1_gen_gap": round(tr_f1 - val_m["macro_f1"], 4),
            "val_bal_acc": val_m["balanced_accuracy"],
            "val_roc_auc": val_m["macro_roc_auc_ovr"],
            "lr_fc": optimizer.param_groups[0]["lr"],
            "peak_gpu_mb": peak_mb,
            "duration_s": dur_s,
        }
        history.append(row_h)
        print(
            f"Ep {epoch:02d}/{args.epochs} | tr_loss={row_h['train_loss']:.4f} tr_f1={row_h['train_macro_f1']:.4f} "
            f"val_loss={row_h['val_loss']:.4f} val_f1={row_h['val_macro_f1']:.4f} gap={row_h['f1_gen_gap']:+.4f} "
            f"gpu={peak_mb}MB ({dur_s}s)",
            flush=True,
        )

        improved = (val_m["macro_f1"] > best_f1 + 1e-4) or (
            abs(val_m["macro_f1"] - best_f1) <= 1e-4 and val_loss < best_val_loss - 1e-4
        )
        if improved:
            best_f1, best_val_loss, best_epoch, no_improve = val_m["macro_f1"], val_loss, epoch, 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": BACKEND_CLASSES,
                "best_epoch": best_epoch,
                "val_macro_f1": best_f1,
                "val_loss": best_val_loss,
                "config": config,
            }, OUT_DIR / "best_model.pt")
        else:
            no_improve += 1
            if no_improve >= args.patience and epoch >= 8:
                print(f"Early stopping at epoch {epoch} (best_epoch={best_epoch}, best_f1={best_f1:.4f})", flush=True)
                break

    hist_df = pd.DataFrame(history)
    hist_df.to_csv(OUT_DIR / "training_metrics.csv", index=False)

    ckpt = torch.load(OUT_DIR / "best_model.pt", map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state_dict"])

    y_val, l_val, _, _, _ = evaluate_loader(model, val_loader, device)
    T_opt = fit_temperature(l_val, y_val)
    ckpt["temperature"] = round(T_opt, 4)
    torch.save(ckpt, OUT_DIR / "best_model.pt")

    y_test, l_test, p_test_uncal, test_loss, latency_ms = evaluate_loader(model, test_loader, device)
    p_test_cal = torch.softmax(torch.tensor(l_test / T_opt), dim=1).numpy()

    metrics = compute_metrics(y_test, p_test_cal)
    metrics["uncalibrated_test"] = compute_metrics(y_test, p_test_uncal)
    metrics["optimal_temperature_val"] = round(T_opt, 4)
    metrics["best_epoch"] = best_epoch
    metrics["best_val_macro_f1"] = round(best_f1, 4)
    metrics["best_val_loss"] = round(best_val_loss, 4)
    metrics["inference_latency_ms_per_img"] = round(latency_ms, 2)
    metrics["peak_train_gpu_mb"] = float(hist_df["peak_gpu_mb"].max())

    subgroups = {}
    for col in ["authenticity_label", "capture_type"]:
        subgroups[col] = {}
        for v in sorted(df_test[col].dropna().unique()):
            mask = (df_test[col] == v).values
            if mask.sum() > 0:
                subgroups[col][str(v)] = {
                    "n": int(mask.sum()),
                    "accuracy": round(float(accuracy_score(y_test[mask], p_test_cal[mask].argmax(axis=1))), 4),
                    "macro_f1": round(float(f1_score(y_test[mask], p_test_cal[mask].argmax(axis=1), average="macro", zero_division=0)), 4),
                }
    metrics["subgroups"] = subgroups

    ablations = {}
    for ab in ["background_only_70", "center_crop_70", "jpeg50_blur"]:
        ab_loader = DataLoader(DocDatasetV3(df_test, eval_tfm, ablation=ab), batch_size=args.batch_size, shuffle=False, num_workers=0)
        ya, la, _, _, _ = evaluate_loader(model, ab_loader, device)
        pa_cal = torch.softmax(torch.tensor(la / T_opt), dim=1).numpy()
        ab_m = compute_metrics(ya, pa_cal)
        ablations[ab] = {"accuracy": ab_m["accuracy"], "macro_f1": ab_m["macro_f1"], "macro_roc_auc_ovr": ab_m["macro_roc_auc_ovr"]}
    metrics["shortcut_ablations"] = ablations

    df_out = df_test.copy()
    for i, cname in enumerate(BACKEND_CLASSES):
        df_out[f"prob_{cname}"] = p_test_cal[:, i]
    df_out["pred_label"] = p_test_cal.argmax(axis=1)
    df_out["pred_category"] = [BACKEND_CLASSES[i] for i in df_out["pred_label"]]
    df_out.to_csv(OUT_DIR / "test_predictions.csv", index=False)

    (OUT_DIR / "evaluation_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    save_plots(hist_df, y_test, p_test_cal, OUT_DIR)

    print("=== RESNET-50 FINAL V3 COMPLETE ===", flush=True)
    print(json.dumps({
        "best_epoch": best_epoch,
        "best_val_macro_f1": round(best_f1, 4),
        "best_val_loss": round(best_val_loss, 4),
        "T_opt": round(T_opt, 4),
        "accuracy": metrics["accuracy"],
        "macro_f1": metrics["macro_f1"],
        "balanced_accuracy": metrics["balanced_accuracy"],
        "macro_roc_auc_ovr": metrics["macro_roc_auc_ovr"],
        "ece": metrics["ece"],
        "brier": metrics["multiclass_brier_score"],
        "subgroups": subgroups,
        "shortcut_ablations": ablations,
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
