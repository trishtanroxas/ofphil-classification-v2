"""
OFPHIL Pipeline 1 — ResNet-50 Experimental Test Training & Checkpoint Verification.
Outputs strictly to: experiments/checkpoints/pipeline_1/test_training/resnet50/
Never overwrites production checkpoints or uses held-out test data for training/selection.
"""
import csv
import datetime
import hashlib
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import cv2
from PIL import Image, ImageFile, ImageOps
ImageFile.LOAD_TRUNCATED_IMAGES = True
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import torchvision
import torchvision.models as models
import torchvision.transforms as transforms
from sklearn.metrics import accuracy_score, f1_score, classification_report
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[5]
MANIFEST_PATH = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "group_split_manifest_resnet50.csv"
OUT_DIR = PROJECT_ROOT / "experiments" / "checkpoints" / "pipeline_1" / "test_training" / "resnet50"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DOCUMENT_CATEGORIES = [
    "certificate_of_indigency",
    "water_bill",
    "government_id",
    "electricity_bill",
    "medical_certificate",
]

CONFIG = {
    "model": "ResNet-50",
    "architecture": "torchvision.models.resnet50",
    "pretrained_source": "ResNet50_Weights.DEFAULT",
    "manifest": str(MANIFEST_PATH.relative_to(PROJECT_ROOT)).replace("\\", "/"),
    "epochs": 8,
    "batch_size": 16,
    "optimizer": "AdamW",
    "learning_rate": 0.0002,
    "weight_decay": 0.0001,
    "loss": "Class-weighted CrossEntropyLoss",
    "early_stopping_patience": 3,
    "best_checkpoint_metric": "val_macro_f1",
    "seed": 42,
    "amp": True,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class DocDataset(Dataset):
    def __init__(self, samples: List[Tuple[Path, int]], transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        path, label = self.samples[idx]
        try:
            with Image.open(path) as raw:
                img = ImageOps.exif_transpose(raw).convert("RGB")
        except Exception:
            bgr = cv2.imread(str(path))
            img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)) if bgr is not None else Image.new("RGB", (224, 224))
        if self.transform:
            img = self.transform(img)
        return img, label


