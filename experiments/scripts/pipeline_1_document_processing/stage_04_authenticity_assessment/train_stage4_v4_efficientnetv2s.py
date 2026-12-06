"""
OFPHIL — Stage 4A & Stage 4B EfficientNetV2-S V4 Corrective Training Pipeline
Hardware-tuned for NVIDIA RTX 3050 4 GB VRAM (384x384, batch=4, grad_accum=4, FP16 AMP train, FP32 eval).

Fixes over V3:
  1. Checkpoint selection: Val PR-AUC primary + Val BCE loss tie-breaker (fixes Ep 5/14 saturation lock).
  2. Cosine LR lag fixed (LR updated before epoch loop) + 2-epoch linear warmup in Phase 2 (Ep 5-6).
  3. Frozen backbone BatchNorm kept strictly in eval() mode (Ep 1-4 all features; Ep 5+ features[:5]).
  4. Forensic-safe conservative training-only augmentations (JPEG Q=65-95, mild blur, grayscale,
     mild perspective, ±5° rotation, ±12% brightness/contrast, conservative 0.88-1.0 crop).
  5. Full logging (train_acc, grad_norm, lr_head, lr_backbone) + Val-only Temperature Scaling +
     built-in shortcut-learning ablation report.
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
from PIL import Image, ImageFilter
from scipy.optimize import minimize_scalar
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


class RandomJPEGCompression:
    def __init__(self, p: float = 0.40, quality_range: Tuple[int, int] = (65, 95)):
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
    def __init__(self, p: float = 0.25, sigma_range: Tuple[float, float] = (0.1, 0.8)):
        self.p = p
        self.sigma_range = sigma_range

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            sigma = random.uniform(self.sigma_range[0], self.sigma_range[1])
            return img.filter(ImageFilter.GaussianBlur(radius=sigma))
        return img


class AuthenticityDataset(Dataset):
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
        return self.tfm(img), torch.tensor(float(row["label"]), dtype=torch.float32)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / max(1, n)) * abs(float(y_true[mask].mean()) - float(y_prob[mask].mean()))
    return round(float(ece), 5)


def compute_all_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "threshold": round(float(threshold), 4),
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
        "sensitivity": round(float(tp / max(1, tp + fn)), 4),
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


def fit_temperature(val_logits: np.ndarray, val_labels: np.ndarray) -> float:
    def nll(T: float) -> float:
        s = val_logits / T
        return float(np.mean(np.logaddexp(0, s) - val_labels * s))

    return float(minimize_scalar(nll, bounds=(0.1, 20.0), method="bounded").x)


@torch.no_grad()
def evaluate_loader(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    model.eval()
    crit = nn.BCEWithLogitsLoss()
    ys, logits_all = [], []
    total_loss, n_samples = 0.0, 0
    t0 = time.perf_counter()
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True).unsqueeze(1)
        logits = model(x).float()
        loss = crit(logits, y)
        ys.append(y.squeeze(1).cpu().numpy())
        logits_all.append(logits.squeeze(1).cpu().numpy())
        total_loss += float(loss.item()) * len(y)
        n_samples += len(y)
    dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, n_samples)
    y_arr = np.concatenate(ys).astype(int)
    l_arr = np.nan_to_num(np.concatenate(logits_all), nan=0.0, posinf=50.0, neginf=-50.0)
    p_arr = 1.0 / (1.0 + np.exp(-np.clip(l_arr, -50.0, 50.0)))
    return y_arr, l_arr, p_arr, total_loss / max(1, n_samples), dt_ms


def set_train_mode_preserving_frozen_bn(model: nn.Module, phase: int) -> None:
    model.train()
    if phase == 1:
        model.features.eval()
    else:
        for i in range(5):
            model.features[i].eval()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["stage4a", "stage4b"], required=True)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--patience", type=int, default=7)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()

    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    manifest_path = PROJECT_ROOT / "data" / "processed" / "authenticity" / f"{args.stage}_v4" / "manifest_v4_locked.csv"
    out_dir = PROJECT_ROOT / "models" / "phase_04" / f"{args.stage}_efficientnetv2s_v4"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest_path)
    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    train_tfm = transforms.Compose([
        transforms.RandomResizedCrop(384, scale=(0.88, 1.0), ratio=(0.90, 1.10)),
        transforms.RandomRotation(degrees=5),
        transforms.RandomPerspective(distortion_scale=0.05, p=0.30),
        transforms.ColorJitter(brightness=0.12, contrast=0.12),
        transforms.RandomGrayscale(p=0.15),
        RandomGaussianBlur(p=0.25, sigma_range=(0.1, 0.8)),
        RandomJPEGCompression(p=0.40, quality_range=(65, 95)),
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

    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    in_feats = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_feats, 1)
    model = model.to(device)

    n_pos = max(1, int((df_train["label"] == 1).sum()))
    n_neg = max(1, int((df_train["label"] == 0).sum()))
    pos_weight = torch.tensor([n_neg / n_pos], dtype=torch.float32, device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    if args.smoke_test:
        for p in model.features[5:].parameters():
            p.requires_grad = True
        opt = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-4)
        torch.cuda.reset_peak_memory_stats()
        x, y = next(iter(train_loader))
        x, y = x.to(device), y.to(device).unsqueeze(1)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            loss = criterion(model(x), y)
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1)
        print(f"SMOKE_TEST_OK | device={device} | peak_vram_mb={peak_mb} | loss={loss.item():.4f}")
        return

    # Phase 1: Freeze backbone (Ep 1-4)
    for p in model.features.parameters():
        p.requires_grad = False
    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=3e-4, weight_decay=1e-4)

    best_pr_auc = -1.0
    best_val_loss = float("inf")
    best_epoch = 0
    no_improve = 0
    history: List[Dict[str, Any]] = []

    print(f"=== Training {args.stage.upper()} V4 EfficientNetV2-S on {device} (train={len(df_train)}, val={len(df_val)}, test={len(df_test)}) ===")

    for epoch in range(1, args.epochs + 1):
        phase = 1 if epoch <= 4 else 2
        if epoch == 5:
            for p in model.features[5:].parameters():
                p.requires_grad = True
            optimizer = torch.optim.AdamW([
                {"params": model.classifier.parameters(), "lr": 1e-4},
                {"params": model.features[5:].parameters(), "lr": 2e-5},
            ], weight_decay=1e-4)

        # Update LR BEFORE epoch loop (fixes V3 1-epoch lag + adds 2-epoch warmup on Ep 5-6)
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

        set_train_mode_preserving_frozen_bn(model, phase)
        optimizer.zero_grad(set_to_none=True)
        tr_loss, tr_correct, n_tr = 0.0, 0, 0
        grad_norms: List[float] = []

        for step, (x, y) in enumerate(train_loader, start=1):
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True).unsqueeze(1)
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
            preds = (torch.sigmoid(logits.detach()) >= 0.5).float()
            tr_correct += int((preds == y).sum().item())
            n_tr += len(y)

        y_val, l_val, p_val, val_loss, _ = evaluate_loader(model, val_loader, device)
        val_m = compute_all_metrics(y_val, p_val, threshold=0.5)
        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
        dur_s = round(time.perf_counter() - t_ep, 2)

        row_h = {
            "epoch": epoch,
            "train_loss": round(tr_loss / max(1, n_tr), 4),
            "train_acc": round(tr_correct / max(1, n_tr), 4),
            "val_loss": round(val_loss, 4),
            "val_acc": val_m["accuracy"],
            "val_prec": val_m["precision"],
            "val_rec": val_m["recall"],
            "val_f1": val_m["f1"],
            "val_bal_acc": val_m["balanced_accuracy"],
            "val_roc_auc": val_m["roc_auc"],
            "val_pr_auc": val_m["pr_auc"],
            "lr_head": optimizer.param_groups[0]["lr"],
            "lr_backbone": optimizer.param_groups[1]["lr"] if len(optimizer.param_groups) > 1 else 0.0,
            "grad_norm_mean": round(float(np.mean(grad_norms)), 4) if grad_norms else 0.0,
            "peak_gpu_mb": peak_mb,
            "duration_s": dur_s,
        }
        history.append(row_h)
        print(
            f"Ep {epoch:02d}/{args.epochs} | tr_loss={row_h['train_loss']:.4f} tr_acc={row_h['train_acc']:.3f} "
            f"val_loss={row_h['val_loss']:.4f} val_acc={row_h['val_acc']:.3f} val_pr={row_h['val_pr_auc']:.4f} "
            f"lr={row_h['lr_head']:.1e} gpu={peak_mb}MB ({dur_s}s)"
        )

        # Primary: val_pr_auc; Tie-breaker: val_loss
        improved = (val_m["pr_auc"] > best_pr_auc + 1e-4) or (
            abs(val_m["pr_auc"] - best_pr_auc) <= 1e-4 and val_loss < best_val_loss - 1e-4
        )
        if improved:
            best_pr_auc = val_m["pr_auc"]
            best_val_loss = val_loss
            best_epoch = epoch
            no_improve = 0
            torch.save(model.state_dict(), out_dir / "best_model.pt")
        else:
            no_improve += 1
            if no_improve >= args.patience and epoch >= 10:
                print(f"Early stopping at epoch {epoch} (best_epoch={best_epoch}, best_pr_auc={best_pr_auc:.4f}, best_val_loss={best_val_loss:.4f})")
                break

    hist_df = pd.DataFrame(history)
    hist_df.to_csv(out_dir / "training_metrics.csv", index=False)

    # Load best checkpoint, fit Temperature Scaling + threshold on VAL only, then evaluate LOCKED TEST
    model.load_state_dict(torch.load(out_dir / "best_model.pt", map_location=device, weights_only=True))
    y_val, l_val, p_val, _, _ = evaluate_loader(model, val_loader, device)
    T_opt = fit_temperature(l_val, y_val)
    p_val_cal = 1.0 / (1.0 + np.exp(-np.clip(l_val / T_opt, -50.0, 50.0)))
    best_thr_uncal = find_best_val_threshold(y_val, p_val)
    best_thr_cal = find_best_val_threshold(y_val, p_val_cal)

    y_test, l_test, p_test, test_loss, latency_ms = evaluate_loader(model, test_loader, device)
    p_test_cal = 1.0 / (1.0 + np.exp(-np.clip(l_test / T_opt, -50.0, 50.0)))

    test_metrics = compute_all_metrics(y_test, p_test_cal, threshold=best_thr_cal)
    test_metrics["uncalibrated_test"] = compute_all_metrics(y_test, p_test, threshold=best_thr_uncal)
    test_metrics["optimal_temperature_val"] = round(T_opt, 4)
    test_metrics["best_epoch"] = best_epoch
    test_metrics["test_loss_uncal"] = round(test_loss, 4)
    test_metrics["inference_latency_ms_per_img"] = round(latency_ms, 2)

    # Shortcut ablations on locked test
    ablations = {}
    for ab in ["background_only_70", "center_crop_70", "jpeg50_blur"]:
        ab_loader = DataLoader(AuthenticityDataset(df_test, eval_tfm, ablation=ab), batch_size=args.batch_size, shuffle=False, num_workers=0)
        ya, la, _, _, _ = evaluate_loader(model, ab_loader, device)
        pa_cal = 1.0 / (1.0 + np.exp(-np.clip(la / T_opt, -50.0, 50.0)))
        ablations[ab] = compute_all_metrics(ya, pa_cal, threshold=best_thr_cal)
    test_metrics["shortcut_ablations"] = ablations

    # Per-category breakdown
    grp_col = "id_subtype" if args.stage == "stage4a" else "document_category"
    df_test_out = df_test.copy()
    df_test_out["logit"] = l_test
    df_test_out["pred_prob_uncal"] = p_test
    df_test_out["pred_prob"] = p_test_cal
    df_test_out["pred_label"] = (p_test_cal >= best_thr_cal).astype(int)
    df_test_out.to_csv(out_dir / "test_predictions.csv", index=False)

    per_group = {}
    for gval, sub in df_test_out.groupby(grp_col):
        per_group[str(gval)] = compute_all_metrics(sub["label"].values, sub["pred_prob"].values, threshold=best_thr_cal)
    test_metrics["per_group"] = per_group

    (out_dir / "evaluation_metrics.json").write_text(json.dumps(test_metrics, indent=2), encoding="utf-8")
    print(f"=== {args.stage.upper()} V4 COMPLETE ===")
    print(json.dumps({
        "best_epoch": best_epoch,
        "T_opt": round(T_opt, 4),
        "accuracy": test_metrics["accuracy"],
        "f1": test_metrics["f1"],
        "roc_auc": test_metrics["roc_auc"],
        "pr_auc": test_metrics["pr_auc"],
        "ece": test_metrics["ece"],
        "brier": test_metrics["brier_score"],
        "cm": test_metrics["confusion_matrix"],
        "bg_only_roc": ablations["background_only_70"]["roc_auc"],
        "center_crop_roc": ablations["center_crop_70"]["roc_auc"],
        "jpeg50_blur_roc": ablations["jpeg50_blur"]["roc_auc"],
    }, indent=2))


if __name__ == "__main__":
    main()
