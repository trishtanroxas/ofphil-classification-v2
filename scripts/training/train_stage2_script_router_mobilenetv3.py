"""
OFPHIL Pipeline 1 Stage 2 — MobileNetV3-Small Binary Script Router Training & Evaluation.

Manual launch only. Classes: 0 = PRINTED_TEXT, 1 = HANDWRITTEN_TEXT.
- Reuses existing labeled OCR crop splits (val/test authentic & unchanged).
- Uses WeightedRandomSampler + class-weighted CrossEntropyLoss for 13.6:1 imbalance.
- Selects best checkpoint strictly on validation (0.5 * Macro F1 + 0.5 * Handwritten Recall).
- Reports Balanced Accuracy, per-class Precision/Recall/F1, Confusion Matrix,
  uncertainty coverage (decided vs. uncertain), and inference latency.
- Preserves all frozen PaddleOCR checkpoints and DBNet untouched.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
import torchvision.models as models
import yaml
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CFG = ROOT / "configs/stage2_mobilenetv3_small_script_router.yaml"


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def load_crop_manifest(path: Path, label: int) -> List[Tuple[Path, int]]:
    items: List[Tuple[Path, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rel = line.split("\t")[0].strip()
        p = Path(rel)
        if not p.is_absolute():
            p = ROOT / rel
            if not p.exists():
                p = path.parent / rel
        if p.exists():
            items.append((p, label))
    return items


class ScriptCropDataset(Dataset):
    def __init__(self, samples: List[Tuple[Path, int]], hw: Tuple[int, int] = (64, 256), train: bool = False):
        self.samples = samples
        self.target_h, self.target_w = hw
        self.train = train

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        path, label = self.samples[idx]
        img = cv2.imread(str(path))
        if img is None:
            img = np.full((self.target_h, self.target_w, 3), 255, dtype=np.uint8)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]
        scale = min(self.target_h / max(1, h), self.target_w / max(1, w))
        nh, nw = max(4, int(round(h * scale))), max(4, int(round(w * scale)))
        resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
        canvas = np.full((self.target_h, self.target_w, 3), 255, dtype=np.uint8)
        canvas[:nh, :nw] = resized

        if self.train:
            if random.random() < 0.35:
                alpha = random.uniform(0.85, 1.15)
                beta = random.uniform(-15, 15)
                canvas = np.clip(canvas.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)
            if random.random() < 0.15:
                canvas = cv2.GaussianBlur(canvas, (3, 3), 0)

        x = canvas.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        x = (x - mean) / std
        return torch.from_numpy(x.transpose(2, 0, 1)), torch.tensor(label, dtype=torch.long)


@torch.no_grad()
def evaluate(model: nn.Module, loader: DataLoader, device: torch.device, low_p: float, high_p: float) -> dict:
    model.eval()
    ys, probs = [], []
    t0 = time.perf_counter()
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        logits = model(x)
        p_hw = torch.softmax(logits, dim=1)[:, 1].cpu().numpy()
        ys.extend(y.numpy().tolist())
        probs.extend(p_hw.tolist())
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    tp = fp = tn = fn = unc = d_tp = d_fp = d_tn = d_fn = 0
    for y, p in zip(ys, probs):
        pred = 1 if p >= 0.5 else 0
        is_unc = low_p < p < high_p
        if is_unc:
            unc += 1
        if y == 1 and pred == 1:
            tp += 1; d_tp += int(not is_unc)
        elif y == 0 and pred == 1:
            fp += 1; d_fp += int(not is_unc)
        elif y == 0 and pred == 0:
            tn += 1; d_tn += int(not is_unc)
        else:
            fn += 1; d_fn += int(not is_unc)

    n = max(1, len(ys))
    p_hw = tp / max(1, tp + fp); r_hw = tp / max(1, tp + fn)
    f1_hw = (2 * p_hw * r_hw / (p_hw + r_hw)) if (p_hw + r_hw) > 0 else 0.0
    p_pr = tn / max(1, tn + fn); r_pr = tn / max(1, tn + fp)
    f1_pr = (2 * p_pr * r_pr / (p_pr + r_pr)) if (p_pr + r_pr) > 0 else 0.0
    macro_f1 = 0.5 * (f1_hw + f1_pr)
    bal_acc = 0.5 * (r_hw + r_pr)
    decided_n = max(1, n - unc)

    return {
        "n": len(ys),
        "accuracy": round((tp + tn) / n, 4),
        "balanced_accuracy": round(bal_acc, 4),
        "macro_f1": round(macro_f1, 4),
        "selection_score": round(0.5 * macro_f1 + 0.5 * r_hw, 4),
        "printed": {"precision": round(p_pr, 4), "recall": round(r_pr, 4), "f1": round(f1_pr, 4)},
        "handwritten": {"precision": round(p_hw, 4), "recall": round(r_hw, 4), "f1": round(f1_hw, 4)},
        "confusion_matrix_all": {"TN": tn, "FP": fp, "FN": fn, "TP": tp},
        "uncertainty": {
            "band": [low_p, high_p],
            "uncertain_count": unc,
            "uncertain_rate": round(unc / n, 4),
            "decided_coverage": round((n - unc) / n, 4),
            "decided_only_accuracy": round((d_tp + d_tn) / decided_n, 4),
        },
        "avg_latency_ms_per_crop": round(elapsed_ms / n, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 2 MobileNetV3-Small Script Router")
    parser.add_argument("--config", type=Path, default=DEFAULT_CFG)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    set_seed(int(cfg["training"]["seed"]))

    ds = cfg["datasets"]
    train_samples = load_crop_manifest(ROOT / ds["printed_train"], 0) + load_crop_manifest(ROOT / ds["handwritten_train"], 1)
    val_samples = load_crop_manifest(ROOT / ds["printed_val"], 0) + load_crop_manifest(ROOT / ds["handwritten_val"], 1)
    test_samples = load_crop_manifest(ROOT / ds["printed_test_diagnostic"], 0) + load_crop_manifest(ROOT / ds["handwritten_test_diagnostic"], 1)

    if args.dry_run:
        print(f"[DRY-RUN] Train: {len(train_samples)} | Val: {len(val_samples)} | Diagnostic Test: {len(test_samples)}")
        print(f"[DRY-RUN] Output dir: {ROOT / cfg['output_dir']}")
        print("[DRY-RUN] PASS — Ready for manual execution (no training launched).")
        return

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    hw = tuple(cfg["model"]["input_size"])
    tr_ds = ScriptCropDataset(train_samples, hw=hw, train=True)
    va_ds = ScriptCropDataset(val_samples, hw=hw, train=False)
    te_ds = ScriptCropDataset(test_samples, hw=hw, train=False)

    n_pr = sum(1 for _, y in train_samples if y == 0)
    n_hw = sum(1 for _, y in train_samples if y == 1)
    w_hw = min(float(cfg["training"]["max_class_weight"]), n_pr / max(1, n_hw))
    sample_weights = [w_hw if y == 1 else 1.0 for _, y in train_samples]
    sampler = WeightedRandomSampler(sample_weights, num_samples=len(sample_weights), replacement=True)

    bs = int(cfg["training"]["batch_size"])
    nw = int(cfg["training"]["num_workers"])
    tr_loader = DataLoader(tr_ds, batch_size=bs, sampler=sampler, num_workers=nw, pin_memory=True)
    va_loader = DataLoader(va_ds, batch_size=bs, shuffle=False, num_workers=nw, pin_memory=True)
    te_loader = DataLoader(te_ds, batch_size=bs, shuffle=False, num_workers=nw, pin_memory=True)

    weights_enum = models.MobileNet_V3_Small_Weights.DEFAULT if cfg["model"]["pretrained_imagenet"] else None
    model = models.mobilenet_v3_small(weights=weights_enum)
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, 2)
    model.to(device)

    if cfg["training"].get("class_weighted_loss", False):
        class_w = torch.tensor([1.0, w_hw], dtype=torch.float32, device=device)
        criterion = nn.CrossEntropyLoss(weight=class_w)
    else:
        criterion = nn.CrossEntropyLoss()
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg["training"]["lr"]), weight_decay=float(cfg["training"]["weight_decay"]))
    epochs = int(cfg["training"]["epochs"])
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=bool(cfg["training"]["amp"] and device.type == "cuda"))

    out_dir = ROOT / cfg["output_dir"]
    rep_dir = ROOT / cfg["report_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    rep_dir.mkdir(parents=True, exist_ok=True)

    low_p = float(cfg["uncertainty_band"]["low_prob_printed_max"])
    high_p = float(cfg["uncertainty_band"]["high_prob_handwritten_min"])
    best_score, no_imp = -1.0, 0
    patience = int(cfg["training"]["patience"])

    for ep in range(1, epochs + 1):
        model.train()
        for x, y in tr_loader:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=bool(cfg["training"]["amp"] and device.type == "cuda")):
                loss = criterion(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
        sched.step()

        val_m = evaluate(model, va_loader, device, low_p, high_p)
        print(f"Epoch {ep:02d}/{epochs} | val_macro_f1={val_m['macro_f1']:.4f} | val_hw_rec={val_m['handwritten']['recall']:.4f} | score={val_m['selection_score']:.4f}")
        if val_m["selection_score"] > best_score:
            best_score = val_m["selection_score"]
            no_imp = 0
            torch.save(model.state_dict(), out_dir / "best_mobilenetv3_small_router.pt")
        else:
            no_imp += 1
            if no_imp >= patience:
                print(f"Early stopping at epoch {ep}.")
                break

    model.load_state_dict(torch.load(out_dir / "best_mobilenetv3_small_router.pt", map_location=device, weights_only=True))
    final_report = {
        "validation_metrics": evaluate(model, va_loader, device, low_p, high_p),
        "diagnostic_test_metrics": evaluate(model, te_loader, device, low_p, high_p),
    }
    (rep_dir / "mobilenetv3_small_router_metrics.json").write_text(json.dumps(final_report, indent=2), encoding="utf-8")
    print(json.dumps(final_report, indent=2))


if __name__ == "__main__":
    main()
