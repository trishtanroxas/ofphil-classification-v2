"""
Stage 4A & Stage 4B — Experiments B (Leakage-Controlled Baseline), C (Training-Only Aug),
and D (Degradation Robustness Evaluation).
- Runs strictly on CPU (0 GPU VRAM; does not disturb running Mask R-CNN).
- Uses frozen pretrained EfficientNetV2-S feature extractor + regularized classification head.
- Preserves all original checkpoints, datasets, and historical results.
"""
from __future__ import annotations

import io
import json
import random
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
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
from torchvision import models, transforms

torch.set_num_threads(8)

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
CKPT_DIR = OUT_DIR / "checkpoints"
CKPT_DIR.mkdir(parents=True, exist_ok=True)

IMG_SIZE = 224
BASE_TF = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def realistic_doc_augment(im: Image.Image, rng: random.Random) -> Image.Image:
    out = im.copy()
    # Small rotation (-6 to +6 deg)
    angle = rng.uniform(-6.0, 6.0)
    out = out.rotate(angle, resample=Image.Resampling.BILINEAR, fillcolor=(235, 235, 235))
    # Brightness / contrast jitter
    out = ImageEnhance.Brightness(out).enhance(rng.uniform(0.82, 1.18))
    out = ImageEnhance.Contrast(out).enhance(rng.uniform(0.82, 1.18))
    # Random grayscale (p=0.35) to reduce photocopy-vs-color shortcut
    if rng.random() < 0.35:
        out = ImageOps.grayscale(out).convert("RGB")
    # Mild blur (p=0.30)
    if rng.random() < 0.30:
        out = out.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.5, 1.3)))
    # Mild downscale/upscale (p=0.30)
    if rng.random() < 0.30:
        w, h = out.size
        s = rng.uniform(0.55, 0.85)
        out = out.resize((max(32, int(w * s)), max(32, int(h * s))), Image.Resampling.BILINEAR).resize((w, h), Image.Resampling.BILINEAR)
    # JPEG compression (p=0.50)
    if rng.random() < 0.50:
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=rng.randint(55, 85))
        buf.seek(0)
        out = Image.open(buf).convert("RGB")
    return out


def apply_degradation(im: Image.Image, mode: str) -> Image.Image:
    if mode == "clean":
        return im
    if mode == "blur":
        return im.filter(ImageFilter.GaussianBlur(radius=2.0))
    if mode == "jpeg_q35":
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=35)
        buf.seek(0)
        return Image.open(buf).convert("RGB")
    if mode == "grayscale":
        return ImageOps.grayscale(im).convert("RGB")
    if mode == "low_res_illumination":
        w, h = im.size
        out = im.resize((max(32, w // 2), max(32, h // 2)), Image.Resampling.BILINEAR).resize((w, h), Image.Resampling.BILINEAR)
        return ImageEnhance.Brightness(out).enhance(0.80)
    return im


def load_backbone():
    m = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.DEFAULT)
    m.classifier = nn.Identity()
    m.eval()
    for p in m.parameters():
        p.requires_grad = False
    return m


@torch.no_grad()
def extract_features(backbone, images: List[Image.Image], batch_size: int = 32) -> Tuple[np.ndarray, float]:
    t0 = time.perf_counter()
    feats = []
    for i in range(0, len(images), batch_size):
        batch = torch.stack([BASE_TF(im) for im in images[i:i + batch_size]])
        f = backbone(batch).numpy()
        feats.append(f)
    elapsed = time.perf_counter() - t0
    return np.vstack(feats), elapsed


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, fn, n_boot: int = 500, seed: int = 42) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        vals.append(fn(y_true[idx], y_pred[idx]))
    if not vals:
        return (0.0, 0.0)
    return (round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4))


def full_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
    sens = tp / max(1, tp + fn)
    spec = tn / max(1, tn + fp)
    acc = accuracy_score(y_true, y_pred)
    mf1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0
    ap = float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0
    return {
        "n_samples": int(len(y_true)),
        "accuracy": round(float(acc), 4),
        "accuracy_ci95": list(bootstrap_ci(y_true, y_pred, accuracy_score)),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(mf1), 4),
        "macro_f1_ci95": list(bootstrap_ci(y_true, y_pred, lambda a, b: f1_score(a, b, average="macro", zero_division=0))),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "roc_auc": round(auc, 4),
        "pr_auc": round(ap, 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "fpr": round(float(1.0 - spec), 4),
        "fnr": round(float(1.0 - sens), 4),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "confusion_matrix": cm.tolist(),
    }


