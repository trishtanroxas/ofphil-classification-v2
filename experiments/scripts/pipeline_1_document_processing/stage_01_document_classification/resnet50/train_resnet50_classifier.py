"""
OFPHIL Pipeline 1 — ResNet-50 5-Class Document Classifier Training Script.
Trains torchvision ResNet-50 on the 5 approved institutional document classes:
  0: certificate_of_indigency
  1: water_bill
  2: government_id
  3: electricity_bill
  4: medical_certificate

Strict Rules:
- Document-level stratified 70/15/15 split (seed=42).
- Held-out test set is NEVER used for training or model selection.
- Saves best validation checkpoint to models/phase_04/resnet50/best_model.pt.
"""
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import torchvision.models as models
import torchvision.transforms as transforms
from sklearn.metrics import accuracy_score, f1_score, classification_report

def _find_project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "data").is_dir() and (parent / "models").is_dir():
            return parent
    return Path(__file__).resolve().parents[5]


PROJECT_ROOT = _find_project_root()
DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document" / "supporting_docu"
MANIFEST_PATH = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "group_split_manifest_resnet50.csv"
OUT_DIR = PROJECT_ROOT / "models" / "phase_04" / "resnet50"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DOCUMENT_CATEGORIES = [
    "certificate_of_indigency",
    "water_bill",
    "government_id",
    "electricity_bill",
    "medical_certificate",
]


