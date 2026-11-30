"""
Pipeline 1 — Stage 4B Experimental Runner (Experiment A: Aug + Class-Weighted Loss;
Experiment B: Aug + Authentic Oversampling).
Strictly preserves group_split_manifest_stage4b_corrected.csv (469/101/100) and
baseline stage4b_efficientnetv2s_documents/ checkpoints.
"""
from __future__ import annotations
import argparse, io, json, random, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from torchvision import transforms
from sklearn.metrics import f1_score, accuracy_score, balanced_accuracy_score, precision_recall_fscore_support, confusion_matrix
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))

from experiments.models.pipeline_1_document_processing.forgery_detection.efficientnetv2s_classifier import (
    build_stage4b_document_model, save_stage4_checkpoint
)

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


class RandomJpegCompression:
    def __init__(self, p: float = 0.25, quality_range=(70, 95)):
        self.p = p
        self.q_min, self.q_max = quality_range

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=random.randint(self.q_min, self.q_max))
            buf.seek(0)
            return Image.open(buf).convert("RGB")
        return img


class RandomResolutionJitter:
    def __init__(self, p: float = 0.20, scale_range=(0.85, 1.0)):
        self.p = p
        self.s_min, self.s_max = scale_range

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            w, h = img.size
            s = random.uniform(self.s_min, self.s_max)
            nw, nh = max(32, int(w * s)), max(32, int(h * s))
            return img.resize((nw, nh), Image.BILINEAR).resize((w, h), Image.BILINEAR)
        return img


def build_transforms(img_size: int, aug_cfg: dict, is_train: bool):
    if is_train and aug_cfg.get("enabled", True):
        cj = aug_cfg.get("color_jitter", {})
        return transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.RandomRotation(degrees=float(aug_cfg.get("rotation_degrees", 4.0))),
            transforms.RandomPerspective(
                distortion_scale=float(aug_cfg.get("perspective_distortion", 0.06)),
                p=float(aug_cfg.get("perspective_p", 0.25)),
            ),
            transforms.ColorJitter(
                brightness=float(cj.get("brightness", 0.15)),
                contrast=float(cj.get("contrast", 0.15)),
                saturation=float(cj.get("saturation", 0.10)),
                hue=float(cj.get("hue", 0.01)),
            ),
            transforms.RandomApply(
                [transforms.GaussianBlur(kernel_size=3, sigma=tuple(aug_cfg.get("gaussian_blur_sigma", [0.1, 0.8])))],
                p=float(aug_cfg.get("gaussian_blur_p", 0.20)),
            ),
            RandomResolutionJitter(
                p=float(aug_cfg.get("resolution_jitter_p", 0.20)),
                scale_range=tuple(aug_cfg.get("resolution_scale_range", [0.85, 1.0])),
            ),
            RandomJpegCompression(
                p=float(aug_cfg.get("jpeg_compression_p", 0.25)),
                quality_range=tuple(aug_cfg.get("jpeg_quality_range", [70, 95])),
            ),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ])
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


class Stage4BExpDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm):
        self.rows = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int):
        r = self.rows.iloc[idx]
        p = Path(r["image_path"]) if Path(r["image_path"]).is_absolute() else ROOT / r["image_path"]
        with Image.open(p) as im:
            img = ImageOps.exif_transpose(im).convert("RGB")
        y = 0 if r["authenticity_label"].strip() == "AUTHENTIC" else 1
        return self.tfm(img), torch.tensor(y, dtype=torch.long), str(r["group_id"])


