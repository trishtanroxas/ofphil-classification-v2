"""OFPHIL — CPU-Only Investigation of EfficientNetV2-S V5 Perfect Validation Performance (Val Split ONLY).

Never accesses locked test split. Uses frozen best_model.pt on CPU (max 2 threads).
"""

from __future__ import annotations

import io
import json
import os
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageFilter
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torchvision import models, transforms

torch.set_num_threads(2)

ROOT = Path(".")
MANIFEST = ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_direct_raw_jpeg95_v5_optionC2/manifest_optionC2_direct_raw_q95_v5.csv"
CKPT_PATH = ROOT / "models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v5_direct_q95_20ep/best_model.pt"
OUT_DIR = ROOT / "reports/pipeline_1/efficientnetv2s_v5_perfect_val_investigation"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NORM = transforms.Compose([
    transforms.Resize((384, 384)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def perturb_image(img: Image.Image, mode: str) -> Image.Image:
    if mode == "baseline":
        return img
    if mode == "center_crop_70pct":
        w, h = img.size
        dw, dh = int(w * 0.15), int(h * 0.15)
        return img.crop((dw, dh, w - dw, h - dh))
    if mode == "heavy_blur_sigma3":
        return img.filter(ImageFilter.GaussianBlur(radius=3.0))
    if mode == "grayscale":
        return img.convert("L").convert("RGB")
    if mode == "jpeg_q35":
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=35)
        buf.seek(0)
        return Image.open(buf).convert("RGB")
    if mode == "downscale_64x64":
        return img.resize((64, 64), Image.Resampling.BILINEAR).resize((384, 384), Image.Resampling.BILINEAR)
    return img


def eval_mode(model: nn.Module, val_df: pd.DataFrame, mode: str) -> Dict[str, Any]:
    logits_all, probs_all, preds_all, labels_all = [], [], [], []
    with torch.no_grad():
        for _, row in val_df.iterrows():
            im = Image.open(ROOT / str(row["image_path"])).convert("RGB")
            im = perturb_image(im, mode)
            x = NORM(im).unsqueeze(0)
            logit = float(model(x).squeeze().item())
            prob = float(1.0 / (1.0 + np.exp(-np.clip(logit, -50, 50))))
            logits_all.append(logit)
            probs_all.append(prob)
            preds_all.append(1 if prob >= 0.5 else 0)
            labels_all.append(int(row["label"]))

    y = np.array(labels_all)
    p = np.array(preds_all)
    pr = np.array(probs_all)
    tn, fp, fn, tp = confusion_matrix(y, p, labels=[0, 1]).ravel()
    return {
        "mode": mode,
        "acc": round(float(accuracy_score(y, p)), 4),
        "prec": round(float(precision_score(y, p, zero_division=0)), 4),
        "rec": round(float(recall_score(y, p, zero_division=0)), 4),
        "f1": round(float(f1_score(y, p, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y, pr)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "logit_auth_mean": round(float(np.mean([l for l, lab in zip(logits_all, labels_all) if lab == 0])), 3),
        "logit_manip_mean": round(float(np.mean([l for l, lab in zip(logits_all, labels_all) if lab == 1])), 3),
        "raw": (logits_all, probs_all, preds_all),
    }


def main() -> None:
    df = pd.read_csv(MANIFEST)
    val_df = df[(df["optC2_split"] == "val") & (df["conservative_val_eligible"] == True)].reset_index(drop=True)

    # 1. Load frozen checkpoint
    ckpt = torch.load(CKPT_PATH, map_location="cpu", weights_only=False)
    model = models.efficientnet_v2_s(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model.load_state_dict(ckpt["state_dict"], strict=True)
    model.eval()

    # 2. Baseline + shortcut ablation probes on val split ONLY
    ablation_summary = {}
    for mode in ("baseline", "center_crop_70pct", "heavy_blur_sigma3", "grayscale", "jpeg_q35", "downscale_64x64"):
        res = eval_mode(model, val_df, mode)
        if mode == "baseline":
            logits, probs, preds = res.pop("raw")
            out_pred = val_df[["file_name", "image_path", "raw_source_path", "document_category", "acquisition_modality", "label"]].copy()
            out_pred["logit"] = [round(x, 5) for x in logits]
            out_pred["prob"] = [round(x, 6) for x in probs]
            out_pred["pred"] = preds
            out_pred.to_csv(OUT_DIR / "val_raw_predictions.csv", index=False)
        else:
            res.pop("raw")
        ablation_summary[mode] = res

    # 3. Actual manipulated & authentic raw_source_path folder composition (entire dataset)
    def folder_bucket(p: str) -> str:
        parts = str(p).replace("\\", "/").split("/")
        return "/".join(parts[:4]) if len(parts) >= 4 else str(p)

    df["raw_folder_prefix"] = df["raw_source_path"].apply(folder_bucket)
    comp_by_label = pd.crosstab(df["raw_folder_prefix"], df["label"]).to_dict()
    cat_by_label = pd.crosstab(df["document_category"], df["label"]).to_dict()

    summary = {
        "ckpt_epoch": ckpt.get("epoch"),
        "ckpt_val_macro_f1": ckpt.get("val_macro_f1"),
        "val_count": len(val_df),
        "ablation_probes_val_only": ablation_summary,
        "raw_folder_composition_by_label": comp_by_label,
        "category_composition_by_label": cat_by_label,
    }
    (OUT_DIR / "investigation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("INVESTIGATION_COMPLETE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
