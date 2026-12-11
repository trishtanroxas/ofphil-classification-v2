"""Train Inception V3 for Stage 4B binary signature forgery screening on ICDAR SigComp 2011.

Methodological inspiration:
  Kao, H. H., & Wen, C. Y. (2020). Applied Sciences, 10(11), 3716.
  https://doi.org/10.3390/app10113716

Scope & guardrails:
  - Binary forgery screening (0 = Genuine, 1 = Forged), distinct from single-reference
    signature verification.
  - Trained exclusively on writer-disjoint ICDAR SigComp 2011 offline signatures.
  - Validation-only threshold calibration (never calibrated on test).
  - Do NOT apply to stamps/seals and do NOT claim local OFPHIL deployment readiness
    without local verified signature validation.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import f1_score, roc_auc_score, roc_curve
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class SignatureDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform: transforms.Compose):
        self.paths = df["image_path"].tolist()
        self.labels = df["label"].astype(np.float32).tolist()
        self.transform = transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx: int):
        img = Image.open(self.paths[idx]).convert("RGB")
        return self.transform(img), torch.tensor(self.labels[idx], dtype=torch.float32)


def build_inception_v3() -> nn.Module:
    model = models.inception_v3(
        weights=models.Inception_V3_Weights.IMAGENET1K_V1,
        aux_logits=True,
    )
    model.fc = nn.Linear(model.fc.in_features, 1)
    if model.AuxLogits is not None:
        model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, 1)
    return model


@torch.no_grad()
def evaluate_probs(model: nn.Module, loader: DataLoader, device: torch.device, use_amp: bool):
    model.eval()
    all_labels, all_probs = [], []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=use_amp):
            logits = model(x)
            if hasattr(logits, "logits"):
                logits = logits.logits
            probs = torch.sigmoid(logits.squeeze(1))
        all_labels.append(y.numpy())
        all_probs.append(probs.detach().cpu().numpy())
    return np.concatenate(all_labels), np.concatenate(all_probs)


def calibrate_threshold_val_only(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    youden_idx = int(np.argmax(tpr - fpr))
    best_thresh = float(thresholds[youden_idx])
    preds = (y_prob >= best_thresh).astype(int)
    return {
        "calibrated_threshold": best_thresh,
        "val_roc_auc": float(roc_auc_score(y_true, y_prob)),
        "val_f1_at_calibrated": float(f1_score(y_true, preds)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Inception V3 Stage 4B signature forgery screener.")
    parser.add_argument("--manifest", type=Path, default=Path("data/external/sigcomp2011/manifests/sigcomp2011_offline_manifest.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("models/pipeline_1/stage_04_authenticity/inceptionv3_sigcomp2011_stage4b"))
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--num-workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"

    df = pd.read_csv(args.manifest)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    val_df = df[df["split"] == "val"].reset_index(drop=True)
    if len(train_df) == 0 or len(val_df) == 0:
        raise SystemExit("Manifest must contain non-empty 'train' and 'val' splits.")

    # Verify writer-disjointness before training
    assert len(set(train_df["writer_id"]) & set(val_df["writer_id"])) == 0, "Writer leakage in train/val!"

    imagenet_norm = transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    train_tf = transforms.Compose([
        transforms.Resize((299, 299)),
        transforms.RandomAffine(degrees=5, translate=(0.03, 0.03), scale=(0.95, 1.05), fill=(255, 255, 255)),
        transforms.ColorJitter(brightness=0.1, contrast=0.1),
        transforms.ToTensor(),
        imagenet_norm,
    ])
    val_tf = transforms.Compose([
        transforms.Resize((299, 299)),
        transforms.ToTensor(),
        imagenet_norm,
    ])

    train_loader = DataLoader(
        SignatureDataset(train_df, train_tf),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        pin_memory=use_amp,
        drop_last=True,  # Inception V3 BatchNorm requires batch size > 1
    )
    val_loader = DataLoader(
        SignatureDataset(val_df, val_tf),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
        pin_memory=use_amp,
    )

    model = build_inception_v3().to(device)
    n_pos = float((train_df["label"] == 1).sum())
    n_neg = float((train_df["label"] == 0).sum())
    pos_weight = torch.tensor([n_neg / max(n_pos, 1.0)], device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    best_auc = -1.0
    best_cal = {}
    no_improve = 0
    history = []

    print(f"Device: {device} | AMP: {use_amp} | Train: {len(train_df)} | Val: {len(val_df)}")
    for epoch in range(1, args.epochs + 1):
        t0 = time.time()
        model.train()
        running_loss = 0.0
        for x, y in train_loader:
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                outputs = model(x)
                loss = criterion(outputs.logits.squeeze(1), y)
                if outputs.aux_logits is not None:
                    loss = loss + 0.4 * criterion(outputs.aux_logits.squeeze(1), y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            running_loss += float(loss.item())

        scheduler.step()
        train_loss = running_loss / max(len(train_loader), 1)
        y_val, p_val = evaluate_probs(model, val_loader, device, use_amp)
        cal = calibrate_threshold_val_only(y_val, p_val)
        elapsed = time.time() - t0
        row = {"epoch": epoch, "train_loss": train_loss, "elapsed_sec": round(elapsed, 2), **cal}
        history.append(row)
        print(
            f"Epoch {epoch:02d}/{args.epochs} | loss={train_loss:.4f} | "
            f"val_auc={cal['val_roc_auc']:.4f} | val_f1={cal['val_f1_at_calibrated']:.4f} | "
            f"thresh={cal['calibrated_threshold']:.4f} | {elapsed:.1f}s"
        )

        if cal["val_roc_auc"] > best_auc:
            best_auc = cal["val_roc_auc"]
            best_cal = cal
            no_improve = 0
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "architecture": "inception_v3",
                    "input_size": 299,
                    "task": "binary_signature_forgery_screening",
                    "methodological_note": (
                        "Inspired by Kao & Wen (2020); binary forgery screening only, "
                        "distinct from single-reference signature verification."
                    ),
                    "calibrated_threshold": best_cal["calibrated_threshold"],
                    "val_metrics": best_cal,
                    "epoch": epoch,
                },
                args.output_dir / "best_inceptionv3_sigcomp2011.pt",
            )
        else:
            no_improve += 1
            if no_improve >= args.patience:
                print(f"Early stopping triggered at epoch {epoch} (patience={args.patience}).")
                break

    meta = {
        "best_val_metrics": best_cal,
        "history": history,
        "manifest": str(args.manifest),
        "local_ofphil_deployment_ready": False,
        "local_validation_required": True,
    }
    (args.output_dir / "training_summary.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\nSaved checkpoint: {args.output_dir / 'best_inceptionv3_sigcomp2011.pt'}")


if __name__ == "__main__":
    main()
