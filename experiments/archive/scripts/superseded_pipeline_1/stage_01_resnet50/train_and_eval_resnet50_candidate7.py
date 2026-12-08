"""
Pipeline 1 — Stage 1: ResNet-50 Candidate 7 Fresh Training & Comprehensive Evaluation.
- Strictly initializes from ImageNet pretrained weights (never from Candidate 5).
- Applies conservative document-appropriate training-only augmentations.
- Saves resumable checkpoints after every epoch and selects best_model.pth by Validation Macro F1.
- Evaluates train, val, and held-out test splits separately with 95% bootstrap CIs and 300-DPI figures.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    auc,
)
from sklearn.preprocessing import label_binarize
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


class RandomJPEGCompression:
    def __init__(self, p: float = 0.3, q_min: int = 55, q_max: int = 95):
        self.p = p
        self.q_min = q_min
        self.q_max = q_max

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            buf = io.BytesIO()
            q = random.randint(self.q_min, self.q_max)
            img.save(buf, format="JPEG", quality=q)
            buf.seek(0)
            return Image.open(buf).convert("RGB")
        return img


class RandomResolutionVariation:
    def __init__(self, p: float = 0.25, target_size: int = 224):
        self.p = p
        self.target_size = target_size

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() < self.p:
            scale = random.uniform(0.55, 0.90)
            s = max(64, int(self.target_size * scale))
            img = img.resize((s, s), Image.Resampling.BILINEAR)
            img = img.resize((self.target_size, self.target_size), Image.Resampling.BILINEAR)
        return img


class AddGaussianNoise:
    def __init__(self, std: float = 0.02, p: float = 0.3):
        self.std = std
        self.p = p

    def __call__(self, tensor: torch.Tensor) -> torch.Tensor:
        if random.random() < self.p:
            return torch.clamp(tensor + torch.randn_like(tensor) * self.std, 0.0, 1.0)
        return tensor


class Candidate7Dataset(Dataset):
    def __init__(self, df: pd.DataFrame, class_to_idx: dict[str, int], transform):
        self.df = df.reset_index(drop=True)
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        r = self.df.iloc[idx]
        p = ROOT / r["relative_path"]
        with Image.open(p) as im:
            img = ImageOps.exif_transpose(im).convert("RGB")
        return self.transform(img), torch.tensor(self.class_to_idx[r["document_category"]], dtype=torch.long), idx


def bootstrap_ci(y_true, y_pred, metric_fn, n_boot: int = 1000, seed: int = 707):
    rng = np.random.default_rng(seed)
    n = len(y_true)
    y_t = np.asarray(y_true)
    y_p = np.asarray(y_pred)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        vals.append(float(metric_fn(y_t[idx], y_p[idx])))
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]


def evaluate_split(model, loader, classes, device):
    model.eval()
    all_gts, all_preds, all_probs, all_idxs = [], [], [], []
    t0 = time.perf_counter()
    with torch.no_grad():
        for x, y, idxs in loader:
            x = x.to(device)
            logits = model(x).float()
            probs = torch.softmax(logits, dim=1).cpu().numpy()
            preds = logits.argmax(dim=1).cpu().numpy()
            all_gts.extend(y.numpy().tolist())
            all_preds.extend(preds.tolist())
            all_probs.append(probs)
            all_idxs.extend(idxs.numpy().tolist())
    elapsed = time.perf_counter() - t0
    probs_mat = np.vstack(all_probs)
    latency_ms = round((elapsed / max(1, len(all_gts))) * 1000.0, 3)

    acc = float(accuracy_score(all_gts, all_preds))
    bal_acc = float(balanced_accuracy_score(all_gts, all_preds))
    macro_p = float(precision_score(all_gts, all_preds, average="macro", zero_division=0))
    macro_r = float(recall_score(all_gts, all_preds, average="macro", zero_division=0))
    macro_f1 = float(f1_score(all_gts, all_preds, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(all_gts, all_preds, average="weighted", zero_division=0))
    cm = confusion_matrix(all_gts, all_preds, labels=list(range(len(classes)))).tolist()
    rep = classification_report(all_gts, all_preds, target_names=classes, output_dict=True, zero_division=0)

    try:
        roc_auc_ovr = float(roc_auc_score(all_gts, probs_mat, multi_class="ovr", average="macro"))
    except Exception:
        roc_auc_ovr = None

    acc_ci = bootstrap_ci(all_gts, all_preds, accuracy_score)
    f1_ci = bootstrap_ci(all_gts, all_preds, lambda a, b: f1_score(a, b, average="macro", zero_division=0))

    return {
        "n_samples": len(all_gts),
        "accuracy": round(acc, 4),
        "accuracy_95ci": acc_ci,
        "balanced_accuracy": round(bal_acc, 4),
        "macro_precision": round(macro_p, 4),
        "macro_recall": round(macro_r, 4),
        "macro_f1": round(macro_f1, 4),
        "macro_f1_95ci": f1_ci,
        "weighted_f1": round(weighted_f1, 4),
        "roc_auc_ovr_macro": round(roc_auc_ovr, 4) if roc_auc_ovr is not None else None,
        "inference_latency_ms_per_image": latency_ms,
        "confusion_matrix": cm,
        "classification_report": rep,
        "gts": all_gts,
        "preds": all_preds,
        "probs": probs_mat,
        "idxs": all_idxs,
    }


def main():
    ap = argparse.ArgumentParser(description="Stage 1 ResNet-50 Candidate 7 Training & Evaluation")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/resnet50_candidate7_seed707.yaml"))
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    manifest = ROOT / cfg["dataset"]["manifest_csv"]
    df = pd.read_csv(manifest)
    tcfg = cfg["training"]
    seed = int(tcfg.get("seed", 707))
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    classes = sorted(df["document_category"].unique().tolist())
    c2i = {c: i for i, c in enumerate(classes)}

    df_tr = df[df["split"] == "train"].reset_index(drop=True)
    df_va = df[df["split"] == "val"].reset_index(drop=True)
    df_te = df[df["split"] == "test"].reset_index(drop=True)

    img_size = int(cfg["preprocessing"].get("image_size", 224))
    aug = cfg["preprocessing"].get("augmentation", {})

    tr_pil_tf = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        RandomResolutionVariation(p=float(aug.get("resolution_variation_prob", 0.25)), target_size=img_size),
        RandomJPEGCompression(
            p=float(aug.get("jpeg_compression_prob", 0.3)),
            q_min=int(aug.get("jpeg_quality_min", 55)),
            q_max=int(aug.get("jpeg_quality_max", 95)),
        ),
        transforms.RandomRotation(degrees=float(aug.get("random_rotation_deg", 5))),
        transforms.RandomPerspective(
            distortion_scale=float(aug.get("perspective_distortion_scale", 0.08)),
            p=float(aug.get("perspective_prob", 0.25)),
        ),
        transforms.ColorJitter(
            brightness=float(aug.get("color_jitter_brightness", 0.15)),
            contrast=float(aug.get("color_jitter_contrast", 0.15)),
        ),
        transforms.RandomApply([transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 1.0))], p=float(aug.get("gaussian_blur_prob", 0.2))),
        transforms.RandomGrayscale(p=float(aug.get("random_grayscale_prob", 0.1))),
    ])
    tr_tf = transforms.Compose([
        tr_pil_tf,
        transforms.ToTensor(),
        AddGaussianNoise(std=float(aug.get("gaussian_noise_std", 0.02)), p=0.3),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    bs = int(tcfg.get("batch_size", 16))
    tr_loader = DataLoader(Candidate7Dataset(df_tr, c2i, tr_tf), batch_size=bs, shuffle=True, num_workers=0)
    tr_eval_loader = DataLoader(Candidate7Dataset(df_tr, c2i, eval_tf), batch_size=bs, shuffle=False, num_workers=0)
    va_loader = DataLoader(Candidate7Dataset(df_va, c2i, eval_tf), batch_size=bs, shuffle=False, num_workers=0)
    te_loader = DataLoader(Candidate7Dataset(df_te, c2i, eval_tf), batch_size=bs, shuffle=False, num_workers=0)

    out_ckpt_dir = ROOT / cfg["outputs"]["checkpoint_dir"]
    out_rep_dir = ROOT / cfg["outputs"]["report_dir"]
    fig_dir = out_rep_dir / "figures"
    out_ckpt_dir.mkdir(parents=True, exist_ok=True)
    out_rep_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 5: Original vs Augmented Examples
    fig, axes = plt.subplots(2, 5, figsize=(12, 5))
    for i, cls in enumerate(classes):
        sample_p = ROOT / df_tr[df_tr["document_category"] == cls].iloc[0]["relative_path"]
        with Image.open(sample_p) as im:
            im_t = ImageOps.exif_transpose(im).convert("RGB").resize((img_size, img_size))
        axes[0, i].imshow(im_t); axes[0, i].set_title(cls.replace("_", "\n"), fontsize=8); axes[0, i].axis("off")
        axes[1, i].imshow(tr_pil_tf(im_t)); axes[1, i].set_title("Augmented", fontsize=8); axes[1, i].axis("off")
    plt.suptitle("Fig 5: Original vs Document-Appropriate Training Augmentations", fontsize=11)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig05_original_vs_augmented_examples.png", dpi=300)
    plt.close()

    # Fresh ImageNet pretrained ResNet-50
    counts_tr = [int((df_tr["document_category"] == c).sum()) for c in classes]
    tot_tr = sum(counts_tr)
    weights = torch.tensor([tot_tr / (len(classes) * max(1, c)) for c in counts_tr], dtype=torch.float32, device=device)

    model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, len(classes))
    model = model.to(device)

    epochs = int(tcfg.get("epochs", 10))
    patience = int(tcfg.get("early_stopping_patience", 5))
    opt = torch.optim.AdamW(model.parameters(), lr=float(tcfg.get("learning_rate", 1e-4)), weight_decay=float(tcfg.get("weight_decay", 1e-4)))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    crit = nn.CrossEntropyLoss(weight=weights)
    use_amp = bool(tcfg.get("mixed_precision", True)) and device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    best_f1 = -1.0
    best_epoch = 0
    no_improve = 0
    history = []
    t_train_start = time.perf_counter()

    print(f"=== Starting ResNet-50 Candidate 7 Fresh Training | train={len(df_tr)}, val={len(df_va)}, test={len(df_te)}, epochs={epochs}, seed={seed}, device={device} ===", flush=True)

    for epoch in range(1, epochs + 1):
        t0 = time.perf_counter()
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

        model.train()
        tr_losses, tr_preds, tr_gts = [], [], []
        for x, y, _ in tr_loader:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                out = model(x)
                loss = crit(out, y)
            old_scale = scaler.get_scale() if use_amp else 1.0
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_losses.append(float(loss.item()))
            tr_preds.extend(out.detach().argmax(dim=1).cpu().tolist())
            tr_gts.extend(y.cpu().tolist())
        if (not use_amp) or (scaler.get_scale() >= old_scale):
            sched.step()

        model.eval()
        va_losses, va_preds, va_gts = [], [], []
        with torch.no_grad():
            for x, y, _ in va_loader:
                x, y = x.to(device), y.to(device)
                out = model(x).float()
                va_losses.append(float(nn.CrossEntropyLoss()(out, y).item()))
                va_preds.extend(out.argmax(dim=1).cpu().tolist())
                va_gts.extend(y.cpu().tolist())

        tr_loss = round(float(np.mean(tr_losses)), 4)
        tr_acc = round(float(accuracy_score(tr_gts, tr_preds)), 4)
        va_loss = round(float(np.mean(va_losses)), 4)
        va_acc = round(float(accuracy_score(va_gts, va_preds)), 4)
        va_f1 = round(float(f1_score(va_gts, va_preds, average="macro", zero_division=0)), 4)
        lr_now = float(opt.param_groups[0]["lr"])
        peak_mb = round(torch.cuda.max_memory_allocated() / 1024**2, 2) if torch.cuda.is_available() else 0.0
        elapsed = round(time.perf_counter() - t0, 2)

        rec = {
            "epoch": epoch, "train_loss": tr_loss, "train_accuracy": tr_acc,
            "val_loss": va_loss, "val_accuracy": va_acc, "val_macro_f1": va_f1,
            "lr": lr_now, "elapsed_s": elapsed, "peak_vram_mb": peak_mb,
        }
        history.append(rec)
        print(f"[Epoch {epoch}/{epochs}] tr_loss={tr_loss:.4f} tr_acc={tr_acc:.4f} | va_loss={va_loss:.4f} va_acc={va_acc:.4f} va_f1={va_f1:.4f} | {elapsed}s | VRAM={peak_mb}MB", flush=True)

        # Save resumable checkpoint after every epoch
        torch.save({
            "model_state_dict": model.state_dict(),
            "optimizer_state_dict": opt.state_dict(),
            "scheduler_state_dict": sched.state_dict(),
            "classes": classes, "epoch": epoch, "val_macro_f1": va_f1, "seed": seed,
        }, out_ckpt_dir / "last_model.pth")

        if va_f1 > best_f1:
            best_f1 = va_f1
            best_epoch = epoch
            no_improve = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "classes": classes, "epoch": epoch, "val_macro_f1": va_f1, "seed": seed,
            }, out_ckpt_dir / "best_model.pth")
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"[EarlyStopping] Stopped at epoch {epoch}", flush=True)
                break

    total_train_s = round(time.perf_counter() - t_train_start, 2)
    peak_vram_overall = max(r["peak_vram_mb"] for r in history) if history else 0.0
    pd.DataFrame(history).to_csv(out_ckpt_dir / "training_history.csv", index=False)
    pd.DataFrame(history).to_csv(out_rep_dir / "training_history.csv", index=False)

    # Load best checkpoint for final evaluation on Train, Val, and Held-out Test
    best_ckpt = torch.load(out_ckpt_dir / "best_model.pth", map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["model_state_dict"])
    best_sha = hashlib.sha256((out_ckpt_dir / "best_model.pth").read_bytes()).hexdigest()

    res_tr = evaluate_split(model, tr_eval_loader, classes, device)
    res_va = evaluate_split(model, va_loader, classes, device)
    res_te = evaluate_split(model, te_loader, classes, device)

    # Save raw predictions
    for sp_name, df_sp, res in [("val", df_va, res_va), ("test", df_te, res_te)]:
        rows = []
        for k, idx in enumerate(res["idxs"]):
            rows.append({
                "relative_path": df_sp.iloc[idx]["relative_path"],
                "true_label": classes[res["gts"][k]],
                "pred_label": classes[res["preds"][k]],
                "correct": int(res["gts"][k] == res["preds"][k]),
                "confidence": round(float(np.max(res["probs"][k])), 4),
            })
        pd.DataFrame(rows).to_csv(out_rep_dir / f"{sp_name}_predictions.csv", index=False)

    # Save evaluation metrics JSON & CSV
    def strip_arrays(d):
        return {k: v for k, v in d.items() if k not in ("gts", "preds", "probs", "idxs")}

    eval_summary = {
        "stage": cfg["stage"],
        "best_epoch": best_epoch,
        "best_model_sha256": best_sha,
        "total_training_duration_s": total_train_s,
        "peak_gpu_vram_mb": peak_vram_overall,
        "train": strip_arrays(res_tr),
        "val": strip_arrays(res_va),
        "test": strip_arrays(res_te),
    }
    (out_rep_dir / "evaluation_metrics.json").write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")

    # Summary CSV
    summary_rows = []
    for sp_name, res in [("train", res_tr), ("val", res_va), ("test", res_te)]:
        summary_rows.append({
            "split": sp_name, "n_samples": res["n_samples"], "accuracy": res["accuracy"],
            "accuracy_95ci": str(res["accuracy_95ci"]), "balanced_accuracy": res["balanced_accuracy"],
            "macro_precision": res["macro_precision"], "macro_recall": res["macro_recall"],
            "macro_f1": res["macro_f1"], "macro_f1_95ci": str(res["macro_f1_95ci"]),
            "weighted_f1": res["weighted_f1"], "roc_auc_ovr_macro": res["roc_auc_ovr_macro"],
            "inference_latency_ms": res["inference_latency_ms_per_image"],
        })
    pd.DataFrame(summary_rows).to_csv(out_rep_dir / "evaluation_metrics.csv", index=False)

    # Generate remaining 300-DPI figures (Figs 6–13)
    ep_x = [r["epoch"] for r in history]
    # Fig 6: Accuracy curves
    plt.figure(figsize=(8, 4.5))
    plt.plot(ep_x, [r["train_accuracy"] for r in history], marker="o", label="Train Accuracy")
    plt.plot(ep_x, [r["val_accuracy"] for r in history], marker="s", label="Val Accuracy")
    plt.xlabel("Epoch"); plt.ylabel("Accuracy"); plt.title("Fig 6: Candidate 7 Training & Validation Accuracy")
    plt.legend(); plt.grid(True, alpha=0.3); plt.tight_layout()
    plt.savefig(fig_dir / "fig06_train_val_accuracy_curves.png", dpi=300); plt.close()

    # Fig 7: Loss curves
    plt.figure(figsize=(8, 4.5))
    plt.plot(ep_x, [r["train_loss"] for r in history], marker="o", label="Train Loss")
    plt.plot(ep_x, [r["val_loss"] for r in history], marker="s", label="Val Loss")
    plt.xlabel("Epoch"); plt.ylabel("Cross-Entropy Loss"); plt.title("Fig 7: Candidate 7 Training & Validation Loss")
    plt.legend(); plt.grid(True, alpha=0.3); plt.tight_layout()
    plt.savefig(fig_dir / "fig07_train_val_loss_curves.png", dpi=300); plt.close()

    # Fig 8: Val Macro F1 per epoch
    plt.figure(figsize=(8, 4.5))
    plt.plot(ep_x, [r["val_macro_f1"] for r in history], marker="D", color="#5cb85c", label="Val Macro F1")
    plt.axvline(best_epoch, linestyle="--", color="red", label=f"Best Epoch ({best_epoch})")
    plt.xlabel("Epoch"); plt.ylabel("Macro F1-score"); plt.title("Fig 8: Candidate 7 Validation Macro F1 per Epoch")
    plt.legend(); plt.grid(True, alpha=0.3); plt.tight_layout()
    plt.savefig(fig_dir / "fig08_val_macro_f1_per_epoch.png", dpi=300); plt.close()

    # Fig 9: Test Confusion Matrix
    cm_arr = np.array(res_te["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(cm_arr, cmap="Blues")
    ax.set_xticks(range(len(classes))); ax.set_yticks(range(len(classes)))
    ax.set_xticklabels([c.replace("_", "\n") for c in classes], fontsize=8)
    ax.set_yticklabels([c.replace("_", "\n") for c in classes], fontsize=8)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title("Fig 9: Candidate 7 Held-Out Test Confusion Matrix")
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(j, i, str(cm_arr[i, j]), ha="center", va="center", color="white" if cm_arr[i, j] > cm_arr.max() / 2 else "black")
    plt.colorbar(im, ax=ax); plt.tight_layout()
    plt.savefig(fig_dir / "fig09_test_confusion_matrix.png", dpi=300); plt.close()

    # Fig 10: Per-class Precision, Recall, F1 (Test)
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(classes)); w = 0.25
    p_v = [res_te["classification_report"][c]["precision"] for c in classes]
    r_v = [res_te["classification_report"][c]["recall"] for c in classes]
    f_v = [res_te["classification_report"][c]["f1-score"] for c in classes]
    ax.bar(x - w, p_v, w, label="Precision")
    ax.bar(x, r_v, w, label="Recall")
    ax.bar(x + w, f_v, w, label="F1-score")
    ax.set_ylim(0, 1.08); ax.set_xticks(x); ax.set_xticklabels([c.replace("_", "\n") for c in classes])
    ax.set_ylabel("Score"); ax.set_title("Fig 10: Candidate 7 Held-Out Test Per-Class Metrics")
    ax.legend(); ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(fig_dir / "fig10_per_class_precision_recall_f1.png", dpi=300); plt.close()

    # Fig 11: Multiclass ROC Curves (Test)
    y_bin = label_binarize(res_te["gts"], classes=list(range(len(classes))))
    plt.figure(figsize=(8, 6))
    for i, cls in enumerate(classes):
        if y_bin[:, i].sum() > 0:
            fpr, tpr, _ = roc_curve(y_bin[:, i], res_te["probs"][:, i])
            plt.plot(fpr, tpr, label=f"{cls} (AUC={auc(fpr, tpr):.3f})")
    plt.plot([0, 1], [0, 1], "k--", alpha=0.5)
    plt.xlabel("False Positive Rate"); plt.ylabel("True Positive Rate")
    plt.title("Fig 11: Candidate 7 Held-Out Test Multiclass ROC Curves (OVR)")
    plt.legend(fontsize=8); plt.grid(True, alpha=0.3); plt.tight_layout()
    plt.savefig(fig_dir / "fig11_multiclass_roc_curves.png", dpi=300); plt.close()

    # Fig 12: Correct and Incorrect Examples (Test)
    correct_idxs = [k for k in range(len(res_te["gts"])) if res_te["gts"][k] == res_te["preds"][k]][:4]
    wrong_idxs = [k for k in range(len(res_te["gts"])) if res_te["gts"][k] != res_te["preds"][k]][:4]
    fig, axes = plt.subplots(2, 4, figsize=(12, 6))
    for col in range(4):
        if col < len(correct_idxs):
            k = correct_idxs[col]
            p = ROOT / df_te.iloc[res_te["idxs"][k]]["relative_path"]
            with Image.open(p) as im:
                axes[0, col].imshow(ImageOps.exif_transpose(im).convert("RGB").resize((224, 224)))
            axes[0, col].set_title(f"OK: {classes[res_te['preds'][k]]}", fontsize=8, color="green")
        axes[0, col].axis("off")
        if col < len(wrong_idxs):
            k = wrong_idxs[col]
            p = ROOT / df_te.iloc[res_te["idxs"][k]]["relative_path"]
            with Image.open(p) as im:
                axes[1, col].imshow(ImageOps.exif_transpose(im).convert("RGB").resize((224, 224)))
            axes[1, col].set_title(f"T:{classes[res_te['gts'][k]]}\nP:{classes[res_te['preds'][k]]}", fontsize=7, color="red")
        axes[1, col].axis("off")
    plt.suptitle("Fig 12: Candidate 7 Held-Out Test Correct (Top) vs Misclassified (Bottom) Examples")
    plt.tight_layout()
    plt.savefig(fig_dir / "fig12_correct_and_incorrect_examples.png", dpi=300); plt.close()

    # Fig 13: Historical (Contaminated) vs Corrected Experiment Summary
    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = ["Candidate 5 Val\n(Historical / Leaky)", "Candidate 7 Val\n(Corrected)", "Candidate 7 Test\n(Corrected Held-Out)"]
    accs = [0.9843, res_va["accuracy"], res_te["accuracy"]]
    f1s = [0.9408, res_va["macro_f1"], res_te["macro_f1"]]
    x = np.arange(len(labels)); w = 0.35
    ax.bar(x - w / 2, accs, w, label="Accuracy", color=["#d9534f", "#5bc0de", "#5cb85c"])
    ax.bar(x + w / 2, f1s, w, label="Macro F1", color=["#f0ad4e", "#337ab7", "#3c763d"])
    ax.set_ylim(0, 1.1); ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_ylabel("Score"); ax.set_title("Fig 13: Historical (Contaminated) vs Corrected Candidate 7 Summary\n(Different splits — not a directly controlled comparison)")
    ax.legend(); ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(fig_dir / "fig13_historical_vs_corrected_summary.png", dpi=300); plt.close()

    print(json.dumps(eval_summary, indent=2))


if __name__ == "__main__":
    main()
