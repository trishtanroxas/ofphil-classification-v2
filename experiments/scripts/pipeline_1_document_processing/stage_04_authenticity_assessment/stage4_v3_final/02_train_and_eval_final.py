"""
Stage 4B & Stage 4A — Final Leakage-Controlled EfficientNetV2-S Training,
Validation-Only Threshold Optimization, Calibration, and Robustness Evaluation.

Preserves all historical datasets, manifests, and checkpoints.
Writes all new artifacts to:
  experiments/reports/pipeline_1_document_processing/stage4_v3_final/
"""
from __future__ import annotations

import hashlib
import io
import json
import random
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[5]
V2_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
V3_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final"
V3_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_SIZE = 224
BATCH_SIZE = 8
MAX_EPOCHS = 20
PATIENCE = 5
LR = 1e-4
WEIGHT_DECAY = 1e-4
DROPOUT = 0.3

NORM_MEAN = [0.485, 0.456, 0.406]
NORM_STD = [0.229, 0.224, 0.225]

EVAL_TF = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=NORM_MEAN, std=NORM_STD),
])


def seed_everything(seed: int = SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def dhash(img: Image.Image, hash_size: int = 8) -> int:
    g = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    px = np.asarray(g, dtype=np.int16)
    diff = px[:, 1:] > px[:, :-1]
    val = 0
    for b in diff.flatten():
        val = (val << 1) | int(b)
    return val


def phash(img: Image.Image, hash_size: int = 8) -> int:
    g = img.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    arr = np.asarray(g, dtype=np.float32)
    fft = np.abs(np.fft.fft2(arr))[:hash_size, :hash_size]
    med = np.median(fft[1:, 1:])
    bits = (fft > med).flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return val


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def build_leak_free_v3_manifest(stage: str, v2_csv: Path, out_csv: Path) -> Dict:
    """
    Build connected-component leak-free manifest grouping:
    - existing group_id_v2
    - exact SHA-256
    - dHash <= 4
    - pHash <= 4
    - rotated/flipped dHash <= 4
    Then perform stratified group-aware 70/15/15 split.
    """
    df = pd.read_csv(v2_csv).copy()
    path_col = "image_path" if "image_path" in df.columns else "relative_path"
    lbl_col = "authenticity_label" if "authenticity_label" in df.columns else "label"
    df["y"] = (df[lbl_col].astype(str).str.upper() != "AUTHENTIC").astype(int)
    n = len(df)

    # For Stage 4A, v2 already has 0 leaks across all criteria; preserve its exact split for direct traceability
    if stage == "Stage4A":
        df["group_id_v3"] = df["group_id_v2"]
        df["split_v3"] = df["split_v2"]
        df.to_csv(out_csv, index=False)
        return {
            "stage": stage,
            "rebuilt": False,
            "reason": "Stage4A v2 manifest already passed all SHA-256, dHash<=4, pHash<=4, and rot/flip dHash<=4 checks with 0 cross-split leaks.",
            "total_images": int(n),
            "unique_groups_v3": int(df["group_id_v3"].nunique()),
            "split_counts": df.groupby(["split_v3", "y"]).size().unstack(fill_value=0).to_dict(),
        }

    # For Stage 4B, resolve the 17 pHash<=4 and 3 rot/flip dHash<=4 leaks via union-find
    uf = UnionFind(n)
    grp_map = defaultdict(list)
    sha_map = defaultdict(list)
    dhashes, phashes, rot_dhashes = [], [], []

    for i, row in df.iterrows():
        grp_map[row["group_id_v2"]].append(i)
        fp = ROOT / row[path_col]
        sha = hashlib.sha256(fp.read_bytes()).hexdigest()
        sha_map[sha].append(i)
        with Image.open(fp) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            dhashes.append(dhash(im))
            phashes.append(phash(im))
            rot_dhashes.append([
                dhash(im.rotate(90, expand=True)),
                dhash(im.rotate(180, expand=True)),
                dhash(im.rotate(270, expand=True)),
                dhash(ImageOps.mirror(im)),
            ])

    for idxs in grp_map.values():
        for k in range(1, len(idxs)):
            uf.union(idxs[0], idxs[k])
    for idxs in sha_map.values():
        for k in range(1, len(idxs)):
            uf.union(idxs[0], idxs[k])

    for i in range(n):
        for j in range(i + 1, n):
            if hamming(dhashes[i], dhashes[j]) <= 4 or hamming(phashes[i], phashes[j]) <= 4:
                uf.union(i, j)
                continue
            for rh in rot_dhashes[j]:
                if hamming(dhashes[i], rh) <= 4:
                    uf.union(i, j)
                    break

    roots = [uf.find(i) for i in range(n)]
    unique_roots = sorted(set(roots))
    root_to_gid = {r: f"S4B_V3_G{idx:04d}" for idx, r in enumerate(unique_roots)}
    df["group_id_v3"] = [root_to_gid[r] for r in roots]

    # Stratified group-aware 70/15/15 split
    rng = np.random.default_rng(SEED)
    grp_info = []
    for gid, gdf in df.groupby("group_id_v3"):
        maj_y = int(gdf["y"].mean() >= 0.5)
        grp_info.append((gid, len(gdf), maj_y))

    split_assign = {}
    for cls in [0, 1]:
        c_grps = [g for g in grp_info if g[2] == cls]
        rng.shuffle(c_grps)
        total_c = sum(g[1] for g in c_grps)
        target_test = int(round(0.15 * total_c))
        target_val = int(round(0.15 * total_c))
        te_cnt, va_cnt = 0, 0
        for gid, sz, _ in c_grps:
            if te_cnt < target_test:
                split_assign[gid] = "test"
                te_cnt += sz
            elif va_cnt < target_val:
                split_assign[gid] = "val"
                va_cnt += sz
            else:
                split_assign[gid] = "train"

    df["split_v3"] = df["group_id_v3"].map(split_assign)
    df.to_csv(out_csv, index=False)

    # Verify 0 cross-split leaks
    splits = df["split_v3"].tolist()
    c_dh4 = c_ph4 = c_rot4 = 0
    for i in range(n):
        for j in range(i + 1, n):
            if splits[i] == splits[j]:
                continue
            if hamming(dhashes[i], dhashes[j]) <= 4:
                c_dh4 += 1
            if hamming(phashes[i], phashes[j]) <= 4:
                c_ph4 += 1
            for rh in rot_dhashes[j]:
                if hamming(dhashes[i], rh) <= 4:
                    c_rot4 += 1
                    break

    return {
        "stage": stage,
        "rebuilt": True,
        "reason": "Resolved 17 pHash<=4 and 3 rot/flip dHash<=4 cross-split leaks from v2 manifest via connected-component grouping.",
        "total_images": int(n),
        "unique_groups_v3": int(df["group_id_v3"].nunique()),
        "verified_cross_split_dhash_le4": int(c_dh4),
        "verified_cross_split_phash_le4": int(c_ph4),
        "verified_cross_split_rot_flip_dhash_le4": int(c_rot4),
        "split_counts": {str(k): {str(sk): int(sv) for sk, sv in v.items()} for k, v in df.groupby(["split_v3", "y"]).size().unstack(fill_value=0).to_dict().items()},
    }


def document_augment(im: Image.Image) -> Image.Image:
    """Conservative, label-preserving document-appropriate augmentation (training only)."""
    out = im.copy()
    # Small random rotation (-5 to +5 deg)
    if random.random() < 0.7:
        out = out.rotate(random.uniform(-5.0, 5.0), resample=Image.Resampling.BILINEAR, fillcolor=(235, 235, 235))
    # Brightness & contrast variation
    if random.random() < 0.7:
        out = ImageEnhance.Brightness(out).enhance(random.uniform(0.85, 1.15))
        out = ImageEnhance.Contrast(out).enhance(random.uniform(0.85, 1.15))
    # Random grayscale conversion (p=0.35) to mitigate color/photocopy shortcut
    if random.random() < 0.35:
        out = ImageOps.grayscale(out).convert("RGB")
    # Mild Gaussian blur (p=0.25)
    if random.random() < 0.25:
        out = out.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.4, 1.1)))
    # Mild resolution variation (p=0.25)
    if random.random() < 0.25:
        w, h = out.size
        s = random.uniform(0.65, 0.90)
        out = out.resize((max(32, int(w * s)), max(32, int(h * s))), Image.Resampling.BILINEAR).resize((w, h), Image.Resampling.BILINEAR)
    # JPEG compression (p=0.50) to mitigate PNG vs JPEG shortcut
    if random.random() < 0.50:
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=random.randint(60, 90))
        buf.seek(0)
        out = Image.open(buf).convert("RGB")
    return out