def train_head(X_tr: np.ndarray, y_tr: np.ndarray, X_va: np.ndarray, y_va: np.ndarray, seed: int = 42, epochs: int = 35):
    torch.manual_seed(seed); np.random.seed(seed)
    head = nn.Sequential(nn.Dropout(0.35), nn.Linear(X_tr.shape[1], 2))
    counts = np.bincount(y_tr, minlength=2)
    weights = torch.tensor([len(y_tr) / (2.0 * max(1, c)) for c in counts], dtype=torch.float32)
    crit = nn.CrossEntropyLoss(weight=weights)
    opt = torch.optim.AdamW(head.parameters(), lr=3e-3, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)

    Xtr_t = torch.tensor(X_tr, dtype=torch.float32)
    ytr_t = torch.tensor(y_tr, dtype=torch.long)
    Xva_t = torch.tensor(X_va, dtype=torch.float32)
    yva_t = torch.tensor(y_va, dtype=torch.long)

    best_f1 = -1.0
    best_state = None
    history = []
    t0 = time.perf_counter()

    for ep in range(1, epochs + 1):
        head.train()
        opt.zero_grad()
        logits = head(Xtr_t)
        loss = crit(logits, ytr_t)
        loss.backward()
        opt.step()
        sched.step()

        head.eval()
        with torch.no_grad():
            tr_acc = float((logits.argmax(1) == ytr_t).float().mean().item())
            va_logits = head(Xva_t)
            va_loss = float(crit(va_logits, yva_t).item())
            va_probs = torch.softmax(va_logits, dim=1)[:, 1].numpy()
            va_pred = (va_probs >= 0.5).astype(int)
            va_acc = float(accuracy_score(y_va, va_pred))
            va_f1 = float(f1_score(y_va, va_pred, average="macro", zero_division=0))

        history.append({
            "epoch": ep,
            "train_loss": round(float(loss.item()), 4),
            "val_loss": round(va_loss, 4),
            "train_acc": round(tr_acc, 4),
            "val_acc": round(va_acc, 4),
            "val_macro_f1": round(va_f1, 4),
        })
        if va_f1 > best_f1:
            best_f1 = va_f1
            best_state = {k: v.clone() for k, v in head.state_dict().items()}

    head.load_state_dict(best_state)
    head.eval()
    return head, history, round(time.perf_counter() - t0, 2)


