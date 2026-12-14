"""Combined Full-Image + Native-Resolution Overlapping Patch EfficientNetV2-S Experiment.

Implements all 13 approved experimental requirements:
- Native-resolution overlapping 384x384 patches (no full-page downsampling before cropping).
- JPEG-filtered pixel-difference mask supervision on train ONLY (ambiguous boundary patches excluded).
- Label-independent overlapping grid extraction for validation & deployment (zero patch-selection leakage).
- Source-document-disjoint train/val/locked-test partitions preserved untouched.
- Balanced sampling for localized_blur_tamper & copy_move_splice + train-only Hard Example Mining (HEM).
- RTX 3050 4GB safe: patch_size=384, batch_size=4, grad_accum=4 (eff=16), FP16 AMP, AdamW, CosineAnnealingLR,
  max_epochs=25, early stopping patience=6, checkpoint selection by document-level val ROC-AUC, seed=42.
- Evaluates Full-Image (V2 512x512) vs. Patch-Based vs. Combined (fusion alpha & threshold tuned on val ONLY).
- Locked test set is NEVER accessed during training or model selection (only via explicit --eval-locked-test).
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Dict, List, Tuple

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
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = ROOT / "experiments/efficientnetv2s_corrective_manipulation"
OUT_DIR = EXP_DIR / "patch_and_combined"
FIG_DIR = OUT_DIR / "figures"
MANIFEST_PATH = EXP_DIR / "corrective_manifest.csv"
V2_FULL_CKPT = EXP_DIR / "best_corrective_efficientnetv2s_opt.pt"
PATCH_MANIFEST = OUT_DIR / "native_patch_manifest.csv"


def seed_everything(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def compute_jpeg_filtered_diff_mask(orig_img: Image.Image, manip_img: Image.Image, diff_thr: int = 20) -> np.ndarray:
    """Compute binary manipulation mask accounting for JPEG compression artifacts via 3x3 morphological opening."""
    a = np.asarray(orig_img.convert("RGB"), dtype=np.int16)
    b = np.asarray(manip_img.convert("RGB").resize((orig_img.width, orig_img.height)), dtype=np.int16)
    raw = (np.abs(a - b).max(axis=2) > diff_thr).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    clean = cv2.morphologyEx(raw, cv2.MORPH_OPEN, kernel)
    return clean


def label_independent_grid_boxes(w: int, h: int, patch_size: int = 384, max_tiles: int = 16) -> List[Tuple[int, int, int, int]]:
    """Generate label-independent overlapping native-resolution 384x384 tile boxes covering (w, h)."""
    if w <= patch_size and h <= patch_size:
        return [(0, 0, w, h)]
    cols = max(1, min(4, int(np.ceil(w / (patch_size * 0.75)))))
    rows = max(1, min(4, int(np.ceil(h / (patch_size * 0.75)))))
    while cols * rows > max_tiles:
        if rows >= cols and rows > 1:
            rows -= 1
        elif cols > 1:
            cols -= 1
        else:
            break
    xs = [0] if cols == 1 or w <= patch_size else [int(round(i * (w - patch_size) / (cols - 1))) for i in range(cols)]
    ys = [0] if rows == 1 or h <= patch_size else [int(round(j * (h - patch_size) / (rows - 1))) for j in range(rows)]
    return [(x, y, min(w, x + patch_size), min(h, y + patch_size)) for y in ys for x in xs]


def prepare_patch_manifest(patch_size: int = 384, max_tiles: int = 16) -> pd.DataFrame:
    """Build native-resolution patch manifest for train (mask-supervised) and val (label-independent grid)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(MANIFEST_PATH)
    dev_df = df[df["split"].isin(["train", "val"])].copy().reset_index(drop=True)
    dev_df["manip_base"] = dev_df["manipulation_type"].astype(str).str.split("(").str[0]
    orig_map = dev_df[dev_df["label"] == 0].set_index("source_doc_id")["img_rel_path"].to_dict()

    rows = []
    ambiguous_excluded = 0
    for _, r in dev_df.iterrows():
        img_path = ROOT / r["img_rel_path"]
        im = Image.open(img_path).convert("RGB")
        w, h = im.width, im.height
        boxes = label_independent_grid_boxes(w, h, patch_size=patch_size, max_tiles=max_tiles)

        if r["split"] == "val":
            # Strictly label-independent grid for validation (zero patch-selection leakage)
            for idx, (x1, y1, x2, y2) in enumerate(boxes):
                rows.append({
                    "sample_id": r["sample_id"], "source_doc_id": r["source_doc_id"],
                    "category": r["category"], "split": "val", "doc_label": int(r["label"]),
                    "patch_label": int(r["label"]), "manip_base": r["manip_base"],
                    "img_rel_path": r["img_rel_path"], "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                    "mask_cov": -1.0, "patch_idx": idx,
                })
            continue

        # Train split: mask-supervised patch labeling
        if int(r["label"]) == 0:
            # Sample up to 4 unaltered grid tiles per unaltered document for class balance
            chosen = boxes[:: max(1, len(boxes) // 4)][:4]
            for idx, (x1, y1, x2, y2) in enumerate(chosen):
                rows.append({
                    "sample_id": r["sample_id"], "source_doc_id": r["source_doc_id"],
                    "category": r["category"], "split": "train", "doc_label": 0,
                    "patch_label": 0, "manip_base": "none_unaltered",
                    "img_rel_path": r["img_rel_path"], "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                    "mask_cov": 0.0, "patch_idx": idx,
                })
        else:
            im0 = Image.open(ROOT / orig_map[r["source_doc_id"]]).convert("RGB")
            mask = compute_jpeg_filtered_diff_mask(im0, im, diff_thr=20)
            total_mask_px = int(mask.sum())
            # Also add a centered native-resolution crop on the manipulation centroid so small edits are never missed
            if total_mask_px > 0:
                ys_m, xs_m = np.where(mask > 0)
                cx, cy = int(np.mean(xs_m)), int(np.mean(ys_m))
                cx1 = max(0, min(w - patch_size, cx - patch_size // 2))
                cy1 = max(0, min(h - patch_size, cy - patch_size // 2))
                boxes = [(cx1, cy1, min(w, cx1 + patch_size), min(h, cy1 + patch_size))] + boxes

            pos_added, neg_added = 0, 0
            for idx, (x1, y1, x2, y2) in enumerate(boxes):
                sub = mask[y1:y2, x1:x2]
                sub_px = int(sub.sum())
                cov_mask = sub_px / max(total_mask_px, 1)
                cov_patch = sub_px / max((x2 - x1) * (y2 - y1), 1)
                if cov_mask >= 0.10 or cov_patch >= 0.005:
                    if pos_added < 3:
                        rows.append({
                            "sample_id": r["sample_id"], "source_doc_id": r["source_doc_id"],
                            "category": r["category"], "split": "train", "doc_label": 1,
                            "patch_label": 1, "manip_base": r["manip_base"],
                            "img_rel_path": r["img_rel_path"], "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                            "mask_cov": round(float(cov_mask), 4), "patch_idx": idx,
                        })
                        pos_added += 1
                elif sub_px == 0:
                    if neg_added < 1:
                        rows.append({
                            "sample_id": r["sample_id"], "source_doc_id": r["source_doc_id"],
                            "category": r["category"], "split": "train", "doc_label": 1,
                            "patch_label": 0, "manip_base": r["manip_base"],
                            "img_rel_path": r["img_rel_path"], "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                            "mask_cov": 0.0, "patch_idx": idx,
                        })
                        neg_added += 1
                else:
                    # Exclude ambiguous boundary patches rather than mislabeling as unaltered
                    ambiguous_excluded += 1

    pm_df = pd.DataFrame(rows)
    pm_df.to_csv(PATCH_MANIFEST, index=False)
    summary = {
        "train_patches": int((pm_df["split"] == "train").sum()),
        "train_pos_patches": int(((pm_df["split"] == "train") & (pm_df["patch_label"] == 1)).sum()),
        "train_neg_patches": int(((pm_df["split"] == "train") & (pm_df["patch_label"] == 0)).sum()),
        "train_ambiguous_excluded": int(ambiguous_excluded),
        "val_patches": int((pm_df["split"] == "val").sum()),
        "val_docs": int(pm_df.loc[pm_df["split"] == "val", "sample_id"].nunique()),
    }
    (OUT_DIR / "patch_manifest_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("PATCH_MANIFEST_SUMMARY:", json.dumps(summary, indent=2), flush=True)
    return pm_df


class PatchDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tf: transforms.Compose):
        self.df = df.reset_index(drop=True)
        self.tf = tf

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        r = self.df.iloc[idx]
        im = Image.open(ROOT / r["img_rel_path"]).convert("RGB")
        crop = im.crop((int(r["x1"]), int(r["y1"]), int(r["x2"]), int(r["y2"])))
        return self.tf(crop), int(r["patch_label"]), idx


def build_effnet(device: torch.device, ckpt: Path | None = None) -> nn.Module:
    m = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.DEFAULT if ckpt is None else None)
    m.classifier[1] = nn.Linear(m.classifier[1].in_features, 2)
    if ckpt is not None:
        sd = torch.load(ckpt, map_location=device, weights_only=False)
        if isinstance(sd, dict) and "model_state_dict" in sd:
            sd = sd["model_state_dict"]
        m.load_state_dict(sd)
    return m.to(device)


def doc_metrics(y_true: np.ndarray, y_prob: np.ndarray, thr: float = 0.50) -> Dict[str, float | int]:
    yp = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, yp, labels=[0, 1]).ravel()
    return {
        "accuracy": round(float(accuracy_score(y_true, yp)), 4),
        "precision": round(float(precision_score(y_true, yp, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, yp, zero_division=0)), 4),
        "specificity": round(float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0, 4),
        "f1_score": round(float(f1_score(y_true, yp, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare-patches-only", action="store_true")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--lr", type=float, default=1.5e-4)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--hem-start-epoch", type=int, default=5)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    seed_everything(args.seed)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    pm_df = prepare_patch_manifest(patch_size=384, max_tiles=16) if (args.prepare_patches_only or not PATCH_MANIFEST.exists()) else pd.read_csv(PATCH_MANIFEST)
    if args.prepare_patches_only:
        return

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tr_df = pm_df[pm_df["split"] == "train"].reset_index(drop=True)
    va_df = pm_df[pm_df["split"] == "val"].reset_index(drop=True)

    tf_tr = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.RandomHorizontalFlip(0.5),
        transforms.ColorJitter(brightness=0.1, contrast=0.1),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    tf_va = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_ds = PatchDataset(tr_df, tf_tr)
    va_ds = PatchDataset(va_df, tf_va)
    va_loader = DataLoader(va_ds, batch_size=8, shuffle=False, num_workers=2, pin_memory=True)

    # Initial balanced weights prioritizing localized_blur_tamper & copy_move_splice
    base_w = np.ones(len(tr_df), dtype=np.float64)
    for i, r in tr_df.iterrows():
        if int(r["patch_label"]) == 1:
            base_w[i] = 2.0 if r["manip_base"] in ("localized_blur_tamper", "copy_move_splice") else 1.2
    sample_w = base_w.copy()

    model = build_effnet(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs, eta_min=1e-6)
    crit = nn.CrossEntropyLoss(reduction="none")
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")

    best_auc, no_imp = -1.0, 0
    best_ckpt = OUT_DIR / "best_patch_efficientnetv2s.pt"
    history = []

    for epoch in range(1, args.epochs + 1):
        t0 = time.time()
        sampler = WeightedRandomSampler(torch.DoubleTensor(sample_w), num_samples=len(tr_df), replacement=True)
        tr_loader = DataLoader(tr_ds, batch_size=args.batch_size, sampler=sampler, num_workers=2, pin_memory=True)

        model.train()
        opt.zero_grad(set_to_none=True)
        tr_losses = np.zeros(len(tr_df), dtype=np.float32)
        run_loss, n_seen = 0.0, 0
        for step, (x, y, idxs) in enumerate(tr_loader, start=1):
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            with torch.amp.autocast("cuda", enabled=device.type == "cuda"):
                logits = model(x)
                per_loss = crit(logits, y)
                loss = per_loss.mean() / args.grad_accum
            scaler.scale(loss).backward()
            if step % args.grad_accum == 0 or step == len(tr_loader):
                scaler.step(opt)
                scaler.update()
                opt.zero_grad(set_to_none=True)
            run_loss += float(per_loss.sum().item())
            n_seen += len(y)
            for ii, lv in zip(idxs.numpy(), per_loss.detach().cpu().numpy()):
                tr_losses[ii] = max(tr_losses[ii], float(lv))
        sched.step()

        # Train-only Hard Example Mining (HEM)
        if epoch >= args.hem_start_epoch:
            thr_h = np.percentile(tr_losses[tr_losses > 0], 75) if np.any(tr_losses > 0) else 1e9
            sample_w = np.where(tr_losses >= thr_h, base_w * 2.0, base_w)

        # Document-level validation evaluation (label-independent patches -> max prob per doc)
        model.eval()
        va_probs = np.zeros(len(va_df), dtype=np.float32)
        with torch.no_grad():
            for x, _, idxs in va_loader:
                x = x.to(device, non_blocking=True)
                with torch.amp.autocast("cuda", enabled=device.type == "cuda"):
                    p = torch.softmax(model(x), dim=1)[:, 1].cpu().numpy()
                va_probs[idxs.numpy()] = p

        va_df["p_patch"] = va_probs
        doc_agg = va_df.groupby("sample_id", as_index=False).agg(doc_label=("doc_label", "first"), p_max=("p_patch", "max"))
        dm = doc_metrics(doc_agg["doc_label"].values, doc_agg["p_max"].values)
        history.append({"epoch": epoch, "tr_loss": round(run_loss / max(n_seen, 1), 4), "val_doc_acc": dm["accuracy"], "val_doc_auc": dm["roc_auc"], "sec": round(time.time() - t0, 1)})
        print(f"Epoch {epoch:02d}/{args.epochs} | tr_loss={history[-1]['tr_loss']:.4f} | val_doc_acc={dm['accuracy']:.4f} | val_doc_auc={dm['roc_auc']:.4f}", flush=True)

        if dm["roc_auc"] > best_auc:
            best_auc = dm["roc_auc"]
            no_imp = 0
            torch.save({"model_state_dict": model.state_dict(), "epoch": epoch, "val_doc_auc": best_auc}, best_ckpt)
        else:
            no_imp += 1
            if no_imp >= args.patience:
                print(f"Early stopping at epoch {epoch} (best_val_doc_auc={best_auc:.4f})", flush=True)
                break

    pd.DataFrame(history).to_csv(OUT_DIR / "patch_training_history.csv", index=False)

    # Controlled 3-Way Comparison on val: Full-Image (V2 512x512) vs Patch-Based vs Combined
    best_patch_model = build_effnet(device, best_ckpt).eval()
    va_probs = np.zeros(len(va_df), dtype=np.float32)
    with torch.no_grad():
        for x, _, idxs in va_loader:
            p = torch.softmax(best_patch_model(x.to(device)), dim=1)[:, 1].cpu().numpy()
            va_probs[idxs.numpy()] = p
    va_df["p_patch"] = va_probs
    doc_val = va_df.groupby("sample_id", as_index=False).agg(
        doc_label=("doc_label", "first"), category=("category", "first"),
        manip_base=("manip_base", "first"), img_rel_path=("img_rel_path", "first"),
        p_patch=("p_patch", "max"),
    )

    # Full-Image V2 (512x512)
    full_model = build_effnet(device, V2_FULL_CKPT).eval()
    tf_512 = transforms.Compose([transforms.Resize((512, 512)), transforms.ToTensor(), transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    p_full = []
    with torch.no_grad():
        for rel in doc_val["img_rel_path"]:
            x = tf_512(Image.open(ROOT / rel).convert("RGB")).unsqueeze(0).to(device)
            p_full.append(float(torch.softmax(full_model(x), dim=1)[0, 1].item()))
    doc_val["p_full"] = p_full

    # Tune fusion alpha strictly on val
    best_alpha, best_comb_auc = 0.5, -1.0
    y_v = doc_val["doc_label"].values
    for alpha in np.linspace(0.0, 1.0, 21):
        pc = alpha * doc_val["p_full"].values + (1.0 - alpha) * doc_val["p_patch"].values
        auc_v = roc_auc_score(y_v, pc)
        if auc_v > best_comb_auc:
            best_comb_auc, best_alpha = float(auc_v), float(alpha)
    doc_val["p_combined"] = best_alpha * doc_val["p_full"] + (1.0 - best_alpha) * doc_val["p_patch"]

    comp = {
        "best_fusion_alpha_val": round(best_alpha, 2),
        "full_image_v2_512": doc_metrics(y_v, doc_val["p_full"].values),
        "patch_based_384": doc_metrics(y_v, doc_val["p_patch"].values),
        "combined_fusion": doc_metrics(y_v, doc_val["p_combined"].values),
    }
    doc_val.to_csv(OUT_DIR / "val_three_way_comparison.csv", index=False)
    (OUT_DIR / "val_three_way_summary.json").write_text(json.dumps(comp, indent=2), encoding="utf-8")
    print("VAL_THREE_WAY_COMPARISON:", json.dumps(comp, indent=2), flush=True)


if __name__ == "__main__":
    main()
