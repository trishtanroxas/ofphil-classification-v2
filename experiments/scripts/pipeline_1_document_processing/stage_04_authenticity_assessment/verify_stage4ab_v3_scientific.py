"""
Read-only scientific verification of Stage 4A V3 and Stage 4B V3 (EfficientNetV2-S).
Does NOT modify any raw images, annotations, manifests, or checkpoints.
Outputs:
  - reports/stage4ab_v3_scientific_verification.json
  - reports/stage4a_v3_calibration_300dpi.png
  - reports/stage4ab_v3_gradcam_300dpi.png
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from scipy.optimize import minimize_scalar
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[4]
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
IMG_SIZE = 384
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]

EVAL_TF = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(MEAN, STD),
])


def build_model() -> nn.Module:
    m = models.efficientnet_v2_s(weights=None)
    in_f = m.classifier[1].in_features
    m.classifier = nn.Sequential(nn.Dropout(p=0.3, inplace=True), nn.Linear(in_f, 1))
    return m


def load_checkpoint(ckpt_path: Path) -> nn.Module:
    model = build_model()
    state = torch.load(ckpt_path, map_location=DEVICE, weights_only=False)
    if isinstance(state, dict) and "model_state_dict" in state:
        model.load_state_dict(state["model_state_dict"])
    else:
        model.load_state_dict(state)
    model.to(DEVICE).eval()
    return model


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        if np.any(mask):
            acc = np.mean(y_true[mask])
            conf = np.mean(y_prob[mask])
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return float(ece)


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    roc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else None
    pr = float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else None
    eps = 1e-7
    p_clip = np.clip(y_prob, eps, 1.0 - eps)
    nll = float(-np.mean(y_true * np.log(p_clip) + (1 - y_true) * np.log(1 - p_clip)))
    return {
        "threshold": round(float(threshold), 4),
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0, 4),
        "roc_auc": round(roc, 4) if roc is not None else None,
        "pr_auc": round(pr, 4) if pr is not None else None,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 5),
        "ece": round(compute_ece(y_true, y_prob), 5),
        "nll": round(nll, 5),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def apply_ablation(img: Image.Image, mode: str) -> Image.Image:
    arr = np.array(img.convert("RGB"))
    h, w, _ = arr.shape
    if mode == "full":
        return img.convert("RGB")
    elif mode == "background_only_70":
        # Mask central 70% of height and width with black (matches V2 audit)
        out = arr.copy()
        y0, y1 = int(h * 0.15), int(h * 0.85)
        x0, x1 = int(w * 0.15), int(w * 0.85)
        out[y0:y1, x0:x1] = 0
        return Image.fromarray(out)
    elif mode == "center_crop_70":
        y0, y1 = int(h * 0.15), int(h * 0.85)
        x0, x1 = int(w * 0.15), int(w * 0.85)
        return Image.fromarray(arr[y0:y1, x0:x1])
    elif mode == "jpeg50_blur":
        blurred = cv2.GaussianBlur(arr, (5, 5), 1.0)
        buf = io.BytesIO()
        Image.fromarray(blurred).save(buf, format="JPEG", quality=50)
        buf.seek(0)
        return Image.open(buf).convert("RGB")
    raise ValueError(mode)


class ManifestDataset(Dataset):
    def __init__(self, df: pd.DataFrame, path_col: str, mode: str = "full"):
        self.paths = df[path_col].tolist()
        self.labels = df["label"].astype(int).tolist()
        self.mode = mode

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx: int):
        p = Path(self.paths[idx])
        if not p.is_absolute():
            p = ROOT / p
        img = Image.open(p).convert("RGB")
        img = apply_ablation(img, self.mode)
        return EVAL_TF(img), self.labels[idx]


@torch.no_grad()
def predict_logits(model: nn.Module, df: pd.DataFrame, path_col: str, mode: str = "full") -> Tuple[np.ndarray, np.ndarray]:
    ds = ManifestDataset(df, path_col, mode=mode)
    loader = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)
    logits_list, labels_list = [], []
    for x, y in loader:
        x = x.to(DEVICE)
        out = model(x).squeeze(1).float().cpu().numpy()
        logits_list.append(out)
        labels_list.append(y.numpy())
    logits = np.concatenate(logits_list)
    labels = np.concatenate(labels_list)
    return labels, logits


def audit_source_grouping(df_v3: pd.DataFrame, df_v2: pd.DataFrame | None, stage_name: str) -> Dict[str, Any]:
    grp_col = "group_id"
    path_col = "image_path"
    orig_col = "original_image_path" if "original_image_path" in df_v3.columns else "image_path"

    res: Dict[str, Any] = {
        "total_images": int(len(df_v3)),
        "total_unique_groups": int(df_v3[grp_col].nunique()),
        "group_size_distribution": {
            "singleton_groups": int((df_v3.groupby(grp_col).size() == 1).sum()),
            "multi_image_groups": int((df_v3.groupby(grp_col).size() > 1).sum()),
            "max_group_size": int(df_v3.groupby(grp_col).size().max()),
            "median_group_size": float(df_v3.groupby(grp_col).size().median()),
        },
        "per_split": {},
    }

    for sp in ["train", "val", "test"]:
        sub = df_v3[df_v3["split"] == sp]
        res["per_split"][sp] = {
            "images": int(len(sub)),
            "unique_groups": int(sub[grp_col].nunique()),
            "authentic_images": int((sub["label"] == 0).sum()),
            "manipulated_images": int((sub["label"] == 1).sum()),
            "authentic_groups": int(sub[sub["label"] == 0][grp_col].nunique()),
            "manipulated_groups": int(sub[sub["label"] == 1][grp_col].nunique()),
        }

    # Check cross-split group leakage
    train_g = set(df_v3[df_v3["split"] == "train"][grp_col])
    val_g = set(df_v3[df_v3["split"] == "val"][grp_col])
    test_g = set(df_v3[df_v3["split"] == "test"][grp_col])
    res["cross_split_group_overlap"] = {
        "train_val": len(train_g & val_g),
        "train_test": len(train_g & test_g),
        "val_test": len(val_g & test_g),
    }

    # Stage 4A specific: check newly collected physical IDs (philid, license, umid, passport)
    if stage_name == "stage4a":
        new_id_audit = {}
        for sub_id in ["philid", "license", "umid", "passport"]:
            mask = df_v3[orig_col].astype(str).str.lower().str.contains(f"government_id[/\\\\]{sub_id}[/\\\\]", regex=True)
            sub = df_v3[mask]
            new_id_audit[sub_id] = {
                "images": int(len(sub)),
                "unique_v3_groups": int(sub[grp_col].nunique()),
                "splits": sub["split"].value_counts().to_dict(),
            }
        res["newly_collected_physical_ids_grouping"] = new_id_audit

        # Subtype breakdown
        if "id_subtype" in df_v3.columns:
            subtype_col = "id_subtype"
        elif "document_category" in df_v3.columns:
            subtype_col = "document_category"
        else:
            subtype_col = None
        if subtype_col:
            res["per_subtype_counts"] = {}
            for st, g in df_v3.groupby(subtype_col):
                res["per_subtype_counts"][str(st)] = {
                    "images": int(len(g)),
                    "unique_groups": int(g[grp_col].nunique()),
                    "train": int((g["split"] == "train").sum()),
                    "val": int((g["split"] == "val").sum()),
                    "test": int((g["split"] == "test").sum()),
                }

    # Stage 4B specific: per-category class and group counts
    if stage_name == "stage4b" and "document_category" in df_v3.columns:
        cat_audit = {}
        for cat, g in df_v3.groupby("document_category"):
            cat_audit[str(cat)] = {}
            for sp in ["train", "val", "test"]:
                sub = g[g["split"] == sp]
                cat_audit[str(cat)][sp] = {
                    "auth_imgs": int((sub["label"] == 0).sum()),
                    "manip_imgs": int((sub["label"] == 1).sum()),
                    "auth_groups": int(sub[sub["label"] == 0][grp_col].nunique()),
                    "manip_groups": int(sub[sub["label"] == 1][grp_col].nunique()),
                }
        res["per_category_coverage"] = cat_audit

    # Historical V2 checkpoint exposure (how many V3 test images were in V2 train/val/test)
    if df_v2 is not None and orig_col in df_v3.columns and "image_path" in df_v2.columns:
        v2_map = dict(zip(df_v2["image_path"].astype(str).str.replace("\\", "/", regex=False), df_v2["split"].astype(str)))
        v3_test_paths = df_v3[df_v3["split"] == "test"][orig_col].astype(str).str.replace("\\", "/", regex=False)
        v2_splits_of_v3_test = v3_test_paths.map(lambda x: v2_map.get(x, "not_in_v2")).value_counts().to_dict()
        res["historical_v2_exposure_of_v3_test"] = v2_splits_of_v3_test

    if "boundary_detected" in df_v3.columns:
        res["boundary_detected_by_label"] = {
            "authentic_true_rate": round(float(df_v3[df_v3["label"] == 0]["boundary_detected"].mean()), 4),
            "manipulated_true_rate": round(float(df_v3[df_v3["label"] == 1]["boundary_detected"].mean()), 4),
        }

    return res


def fit_temperature_scaling(val_logits: np.ndarray, val_labels: np.ndarray) -> float:
    def nll_loss(T: float) -> float:
        scaled = val_logits / T
        # Stable binary cross-entropy with logits
        loss = np.mean(np.logaddexp(0, scaled) - val_labels * scaled)
        return float(loss)

    res = minimize_scalar(nll_loss, bounds=(0.1, 20.0), method="bounded")
    return float(res.x)


def select_best_threshold(probs: np.ndarray, labels: np.ndarray) -> float:
    best_t, best_f1 = 0.5, -1.0
    for t in np.linspace(0.05, 0.95, 91):
        f1 = f1_score(labels, (probs >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
    return best_t


def plot_calibration(y_true: np.ndarray, p_uncal: np.ndarray, p_cal: np.ndarray, T: float, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)

    # Reliability diagram
    ax = axes[0]
    bins = np.linspace(0, 1, 11)
    for probs, label, color, marker in [
        (p_uncal, f"Uncalibrated (ECE={compute_ece(y_true, p_uncal):.4f})", "#d62728", "o"),
        (p_cal, f"Temp-Scaled T={T:.2f} (ECE={compute_ece(y_true, p_cal):.4f})", "#1f77b4", "s"),
    ]:
        xs, ys = [], []
        for i in range(10):
            lo, hi = bins[i], bins[i + 1]
            mask = (probs >= lo) & (probs <= hi if i == 9 else probs < hi)
            if np.any(mask):
                xs.append(np.mean(probs[mask]))
                ys.append(np.mean(y_true[mask]))
        ax.plot(xs, ys, marker=marker, linewidth=2, label=label, color=color)
    ax.plot([0, 1], [0, 1], "k--", alpha=0.6, label="Perfect Calibration")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Empirical Fraction of Positives")
    ax.set_title("Stage 4A V3 — Reliability Diagram (Locked Test)")
    ax.legend(loc="lower right", fontsize=8)
    ax.grid(True, alpha=0.3)

    # Confidence histogram
    ax2 = axes[1]
    ax2.hist(p_uncal, bins=20, alpha=0.5, label="Uncalibrated", color="#d62728", range=(0, 1))
    ax2.hist(p_cal, bins=20, alpha=0.5, label=f"Temp-Scaled (T={T:.2f})", color="#1f77b4", range=(0, 1))
    ax2.set_xlabel("Predicted Probability P(Manipulated)")
    ax2.set_ylabel("Count")
    ax2.set_title("Stage 4A V3 — Confidence Distribution (Locked Test)")
    ax2.legend(loc="upper center", fontsize=8)
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close(fig)


def compute_gradcam(model: nn.Module, img_path: Path) -> Tuple[np.ndarray, float]:
    target_layer = model.features[-1]
    activations = []
    gradients = []

    def fwd_hook(_, __, output):
        activations.append(output.detach())

    def bwd_hook(_, __, grad_output):
        gradients.append(grad_output[0].detach())

    h1 = target_layer.register_forward_hook(fwd_hook)
    h2 = target_layer.register_full_backward_hook(bwd_hook)

    img = Image.open(img_path).convert("RGB")
    x = EVAL_TF(img).unsqueeze(0).to(DEVICE)
    x.requires_grad_(True)
    logit = model(x).squeeze()
    prob = float(torch.sigmoid(logit).item())
    model.zero_grad()
    logit.backward()

    h1.remove()
    h2.remove()

    act = activations[0][0]  # C, H, W
    grad = gradients[0][0]   # C, H, W
    weights = grad.mean(dim=(1, 2), keepdim=True)
    cam = F.relu((weights * act).sum(dim=0)).cpu().numpy()
    cam = cv2.resize(cam, (IMG_SIZE, IMG_SIZE))
    if cam.max() > 0:
        cam = (cam - cam.min()) / (cam.max() - cam.min())

    rgb = np.array(img.resize((IMG_SIZE, IMG_SIZE)))
    heatmap = cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET)
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
    overlay = np.uint8(0.6 * rgb + 0.4 * heatmap)
    return overlay, prob


def generate_gradcam_grid(
    model_4a: nn.Module, df_4a_test: pd.DataFrame, p_4a: np.ndarray,
    model_4b: nn.Module, df_4b_test: pd.DataFrame, p_4b: np.ndarray,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(2, 4, figsize=(14, 7), dpi=300)

    def pick_samples(df: pd.DataFrame, probs: np.ndarray, thresh: float):
        y = df["label"].values
        preds = (probs >= thresh).astype(int)
        picks = []
        for name, mask in [
            ("TN (Auth)", (y == 0) & (preds == 0)),
            ("TP (Manip)", (y == 1) & (preds == 1)),
            ("FP / Borderline", (y == 0) & (preds == 1)),
            ("FN / Borderline", (y == 1) & (preds == 0)),
        ]:
            idxs = np.where(mask)[0]
            if len(idxs) > 0:
                picks.append((name, idxs[0]))
            else:
                # fallback to lowest-confidence correct sample
                if "FP" in name:
                    cand = np.where(y == 0)[0]
                    idx = cand[np.argmax(probs[cand])]
                    picks.append(("Hardest Auth", idx))
                else:
                    cand = np.where(y == 1)[0]
                    idx = cand[np.argmin(probs[cand])]
                    picks.append(("Hardest Manip", idx))
        return picks

    path_col_4a = "v3_image_path" if "v3_image_path" in df_4a_test.columns else "image_path"
    path_col_4b = "v3_image_path" if "v3_image_path" in df_4b_test.columns else "image_path"

    for row_idx, (stage_lbl, model, df, probs, thresh, pcol) in enumerate([
        ("Stage 4A V3", model_4a, df_4a_test, p_4a, 0.55, path_col_4a),
        ("Stage 4B V3", model_4b, df_4b_test, p_4b, 0.15, path_col_4b),
    ]):
        picks = pick_samples(df, probs, thresh)
        for col_idx, (tag, idx) in enumerate(picks):
            p = Path(df.iloc[idx][pcol])
            if not p.is_absolute():
                p = ROOT / p
            overlay, prob = compute_gradcam(model, p)
            ax = axes[row_idx, col_idx]
            ax.imshow(overlay)
            ax.set_title(f"{stage_lbl}: {tag}\ny={int(df.iloc[idx]['label'])}, p={prob:.3f}", fontsize=9)
            ax.axis("off")

    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close(fig)


def audit_training_curve(csv_path: Path) -> Dict[str, Any]:
    df = pd.read_csv(csv_path)
    best_idx = int(df["val_pr_auc"].idxmax()) if "val_pr_auc" in df.columns else int(df["val_loss"].idxmin())
    best_row = df.iloc[best_idx]
    last_row = df.iloc[-1]
    return {
        "total_epochs_run": int(len(df)),
        "best_epoch": int(best_row["epoch"]) if "epoch" in df.columns else best_idx + 1,
        "best_train_loss": round(float(best_row["train_loss"]), 5) if "train_loss" in df.columns else None,
        "best_val_loss": round(float(best_row["val_loss"]), 5) if "val_loss" in df.columns else None,
        "best_val_pr_auc": round(float(best_row["val_pr_auc"]), 5) if "val_pr_auc" in df.columns else None,
        "final_train_loss": round(float(last_row["train_loss"]), 5) if "train_loss" in df.columns else None,
        "final_val_loss": round(float(last_row["val_loss"]), 5) if "val_loss" in df.columns else None,
    }


def main() -> None:
    m4a_v3 = pd.read_csv(ROOT / "data/processed/authenticity/stage4a_v3/manifest_v3_locked.csv")
    m4b_v3 = pd.read_csv(ROOT / "data/processed/authenticity/stage4b_v3/manifest_v3_locked.csv")
    m4a_v2_p = ROOT / "data/processed/authenticity/stage4a_v2/manifest_locked.csv"
    m4b_v2_p = ROOT / "data/processed/authenticity/stage4b_v2/manifest_locked.csv"
    m4a_v2 = pd.read_csv(m4a_v2_p) if m4a_v2_p.exists() else None
    m4b_v2 = pd.read_csv(m4b_v2_p) if m4b_v2_p.exists() else None

    report: Dict[str, Any] = {}

    # 1. Source identity grouping & coverage
    report["source_grouping_4a"] = audit_source_grouping(m4a_v3, m4a_v2, "stage4a")
    report["source_grouping_4b"] = audit_source_grouping(m4b_v3, m4b_v2, "stage4b")

    # Load V3 models
    model_4a = load_checkpoint(ROOT / "models/phase_04/stage4a_efficientnetv2s_v3/best_model.pt")
    model_4b = load_checkpoint(ROOT / "models/phase_04/stage4b_efficientnetv2s_v3/best_model.pt")

    pcol_4a = "v3_image_path" if "v3_image_path" in m4a_v3.columns else "image_path"
    pcol_4b = "v3_image_path" if "v3_image_path" in m4b_v3.columns else "image_path"

    df_4a_val = m4a_v3[m4a_v3["split"] == "val"].reset_index(drop=True)
    df_4a_test = m4a_v3[m4a_v3["split"] == "test"].reset_index(drop=True)
    df_4b_test = m4b_v3[m4b_v3["split"] == "test"].reset_index(drop=True)

    # 2. Shortcut-learning ablations
    shortcut_4a, shortcut_4b = {}, {}
    for mode in ["full", "background_only_70", "center_crop_70", "jpeg50_blur"]:
        y4a, l4a = predict_logits(model_4a, df_4a_test, pcol_4a, mode=mode)
        p4a = 1.0 / (1.0 + np.exp(-np.clip(l4a, -50, 50)))
        shortcut_4a[mode] = compute_metrics(y4a, p4a, threshold=0.55)

        y4b, l4b = predict_logits(model_4b, df_4b_test, pcol_4b, mode=mode)
        p4b = 1.0 / (1.0 + np.exp(-np.clip(l4b, -50, 50)))
        shortcut_4b[mode] = compute_metrics(y4b, p4b, threshold=0.15)

    report["shortcut_audit_4a"] = shortcut_4a
    report["shortcut_audit_4b"] = shortcut_4b

    # 4. Stage 4A Temperature Scaling (fit on Val ONLY)
    y4a_val, l4a_val = predict_logits(model_4a, df_4a_val, pcol_4a, mode="full")
    y4a_test, l4a_test = predict_logits(model_4a, df_4a_test, pcol_4a, mode="full")
    p4a_test_uncal = 1.0 / (1.0 + np.exp(-np.clip(l4a_test, -50, 50)))

    T_opt = fit_temperature_scaling(l4a_val, y4a_val)
    p4a_val_cal = 1.0 / (1.0 + np.exp(-np.clip(l4a_val / T_opt, -50, 50)))
    p4a_test_cal = 1.0 / (1.0 + np.exp(-np.clip(l4a_test / T_opt, -50, 50)))
    thresh_cal = select_best_threshold(p4a_val_cal, y4a_val)

    report["stage4a_calibration"] = {
        "optimal_temperature_val": round(T_opt, 4),
        "val_logit_stats": {
            "min": round(float(l4a_val.min()), 4),
            "max": round(float(l4a_val.max()), 4),
            "median_abs": round(float(np.median(np.abs(l4a_val))), 4),
        },
        "test_logit_stats": {
            "min": round(float(l4a_test.min()), 4),
            "max": round(float(l4a_test.max()), 4),
            "median_abs": round(float(np.median(np.abs(l4a_test))), 4),
        },
        "uncalibrated_test": compute_metrics(y4a_test, p4a_test_uncal, threshold=0.55),
        "calibrated_test_at_val_thresh": compute_metrics(y4a_test, p4a_test_cal, threshold=thresh_cal),
    }

    plot_calibration(
        y4a_test, p4a_test_uncal, p4a_test_cal, T_opt,
        REPORTS_DIR / "stage4a_v3_calibration_300dpi.png",
    )

    # Grad-CAM grid
    y4b_test, l4b_test = predict_logits(model_4b, df_4b_test, pcol_4b, mode="full")
    p4b_test = 1.0 / (1.0 + np.exp(-np.clip(l4b_test, -50, 50)))
    generate_gradcam_grid(
        model_4a, df_4a_test, p4a_test_uncal,
        model_4b, df_4b_test, p4b_test,
        REPORTS_DIR / "stage4ab_v3_gradcam_300dpi.png",
    )

    # 5. Recompute directly from saved test_predictions.csv & check training curves
    pred_4a_csv = pd.read_csv(ROOT / "models/phase_04/stage4a_efficientnetv2s_v3/test_predictions.csv")
    pred_4b_csv = pd.read_csv(ROOT / "models/phase_04/stage4b_efficientnetv2s_v3/test_predictions.csv")
    prob_col_4a = "prob" if "prob" in pred_4a_csv.columns else [c for c in pred_4a_csv.columns if "prob" in c][0]
    prob_col_4b = "prob" if "prob" in pred_4b_csv.columns else [c for c in pred_4b_csv.columns if "prob" in c][0]
    lbl_col_4a = "label" if "label" in pred_4a_csv.columns else "y_true"
    lbl_col_4b = "label" if "label" in pred_4b_csv.columns else "y_true"

    report["numerical_verification_from_csv"] = {
        "stage4a": compute_metrics(pred_4a_csv[lbl_col_4a].values, pred_4a_csv[prob_col_4a].values, 0.55),
        "stage4b": compute_metrics(pred_4b_csv[lbl_col_4b].values, pred_4b_csv[prob_col_4b].values, 0.15),
    }

    report["training_curves"] = {
        "stage4a": audit_training_curve(ROOT / "models/phase_04/stage4a_efficientnetv2s_v3/training_metrics.csv"),
        "stage4b": audit_training_curve(ROOT / "models/phase_04/stage4b_efficientnetv2s_v3/training_metrics.csv"),
    }

    out_json = REPORTS_DIR / "stage4ab_v3_scientific_verification.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {out_json}")
    print(json.dumps({
        "4a_groups": report["source_grouping_4a"]["newly_collected_physical_ids_grouping"],
        "4a_v2_exposure": report["source_grouping_4a"].get("historical_v2_exposure_of_v3_test"),
        "4b_v2_exposure": report["source_grouping_4b"].get("historical_v2_exposure_of_v3_test"),
        "4a_bg_roc": report["shortcut_audit_4a"]["background_only_70"]["roc_auc"],
        "4b_bg_roc": report["shortcut_audit_4b"]["background_only_70"]["roc_auc"],
        "4a_cal": report["stage4a_calibration"]["calibrated_test_at_val_thresh"],
    }, indent=2))


if __name__ == "__main__":
    main()
