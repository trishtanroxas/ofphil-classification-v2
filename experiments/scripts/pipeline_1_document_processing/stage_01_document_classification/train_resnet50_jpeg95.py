"""Stage 1 — ResNet-50 Document Classification Training Script (JPEG Q95 + Conservative Filtering).

Dataset: `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v1_locked.csv`
  - Train: 878 images (all 5 document categories)
  - Conservative Validation (`conservative_val_eligible=True`): 137 images (checkpoint selection by Macro F1)
  - Primary Conservative Test (`conservative_eval_eligible=True`): 161 images
  - Supplementary Full Locked Test: 205 images

Config: ResNet-50 (fresh ImageNet weights), 224x224, batch_size=8, max_epochs=50,
patience=10, AdamW, FP16 AMP, CrossEntropyLoss with training-only inverse-frequency
class weights, document-appropriate augmentation (NO horizontal/vertical flips).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, f1_score
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_MANIFEST = PROJECT_ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv"
DEFAULT_OUT_DIR = PROJECT_ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v5_jpeg95_balanced"


class DocClassDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm: transforms.Compose):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        img = Image.open(PROJECT_ROOT / str(row["file_path"])).convert("RGB")
        return self.tfm(img), torch.tensor(int(row["label"]), dtype=torch.long)


def build_train_transform() -> transforms.Compose:
    """Document-appropriate augmentation (no horizontal/vertical flips)."""
    return transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomRotation(degrees=4),
        transforms.ColorJitter(brightness=0.12, contrast=0.12),
        transforms.RandomGrayscale(p=0.10),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])


def build_eval_transform() -> transforms.Compose:
    return transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])


@torch.no_grad()
def eval_loader(model: nn.Module, loader: DataLoader, device: torch.device):
    model.eval()
    ys, ps = [], []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
            logits = model(x)
        ys.append(y.numpy())
        ps.append(logits.argmax(dim=1).cpu().numpy())
    return np.concatenate(ys), np.concatenate(ps)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--lr", type=float, default=1e-4)
    args = parser.parse_args()

    torch.manual_seed(42)
    np.random.seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.manifest)
    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[(df["split"] == "val") & (df["conservative_val_eligible"] == True)].reset_index(drop=True)
    df_test_clean = df[(df["split"] == "test") & (df["conservative_eval_eligible"] == True)].reset_index(drop=True)
    df_test_full = df[df["split"] == "test"].reset_index(drop=True)

    # Training-only inverse-frequency class weights
    counts = df_train["label"].value_counts().sort_index()
    cls_weights = torch.tensor([len(df_train) / (len(counts) * float(counts[c])) for c in range(len(counts))], dtype=torch.float32, device=device)

    train_loader = DataLoader(DocClassDataset(df_train, build_train_transform()), batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(DocClassDataset(df_val, build_eval_transform()), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_clean_loader = DataLoader(DocClassDataset(df_test_clean, build_eval_transform()), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_full_loader = DataLoader(DocClassDataset(df_test_full, build_eval_transform()), batch_size=args.batch_size, shuffle=False, num_workers=0)

    model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.fc.in_features, 5))
    model = model.to(device)

    crit = nn.CrossEntropyLoss(weight=cls_weights, label_smoothing=0.05)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_mf1, best_epoch, wait = -1.0, 0, 0
    best_ckpt = args.out_dir / "best_model.pt"
    history = []

    for epoch in range(1, args.epochs + 1):
        t0 = time.perf_counter()
        model.train()
        running_loss, seen = 0.0, 0
        for x, y in train_loader:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                loss = crit(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            running_loss += float(loss.item()) * len(y)
            seen += len(y)
        sched.step()
        yv, pv = eval_loader(model, val_loader, device)
        val_acc = float(accuracy_score(yv, pv))
        val_mf1 = float(f1_score(yv, pv, average="macro", zero_division=0))
        history.append({"epoch": epoch, "train_loss": round(running_loss / max(1, seen), 4), "cons_val_acc": round(val_acc, 4), "cons_val_macro_f1": round(val_mf1, 4), "sec": round(time.perf_counter() - t0, 1)})
        print(f"Epoch {epoch:02d}/{args.epochs} | tr_loss={history[-1]['train_loss']:.4f} | cons_val_acc={val_acc:.4f} | cons_val_mf1={val_mf1:.4f}", flush=True)
        if val_mf1 > best_mf1:
            best_mf1, best_epoch, wait = val_mf1, epoch, 0
            torch.save({"model_state_dict": model.state_dict(), "best_epoch": best_epoch}, best_ckpt)
        else:
            wait += 1
            if wait >= args.patience:
                break

    pd.DataFrame(history).to_csv(args.out_dir / "training_metrics.csv", index=False)
    model.load_state_dict(torch.load(best_ckpt, map_location=device, weights_only=False)["model_state_dict"])
    yc, pc = eval_loader(model, test_clean_loader, device)
    yf, pf = eval_loader(model, test_full_loader, device)
    out = {
        "best_epoch": best_epoch,
        "primary_conservative_test_161": {"n": len(yc), "accuracy": round(float(accuracy_score(yc, pc)), 4), "macro_f1": round(float(f1_score(yc, pc, average="macro")), 4), "balanced_accuracy": round(float(balanced_accuracy_score(yc, pc)), 4)},
        "supplementary_full_test_205": {"n": len(yf), "accuracy": round(float(accuracy_score(yf, pf)), 4), "macro_f1": round(float(f1_score(yf, pf, average="macro")), 4), "balanced_accuracy": round(float(balanced_accuracy_score(yf, pf)), 4)},
    }
    (args.out_dir / "evaluation_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("RESNET50_TRAIN_COMPLETE:", json.dumps(out, indent=2), flush=True)


if __name__ == "__main__":
    main()
