"""
Validation-Only Evaluation & Fusion Comparison:
Corrective V1 vs. Corrective V2 vs. Patch-Based vs. Combined Fusion.

- Strictly evaluates on the 132-sample validation split ONLY (locked test set untouched).
- Zero retraining, zero dataset modification, zero checkpoint overwriting.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = ROOT / "experiments/efficientnetv2s_corrective_manipulation"
PATCH_DIR = EXP_DIR / "patch_and_combined"
VAL_V1_V2_CSV = EXP_DIR / "diagnostics/val_v1_v2_predictions.csv"
PATCH_MANIFEST = PATCH_DIR / "native_patch_manifest.csv"
PATCH_CKPT = PATCH_DIR / "best_patch_efficientnetv2s.pt"
OUT_JSON = PATCH_DIR / "val_v1_v2_patch_fusion_comparison.json"


class ValPatchDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tfm):
        self.df = df.reset_index(drop=True)
        self.tfm = tfm

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        r = self.df.iloc[idx]
        with Image.open(ROOT / r["img_rel_path"]) as im:
            crop = im.convert("RGB").crop((int(r["x1"]), int(r["y1"]), int(r["x2"]), int(r["y2"])))
            x = self.tfm(crop)
        return x, str(r["sample_id"])


def best_val_metrics(y_true: np.ndarray, probs: np.ndarray) -> dict:
    best_thr, best_f1 = 0.50, -1.0
    for thr in np.linspace(0.05, 0.95, 91):
        f1 = float(f1_score(y_true, (probs >= thr).astype(int), zero_division=0))
        if f1 > best_f1:
            best_f1, best_thr = f1, float(thr)
    pred = (probs >= best_thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "val_threshold": round(best_thr, 3),
        "accuracy": round(float(accuracy_score(y_true, pred)), 4),
        "precision": round(float(precision_score(y_true, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    v12 = pd.read_csv(VAL_V1_V2_CSV)
    pm = pd.read_csv(PATCH_MANIFEST)
    val_pm = pm[pm["split"] == "val"].copy().reset_index(drop=True)

    # Load best patch-based checkpoint
    model = models.efficientnet_v2_s(weights=None)
    model.classifier = nn.Sequential(nn.Dropout(p=0.3, inplace=True), nn.Linear(model.classifier[1].in_features, 2))
    sd = torch.load(PATCH_CKPT, map_location=device, weights_only=True)
    if isinstance(sd, dict) and "model_state_dict" in sd:
        sd = sd["model_state_dict"]
    model.load_state_dict(sd)
    model = model.to(device).eval()

    tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    loader = DataLoader(ValPatchDataset(val_pm, tfm), batch_size=16, shuffle=False, num_workers=0)

    sids, p_probs = [], []
    with torch.inference_mode():
        for x, sid in loader:
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                pr = torch.softmax(model(x.to(device)), dim=1)[:, 1].cpu().numpy()
            sids.extend(list(sid))
            p_probs.extend(pr.tolist())

    pdf = pd.DataFrame({"sample_id": sids, "patch_prob": p_probs})
    agg = pdf.groupby("sample_id")["patch_prob"].agg(
        patch_max="max",
        patch_top2=lambda s: float(np.sort(s.values)[-min(2, len(s)):].mean()),
        patch_mean="mean",
    ).reset_index()

    merged = v12.merge(agg, on="sample_id", how="inner")
    y_true = merged["label"].values.astype(int)

    # Identify probability columns in val_v1_v2_predictions.csv
    v1_col = [c for c in merged.columns if "v1" in c.lower() and "prob" in c.lower()][0]
    v2_col = [c for c in merged.columns if "v2" in c.lower() and "prob" in c.lower()][0]
    p_v1 = merged[v1_col].values.astype(float)
    p_v2 = merged[v2_col].values.astype(float)

    # Pick best patch aggregation strictly on validation ROC-AUC
    agg_aucs = {k: float(roc_auc_score(y_true, merged[k].values)) for k in ["patch_max", "patch_top2", "patch_mean"]}
    best_agg_key = max(agg_aucs, key=agg_aucs.get)
    p_patch = merged[best_agg_key].values.astype(float)

    # Tune fusion alpha strictly on validation ROC-AUC (with V2 full-image & V1 full-image)
    best_alpha, best_f_auc, best_full_name = 1.0, -1.0, "V2"
    best_p_fused = p_v2
    for full_name, p_full in [("V1", p_v1), ("V2", p_v2)]:
        for alpha in np.linspace(0.0, 1.0, 21):
            pf = alpha * p_full + (1.0 - alpha) * p_patch
            auc = float(roc_auc_score(y_true, pf))
            if auc > best_f_auc:
                best_f_auc = auc
                best_alpha = round(float(alpha), 2)
                best_full_name = full_name
                best_p_fused = pf

    results = {
        "val_n": int(len(merged)),
        "locked_test_touched": False,
        "patch_aggregation_aucs": {k: round(v, 4) for k, v in agg_aucs.items()},
        "selected_patch_aggregation": best_agg_key,
        "selected_fusion": f"{best_alpha}*Full({best_full_name}) + {round(1.0-best_alpha,2)}*Patch({best_agg_key})",
        "models": {
            "Corrective_V1": best_val_metrics(y_true, p_v1),
            "Corrective_V2": best_val_metrics(y_true, p_v2),
            "Patch_Based": best_val_metrics(y_true, p_patch),
            "Combined_Fusion": best_val_metrics(y_true, best_p_fused),
        },
    }
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
