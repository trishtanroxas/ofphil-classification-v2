"""
Pipeline 1 — Stage 1: ResNet-50 Document Classification Training Entrypoint.
Reads manifest, hyperparameters, and output paths directly from the YAML config
(defaults to Candidate 5: resnet50_candidate5_seed505.yaml).
Never overwrites production checkpoints under models/phase_04/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


class ResNet50ManifestDataset(Dataset):
    def __init__(self, df: pd.DataFrame, class_to_idx: dict[str, int], transform):
        self.df = df.reset_index(drop=True)
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        r = self.df.iloc[idx]
        p = Path(r["relative_path"])
        if not p.is_absolute():
            p = ROOT / p
        with Image.open(p) as im:
            img = ImageOps.exif_transpose(im).convert("RGB")
        return self.transform(img), torch.tensor(self.class_to_idx[r["document_category"]], dtype=torch.long)


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 ResNet-50 Training")
    ap.add_argument(
        "--config",
        default=str(ROOT / "experiments/configs/pipeline_1_document_processing/resnet50_candidate5_seed505.yaml"),
    )
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    manifest = ROOT / cfg["dataset"]["manifest_csv"]
    df = pd.read_csv(manifest)
    tcfg = cfg["training"]

    if args.dry_run:
        print(json.dumps({
            "stage": cfg["stage"],
            "config": args.config,
            "manifest_csv": cfg["dataset"]["manifest_csv"],
            "manifest_exists": manifest.exists(),
            "splits": df["split"].value_counts().to_dict(),
            "epochs": tcfg["epochs"],
            "patience": tcfg["early_stopping_patience"],
            "seed": tcfg["seed"],
            "checkpoint_dir": cfg["outputs"]["checkpoint_dir"],
            "dry_run": True,
        }, indent=2))
        return

    seed = int(tcfg.get("seed", 505))
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    classes = sorted(df["document_category"].unique().tolist())
    c2i = {c: i for i, c in enumerate(classes)}
    df_tr = df[df["split"] == "train"].reset_index(drop=True)
    df_va = df[df["split"] == "val"].reset_index(drop=True)

    img_size = int(cfg["preprocessing"].get("image_size", 224))
    aug = cfg["preprocessing"].get("augmentation", {})
    tr_tf = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.RandomRotation(degrees=float(aug.get("random_rotation_deg", 5))),
        transforms.ColorJitter(
            brightness=float(aug.get("color_jitter_brightness", 0.15)),
            contrast=float(aug.get("color_jitter_contrast", 0.15)),
        ),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    va_tf = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    bs = int(tcfg.get("batch_size", 16))
    tr_loader = DataLoader(ResNet50ManifestDataset(df_tr, c2i, tr_tf), batch_size=bs, shuffle=True)
    va_loader = DataLoader(ResNet50ManifestDataset(df_va, c2i, va_tf), batch_size=bs, shuffle=False)

    counts_tr = [int((df_tr["document_category"] == c).sum()) for c in classes]
    tot_tr = sum(counts_tr)
    weights = torch.tensor([tot_tr / (len(classes) * max(1, c)) for c in counts_tr], dtype=torch.float32, device=device)

    model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT if cfg.get("pretrained", True) else None)
    model.fc = nn.Linear(model.fc.in_features, len(classes))
    model = model.to(device)

    epochs = int(tcfg.get("epochs", 20))
    patience = int(tcfg.get("early_stopping_patience", 5))
    opt = torch.optim.AdamW(model.parameters(), lr=float(tcfg.get("learning_rate", 1e-4)), weight_decay=float(tcfg.get("weight_decay", 1e-4)))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    crit = nn.CrossEntropyLoss(weight=weights)
    use_amp = bool(tcfg.get("mixed_precision", True)) and device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    out_dir = ROOT / cfg["outputs"]["checkpoint_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    best_f1 = -1.0
    best_epoch = 0
    no_improve = 0
    history = []

    print(f"=== Starting ResNet-50 Training ({cfg['stage']}) | train={len(df_tr)}, val={len(df_va)}, epochs={epochs}, seed={seed}, device={device} ===", flush=True)

    for epoch in range(1, epochs + 1):
        t0 = time.perf_counter()
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

        model.train()
        tr_losses = []
        for x, y in tr_loader:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                loss = crit(model(x), y)
            old_scale = scaler.get_scale() if use_amp else 1.0
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_losses.append(float(loss.item()))
        if (not use_amp) or (scaler.get_scale() >= old_scale):
            sched.step()

        model.eval()
        va_losses, preds, gts = [], [], []
        with torch.no_grad():
            for x, y in va_loader:
                x, y = x.to(device), y.to(device)
                out = model(x).float()
                va_losses.append(float(nn.CrossEntropyLoss()(out, y).item()))
                preds.extend(out.argmax(dim=1).cpu().tolist())
                gts.extend(y.cpu().tolist())

        tr_loss = round(float(np.mean(tr_losses)), 4)
        va_loss = round(float(np.mean(va_losses)), 4)
        va_acc = round(float(accuracy_score(gts, preds)), 4)
        va_f1 = round(float(f1_score(gts, preds, average="macro", zero_division=0)), 4)
        lr_now = float(opt.param_groups[0]["lr"])
        peak_mb = round(torch.cuda.max_memory_allocated() / 1024**2, 2) if torch.cuda.is_available() else 0.0
        elapsed = round(time.perf_counter() - t0, 2)

        rec = {
            "epoch": epoch, "train_loss": tr_loss, "val_loss": va_loss,
            "val_accuracy": va_acc, "val_macro_f1": va_f1, "lr": lr_now,
            "elapsed_s": elapsed, "peak_vram_mb": peak_mb,
        }
        history.append(rec)
        print(f"[Epoch {epoch}/{epochs}] train_loss={tr_loss:.4f} | val_loss={va_loss:.4f} | val_acc={va_acc:.4f} | val_macro_f1={va_f1:.4f} | lr={lr_now:.2e} | {elapsed}s | VRAM={peak_mb} MB", flush=True)

        if va_f1 > best_f1:
            best_f1 = va_f1
            best_epoch = epoch
            no_improve = 0
            best_path = out_dir / "best_model.pth"
            torch.save({"model_state_dict": model.state_dict(), "classes": classes, "epoch": epoch, "val_macro_f1": va_f1, "seed": seed}, best_path)
            cm = confusion_matrix(gts, preds, labels=list(range(len(classes)))).tolist()
            rep = classification_report(gts, preds, target_names=classes, output_dict=True, zero_division=0)
            (out_dir / "validation_metrics.json").write_text(json.dumps({
                "best_epoch": best_epoch, "val_loss": va_loss, "val_accuracy": va_acc,
                "val_macro_f1": va_f1, "confusion_matrix": cm, "classification_report": rep,
                "best_model_sha256": hashlib.sha256(best_path.read_bytes()).hexdigest(),
            }, indent=2), encoding="utf-8")
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"[EarlyStopping] No val_macro_f1 improvement for {patience} epochs. Stopping at epoch {epoch}.", flush=True)
                break

    torch.save({"model_state_dict": model.state_dict(), "classes": classes, "best_epoch": best_epoch, "best_val_macro_f1": best_f1, "seed": seed}, out_dir / "last_model.pth")
    with (out_dir / "training_history.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0].keys()))
        w.writeheader()
        w.writerows(history)

    print(json.dumps({"status": "COMPLETED", "best_epoch": best_epoch, "best_val_macro_f1": best_f1, "checkpoint_dir": str(out_dir)}, indent=2))


if __name__ == "__main__":
    main()
