"""
OFPHIL — Critical Stage 4A & Stage 4B Scientific Integrity, Source-Grouping,
Dataset Bias, Background Shortcut-Learning, and Calibration Audit.
Read-only: does NOT modify raw images, annotations, or locked checkpoints.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from scipy.optimize import minimize_scalar
from sklearn.metrics import accuracy_score, average_precision_score, brier_score_loss, roc_auc_score
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[4]


def hamming64(h1: str, h2: str) -> int:
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        m = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if m.sum() > 0:
            ece += (m.sum() / max(1, n)) * abs(float(y_true[m].mean()) - float(y_prob[m].mean()))
    return round(float(ece), 5)


def load_model(ckpt_path: Path, device: torch.device) -> nn.Module:
    model = models.efficientnet_v2_s(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))
    return model.to(device).eval()


@torch.no_grad()
def predict_logits(model: nn.Module, df: pd.DataFrame, device: torch.device, mode: str = "original") -> np.ndarray:
    tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    logits_out = []
    for _, row in df.iterrows():
        p = PROJECT_ROOT / str(row["image_path"])
        img = Image.open(p).convert("RGB")
        arr = np.array(img)
        h, w = arr.shape[:2]
        if mode == "center_crop":
            # Remove outer 15% border (hands, tables, background margins)
            my, mx = int(h * 0.15), int(w * 0.15)
            arr = arr[my : max(my + 8, h - my), mx : max(mx + 8, w - mx)]
            img = Image.fromarray(arr)
        elif mode == "background_only":
            # Mask out center 70% document area, leaving ONLY outer 15% background/border
            my, mx = int(h * 0.15), int(w * 0.15)
            masked = arr.copy()
            masked[my : h - my, mx : w - mx] = 128
            img = Image.fromarray(masked)
        x = tfm(img).unsqueeze(0).to(device)
        lg = float(model(x).squeeze().cpu().item())
        logits_out.append(0.0 if not np.isfinite(lg) else lg)
    return np.asarray(logits_out, dtype=np.float64)


def audit_stage(stage: str, device: torch.device) -> Dict[str, Any]:
    manifest_p = PROJECT_ROOT / "data" / "processed" / "authenticity" / f"{stage}_v2" / "manifest_locked.csv"
    ckpt_p = PROJECT_ROOT / "models" / "phase_04" / f"{stage}_efficientnetv2s_v2" / "best_model.pt"
    df = pd.read_csv(manifest_p)

    # 1. Cross-split near-duplicate (dHash Hamming <= 10) check
    tr_df = df[df["split"] == "train"]
    ev_df = df[df["split"].isin(["val", "test"])]
    near_cross = 0
    for _, er in ev_df.iterrows():
        eh = str(er["dhash64"])
        for _, tr in tr_df.iterrows():
            if hamming64(eh, str(tr["dhash64"])) <= 10:
                near_cross += 1
                break

    # 2. Dataset bias distribution (resolution, file size, border saturation)
    bias_stats = {}
    for cls_val, cls_name in ((0, "AUTHENTIC"), (1, "MANIPULATED")):
        sub = df[df["label"] == cls_val]
        widths, heights, kb_sizes, border_stds = [], [], [], []
        for _, r in sub.iterrows():
            p = PROJECT_ROOT / str(r["image_path"])
            kb_sizes.append(p.stat().st_size / 1024.0)
            im = cv2.imread(str(p))
            if im is not None:
                h, w = im.shape[:2]
                widths.append(w)
                heights.append(h)
                m = max(4, int(min(h, w) * 0.10))
                border = np.concatenate([im[:m, :].reshape(-1, 3), im[-m:, :].reshape(-1, 3)], axis=0)
                border_stds.append(float(border.std()))
        bias_stats[cls_name] = {
            "count": len(sub),
            "median_width": int(np.median(widths)) if widths else 0,
            "median_height": int(np.median(heights)) if heights else 0,
            "median_kb": round(float(np.median(kb_sizes)), 1) if kb_sizes else 0.0,
            "median_border_std": round(float(np.median(border_stds)), 2) if border_stds else 0.0,
            "extensions": sub["file_name"].apply(lambda s: Path(str(s)).suffix.lower()).value_counts().to_dict(),
        }

    # 3. Shortcut-learning diagnostic + Validation-only Temperature Scaling
    model = load_model(ckpt_p, device)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)
    y_val = df_val["label"].values.astype(int)
    y_test = df_test["label"].values.astype(int)

    val_logits = predict_logits(model, df_val, device, mode="original")
    # Fit temperature T on validation NLL only
    def val_nll(T: float) -> float:
        p = 1.0 / (1.0 + np.exp(-np.clip(val_logits / max(0.05, T), -30, 30)))
        eps = 1e-7
        return float(-np.mean(y_val * np.log(p + eps) + (1 - y_val) * np.log(1 - p + eps)))
    opt_T = float(minimize_scalar(val_nll, bounds=(0.1, 5.0), method="bounded").x)

    shortcut_results = {}
    for mode in ("original", "center_crop", "background_only"):
        lg = predict_logits(model, df_test, device, mode=mode)
        probs = 1.0 / (1.0 + np.exp(-np.clip(lg, -30, 30)))
        probs_cal = 1.0 / (1.0 + np.exp(-np.clip(lg / opt_T, -30, 30)))
        shortcut_results[mode] = {
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "pr_auc": round(float(average_precision_score(y_test, probs)), 4),
            "acc_05": round(float(accuracy_score(y_test, (probs >= 0.5).astype(int))), 4),
            "ece_raw": compute_ece(y_test, probs),
            "ece_temp_scaled": compute_ece(y_test, probs_cal),
            "brier_raw": round(float(brier_score_loss(y_test, probs)), 5),
            "brier_temp_scaled": round(float(brier_score_loss(y_test, probs_cal)), 5),
        }

    return {
        "stage": stage,
        "total_images": len(df),
        "reported_unique_groups": int(df["group_id"].nunique()),
        "cross_split_dhash_near_dups_hamming_le_10": near_cross,
        "bias_stats": bias_stats,
        "val_temperature_T": round(opt_T, 4),
        "shortcut_diagnostic": shortcut_results,
    }


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    res_4a = audit_stage("stage4a", device)
    res_4b = audit_stage("stage4b", device)
    out = {"stage4a": res_4a, "stage4b": res_4b}
    out_json = PROJECT_ROOT / "reports" / "stage4ab_scientific_integrity_audit.json"
    out_json.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