def compute_class_weights(df_tr: pd.DataFrame, power: float = 1.0) -> torch.Tensor:
    n0 = int((df_tr["authenticity_label"] == "AUTHENTIC").sum())
    n1 = int((df_tr["authenticity_label"] == "SYNTHETIC_MANIPULATED").sum())
    tot = n0 + n1
    return torch.tensor([(tot / (2.0 * max(n0, 1))) ** power, (tot / (2.0 * max(n1, 1))) ** power], dtype=torch.float32)


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 4B Minority-Class Experimental Runner")
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    man_p = ROOT / cfg["dataset"]["manifest_csv"]
    df = pd.read_csv(man_p, dtype=str).fillna("")
    df_tr = df[df["split"] == "train"].reset_index(drop=True)
    df_va = df[df["split"] == "val"].reset_index(drop=True)
    df_te = df[df["split"] == "test"].reset_index(drop=True)

    req = {"AUTHENTIC", "SYNTHETIC_MANIPULATED"}
    for name, sub in (("train", df_tr), ("val", df_va), ("test", df_te)):
        if not req.issubset(set(sub["authenticity_label"].unique())):
            raise ValueError(f"[Stage 4B Guardrail] Split '{name}' missing required classes: {sub['authenticity_label'].value_counts().to_dict()}")

    imb = cfg["imbalance_handling"]
    loss_w = compute_class_weights(df_tr, power=float(imb.get("loss_weight_power", 1.0))) if imb.get("loss_weight_enabled", False) else None
    samp_w = compute_class_weights(df_tr, power=float(imb.get("sampler_weight_power", 1.0))) if imb.get("sampler_enabled", False) else None

    if args.dry_run:
        print(json.dumps({
            "stage": cfg["stage"],
            "manifest": str(man_p),
            "splits": {
                "train": df_tr["authenticity_label"].value_counts().to_dict(),
                "val": df_va["authenticity_label"].value_counts().to_dict(),
                "test_untouched": df_te["authenticity_label"].value_counts().to_dict(),
            },
            "unique_train_groups": int(df_tr["group_id"].nunique()),
            "sampler_enabled": bool(imb.get("sampler_enabled", False)),
            "sampler_weights_0_auth_1_synth": [round(float(x), 4) for x in samp_w.tolist()] if samp_w is not None else None,
            "loss_weight_enabled": bool(imb.get("loss_weight_enabled", False)),
            "loss_weights_0_auth_1_synth": [round(float(x), 4) for x in loss_w.tolist()] if loss_w is not None else None,
            "checkpoint_dir": cfg["outputs"]["checkpoint_dir"],
            "dry_run": True,
        }, indent=2))
        return

    seed = int(cfg["training"]["seed"])
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    img_sz = int(cfg["preprocessing"]["image_size"])
    tr_ds = Stage4BExpDataset(df_tr, build_transforms(img_sz, cfg["augmentation_train_only"], is_train=True))
    va_ds = Stage4BExpDataset(df_va, build_transforms(img_sz, cfg["augmentation_train_only"], is_train=False))

    bs = int(cfg["training"]["batch_size"]); accum = int(cfg["training"]["grad_accum_steps"])
    if samp_w is not None:
        sample_weights = [float(samp_w[0] if lbl == "AUTHENTIC" else samp_w[1]) for lbl in df_tr["authenticity_label"]]
        sampler = WeightedRandomSampler(sample_weights, num_samples=len(sample_weights), replacement=True)
        tr_loader = DataLoader(tr_ds, batch_size=bs, sampler=sampler)
    else:
        tr_loader = DataLoader(tr_ds, batch_size=bs, shuffle=True)
    va_loader = DataLoader(va_ds, batch_size=bs, shuffle=False)

    model = build_stage4b_document_model(pretrained=bool(cfg["pretrained"]), dropout=float(cfg["training"]["dropout"]), in_channels=int(cfg["preprocessing"]["in_channels"])).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg["training"]["learning_rate"]), weight_decay=float(cfg["training"]["weight_decay"]))
    total_epochs = int(cfg["training"]["epochs"])
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=total_epochs, eta_min=1e-6)
    crit = nn.CrossEntropyLoss(
        weight=loss_w.to(device) if loss_w is not None else None,
        label_smoothing=float(imb.get("label_smoothing", 0.03)),
    )
    scaler = torch.amp.GradScaler("cuda", enabled=bool(cfg["training"]["mixed_precision"]) and device.type == "cuda")

    out_dir = ROOT / cfg["outputs"]["checkpoint_dir"]; out_dir.mkdir(parents=True, exist_ok=True)
    hist_path = out_dir / "training_history.json"
    best_f1 = -1.0; patience = 0; max_patience = int(cfg["training"]["early_stopping_patience"])
    history = []

    for epoch in range(1, total_epochs + 1):
        t0 = time.time()
        model.train(); opt.zero_grad(set_to_none=True)
        tr_loss_sum = 0.0; tr_views = 0; seen_groups = set()
        for step, (x, y, gids) in enumerate(tr_loader, 1):
            x, y = x.to(device), y.to(device)
            seen_groups.update(gids)
            with torch.amp.autocast("cuda", enabled=device.type == "cuda" and bool(cfg["training"]["mixed_precision"])):
                raw_loss = crit(model(x), y)
                loss = raw_loss / accum
            tr_loss_sum += float(raw_loss.item()) * x.size(0); tr_views += x.size(0)
            scaler.scale(loss).backward()
            if step % accum == 0 or step == len(tr_loader):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), float(cfg["training"]["grad_clip_norm"]))
                scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)
        sched.step()
        train_loss = tr_loss_sum / max(tr_views, 1)

        model.eval(); preds, gts = [], []; va_loss_sum = 0.0; va_n = 0
        with torch.no_grad():
            for x, y, _ in va_loader:
                x_d, y_d = x.to(device), y.to(device)
                out = model(x_d)
                va_loss_sum += float(crit(out, y_d).item()) * x_d.size(0); va_n += x_d.size(0)
                preds.extend(out.argmax(dim=1).cpu().tolist()); gts.extend(y.tolist())

        val_loss = va_loss_sum / max(va_n, 1)
        val_acc = float(accuracy_score(gts, preds))
        val_bal_acc = float(balanced_accuracy_score(gts, preds))
        val_f1 = float(f1_score(gts, preds, average="macro", zero_division=0))
        _, _, f1_cls, _ = precision_recall_fscore_support(gts, preds, labels=[0, 1], zero_division=0)
        cm = confusion_matrix(gts, preds, labels=[0, 1]).tolist()
        is_best = val_f1 > best_f1
        history.append({
            "epoch": epoch, "train_loss": round(train_loss, 6), "val_loss": round(val_loss, 6),
            "train_augmented_views": tr_views, "train_unique_document_groups_seen": len(seen_groups),
            "val_acc": round(val_acc, 6), "val_balanced_acc": round(val_bal_acc, 6),
            "val_macro_f1": round(val_f1, 6),
            "val_auth_f1": round(float(f1_cls[0]), 6), "val_synth_f1": round(float(f1_cls[1]), 6),
            "val_cm": cm, "elapsed_s": round(time.time() - t0, 2), "is_best": is_best,
        })
        hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
        if is_best:
            best_f1 = val_f1; patience = 0
            save_stage4_checkpoint(model, str(out_dir / "best_model.pth"), {"epoch": epoch, "val_macro_f1": val_f1, "val_balanced_acc": val_bal_acc, "val_loss": val_loss})
        else:
            patience += 1
            if patience >= max_patience:
                break
    save_stage4_checkpoint(model, str(out_dir / "last_model.pth"), {"best_val_macro_f1": best_f1})


if __name__ == "__main__":
    main()
