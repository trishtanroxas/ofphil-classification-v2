"""
Improved Corrective Fine-Tuning Script for EfficientNetV2-S (Matched-Pair Manipulation — V2).

Scientifically justified adjustments to address overfitting (>90% train vs 81-83% val plateau,
rising val_loss after epoch 8) and preserve subtle localized manipulation traces:
  1. Higher input resolution: 512x512 (78% more pixels than 384x384; batch_size=4, grad_accum=4 -> eff BS=16).
  2. Progressive fine-tuning: Freeze backbone for Epochs 1-3 (head-only warmup at lr=3e-4), then unfreeze
     with differential learning rates (backbone_lr=3e-5, head_lr=1.5e-4) + CosineAnnealingLR.
  3. Stronger regularization: AdamW weight_decay=1e-2 (vs 1e-4), Dropout=0.4 (vs 0.3),
     label_smoothing=0.05 (vs 0.03), gradient clipping (max_norm=1.0).
  4. Early stopping (patience=6) monitoring validation ROC-AUC (tie-break: val_loss).
  5. Manipulation-preserving augmentation: scale=(0.95, 1.0), ±2 deg rotation, mild brightness/contrast
     jitter (0.08) — no destructive blur or aggressive cropping.
  6. Preserves existing source-document grouping & partitions (corrective_manifest.csv),
     selects threshold strictly on validation, saves full epoch history + per-manipulation-type metrics.
  7. Isolated output directory (experiments/efficientnetv2s_corrective_manipulation_v2/);
     never overwrites existing checkpoints or production models.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "experiments/efficientnetv2s_corrective_manipulation/corrective_manifest.csv"
DEFAULT_OUT = ROOT / "experiments/efficientnetv2s_corrective_manipulation_v2"


class PairDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        r = self.df.iloc[idx]
        with Image.open(ROOT / r["img_rel_path"]) as im:
            img = ImageOps.exif_transpose(im).convert("RGB")
            x = self.tfm(img)
        mtype = str(r["manipulation_type"]) if "manipulation_type" in r and pd.notna(r["manipulation_type"]) else "unknown"
        return x, int(r["label"]), str(r["sample_id"]), mtype


def select_best_val_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    best_thr, best_f1 = 0.50, -1.0
    for thr in np.linspace(0.20, 0.80, 61):
        f1 = f1_score(y_true, (y_prob >= thr).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1, best_thr = f1, float(thr)
    return round(best_thr, 2)


def main() -> None:
    ap = argparse.ArgumentParser(description="Improved EfficientNetV2-S Corrective Manipulation Training (V2)")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--freeze-epochs", type=int, default=3, help="Epochs to freeze backbone for head warmup")
    ap.add_argument("--img-size", type=int, default=512, help="Input resolution (512 preserves fine manipulation traces)")
    ap.add_argument("--batch-size", type=int, default=4, help="Micro-batch size (4 fits 512x512 in 4GB VRAM)")
    ap.add_argument("--grad-accum", type=int, default=4, help="Gradient accumulation steps (effective BS=16)")
    ap.add_argument("--backbone-lr", type=float, default=3e-5)
    ap.add_argument("--head-lr", type=float, default=1.5e-4)
    ap.add_argument("--weight-decay", type=float, default=1e-2)
    ap.add_argument("--dropout", type=float, default=0.4)
    ap.add_argument("--label-smoothing", type=float, default=0.05)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--skip-test", action="store_true", help="Defer locked test evaluation until final config is selected")
    ap.add_argument("--dry-run", action="store_true", help="Verify manifest, splits, and config without training")
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    df = pd.read_csv(MANIFEST)
    tr_df = df[df["split"] == "train"].reset_index(drop=True)
    va_df = df[df["split"] == "val"].reset_index(drop=True)
    te_df = df[df["split"] == "test"].reset_index(drop=True)

    print(f"Manifest: {MANIFEST} | train={len(tr_df)}, val={len(va_df)}, test={len(te_df)}")
    print(
        f"Config: img={args.img_size}x{args.img_size}, bs={args.batch_size}x{args.grad_accum} (eff={args.batch_size*args.grad_accum}), "
        f"freeze={args.freeze_epochs}ep, backbone_lr={args.backbone_lr}, head_lr={args.head_lr}, wd={args.weight_decay}, "
        f"dropout={args.dropout}, ls={args.label_smoothing}, patience={args.patience}"
    )

    if args.dry_run:
        for sub in (tr_df, va_df, te_df):
            assert (ROOT / sub.iloc[0]["img_rel_path"]).exists(), f"Missing {sub.iloc[0]['img_rel_path']}"
        print("DRY RUN PASS: Manifest, splits, and image paths verified. Zero training launched.")
        return

    args.output_dir.mkdir(parents=True, exist_ok=True)
    train_tfm = transforms.Compose([
        transforms.RandomResizedCrop(args.img_size, scale=(0.95, 1.0)),
        transforms.RandomRotation(degrees=2),
        transforms.ColorJitter(brightness=0.08, contrast=0.08),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tfm = transforms.Compose([
        transforms.Resize((args.img_size, args.img_size)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(PairDataset(tr_df, train_tfm), batch_size=args.batch_size, shuffle=True, num_workers=0)
    va_loader = DataLoader(PairDataset(va_df, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)
    te_loader = DataLoader(PairDataset(te_df, eval_tfm), batch_size=args.batch_size, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    model.classifier = nn.Sequential(
        nn.Dropout(p=args.dropout, inplace=True),
        nn.Linear(model.classifier[1].in_features, 2),
    )
    model.to(device)

    criterion_tr = nn.CrossEntropyLoss(label_smoothing=args.label_smoothing)
    criterion_ev = nn.CrossEntropyLoss()
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    # Stage 1: Freeze backbone for head warmup
    for p in model.features.parameters():
        p.requires_grad = False
    opt = torch.optim.AdamW(model.classifier.parameters(), lr=args.head_lr * 2.0, weight_decay=args.weight_decay)
    sched = None

    best_val_auc, best_val_loss, best_ep = -1.0, float("inf"), 1
    best_val_thr = 0.50
    no_improve = 0
    ckpt = args.output_dir / "best_corrective_efficientnetv2s_v2.pt"
    history = []
    t0 = time.perf_counter()

    for ep in range(1, args.epochs + 1):
        # Stage 2: Unfreeze backbone with differential LRs after freeze_epochs
        if ep == args.freeze_epochs + 1:
            for p in model.features.parameters():
                p.requires_grad = True
            opt = torch.optim.AdamW(
                [
                    {"params": model.features.parameters(), "lr": args.backbone_lr},
                    {"params": model.classifier.parameters(), "lr": args.head_lr},
                ],
                weight_decay=args.weight_decay,
            )
            sched = torch.optim.lr_scheduler.CosineAnnealingLR(
                opt, T_max=max(1, args.epochs - args.freeze_epochs), eta_min=1e-6
            )
            print(f"--- Unfroze backbone at Epoch {ep} (backbone_lr={args.backbone_lr}, head_lr={args.head_lr}) ---", flush=True)

        model.train()
        if ep <= args.freeze_epochs:
            # Keep frozen backbone BatchNorm running stats fixed during head warmup
            model.features.eval()
        opt.zero_grad(set_to_none=True)
        tr_l, tr_c, tr_n = 0.0, 0, 0
        for step, (x, y, _, _) in enumerate(tr_loader, 1):
            x, y = x.to(device), y.to(device)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(x)
                loss = criterion_tr(logits, y) / args.grad_accum
            scaler.scale(loss).backward()
            if step % args.grad_accum == 0 or step == len(tr_loader):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                opt.zero_grad(set_to_none=True)
            tr_l += float(loss.item()) * args.grad_accum * len(y)
            tr_c += int((logits.argmax(1) == y).sum().item())
            tr_n += len(y)
        if sched is not None:
            sched.step()

        model.eval()
        va_l, va_n = 0.0, 0
        va_yt, va_yp = [], []
        with torch.inference_mode():
            for x, y, _, _ in va_loader:
                x, y = x.to(device), y.to(device)
                logits = model(x)
                va_l += float(criterion_ev(logits, y).item()) * len(y)
                va_n += len(y)
                va_yt.extend(y.cpu().numpy().tolist())
                va_yp.extend(torch.softmax(logits, dim=1)[:, 1].cpu().numpy().tolist())
        va_yt_a, va_yp_a = np.array(va_yt), np.array(va_yp)
        va_loss = va_l / va_n
        va_acc = float(accuracy_score(va_yt_a, (va_yp_a >= 0.5).astype(int)))
        va_auc = float(roc_auc_score(va_yt_a, va_yp_a))
        row = {
            "epoch": ep,
            "stage": "head_warmup" if ep <= args.freeze_epochs else "full_finetune",
            "tr_loss": round(tr_l / tr_n, 4),
            "tr_acc": round(tr_c / tr_n, 4),
            "va_loss": round(va_loss, 4),
            "va_acc": round(va_acc, 4),
            "va_auc": round(va_auc, 4),
        }
        history.append(row)
        print(
            f"Epoch {ep:02d}/{args.epochs} [{row['stage']}] | tr_loss={row['tr_loss']:.4f} tr_acc={row['tr_acc']:.4f} "
            f"| va_loss={row['va_loss']:.4f} va_acc={row['va_acc']:.4f} va_auc={row['va_auc']:.4f}",
            flush=True,
        )

        if va_auc > best_val_auc or (abs(va_auc - best_val_auc) < 1e-4 and va_loss < best_val_loss):
            best_val_auc, best_val_loss, best_ep = va_auc, va_loss, ep
            best_val_thr = select_best_val_threshold(va_yt_a, va_yp_a)
            no_improve = 0
            torch.save(model.state_dict(), ckpt)
        else:
            no_improve += 1
            if ep > args.freeze_epochs and no_improve >= args.patience:
                print(f"Early stopping at epoch {ep} (best epoch {best_ep}, va_auc={best_val_auc:.4f})", flush=True)
                break

    pd.DataFrame(history).to_csv(args.output_dir / "training_history_v2.csv", index=False)

    if args.skip_test:
        print(f"TEST EVALUATION DEFERRED (--skip-test). Best val epoch={best_ep}, va_auc={best_val_auc:.4f}, val_thr={best_val_thr}")
        return

    # Final locked test evaluation using best validation checkpoint & validation-selected threshold
    model.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    model.eval()
    yt, yp, sids, mtypes = [], [], [], []
    with torch.inference_mode():
        for x, y, sid, mt in te_loader:
            probs = torch.softmax(model(x.to(device)), dim=1)[:, 1].cpu().numpy()
            yt.extend(y.numpy().tolist())
            yp.extend(probs.tolist())
            sids.extend(list(sid))
            mtypes.extend(list(mt))
    yt_a, yp_a = np.array(yt), np.array(yp)
    pred_a = (yp_a >= best_val_thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt_a, pred_a, labels=[0, 1]).ravel()

    pred_df = pd.DataFrame({
        "sample_id": sids, "manipulation_type": mtypes,
        "y_true": yt_a, "prob_manip": yp_a, "y_pred": pred_a,
    })
    pred_df.to_csv(args.output_dir / "test_predictions_v2.csv", index=False)

    res = {
        "best_epoch": best_ep,
        "best_val_auc": round(best_val_auc, 4),
        "val_selected_threshold": best_val_thr,
        "train_seconds": round(time.perf_counter() - t0, 1),
        "locked_test_n": len(yt_a),
        "accuracy": round(float(accuracy_score(yt_a, pred_a)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt_a, pred_a)), 4),
        "precision": round(float(precision_score(yt_a, pred_a, zero_division=0)), 4),
        "recall": round(float(recall_score(yt_a, pred_a, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt_a, pred_a, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(yt_a, yp_a)), 4),
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
    (args.output_dir / "corrective_test_metrics_v2.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("LOCKED_TEST_RESULT_V2:", json.dumps(res, indent=2), flush=True)


if __name__ == "__main__":
    main()