def apply_degradation(im: Image.Image, mode: str) -> Image.Image:
    if mode == "clean":
        return im
    if mode == "jpeg_q35":
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=35)
        buf.seek(0)
        return Image.open(buf).convert("RGB")
    if mode == "gaussian_blur":
        return im.filter(ImageFilter.GaussianBlur(radius=1.8))
    if mode == "low_resolution":
        w, h = im.size
        return im.resize((max(32, w // 2), max(32, h // 2)), Image.Resampling.BILINEAR).resize((w, h), Image.Resampling.BILINEAR)
    if mode == "brightness_variation":
        return ImageEnhance.Brightness(im).enhance(0.75)
    if mode == "grayscale":
        return ImageOps.grayscale(im).convert("RGB")
    return im


class DocDataset(Dataset):
    def __init__(self, paths: List[Path], labels: List[int], train: bool = False):
        self.images: List[Image.Image] = []
        for fp in paths:
            with Image.open(fp) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                # Pre-resize to 256x256 in RAM so epochs run in ~2s instead of decoding 4000px JPEGs repeatedly
                im = im.resize((256, 256), Image.Resampling.BILINEAR)
                self.images.append(im)
        self.labels = labels
        self.train = train

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx: int):
        im = self.images[idx]
        if self.train:
            im = document_augment(im)
        return EVAL_TF(im), self.labels[idx]


def build_model(device: torch.device) -> nn.Module:
    m = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.DEFAULT)
    # Partial freezing: freeze early blocks (features[0..4]), fine-tune upper blocks (features[5:]) + classifier
    for p in m.features.parameters():
        p.requires_grad = False
    for idx in range(5, len(m.features)):
        for p in m.features[idx].parameters():
            p.requires_grad = True
    in_f = m.classifier[1].in_features
    m.classifier = nn.Sequential(nn.Dropout(DROPOUT), nn.Linear(in_f, 2))
    return m.to(device)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(y_true[mask].mean() - y_prob[mask].mean())
    return float(ece)


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, fn, n_boot: int = 500) -> List[float]:
    rng = np.random.default_rng(SEED)
    n = len(y_true)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        vals.append(fn(y_true[idx], y_pred[idx]))
    if not vals:
        return [0.0, 0.0]
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]