def collect_samples() -> List[Tuple[Path, int]]:
    samples: List[Tuple[Path, int]] = []
    for p in sorted(DOC_DIR.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            parts = [x.lower() for x in p.relative_to(DOC_DIR).parts]
            for idx, cat in enumerate(DOCUMENT_CATEGORIES):
                if cat in parts:
                    samples.append((p, idx))
                    break
    return samples


def stratified_split(
    samples: List[Tuple[Path, int]], seed: int = 42
) -> Tuple[List[Tuple[Path, int]], List[Tuple[Path, int]], List[Tuple[Path, int]]]:
    rng = np.random.default_rng(seed)
    by_class: Dict[int, List[Tuple[Path, int]]] = {i: [] for i in range(len(DOCUMENT_CATEGORIES))}
    for s in samples:
        by_class[s[1]].append(s)

    train, val, test = [], [], []
    for cls_idx, items in by_class.items():
        perm = rng.permutation(len(items))
        n = len(items)
        n_train = max(1, int(0.70 * n))
        n_val = max(1, int(0.15 * n))
        train.extend(items[i] for i in perm[:n_train])
        val.extend(items[i] for i in perm[n_train : n_train + n_val])
        test.extend(items[i] for i in perm[n_train + n_val :])
    return train, val, test


def load_manifest_splits(
    manifest_path: Path = MANIFEST_PATH,
) -> Tuple[List[Tuple[Path, int]], List[Tuple[Path, int]], List[Tuple[Path, int]], Dict[str, Dict[str, int]]]:
    """Load explicit leakage-safe group splits from group_split_manifest_resnet50.csv.
    Verifies every manifest path exists on disk (never silently omits unresolved images).
    """
    if not manifest_path.exists():
        raise FileNotFoundError(f"ResNet-50 group split manifest not found: {manifest_path}")
    df = pd.read_csv(manifest_path)
    cat_to_idx = {c: i for i, c in enumerate(DOCUMENT_CATEGORIES)}
    splits: Dict[str, List[Tuple[Path, int]]] = {"train": [], "val": [], "test": []}
    class_dist: Dict[str, Dict[str, int]] = {
        sp: {c: 0 for c in DOCUMENT_CATEGORIES} for sp in ("train", "val", "test")
    }
    missing: List[str] = []

    for _, row in df.iterrows():
        rel_p = str(row["relative_path"]).strip()
        sp = str(row["split"]).strip().lower()
        cat = str(row["document_category"]).strip().lower()
        if cat not in cat_to_idx:
            raise ValueError(f"Unknown document_category '{cat}' in manifest.")
        if sp not in splits:
            raise ValueError(f"Unknown split '{sp}' in manifest.")
        abs_p = PROJECT_ROOT / rel_p
        if not abs_p.is_file():
            missing.append(rel_p)
            continue
        splits[sp].append((abs_p, cat_to_idx[cat]))
        class_dist[sp][cat] += 1

    if missing:
        raise FileNotFoundError(f"{len(missing)} manifest image(s) missing on disk, e.g.: {missing[:5]}")
    return splits["train"], splits["val"], splits["test"], class_dist


class DocDataset(Dataset):
    def __init__(self, samples: List[Tuple[Path, int]], transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        path, label = self.samples[idx]
        try:
            with Image.open(path) as raw_img:
                img = ImageOps.exif_transpose(raw_img).convert("RGB")
                img.load()
        except Exception as exc:
            raise RuntimeError(
                f"Failed to load/decode image (idx={idx}, label={label}, path='{path}'): "
                f"{type(exc).__name__}: {exc}"
            ) from exc
        if self.transform:
            img = self.transform(img)
        return img, label


def main():
    t0 = time.time()
    torch.manual_seed(42)
    np.random.seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[ResNet-50] Using device: {device}")

    train_s, val_s, test_s, class_dist = load_manifest_splits(MANIFEST_PATH)
    total_n = len(train_s) + len(val_s) + len(test_s)
    print(f"[ResNet-50] Manifest={MANIFEST_PATH.name} | Total={total_n} | Train={len(train_s)} | Val={len(val_s)} | Held-out Test={len(test_s)}")
    print(f"[ResNet-50] Class distributions: {json.dumps(class_dist)}")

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

    train_loader = DataLoader(DocDataset(train_s, train_tf), batch_size=16, shuffle=True, num_workers=0)
    val_loader = DataLoader(DocDataset(val_s, eval_tf), batch_size=16, shuffle=False, num_workers=0)
    test_loader = DataLoader(DocDataset(test_s, eval_tf), batch_size=16, shuffle=False, num_workers=0)

    # Class weights for imbalanced classes
    counts = np.bincount([y for _, y in train_s], minlength=len(DOCUMENT_CATEGORIES)).astype(np.float32)
    weights = len(train_s) / (len(DOCUMENT_CATEGORIES) * np.maximum(counts, 1.0))
    criterion = nn.CrossEntropyLoss(weight=torch.tensor(weights, device=device))

    model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, len(DOCUMENT_CATEGORIES))
    model = model.to(device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4, weight_decay=1e-4)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_val_f1 = -1.0
    best_path = OUT_DIR / "best_model.pt"
    epochs = 8

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(imgs)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            total_loss += loss.item() * imgs.size(0)

        # Validation
        model.eval()
        val_preds, val_true = [], []
        with torch.no_grad():
            for imgs, labels in val_loader:
                imgs = imgs.to(device)
                logits = model(imgs)
                val_preds.extend(logits.argmax(dim=1).cpu().tolist())
                val_true.extend(labels.tolist())
        val_acc = accuracy_score(val_true, val_preds)
        val_f1 = f1_score(val_true, val_preds, average="macro")
        print(f"Epoch {epoch}/{epochs} | Train Loss: {total_loss/len(train_s):.4f} | Val Acc: {val_acc:.4f} | Val Macro-F1: {val_f1:.4f}")

        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "classes": DOCUMENT_CATEGORIES,
                    "val_macro_f1": round(val_f1, 4),
                    "val_accuracy": round(val_acc, 4),
                    "epoch": epoch,
                },
                best_path,
            )

    # Final evaluation on held-out test set
    ckpt = torch.load(str(best_path), map_location=device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    test_preds, test_true = [], []
    with torch.no_grad():
        for imgs, labels in test_loader:
            imgs = imgs.to(device)
            logits = model(imgs)
            test_preds.extend(logits.argmax(dim=1).cpu().tolist())
            test_true.extend(labels.tolist())

    test_acc = round(float(accuracy_score(test_true, test_preds)), 4)
    test_f1 = round(float(f1_score(test_true, test_preds, average="macro")), 4)
    report = classification_report(test_true, test_preds, target_names=DOCUMENT_CATEGORIES, output_dict=True)

    metrics = {
        "architecture": "ResNet-50 (torchvision)",
        "classes": DOCUMENT_CATEGORIES,
        "split": {"train": len(train_s), "val": len(val_s), "test": len(test_s), "seed": 42},
        "best_val_macro_f1": round(float(best_val_f1), 4),
        "held_out_test_accuracy": test_acc,
        "held_out_test_macro_f1": test_f1,
        "per_class_report": report,
        "checkpoint_path": str(best_path),
        "elapsed_seconds": round(time.time() - t0, 2),
    }
    (OUT_DIR / "training_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\n[ResNet-50 DONE] Held-out Test Acc: {test_acc:.4f} | Macro-F1: {test_f1:.4f} | Saved: {best_path}")


if __name__ == "__main__":
    main()
