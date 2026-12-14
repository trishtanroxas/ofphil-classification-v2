"""Read-Only Validation Diagnostic Audit for Corrective EfficientNetV2-S (V1 vs V2).

- Evaluates ONLY the `val` split (n=132). Strictly NEVER accesses `test` for optimization!
- Breaks down V1 and V2 validation errors by document category and manipulation type.
- Computes exact pixel-difference manipulation region area (%) between matched pairs
  to quantify how much localized detail is lost under 384x384 resizing.
- Generates Grad-CAM visualizations for representative TP, TN, FN, FP validation cases.
"""
from __future__ import annotations

import json
from pathlib import Path
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, roc_auc_score, confusion_matrix
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = ROOT / "experiments/efficientnetv2s_corrective_manipulation"
DIAG_DIR = EXP_DIR / "diagnostics"
DIAG_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST = EXP_DIR / "corrective_manifest.csv"
V1_CKPT = EXP_DIR / "best_corrective_efficientnetv2s.pt"
V2_CKPT = EXP_DIR / "best_corrective_efficientnetv2s_opt.pt"


def build_model(ckpt_path: Path, device: torch.device) -> nn.Module:
    m = models.efficientnet_v2_s(weights=None)
    in_f = m.classifier[1].in_features
    m.classifier[1] = nn.Linear(in_f, 2)
    sd = torch.load(ckpt_path, map_location=device, weights_only=False)
    if isinstance(sd, dict) and "model_state_dict" in sd:
        sd = sd["model_state_dict"]
    m.load_state_dict(sd, strict=False)
    m.to(device).eval()
    return m


def compute_gradcam(model: nn.Module, x: torch.Tensor) -> np.ndarray:
    acts, grads = [], []
    target_layer = model.features[-1]
    h1 = target_layer.register_forward_hook(lambda m, i, o: acts.append(o.detach()))
    h2 = target_layer.register_full_backward_hook(lambda m, gi, go: grads.append(go[0].detach()))
    model.zero_grad()
    out = model(x)
    out[:, 1].squeeze().backward()
    h1.remove(); h2.remove()
    w = grads[0].mean(dim=(2, 3), keepdim=True)
    cam = torch.relu((w * acts[0]).sum(dim=1, keepdim=True))
    cam = cam.squeeze().cpu().numpy()
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    return cam