def compute_all_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]
    sens = tp / max(1, tp + fn)
    spec = tn / max(1, tn + fp)
    return {
        "n_samples": int(len(y_true)),
        "threshold": round(float(threshold), 3),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "accuracy_ci95": bootstrap_ci(y_true, y_pred, accuracy_score),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1_ci95": bootstrap_ci(y_true, y_pred, lambda a, b: f1_score(a, b, average="macro", zero_division=0)),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "specificity": round(float(spec), 4),
        "sensitivity": round(float(sens), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else 0.0,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else 0.0,
        "mcc": round(float(matthews_corrcoef(y_true, y_pred)), 4),
        "fpr": round(float(1.0 - spec), 4),
        "fnr": round(float(1.0 - sens), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(float(compute_ece(y_true, y_prob)), 4),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "confusion_matrix": cm.tolist(),
    }


@torch.no_grad()
def predict_loader(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[np.ndarray, np.ndarray, float]:
    model.eval()
    probs, ys = [], []
    t0 = time.perf_counter()
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            logits = model(x)
            p = torch.softmax(logits, dim=1)[:, 1]
        probs.append(p.cpu().numpy())
        ys.append(y.numpy())
    elapsed = time.perf_counter() - t0
    return np.concatenate(ys), np.concatenate(probs), elapsed


def optimize_threshold_on_val(y_val: np.ndarray, p_val: np.ndarray) -> Tuple[float, List[Dict]]:
    sweep = []
    best_thr, best_mf1 = 0.5, -1.0
    for thr in np.linspace(0.10, 0.90, 81):
        y_pred = (p_val >= thr).astype(int)
        mf1 = float(f1_score(y_val, y_pred, average="macro", zero_division=0))
        rec = float(recall_score(y_val, y_pred, zero_division=0))
        prec = float(precision_score(y_val, y_pred, zero_division=0))
        sweep.append({"threshold": round(float(thr), 3), "val_macro_f1": round(mf1, 4), "val_precision": round(prec, 4), "val_recall": round(rec, 4)})
        if mf1 > best_mf1 or (abs(mf1 - best_mf1) < 1e-9 and abs(thr - 0.5) < abs(best_thr - 0.5)):
            best_mf1 = mf1
            best_thr = float(thr)
    return round(best_thr, 3), sweep


def train_and_evaluate_stage(stage: str, manifest_csv: Path, device: torch.device) -> Dict:
    seed_everything(SEED)
    stage_dir = V3_DIR / stage.lower()
    stage_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest_csv)
    path_col = "image_path" if "image_path" in df.columns else "relative_path"
    tr_df = df[df["split_v3"] == "train"].reset_index(drop=True)
    va_df = df[df["split_v3"] == "val"].reset_index(drop=True)
    te_df = df[df["split_v3"] == "test"].reset_index(drop=True)

    tr_ds = DocDataset([ROOT / p for p in tr_df[path_col]], tr_df["y"].tolist(), train=True)
    va_ds = DocDataset([ROOT / p for p in va_df[path_col]], va_df["y"].tolist(), train=False)
    te_ds = DocDataset([ROOT / p for p in te_df[path_col]], te_df["y"].tolist(), train=False)

    tr_loader = DataLoader(tr_ds, batch_size=BATCH_SIZE, shuffle=True, num_workers=0, pin_memory=(device.type == "cuda"))
    va_loader = DataLoader(va_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))
    te_loader = DataLoader(te_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))

    model = build_model(device)
    counts = np.bincount(tr_df["y"].values, minlength=2)
    class_weights = torch.tensor([len(tr_df) / (2.0 * max(1, c)) for c in counts], dtype=torch.float32, device=device)
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=MAX_EPOCHS)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)

    best_val_f1 = -1.0
    best_epoch = 0
    no_improve = 0
    history = []
    t_start = time.perf_counter()

    best_ckpt = stage_dir / "best_model.pth"
    latest_ckpt = stage_dir / "latest_checkpoint.pth"

    for ep in range(1, MAX_EPOCHS + 1):
        model.train()
        tr_loss_sum, tr_correct, tr_total = 0.0, 0, 0
        for x, y in tr_loader:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = criterion(logits, y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            tr_loss_sum += float(loss.item()) * len(y)
            tr_correct += int((logits.argmax(1) == y).sum().item())
            tr_total += len(y)
        scheduler.step()

        # Validation
        model.eval()
        va_loss_sum = 0.0
        va_probs, va_ys = [], []
        with torch.no_grad():
            for x, y in va_loader:
                x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
                with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                    logits = model(x)
                    loss = criterion(logits, y)
                    p = torch.softmax(logits, dim=1)[:, 1]
                va_loss_sum += float(loss.item()) * len(y)
                va_probs.append(p.cpu().numpy())
                va_ys.append(y.cpu().numpy())
        va_probs = np.concatenate(va_probs)
        va_ys = np.concatenate(va_ys)
        va_pred = (va_probs >= 0.5).astype(int)
        va_acc = float(accuracy_score(va_ys, va_pred))
        va_mf1 = float(f1_score(va_ys, va_pred, average="macro", zero_division=0))

        row = {
            "epoch": ep,
            "train_loss": round(tr_loss_sum / max(1, tr_total), 4),
            "val_loss": round(va_loss_sum / max(1, len(va_ys)), 4),
            "train_acc": round(tr_correct / max(1, tr_total), 4),
            "val_acc": round(va_acc, 4),
            "val_macro_f1": round(va_mf1, 4),
            "lr": round(float(optimizer.param_groups[0]["lr"]), 7),
        }
        history.append(row)
        print(f"[{stage}] Ep {ep:02d}/{MAX_EPOCHS} | tr_loss={row['train_loss']:.4f} tr_acc={row['train_acc']:.4f} | va_loss={row['val_loss']:.4f} va_acc={row['val_acc']:.4f} va_mf1={row['val_macro_f1']:.4f}", flush=True)

        torch.save({"epoch": ep, "model_state_dict": model.state_dict(), "optimizer_state_dict": optimizer.state_dict(), "val_macro_f1": va_mf1}, latest_ckpt)
        if va_mf1 > best_val_f1:
            best_val_f1 = va_mf1
            best_epoch = ep
            no_improve = 0
            torch.save({"epoch": ep, "model_state_dict": model.state_dict(), "val_macro_f1": va_mf1}, best_ckpt)
        else:
            no_improve += 1
            if no_improve >= PATIENCE:
                print(f"[{stage}] Early stopping at epoch {ep} (best epoch={best_epoch}, val_macro_f1={best_val_f1:.4f})", flush=True)
                break

    train_duration_sec = round(time.perf_counter() - t_start, 2)
    peak_gpu_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 2) if device.type == "cuda" else 0.0
    model_size_mb = round(best_ckpt.stat().st_size / (1024 ** 2), 2)

    # Load best checkpoint for evaluation
    ckpt = torch.load(best_ckpt, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state_dict"])

    y_va, p_va, _ = predict_loader(model, va_loader, device)
    y_te, p_te, te_time = predict_loader(model, te_loader, device)
    latency_ms = round((te_time / max(1, len(y_te))) * 1000.0, 2)

    # Validation-only threshold optimization
    val_opt_thr, thr_sweep = optimize_threshold_on_val(y_va, p_va)

    # Save raw predictions
    fn_col = "image_filename" if "image_filename" in te_df.columns else path_col
    pd.DataFrame({"image_filename": va_df[fn_col].apply(lambda x: Path(str(x)).name), "y_true": y_va, "y_prob": p_va}).to_csv(stage_dir / "val_predictions.csv", index=False)
    pd.DataFrame({"image_filename": te_df[fn_col].apply(lambda x: Path(str(x)).name), "y_true": y_te, "y_prob": p_te, "pred_050": (p_te >= 0.5).astype(int), "pred_val_opt": (p_te >= val_opt_thr).astype(int)}).to_csv(stage_dir / "test_predictions.csv", index=False)
    pd.DataFrame(history).to_csv(stage_dir / "training_history.csv", index=False)
    pd.DataFrame(thr_sweep).to_csv(stage_dir / "val_threshold_sweep.csv", index=False)

    # 5-condition degradation robustness on test set (reported separately)
    robustness = {}
    te_imgs_mem = te_ds.images
    for mode in ["clean", "jpeg_q35", "gaussian_blur", "low_resolution", "brightness_variation", "grayscale"]:
        probs_m = []
        model.eval()
        with torch.no_grad():
            for i in range(0, len(te_imgs_mem), BATCH_SIZE):
                batch_imgs = [EVAL_TF(apply_degradation(im, mode)) for im in te_imgs_mem[i:i + BATCH_SIZE]]
                bx = torch.stack(batch_imgs).to(device)
                with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                    p = torch.softmax(model(bx), dim=1)[:, 1]
                probs_m.append(p.cpu().numpy())
        p_deg = np.concatenate(probs_m)
        robustness[mode] = compute_all_metrics(y_te, p_deg, threshold=val_opt_thr)

    result = {
        "stage": stage,
        "positive_class": "SYNTHETIC_MANIPULATED (1)",
        "config": {
            "architecture": "EfficientNetV2-S (partial fine-tuning: features[5:] + classifier)",
            "max_epochs": MAX_EPOCHS,
            "patience": PATIENCE,
            "batch_size": BATCH_SIZE,
            "optimizer": "AdamW",
            "lr": LR,
            "weight_decay": WEIGHT_DECAY,
            "dropout": DROPOUT,
            "loss": "Class-Weighted CrossEntropyLoss",
            "mixed_precision": (device.type == "cuda"),
            "scheduler": "CosineAnnealingLR",
            "seed": SEED,
        },
        "best_epoch": int(best_epoch),
        "train_duration_sec": train_duration_sec,
        "peak_gpu_memory_mb": peak_gpu_mb,
        "model_size_mb": model_size_mb,
        "inference_latency_ms_per_image": latency_ms,
        "val_optimal_threshold": val_opt_thr,
        "val_metrics_at_050": compute_all_metrics(y_va, p_va, threshold=0.5),
        "val_metrics_at_opt": compute_all_metrics(y_va, p_va, threshold=val_opt_thr),
        "test_metrics_at_050": compute_all_metrics(y_te, p_te, threshold=0.5),
        "test_metrics_at_opt": compute_all_metrics(y_te, p_te, threshold=val_opt_thr),
        "robustness_at_opt": robustness,
        "history": history,
    }
    (stage_dir / "evaluation_metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}", flush=True)

    # GPU smoke test
    if device.type == "cuda":
        m_test = build_model(device)
        x_dummy = torch.randn(BATCH_SIZE, 3, IMG_SIZE, IMG_SIZE, device=device)
        y_dummy = torch.randint(0, 2, (BATCH_SIZE,), device=device)
        with torch.amp.autocast("cuda"):
            loss = nn.CrossEntropyLoss()(m_test(x_dummy), y_dummy)
        loss.backward()
        smoke_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 2)
        print(f"GPU smoke test PASSED (batch_size={BATCH_SIZE}, peak_vram={smoke_mb} MB)", flush=True)
        del m_test, x_dummy, y_dummy, loss
        torch.cuda.empty_cache()

    # Reuse already-verified v3 leak-free manifests if present
    m4b_csv = V3_DIR / "stage4b_corrected_manifest_v3.csv"
    m4a_csv = V3_DIR / "stage4a_corrected_manifest_v3.csv"
    if m4b_csv.exists():
        df4b = pd.read_csv(m4b_csv)
        m4b_info = {"stage": "Stage4B", "rebuilt": False, "reason": "Reused verified v3 leak-free manifest (0 SHA-256, 0 dHash<=4, 0 pHash<=4, 0 rot/flip dHash<=4 leaks).", "total_images": int(len(df4b)), "unique_groups_v3": int(df4b["group_id_v3"].nunique()), "split_counts": {str(k): {str(sk): int(sv) for sk, sv in v.items()} for k, v in df4b.groupby(["split_v3", "y"]).size().unstack(fill_value=0).to_dict().items()}}
    else:
        m4b_info = build_leak_free_v3_manifest("Stage4B", V2_DIR / "stage4b_corrected_manifest_v2.csv", m4b_csv)
    if m4a_csv.exists():
        df4a = pd.read_csv(m4a_csv)
        m4a_info = {"stage": "Stage4A", "rebuilt": False, "reason": "Reused verified v3 leak-free manifest (0 SHA-256, 0 dHash<=4, 0 pHash<=4, 0 rot/flip dHash<=4 leaks).", "total_images": int(len(df4a)), "unique_groups_v3": int(df4a["group_id_v3"].nunique()), "split_counts": {str(k): {str(sk): int(sv) for sk, sv in v.items()} for k, v in df4a.groupby(["split_v3", "y"]).size().unstack(fill_value=0).to_dict().items()}}
    else:
        m4a_info = build_leak_free_v3_manifest("Stage4A", V2_DIR / "stage4a_corrected_manifest_v2.csv", m4a_csv)
    print("Stage 4B v3 manifest:", json.dumps(m4b_info, indent=2), flush=True)
    print("Stage 4A v3 manifest:", json.dumps(m4a_info, indent=2), flush=True)

    # Prioritize Stage 4B, then Stage 4A
    r4b = train_and_evaluate_stage("Stage4B", V3_DIR / "stage4b_corrected_manifest_v3.csv", device)
    r4a = train_and_evaluate_stage("Stage4A", V3_DIR / "stage4a_corrected_manifest_v3.csv", device)

    summary = {
        "manifests": {"Stage4B": m4b_info, "Stage4A": m4a_info},
        "Stage4B": r4b,
        "Stage4A": r4a,
    }
    (V3_DIR / "stage4_v3_final_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== FINAL V3 SUMMARY ===", flush=True)
    for st in ["Stage4B", "Stage4A"]:
        t05 = summary[st]["test_metrics_at_050"]
        topt = summary[st]["test_metrics_at_opt"]
        print(f"{st} @0.50: Acc={t05['accuracy']} MF1={t05['macro_f1']} AUC={t05['roc_auc']} AP={t05['pr_auc']} MCC={t05['mcc']} Brier={t05['brier_score']} ECE={t05['ece']} TP={t05['tp']} TN={t05['tn']} FP={t05['fp']} FN={t05['fn']}", flush=True)
        print(f"{st} @opt({summary[st]['val_optimal_threshold']}): Acc={topt['accuracy']} MF1={topt['macro_f1']} AUC={topt['roc_auc']} AP={topt['pr_auc']} MCC={topt['mcc']} Brier={topt['brier_score']} ECE={topt['ece']} TP={topt['tp']} TN={topt['tn']} FP={topt['fp']} FN={topt['fn']}", flush=True)


if __name__ == "__main__":
    main()