def main():
    t0 = time.time()
    torch.manual_seed(CONFIG["seed"])
    np.random.seed(CONFIG["seed"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    df = pd.read_csv(MANIFEST_PATH)
    cat_to_idx = {c: i for i, c in enumerate(DOCUMENT_CATEGORIES)}
    train_s, val_s = [], []
    for _, row in df.iterrows():
        sp = str(row["split"]).strip().lower()
        cat = str(row["document_category"]).strip().lower()
        p = PROJECT_ROOT / str(row["relative_path"]).strip()
        if sp == "train":
            train_s.append((p, cat_to_idx[cat]))
        elif sp == "val":
            val_s.append((p, cat_to_idx[cat]))

    train_tf = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomResizedCrop(224, scale=(0.8, 1.0)),
        transforms.RandomRotation(8),
        transforms.ColorJitter(brightness=0.15, contrast=0.15),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    train_loader = DataLoader(DocDataset(train_s, train_tf), batch_size=CONFIG["batch_size"], shuffle=True, num_workers=0)
    val_loader = DataLoader(DocDataset(val_s, eval_tf), batch_size=CONFIG["batch_size"], shuffle=False, num_workers=0)

    counts = np.bincount([y for _, y in train_s], minlength=len(DOCUMENT_CATEGORIES)).astype(np.float32)
    weights = len(train_s) / (len(DOCUMENT_CATEGORIES) * np.maximum(counts, 1.0))
    criterion = nn.CrossEntropyLoss(weight=torch.tensor(weights, device=device))

    model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, len(DOCUMENT_CATEGORIES))
    model = model.to(device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=CONFIG["learning_rate"], weight_decay=CONFIG["weight_decay"])
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_val_f1 = -1.0
    best_epoch = 0
    best_val_acc = 0.0
    best_val_report = {}
    no_improve = 0
    history = []

    best_path = OUT_DIR / "best_model.pth"
    last_path = OUT_DIR / "last_model.pth"

    for epoch in range(1, CONFIG["epochs"] + 1):
        ep_t0 = time.time()
        model.train()
        tr_loss = 0.0
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(imgs)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            tr_loss += loss.item() * imgs.size(0)
        tr_loss /= max(1, len(train_s))

        model.eval()
        val_loss = 0.0
        val_preds, val_true = [], []
        with torch.no_grad():
            for imgs, labels in val_loader:
                imgs, labels = imgs.to(device), labels.to(device)
                logits = model(imgs)
                val_loss += criterion(logits, labels).item() * imgs.size(0)
                val_preds.extend(logits.argmax(dim=1).cpu().tolist())
                val_true.extend(labels.cpu().tolist())
        val_loss /= max(1, len(val_s))
        val_acc = float(accuracy_score(val_true, val_preds))
        val_f1 = float(f1_score(val_true, val_preds, average="macro"))
        ep_sec = round(time.time() - ep_t0, 2)

        row = {
            "epoch": epoch,
            "train_loss": round(tr_loss, 4),
            "val_loss": round(val_loss, 4),
            "val_accuracy": round(val_acc, 4),
            "val_macro_f1": round(val_f1, 4),
            "epoch_seconds": ep_sec,
        }
        history.append(row)
        print(f"[ResNet-50] Ep {epoch}/{CONFIG['epochs']} | tr_loss={tr_loss:.4f} | val_loss={val_loss:.4f} | val_acc={val_acc:.4f} | val_f1={val_f1:.4f} ({ep_sec}s)")

        ckpt_obj = {
            "model_state_dict": model.state_dict(),
            "classes": DOCUMENT_CATEGORIES,
            "epoch": epoch,
            "val_macro_f1": round(val_f1, 4),
            "val_accuracy": round(val_acc, 4),
        }
        torch.save(ckpt_obj, last_path)
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_val_acc = val_acc
            best_epoch = epoch
            best_val_report = classification_report(val_true, val_preds, target_names=DOCUMENT_CATEGORIES, output_dict=True)
            torch.save(ckpt_obj, best_path)
            no_improve = 0
        else:
            no_improve += 1
            if no_improve >= CONFIG["early_stopping_patience"]:
                print(f"[ResNet-50] Early stopping triggered at epoch {epoch} (patience={CONFIG['early_stopping_patience']}).")
                break

    # Save training_config.yaml, training_history.csv, validation_metrics.json
    (OUT_DIR / "training_config.yaml").write_text(yaml.safe_dump(CONFIG, sort_keys=False), encoding="utf-8")
    with open(OUT_DIR / "training_history.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0].keys()))
        w.writeheader()
        w.writerows(history)

    # Checkpoint verification: reconstruct architecture, load best_model.pth, run inference on 1 val sample
    verify_model = models.resnet50(weights=None)
    verify_model.fc = nn.Linear(verify_model.fc.in_features, len(DOCUMENT_CATEGORIES))
    loaded = torch.load(str(best_path), map_location=device, weights_only=False)
    incompat = verify_model.load_state_dict(loaded["model_state_dict"], strict=True)
    verify_model = verify_model.to(device).eval()
    sample_img, sample_lbl = DocDataset([val_s[0]], eval_tf)[0]
    with torch.no_grad():
        probs = torch.softmax(verify_model(sample_img.unsqueeze(0).to(device)), dim=1)[0]
        pred_idx = int(probs.argmax().item())
        pred_conf = round(float(probs[pred_idx].item()), 4)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2) if device.type == "cuda" else 0.0
    total_sec = round(time.time() - t0, 2)

    val_metrics = {
        "best_epoch": best_epoch,
        "completed_epochs": len(history),
        "best_val_accuracy": round(best_val_acc, 4),
        "best_val_macro_f1": round(best_val_f1, 4),
        "per_class_validation_report": best_val_report,
        "runtime_seconds": total_sec,
        "peak_vram_mb": peak_vram_mb,
    }
    (OUT_DIR / "validation_metrics.json").write_text(json.dumps(val_metrics, indent=2), encoding="utf-8")

    meta = {
        "model": CONFIG["model"],
        "architecture": CONFIG["architecture"],
        "framework_version": f"torch=={torch.__version__}, torchvision=={torchvision.__version__}",
        "pretrained_source": CONFIG["pretrained_source"],
        "dataset_manifest": CONFIG["manifest"],
        "split_counts": {"train": len(train_s), "val": len(val_s), "held_out_test_untouched": True},
        "seed": CONFIG["seed"],
        "optimizer": CONFIG["optimizer"],
        "learning_rate": CONFIG["learning_rate"],
        "weight_decay": CONFIG["weight_decay"],
        "batch_size": CONFIG["batch_size"],
        "configured_epochs": CONFIG["epochs"],
        "completed_epochs": len(history),
        "best_validation_epoch": best_epoch,
        "best_validation_metric": round(best_val_f1, 4),
        "training_script": "experiments/scripts/pipeline_1_document_processing/classification/run_resnet50_test_training.py",
        "config_path": str((OUT_DIR / "training_config.yaml").relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "best_checkpoint_path": str(best_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "best_checkpoint_size_bytes": best_path.stat().st_size,
        "best_checkpoint_sha256": sha256_file(best_path),
        "last_checkpoint_sha256": sha256_file(last_path),
        "verification": {
            "missing_keys": list(incompat.missing_keys),
            "unexpected_keys": list(incompat.unexpected_keys),
            "cuda_executed": device.type == "cuda",
            "peak_vram_mb": peak_vram_mb,
            "sample_pred_class": DOCUMENT_CATEGORIES[pred_idx],
            "sample_pred_conf": pred_conf,
            "sample_true_class": DOCUMENT_CATEGORIES[sample_lbl],
        },
    }
    (OUT_DIR / "checkpoint_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[ResNet-50 VERIFIED] best_ep={best_epoch} | best_val_f1={best_val_f1:.4f} | peak_vram={peak_vram_mb}MB | sha256={meta['best_checkpoint_sha256'][:16]}...")


if __name__ == "__main__":
    main()