def main() -> None:
    df = pd.read_csv(MANIFEST)
    # 1. Source-document separation audit (read-only)
    splits_src = {s: set(df.loc[df["split"] == s, "source_doc_id"].astype(str)) for s in df["split"].unique()}
    df["image_path"] = df["img_rel_path"].apply(lambda p: str(ROOT / p))
    df["manip_base"] = df["manipulation_type"].astype(str).str.split("(").str[0]
    overlaps = {
        "train_val": len(splits_src.get("train", set()) & splits_src.get("val", set())),
        "train_test": len(splits_src.get("train", set()) & splits_src.get("test", set())),
        "val_test": len(splits_src.get("val", set()) & splits_src.get("test", set())),
    }

    val_df = df[df["split"] == "val"].copy().reset_index(drop=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tf = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    # Compute pair pixel-diff area (%) for val manipulated docs
    orig_map = val_df[val_df["label"] == 0].set_index("source_doc_id")["image_path"].to_dict()
    diff_areas, res_list = [], []
    for _, r in val_df.iterrows():
        im = Image.open(r["image_path"]).convert("RGB")
        res_list.append((im.width, im.height))
        if int(r["label"]) == 1 and r["source_doc_id"] in orig_map:
            im0 = Image.open(orig_map[r["source_doc_id"]]).convert("RGB").resize((im.width, im.height))
            d = np.abs(np.asarray(im, dtype=np.int16) - np.asarray(im0, dtype=np.int16)).max(axis=2)
            area_pct = float((d > 15).mean() * 100.0)
            diff_areas.append(area_pct)
        else:
            diff_areas.append(0.0)
    val_df["orig_w"] = [x[0] for x in res_list]
    val_df["orig_h"] = [x[1] for x in res_list]
    val_df["manip_area_pct"] = diff_areas

    results = {"source_overlaps": overlaps, "val_n": len(val_df), "val_median_res": [int(np.median(val_df["orig_w"])), int(np.median(val_df["orig_h"]))]}
    for tag, ckpt in [("v1", V1_CKPT), ("v2", V2_CKPT)]:
        model = build_model(ckpt, device)
        probs = []
        with torch.no_grad():
            for p in val_df["image_path"]:
                x = tf(Image.open(p).convert("RGB")).unsqueeze(0).to(device)
                probs.append(float(torch.softmax(model(x), dim=1)[0, 1].item()))
        val_df[f"{tag}_prob"] = probs
        val_df[f"{tag}_pred"] = (val_df[f"{tag}_prob"] >= 0.50).astype(int)
        y = val_df["label"].values
        yp = val_df[f"{tag}_pred"].values
        tn, fp, fn, tp = confusion_matrix(y, yp, labels=[0, 1]).ravel()
        by_cat = {}
        for cat, g in val_df.groupby("category"):
            by_cat[str(cat)] = {
                "n": int(len(g)),
                "acc": round(float(accuracy_score(g["label"], g[f"{tag}_pred"])), 4),
                "fn": int(((g["label"] == 1) & (g[f"{tag}_pred"] == 0)).sum()),
                "fp": int(((g["label"] == 0) & (g[f"{tag}_pred"] == 1)).sum()),
            }
        by_mtype = {}
        if "manip_base" in val_df.columns:
            for mt, g in val_df[val_df["label"] == 1].groupby("manip_base"):
                by_mtype[str(mt)] = {
                    "n": int(len(g)),
                    "recall": round(float((g[f"{tag}_pred"] == 1).mean()), 4),
                    "fn": int((g[f"{tag}_pred"] == 0).sum()),
                    "median_area_pct": round(float(g["manip_area_pct"].median()), 2),
                }
        results[tag] = {
            "val_acc": round(float(accuracy_score(y, yp)), 4),
            "val_auc": round(float(roc_auc_score(y, val_df[f"{tag}_prob"])), 4),
            "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "by_category": by_cat,
            "by_manipulation_type": by_mtype,
        }

    # Area comparison: V2 TP vs V2 FN
    v2_tp = val_df[(val_df["label"] == 1) & (val_df["v2_pred"] == 1)]["manip_area_pct"]
    v2_fn = val_df[(val_df["label"] == 1) & (val_df["v2_pred"] == 0)]["manip_area_pct"]
    results["v2_area_tp_median_pct"] = round(float(v2_tp.median()), 2) if len(v2_tp) else None
    results["v2_area_fn_median_pct"] = round(float(v2_fn.median()), 2) if len(v2_fn) else None

    # Grad-CAM on 4 representative V2 val cases (TP, TN, FN, FP)
    v2_model = build_model(V2_CKPT, device)
    cases = []
    for title, cond in [
        ("TP (Correct Manipulated)", (val_df["label"] == 1) & (val_df["v2_pred"] == 1)),
        ("TN (Correct Unaltered)", (val_df["label"] == 0) & (val_df["v2_pred"] == 0)),
        ("FN (Missed Manipulation)", (val_df["label"] == 1) & (val_df["v2_pred"] == 0)),
        ("FP (False Alarm)", (val_df["label"] == 0) & (val_df["v2_pred"] == 1)),
    ]:
        sub = val_df[cond]
        if len(sub) > 0:
            cases.append((title, sub.iloc[0]))

    if cases:
        fig, axes = plt.subplots(1, len(cases), figsize=(4.2 * len(cases), 4.2), dpi=220)
        if len(cases) == 1:
            axes = [axes]
        for ax, (title, r) in zip(axes, cases):
            im = Image.open(r["image_path"]).convert("RGB").resize((384, 384))
            x = tf(im).unsqueeze(0).to(device).requires_grad_(True)
            cam = compute_gradcam(v2_model, x)
            cam_r = cv2.resize(cam, (384, 384))
            heat = cv2.applyColorMap(np.uint8(255 * cam_r), cv2.COLORMAP_JET)[:, :, ::-1]
            overlay = (0.60 * np.asarray(im) + 0.40 * heat).astype(np.uint8)
            ax.imshow(overlay)
            ax.set_title(f"{title}\n{r['category']} | P={r['v2_prob']:.2f} | Area={r['manip_area_pct']:.1f}%", fontsize=8.5)
            ax.axis("off")
        plt.tight_layout()
        plt.savefig(DIAG_DIR / "gradcam_val_errors.png", dpi=220)
        plt.close()

    val_df.to_csv(DIAG_DIR / "val_v1_v2_predictions.csv", index=False)
    (DIAG_DIR / "val_diagnostic_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
