"""
OFPHIL Pipeline 1 Stage 4 — EfficientNetV2-S V8 Clean Training Script (ImageNet Pretrained).

- Initialization: Standard ImageNet1K pretrained weights (NO V6/V7 warm-start!)
- Dataset: data/processed/stage4_v8_clean_imagenet/manifest_v8_clean.csv (70:15:15 group-aware)
- On-the-fly matched RGB JPEG Q=92 normalization (preserves RAW files read-only)
- 384x384, BCEWithLogitsLoss, AdamW (lr=1e-4, weight_decay=1e-4), batch_size=4,
  max epochs=10, early stopping patience=3, CUDA AMP, validation-only threshold calibration.
- Staging output: models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/
"""
from __future__ import annotations

import argparse
import io
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, roc_auc_score
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = PROJECT_ROOT / "data/processed/stage4_v8_clean_imagenet/manifest_v8_clean.csv"
DEFAULT_OUT = PROJECT_ROOT / "models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet"


class CleanDocDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform):
        self.df = df.reset_index(drop=True)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        with Image.open(PROJECT_ROOT / row["image_path"]) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=92, subsampling=0)
            buf.seek(0)
            norm_im = Image.open(buf).convert("RGB")
            x = self.transform(norm_im)
        return x, torch.tensor(float(row["label"]), dtype=torch.float32), row["category"]


def eval_split(model, loader, device, thr=0.5):
    model.eval()
    ys, probs, cats = [], [], []
    with torch.no_grad():
        for x, y, c in loader:
            x = x.to(device)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                p = torch.sigmoid(model(x).squeeze(1)).cpu().numpy()
            ys.extend(y.numpy().tolist())
            probs.extend(p.tolist())
            cats.extend(list(c))
    y_arr, p_arr = np.array(ys, dtype=int), np.array(probs, dtype=float)
    yhat = (p_arr >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_arr, yhat, labels=[0, 1]).ravel()
    return {
        "n": int(len(y_arr)),
        "accuracy": round(float(accuracy_score(y_arr, yhat)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_arr, yhat)), 4),
        "macro_f1": round(float(f1_score(y_arr, yhat, average="macro", zero_division=0)), 4),
        "sensitivity": round(float(tp / (tp + fn)) if (tp + fn) else 0.0, 4),
        "specificity": round(float(tn / (tn + fp)) if (tn + fp) else 0.0, 4),
        "roc_auc": round(float(roc_auc_score(y_arr, p_arr)), 4),
        "cm": [int(tn), int(fp), int(fn), int(tp)],
    }, y_arr, p_arr, cats


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL EfficientNetV2-S V8 Clean ImageNet Training")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    df = pd.read_csv(MANIFEST_PATH)
    tr_df = df[df["split"] == "train"].reset_index(drop=True)
    va_df = df[df["split"] == "val"].reset_index(drop=True)
    te_df = df[df["split"] == "locked_test"].reset_index(drop=True)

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

    tr_loader = DataLoader(CleanDocDataset(tr_df, train_tf), batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=(device == "cuda"))
    va_loader = DataLoader(CleanDocDataset(va_df, eval_tf), batch_size=args.batch_size, shuffle=False, num_workers=0, pin_memory=(device == "cuda"))
    te_loader = DataLoader(CleanDocDataset(te_df, eval_tf), batch_size=args.batch_size, shuffle=False, num_workers=0, pin_memory=(device == "cuda"))

    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model = model.to(device)

    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    best_f1, no_imp = -1.0, 0
    history = []

    for epoch in range(1, args.epochs + 1):
        t0 = time.perf_counter()
        model.train()
        tr_loss = 0.0
        for x, y, _ in tr_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                loss = criterion(model(x).squeeze(1), y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            tr_loss += float(loss.item()) * len(y)
        tr_loss /= max(1, len(tr_df))

        val_m, y_va, p_va, _ = eval_split(model, va_loader, device, thr=0.5)
        row = {"epoch": epoch, "train_loss": round(tr_loss, 4), **val_m, "elapsed_sec": round(time.perf_counter() - t0, 1)}
        history.append(row)
        print(json.dumps(row), flush=True)

        if val_m["macro_f1"] > best_f1:
            best_f1 = val_m["macro_f1"]
            no_imp = 0
            torch.save({"epoch": epoch, "state_dict": model.state_dict(), "val_macro_f1": best_f1}, args.output_dir / "best_model.pt")
        else:
            no_imp += 1
            if no_imp >= args.patience:
                print(f"Early stopping at epoch {epoch}.")
                break

    pd.DataFrame(history).to_csv(args.output_dir / "epoch_metrics.csv", index=False)

    # Validation-only threshold selection -> single locked_test evaluation
    best_sd = torch.load(str(args.output_dir / "best_model.pt"), map_location=device, weights_only=False)["state_dict"]
    model.load_state_dict(best_sd)
    _, y_va, p_va, _ = eval_split(model, va_loader, device)
    best_thr, best_va_f1 = 0.5, -1.0
    for thr in np.linspace(0.20, 0.80, 61):
        f1 = f1_score(y_va, (p_va >= thr).astype(int), average="macro", zero_division=0)
        if f1 > best_va_f1:
            best_va_f1, best_thr = f1, float(thr)

    test_m, y_te, p_te, c_te = eval_split(model, te_loader, device, thr=best_thr)
    pd.DataFrame({"category": c_te, "y_true": y_te, "y_prob": p_te, "y_pred": (p_te >= best_thr).astype(int)}).to_csv(args.output_dir / "locked_test_predictions.csv", index=False)
    (args.output_dir / "final_evaluation.json").write_text(json.dumps({"val_selected_threshold": round(best_thr, 3), "locked_test": test_m}, indent=2), encoding="utf-8")
    print("FINAL LOCKED TEST:", json.dumps({"val_selected_threshold": round(best_thr, 3), "locked_test": test_m}, indent=2))


if __name__ == "__main__":
    main()
