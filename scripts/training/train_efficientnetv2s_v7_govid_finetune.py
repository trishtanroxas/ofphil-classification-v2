"""
OFPHIL Pipeline 1 Stage 4 — EfficientNetV2-S V7 Rapid Fine-Tuning Script (Gov ID Bias Correction).

- Pretrained starting point: models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt
- Output staging directory:  models/pipeline_1/stage_04_authenticity/staging_v7_govid_finetune/
- Binary single-logit BCEWithLogitsLoss (Authentic=0, Manipulated=1)
- 384x384, AdamW (lr=1e-5, weight_decay=1e-4), batch_size=4, epochs=10, early_stopping patience=3
- CUDA AMP on RTX 3050 4 GB VRAM with resumable checkpoints and separate Gov ID vs Supporting Doc metrics.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = PROJECT_ROOT / "data/processed/stage4_v7_govid_balanced/manifest_v7_govid_balanced.csv"
V6_CKPT = PROJECT_ROOT / "models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt"
DEFAULT_OUT = PROJECT_ROOT / "models/pipeline_1/stage_04_authenticity/staging_v7_govid_finetune"


class DocDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform):
        self.df = df.reset_index(drop=True)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        img = Image.open(PROJECT_ROOT / row["image_path"]).convert("RGB")
        return self.transform(img), torch.tensor(float(row["label"]), dtype=torch.float32), row["doc_domain"], row["sample_id"]


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, thr: float = 0.5) -> Dict[str, float]:
    y_pred = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "fpr": round(float(1.0 - spec), 4),
        "fnr": round(float(1.0 - sens), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else 0.0,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else 0.0,
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def load_v6_model(device: str) -> nn.Module:
    ckpt = torch.load(str(V6_CKPT), map_location=device, weights_only=False)
    sd = ckpt.get("model_state_dict") or ckpt.get("state_dict") or ckpt if isinstance(ckpt, dict) else ckpt
    model = models.efficientnet_v2_s(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model.load_state_dict(sd, strict=True)
    return model.to(device)


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL EfficientNetV2-S V7 Rapid Fine-Tuning (Gov ID Bias Correction)")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--smoke-test", action="store_true", help="Run minimal 1-batch RTX 3050 GPU smoke test")
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    df = pd.read_csv(MANIFEST_PATH)
    tr_df = df[df["split"] == "train"].reset_index(drop=True)
    va_df = df[df["split"] == "val"].reset_index(drop=True)

    train_tf = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=5),
        transforms.ColorJitter(brightness=0.12, contrast=0.12, saturation=0.08),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(DocDataset(tr_df, train_tf), batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=(device == "cuda"))
    va_loader = DataLoader(DocDataset(va_df, eval_tf), batch_size=args.batch_size, shuffle=False, num_workers=0, pin_memory=(device == "cuda"))

    model = load_v6_model(device)
    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))

    if args.smoke_test:
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        model.train()
        x, y, _, _ = next(iter(tr_loader))
        x, y = x.to(device), y.to(device)
        optimizer.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", enabled=(device == "cuda")):
            logits = model(x).squeeze(1)
            loss = criterion(logits, y)
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        elapsed = time.perf_counter() - t0
        peak_mb = torch.cuda.max_memory_allocated() / (1024 ** 2) if device == "cuda" else 0.0
        est_epoch_sec = elapsed * len(tr_loader)
        print(json.dumps({
            "mode": "smoke_test",
            "device": device,
            "gpu_name": torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
            "train_samples": len(tr_df),
            "val_samples": len(va_df),
            "batch_size": args.batch_size,
            "one_step_sec": round(elapsed, 3),
            "est_10_epochs_min": round((est_epoch_sec * 10) / 60.0, 2),
            "peak_vram_mb": round(peak_mb, 2),
            "loss_finite": bool(torch.isfinite(loss).item()),
        }, indent=2))
        return

    args.output_dir.mkdir(parents=True, exist_ok=True)
    best_score = -1.0
    no_improve = 0
    history = []

    for epoch in range(1, args.epochs + 1):
        t0 = time.perf_counter()
        model.train()
        tr_loss = 0.0
        for x, y, _, _ in tr_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                logits = model(x).squeeze(1)
                loss = criterion(logits, y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            tr_loss += float(loss.item()) * len(y)
        tr_loss /= max(1, len(tr_df))

        # Validation
        model.eval()
        ys, probs, domains, sids = [], [], [], []
        with torch.no_grad():
            for x, y, dom, sid in va_loader:
                x = x.to(device)
                with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                    p = torch.sigmoid(model(x).squeeze(1)).cpu().numpy()
                ys.extend(y.numpy().tolist())
                probs.extend(p.tolist())
                domains.extend(list(dom))
                sids.extend(list(sid))

        y_arr, p_arr, d_arr = np.array(ys, dtype=int), np.array(probs, dtype=float), np.array(domains)
        all_m = compute_metrics(y_arr, p_arr)
        gov_m = compute_metrics(y_arr[d_arr == "government_id"], p_arr[d_arr == "government_id"])
        sup_m = compute_metrics(y_arr[d_arr == "supporting_document"], p_arr[d_arr == "supporting_document"])

        row = {
            "epoch": epoch,
            "train_loss": round(tr_loss, 4),
            "val_macro_f1": all_m["macro_f1"],
            "gov_specificity": gov_m["specificity"],
            "gov_sensitivity": gov_m["sensitivity"],
            "gov_roc_auc": gov_m["roc_auc"],
            "supp_macro_f1": sup_m["macro_f1"],
            "elapsed_sec": round(time.perf_counter() - t0, 1),
        }
        history.append(row)
        print(json.dumps(row), flush=True)

        torch.save({"epoch": epoch, "state_dict": model.state_dict(), "val_macro_f1": all_m["macro_f1"]}, args.output_dir / "latest_checkpoint.pt")
        if all_m["macro_f1"] > best_score:
            best_score = all_m["macro_f1"]
            no_improve = 0
            torch.save({"epoch": epoch, "state_dict": model.state_dict(), "val_macro_f1": all_m["macro_f1"]}, args.output_dir / "best_model.pt")
            pd.DataFrame({"sample_id": sids, "doc_domain": domains, "y_true": y_arr, "y_prob": p_arr}).to_csv(args.output_dir / "val_predictions.csv", index=False)
            (args.output_dir / "best_val_metrics.json").write_text(json.dumps({"overall": all_m, "government_id": gov_m, "supporting_document": sup_m}, indent=2), encoding="utf-8")
        else:
            no_improve += 1
            if no_improve >= args.patience:
                print(f"Early stopping triggered at epoch {epoch}.")
                break

    pd.DataFrame(history).to_csv(args.output_dir / "epoch_metrics.csv", index=False)


if __name__ == "__main__":
    main()