def run_stage(backbone, stage_name: str, manifest_csv: Path) -> Dict:
    df = pd.read_csv(manifest_csv)
    path_col = "image_path" if "image_path" in df.columns else "relative_path"
    lbl_col = "authenticity_label" if "authenticity_label" in df.columns else "label"
    df["y"] = (df[lbl_col].astype(str).str.upper() != "AUTHENTIC").astype(int)

    tr_df = df[df["split_v2"] == "train"].reset_index(drop=True)
    va_df = df[df["split_v2"] == "val"].reset_index(drop=True)
    te_df = df[df["split_v2"] == "test"].reset_index(drop=True)

    tr_imgs = [ImageOps.exif_transpose(Image.open(ROOT / p)).convert("RGB") for p in tr_df[path_col]]
    va_imgs = [ImageOps.exif_transpose(Image.open(ROOT / p)).convert("RGB") for p in va_df[path_col]]
    te_imgs = [ImageOps.exif_transpose(Image.open(ROOT / p)).convert("RGB") for p in te_df[path_col]]

    print(f"[{stage_name}] Extracting clean features (train={len(tr_imgs)}, val={len(va_imgs)}, test={len(te_imgs)})...", flush=True)
    X_tr_clean, _ = extract_features(backbone, tr_imgs)
    X_va, _ = extract_features(backbone, va_imgs)
    X_te, te_time = extract_features(backbone, te_imgs)
    latency_ms = round((te_time / max(1, len(te_imgs))) * 1000.0, 2)

    y_tr = tr_df["y"].values
    y_va = va_df["y"].values
    y_te = te_df["y"].values

    # Experiment B: Leakage-Controlled Baseline (No Augmentation)
    head_b, hist_b, time_b = train_head(X_tr_clean, y_tr, X_va, y_va, seed=42)
    torch.save(head_b.state_dict(), CKPT_DIR / f"{stage_name.lower()}_expB_head.pt")
    with torch.no_grad():
        va_prob_b = torch.softmax(head_b(torch.tensor(X_va, dtype=torch.float32)), dim=1)[:, 1].numpy()
        te_prob_b = torch.softmax(head_b(torch.tensor(X_te, dtype=torch.float32)), dim=1)[:, 1].numpy()

    # Experiment C: Optimized with Realistic Training-Only Augmentation (2 aug views per train image)
    rng = random.Random(42)
    aug_imgs = [realistic_doc_augment(im, rng) for im in tr_imgs for _ in range(2)]
    X_tr_aug_only, _ = extract_features(backbone, aug_imgs)
    X_tr_aug = np.vstack([X_tr_clean, X_tr_aug_only])
    y_tr_aug = np.concatenate([y_tr, np.repeat(y_tr, 2)])

    head_c, hist_c, time_c = train_head(X_tr_aug, y_tr_aug, X_va, y_va, seed=42)
    torch.save(head_c.state_dict(), CKPT_DIR / f"{stage_name.lower()}_expC_head.pt")
    with torch.no_grad():
        va_prob_c = torch.softmax(head_c(torch.tensor(X_va, dtype=torch.float32)), dim=1)[:, 1].numpy()
        te_prob_c = torch.softmax(head_c(torch.tensor(X_te, dtype=torch.float32)), dim=1)[:, 1].numpy()

    # Save raw test predictions
    pred_df = pd.DataFrame({
        "image_filename": te_df["image_filename"] if "image_filename" in te_df.columns else te_df[path_col].apply(lambda x: Path(x).name),
        "y_true": y_te,
        "prob_expB": te_prob_b,
        "prob_expC": te_prob_c,
        "is_grayscale": te_df["is_grayscale"],
    })
    pred_df.to_csv(OUT_DIR / f"{stage_name.lower()}_test_predictions.csv", index=False)

    # Experiment D: Robustness Evaluation on Exp C across 5 degradation conditions
    robustness = {}
    for mode in ["clean", "blur", "jpeg_q35", "grayscale", "low_res_illumination"]:
        deg_imgs = [apply_degradation(im, mode) for im in te_imgs]
        X_deg, _ = extract_features(backbone, deg_imgs)
        with torch.no_grad():
            p_deg = torch.softmax(head_c(torch.tensor(X_deg, dtype=torch.float32)), dim=1)[:, 1].numpy()
        robustness[mode] = full_metrics(y_te, p_deg)

    return {
        "stage": stage_name,
        "positive_class": "SYNTHETIC_MANIPULATED (1)",
        "classification_threshold": 0.5,
        "inference_latency_ms_per_image_cpu": latency_ms,
        "expB_no_aug": {
            "train_time_sec": time_b,
            "val_metrics": full_metrics(y_va, va_prob_b),
            "test_metrics": full_metrics(y_te, te_prob_b),
            "history": hist_b,
        },
        "expC_with_aug": {
            "train_time_sec": time_c,
            "val_metrics": full_metrics(y_va, va_prob_c),
            "test_metrics": full_metrics(y_te, te_prob_c),
            "history": hist_c,
        },
        "expD_robustness_expC": robustness,
    }


def main():
    backbone = load_backbone()
    r4a = run_stage(backbone, "Stage4A", OUT_DIR / "stage4a_corrected_manifest_v2.csv")
    r4b = run_stage(backbone, "Stage4B", OUT_DIR / "stage4b_corrected_manifest_v2.csv")
    summary = {"Stage4A": r4a, "Stage4B": r4b}
    (OUT_DIR / "stage4_v2_evaluation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    for st in ["Stage4A", "Stage4B"]:
        s = summary[st]
        print(f"\n=== {st} ===")
        print("  ExpB Test:", {k: s["expB_no_aug"]["test_metrics"][k] for k in ["accuracy", "macro_f1", "roc_auc", "tp", "tn", "fp", "fn"]})
        print("  ExpC Test:", {k: s["expC_with_aug"]["test_metrics"][k] for k in ["accuracy", "macro_f1", "roc_auc", "tp", "tn", "fp", "fn"]})
        print("  ExpD Grayscale Test:", {k: s["expD_robustness_expC"]["grayscale"][k] for k in ["accuracy", "macro_f1", "roc_auc"]})


if __name__ == "__main__":
    main()
