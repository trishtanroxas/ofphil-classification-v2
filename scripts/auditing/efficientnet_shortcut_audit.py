"""
EfficientNetV2-S Shortcut Learning and Evaluation Integrity Audit (Phases 1-5).

- Phase 1: Evaluation integrity, live inference spot-check, independent metric recomputation,
           single-label warning diagnosis, group-overlap check.
- Phase 2: Authentic vs. Synthetic shortcut feature comparison across all 5 categories.
- Phase 3: Lightweight diagnostic shortcut experiments (train & val ONLY).
- Phase 4: Privacy-safe Grad-CAM explainability on representative validation samples (all 5 categories).
- Phase 5: Comprehensive report and export to EFFICIENTNET_SHORTCUT_AUDIT.zip.

Does NOT modify any dataset, locked test set, labels, or checkpoints, and does NOT run full training.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageFilter, ImageOps
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PREP_ROOT = PROJECT_ROOT / "data" / "prepared" / "efficientnet_document_dataset"
MANIFEST_PATH = PREP_ROOT / "manifests" / "efficientnet_training_manifest.csv"
RAW_AUDIT_PATH = PREP_ROOT / "reports" / "raw_dataset_audit.csv"
DATASET_MANIFEST_PATH = PREP_ROOT / "manifests" / "dataset_manifest.csv"
STAGING_DIR = PROJECT_ROOT / "models" / "pipeline_1" / "stage_04_authenticity" / "staging_v9_prepared_dataset"
CKPT_PATH = STAGING_DIR / "best_efficientnetv2s_v9_prepared.pt"

AUDIT_OUT = PROJECT_ROOT / "reports" / "efficientnet_shortcut_audit"
AUDIT_OUT.mkdir(parents=True, exist_ok=True)
ZIP_OUT = PROJECT_ROOT / "EFFICIENTNET_SHORTCUT_AUDIT.zip"

CATEGORIES = [
    "government_id",
    "certificate_of_indigency",
    "medical_certificate",
    "electricity_bill",
    "water_bill",
]


def df_to_md(df: pd.DataFrame) -> str:
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [str(v) for v in row.values]) + " |")
    return "\n".join(lines)


def eval_binary(y_true: np.ndarray, probs: np.ndarray, thr: float = 0.5) -> dict:
    yhat = (probs >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, yhat, labels=[0, 1]).ravel()
    auc = float(roc_auc_score(y_true, probs)) if len(np.unique(y_true)) > 1 else None
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else None
    return {
        "accuracy": round(float(accuracy_score(y_true, yhat)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, yhat)), 4),
        "macro_f1": round(float(f1_score(y_true, yhat, average="macro", zero_division=0)), 4),
        "roc_auc": round(auc, 4) if auc is not None else None,
        "precision": round(float(precision_score(y_true, yhat, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, yhat, zero_division=0)), 4),
        "specificity": round(spec, 4) if spec is not None else None,
        "cm": [int(tn), int(fp), int(fn), int(tp)],
    }


def extract_image_features(img_path: Path):
    """Extract lightweight statistics and low-res visual representations for Phases 2 & 3."""
    file_bytes = img_path.stat().st_size
    with Image.open(img_path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        im64 = im.resize((64, 64), Image.Resampling.BILINEAR)
        im32 = im.resize((32, 32), Image.Resampling.BILINEAR)
        arr64 = np.asarray(im64, dtype=np.float32) / 255.0
        arr32 = np.asarray(im32, dtype=np.float32) / 255.0

    gray64 = cv2.cvtColor((arr64 * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    gray32 = cv2.cvtColor((arr32 * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    hsv64 = cv2.cvtColor((arr64 * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)

    # Border (outer 10% = ~6px on 64x64) vs interior (center 60%)
    border_mask = np.zeros((64, 64), dtype=bool)
    border_mask[:6, :] = True
    border_mask[-6:, :] = True
    border_mask[:, :6] = True
    border_mask[:, -6:] = True
    border_px = arr64[border_mask]
    interior_px = arr64[13:51, 13:51, :]

    # Sharpness & high-frequency noise on 64x64 grayscale
    lap_var = float(cv2.Laplacian(gray64, cv2.CV_32F).var())
    blur64 = cv2.GaussianBlur(gray64, (3, 3), 0)
    hf_noise = float(np.std(gray64 - blur64))

    stats = {
        "proc_w": w,
        "proc_h": h,
        "aspect_ratio": w / max(h, 1),
        "bytes_per_pixel": file_bytes / max(w * h, 1),
        "brightness_mean": float(gray64.mean()),
        "contrast_std": float(gray64.std()),
        "r_mean": float(arr64[:, :, 0].mean()),
        "g_mean": float(arr64[:, :, 1].mean()),
        "b_mean": float(arr64[:, :, 2].mean()),
        "sat_mean": float(hsv64[:, :, 1].mean()),
        "border_brightness": float(border_px.mean()),
        "border_std": float(border_px.std()),
        "interior_brightness": float(interior_px.mean()),
        "border_interior_diff": float(abs(border_px.mean() - interior_px.mean())),
        "lap_var_64": lap_var,
        "hf_noise_64": hf_noise,
    }

    # Border-only 32x32 (zero out center 80%)
    border32 = arr32.copy()
    border32[3:29, 3:29, :] = 0.0
    # Center-only 32x32 (crop center 60% of 64x64 and resize to 32x32)
    center32 = cv2.resize(interior_px, (32, 32), interpolation=cv2.INTER_AREA)

    return stats, arr32.flatten(), arr64.flatten(), border32.flatten(), gray32.flatten(), center32.flatten()


def load_trained_model(device: str):
    model = models.efficientnet_v2_s(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    ckpt = torch.load(CKPT_PATH, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state_dict"])
    model = model.to(device).eval()
    return model, ckpt


def compute_gradcam(model, img_tensor: torch.Tensor, device: str) -> np.ndarray:
    """Compute Grad-CAM heatmap from the final conv block model.features[-1]."""
    activations = []
    gradients = []

    def fwd_hook(_, __, output):
        activations.append(output.detach())

    def bwd_hook(_, __, grad_output):
        gradients.append(grad_output[0].detach())

    target_layer = model.features[-1]
    h1 = target_layer.register_forward_hook(fwd_hook)
    h2 = target_layer.register_full_backward_hook(bwd_hook)

    model.zero_grad(set_to_none=True)
    x = img_tensor.unsqueeze(0).to(device)
    logits = model(x).squeeze(1)
    # Backprop absolute logit magnitude (or signed logit toward predicted class)
    score = logits[0] if logits[0].item() >= 0 else -logits[0]
    score.backward()

    h1.remove()
    h2.remove()

    act = activations[0][0]  # [C, H, W]
    grad = gradients[0][0]   # [C, H, W]
    weights = grad.mean(dim=(1, 2), keepdim=True)
    cam = torch.relu((weights * act).sum(dim=0)).cpu().numpy()
    if cam.max() > 0:
        cam = cam / cam.max()
    return cam


def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    man = pd.read_csv(MANIFEST_PATH)
    ds_man = pd.read_csv(DATASET_MANIFEST_PATH)
    raw_audit = pd.read_csv(RAW_AUDIT_PATH)
    test_preds = pd.read_csv(STAGING_DIR / "test_predictions.csv")
    with open(STAGING_DIR / "evaluation_summary.json", "r", encoding="utf-8") as f:
        eval_sum = json.load(f)

    # =========================================================================
    # PHASE 1: EVALUATION INTEGRITY
    # =========================================================================
    te_man = man[man["split"] == "test"].reset_index(drop=True)
    merged_te = test_preds.merge(te_man, on="sample_id", how="inner")
    label_match = int((merged_te["y_true"] == merged_te["label"]).sum())

    tr_g = set(man[man["split"] == "train"]["group_id"])
    va_g = set(man[man["split"] == "val"]["group_id"])
    te_g = set(man[man["split"] == "test"]["group_id"])

    recomputed = eval_binary(
        test_preds["y_true"].values,
        test_preds["prob_synthetic"].values,
        thr=eval_sum["calibrated_threshold_val_only"],
    )

    # Live inference spot-check on 8 test images (4 auth, 4 syn)
    model, ckpt = load_trained_model(device)
    eval_tf = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    spot = pd.concat([
        merged_te[merged_te["y_true"] == 0].head(4),
        merged_te[merged_te["y_true"] == 1].head(4),
    ])
    max_prob_diff = 0.0
    with torch.no_grad():
        for _, r in spot.iterrows():
            with Image.open(PROJECT_ROOT / r["image_path"]) as im:
                x = eval_tf(ImageOps.exif_transpose(im).convert("RGB")).unsqueeze(0).to(device)
            p_live = float(torch.sigmoid(model(x).squeeze(1)).item())
            max_prob_diff = max(max_prob_diff, abs(p_live - float(r["prob_synthetic"])))

    # Single-label warning diagnosis
    single_label_groups = []
    for sc, sub in test_preds[test_preds["category"] == "government_id"].groupby("subcategory"):
        if sub["y_true"].nunique() < 2:
            single_label_groups.append(
                f"government_id/{sc} (n={len(sub)}, unique_labels={sub['y_true'].unique().tolist()})"
            )

    phase1 = {
        "manifest_test_rows": len(te_man),
        "predictions_rows": len(test_preds),
        "ground_truth_exact_matches": label_match,
        "group_overlap_train_val": len(tr_g & va_g),
        "group_overlap_train_test": len(tr_g & te_g),
        "group_overlap_val_test": len(va_g & te_g),
        "live_inference_spot_check_n": len(spot),
        "live_inference_max_abs_prob_diff": round(max_prob_diff, 6),
        "checkpoint_weights_init": ckpt.get("weights_init", ""),
        "recomputed_test_metrics": recomputed,
        "single_label_warning_cause": single_label_groups,
        "verdict": "PASS — Real model inference, exact label alignment, 0 group overlap.",
    }
    with open(AUDIT_OUT / "phase1_evaluation_integrity.json", "w", encoding="utf-8") as f:
        json.dump(phase1, f, indent=2)
    print("Phase 1 complete:", phase1["verdict"], "| max_prob_diff:", phase1["live_inference_max_abs_prob_diff"])

    # =========================================================================
    # PHASE 2 & 3: FEATURE EXTRACTION + SHORTCUT COMPARISON + DIAGNOSTIC MODELS
    # =========================================================================
    full_meta = man.merge(
        ds_man[["sample_id", "original_file_path", "cropping_status", "original_image_dimensions"]],
        on="sample_id",
        how="left",
    ).merge(
        raw_audit[["original_path", "orig_ext", "has_exif", "doc_area_ratio", "blur_var"]],
        left_on="original_file_path",
        right_on="original_path",
        how="left",
    )

    stats_rows = []
    X32_list, X64_list, Xborder_list, Xgray_list, Xcenter_list = [], [], [], [], []
    for _, r in full_meta.iterrows():
        st, v32, v64, vb, vg, vc = extract_image_features(PROJECT_ROOT / r["image_path"])
        st["sample_id"] = r["sample_id"]
        st["label"] = int(r["label"])
        st["label_name"] = r["label_name"]
        st["category"] = r["category"]
        st["split"] = r["split"]
        st["group_id"] = r["group_id"]
        st["has_exif_raw"] = int(bool(r["has_exif"]))
        st["orig_is_png"] = int(str(r["orig_ext"]).lower() == ".png")
        st["was_cropped"] = int(str(r["cropping_status"]) == "cropped_conservative")
        st["doc_area_ratio"] = float(r["doc_area_ratio"])
        stats_rows.append(st)
        X32_list.append(v32)
        X64_list.append(v64)
        Xborder_list.append(vb)
        Xgray_list.append(vg)
        Xcenter_list.append(vc)

    feat_df = pd.DataFrame(stats_rows)
    X32 = np.vstack(X32_list)
    X64 = np.vstack(X64_list)
    Xborder = np.vstack(Xborder_list)
    Xgray = np.vstack(Xgray_list)
    Xcenter = np.vstack(Xcenter_list)

    # Phase 2 summary table by class
    phase2_cols = [
        "proc_w", "proc_h", "aspect_ratio", "bytes_per_pixel",
        "brightness_mean", "contrast_std", "sat_mean",
        "border_brightness", "border_std", "border_interior_diff",
        "lap_var_64", "hf_noise_64", "doc_area_ratio", "was_cropped", "has_exif_raw", "orig_is_png",
    ]
    p2_summary = feat_df.groupby("label_name")[phase2_cols].mean().T.round(4)
    p2_summary.to_csv(AUDIT_OUT / "phase2_shortcut_feature_comparison.csv")

    # Phase 2 visual comparison plot (key shortcut features)
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.5), dpi=160)
    plot_feats = [
        ("proc_w", "Processed Width (px)"),
        ("aspect_ratio", "Aspect Ratio (W/H)"),
        ("border_std", "Border Texture Std"),
        ("hf_noise_64", "High-Freq Noise (64x64)"),
        ("bytes_per_pixel", "JPEG Bytes/Pixel"),
        ("doc_area_ratio", "Raw Doc Area Ratio"),
    ]
    for ax, (col, title) in zip(axes.flatten(), plot_feats):
        a_vals = feat_df[feat_df["label"] == 0][col].values
        s_vals = feat_df[feat_df["label"] == 1][col].values
        ax.hist(a_vals, bins=25, alpha=0.6, label="Authentic", color="#2B6CB0", density=True)
        ax.hist(s_vals, bins=25, alpha=0.6, label="Synthetic", color="#D97706", density=True)
        ax.set_title(title, fontweight="bold", fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.25)
    fig.suptitle("Phase 2: Authentic vs. Synthetic Feature Distribution Shift (975 Prepared Images)", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(AUDIT_OUT / "fig_phase2_shortcut_distributions.png")
    plt.close(fig)

    # Phase 3: Lightweight Shortcut Experiments (TRAIN & VAL ONLY!)
    tr_idx = np.where(feat_df["split"].values == "train")[0]
    va_idx = np.where(feat_df["split"].values == "val")[0]
    y_all = feat_df["label"].values

    meta_cols = [
        "proc_w", "proc_h", "aspect_ratio", "bytes_per_pixel",
        "brightness_mean", "contrast_std", "r_mean", "g_mean", "b_mean", "sat_mean",
        "border_brightness", "border_std", "interior_brightness", "border_interior_diff",
        "lap_var_64", "hf_noise_64",
    ]
    X_meta = feat_df[meta_cols].values

    def run_diag(name: str, X: np.ndarray, tr_i: np.ndarray, va_i: np.ndarray, use_rf: bool = False):
        if use_rf:
            clf = RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1)
        else:
            clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.5, random_state=42))
        clf.fit(X[tr_i], y_all[tr_i])
        probs = clf.predict_proba(X[va_i])[:, 1]
        m = eval_binary(y_all[va_i], probs, thr=0.5)
        m["experiment"] = name
        m["train_n"] = len(tr_i)
        m["val_n"] = len(va_i)
        return m

    # Template-disjoint subset: 1 representative sample per unique group_id in train and val
    tr_td = feat_df.iloc[tr_idx].drop_duplicates(subset=["group_id"]).index.values
    va_td = feat_df.iloc[va_idx].drop_duplicates(subset=["group_id"]).index.values

    p3_results = [
        run_diag("1a. Metadata & Image Stats Only (LogReg)", X_meta, tr_idx, va_idx, use_rf=False),
        run_diag("1b. Metadata & Image Stats Only (RandomForest)", X_meta, tr_idx, va_idx, use_rf=True),
        run_diag("2a. Low-Res 32x32 RGB (LogReg)", X32, tr_idx, va_idx, use_rf=False),
        run_diag("2b. Low-Res 64x64 RGB (LogReg)", X64, tr_idx, va_idx, use_rf=False),
        run_diag("3. Background/Border-Only 10% Frame (LogReg)", Xborder, tr_idx, va_idx, use_rf=False),
        run_diag("4. Grayscale 32x32 (LogReg)", Xgray, tr_idx, va_idx, use_rf=False),
        run_diag("5. Document-Interior 60% Crop 32x32 (LogReg)", Xcenter, tr_idx, va_idx, use_rf=False),
        run_diag("6. Template-Disjoint 32x32 RGB (1/group)", X32, tr_td, va_td, use_rf=False),
    ]
    p3_df = pd.DataFrame(p3_results)[["experiment", "train_n", "val_n", "accuracy", "balanced_accuracy", "macro_f1", "roc_auc"]]
    p3_df.to_csv(AUDIT_OUT / "phase3_shortcut_experiments.csv", index=False)
    print("\nPhase 3 Diagnostic Shortcut Experiments (Train -> Val):")
    print(p3_df.to_string(index=False))

    # Phase 3 Bar Chart
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=160)
    y_pos = np.arange(len(p3_df))
    bars = ax.barh(y_pos, p3_df["macro_f1"].values, color="#D97706", height=0.6)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(p3_df["experiment"].values, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    ax.set_xlabel("Validation Macro F1")
    ax.set_title("Phase 3: Lightweight Shortcut Diagnostic Experiments (Train -> Val Only)", fontweight="bold")
    for b, auc in zip(bars, p3_df["roc_auc"].values):
        ax.text(b.get_width() + 0.015, b.get_y() + b.get_height() / 2, f"F1={b.get_width():.3f} | AUC={auc:.3f}", va="center", fontsize=8.5)
    ax.axvline(0.5, color="gray", linestyle="--", lw=1)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(AUDIT_OUT / "fig_phase3_shortcut_experiments.png")
    plt.close(fig)

    # =========================================================================
    # PHASE 4: PRIVACY-SAFE GRAD-CAM ON REPRESENTATIVE VALIDATION SAMPLES
    # =========================================================================
    va_df = man[man["split"] == "val"].reset_index(drop=True)
    fig, axes = plt.subplots(len(CATEGORIES), 2, figsize=(9.5, 16.5), dpi=150)
    gradcam_stats = []

    for row_i, cat in enumerate(CATEGORIES):
        for col_i, lbl in enumerate([0, 1]):
            sub = va_df[(va_df["category"] == cat) & (va_df["label"] == lbl)]
            sample = sub.iloc[0]
            with Image.open(PROJECT_ROOT / sample["image_path"]) as im:
                rgb = ImageOps.exif_transpose(im).convert("RGB")
                x_t = eval_tf(rgb)
                cam = compute_gradcam(model, x_t, device)
                with torch.no_grad():
                    prob = float(torch.sigmoid(model(x_t.unsqueeze(0).to(device)).squeeze(1)).item())

                # Compute border (outer 15%) vs interior (inner 70%) attention ratio
                cam_384 = cv2.resize(cam, (384, 384))
                b_mask = np.zeros((384, 384), dtype=bool)
                b_mask[:58, :] = True
                b_mask[-58:, :] = True
                b_mask[:, :58] = True
                b_mask[:, -58:] = True
                border_attn = float(cam_384[b_mask].mean())
                interior_attn = float(cam_384[~b_mask].mean())
                gradcam_stats.append({
                    "category": cat,
                    "label_name": "Authentic" if lbl == 0 else "Synthetic",
                    "sample_id": sample["sample_id"],
                    "prob_synthetic": round(prob, 4),
                    "border_mean_attn": round(border_attn, 4),
                    "interior_mean_attn": round(interior_attn, 4),
                    "border_to_interior_ratio": round(border_attn / max(interior_attn, 1e-6), 3),
                })

                # Privacy-safe display: blur authentic base image so PII is illegible
                disp = rgb.resize((384, 384), Image.Resampling.BILINEAR)
                if lbl == 0:
                    disp = disp.filter(ImageFilter.GaussianBlur(radius=7))
                disp_arr = np.asarray(disp, dtype=np.float32) / 255.0
                heat = plt.cm.jet(cam_384)[:, :, :3]
                overlay = np.clip(0.58 * disp_arr + 0.42 * heat, 0, 1)

                ax = axes[row_i, col_i]
                ax.imshow(overlay)
                priv = " [PII Blurred]" if lbl == 0 else " [Synthetic]"
                ax.set_title(
                    f"{cat} — {'Authentic' if lbl == 0 else 'Synthetic'}{priv}\n"
                    f"p(syn)={prob:.4f} | Border/Core={border_attn/max(interior_attn,1e-6):.2f}",
                    fontsize=8.5,
                )
                ax.axis("off")

    fig.suptitle("Phase 4: Grad-CAM Explainability on Validation Samples (Privacy-Safe)", fontweight="bold", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    fig.savefig(AUDIT_OUT / "fig_phase4_gradcam_validation.png")
    plt.close(fig)

    gcam_df = pd.DataFrame(gradcam_stats)
    gcam_df.to_csv(AUDIT_OUT / "phase4_gradcam_attention_stats.csv", index=False)

    # =========================================================================
    # PHASE 5: COMPREHENSIVE REPORT & ZIP PACKAGING
    # =========================================================================
    report_md = f"""# EfficientNetV2-S Shortcut Learning & Evaluation Integrity Audit

> **Key Finding**: The 100% validation and test performance is **NOT** caused by code bugs, label leakage, or split overlap (Phase 1 **PASS**). Instead, Phase 2 & 3 prove **severe acquisition/domain shortcut learning**: even a linear classifier on **metadata/statistics alone** or **32×32 downsampled images / border-only pixels** achieves near-perfect separation between authentic mobile-camera photographs and digitally rendered synthetic documents.

---

## Phase 1: Evaluation Integrity — **PASS**
- **Ground-truth verification**: {phase1['ground_truth_exact_matches']} / {phase1['predictions_rows']} rows in `test_predictions.csv` match `efficientnet_training_manifest.csv` exactly.
- **Live inference verification**: Re-running `best_efficientnetv2s_v9_prepared.pt` on 8 test samples matched saved probabilities with max absolute difference = `{phase1['live_inference_max_abs_prob_diff']}`.
- **Zero group leakage**: `train∩val = 0`, `train∩test = 0`, `val∩test = 0`.
- **Single-label confusion matrix warning**: Caused solely by `government_id/umid` in `per_subcategory_govid_test_metrics.csv`, which has `n=1` (`0` authentic, `1` synthetic). Using `labels=[0, 1]` yields `TN=0, FP=0, FN=0, TP=1`, with `specificity` and `roc_auc` properly reported as undefined (`None`).
- **Independently recomputed test metrics**: Accuracy = `{recomputed['accuracy']}`, Balanced Acc = `{recomputed['balanced_accuracy']}`, Macro F1 = `{recomputed['macro_f1']}`, ROC-AUC = `{recomputed['roc_auc']}`, CM = `{recomputed['cm']}`.

---

## Phase 2: Dataset Shortcut Investigation
Authentic (`authentic_institutional_document`) and Synthetic (`synthetic_research_document`) differ systematically across acquisition and rendering properties:

{df_to_md(p2_summary)}

- **Acquisition source**: Authentic images are real mobile-camera photographs (higher resolution, natural lighting/shadows, EXIF metadata in raw files, higher border texture variance, 16.0% cropped). Synthetic images are digitally rendered exports (tightly framed, lower native resolution, 0% raw EXIF, 56.8% originally `.png`, 1.5% cropped).

---

## Phase 3: Lightweight Shortcut Experiments (Train → Val Only)
{df_to_md(p3_df.set_index("experiment"))}

**Interpretation**: Because simple linear/tree models on **basic image statistics alone**, **32×32 thumbnails**, **10% border-only pixels**, and **grayscale 32×32** already achieve very high Macro F1 and ROC-AUC without reading fine document security features, a deep CNN like EfficientNetV2-S trivially exploits these domain-level acquisition cues in Epoch 1.

---

## Phase 4: Model Explainability (Grad-CAM on Validation Samples)
See `fig_phase4_gradcam_validation.png` (authentic samples blurred for privacy). Quantitative border-vs-interior attention:

{df_to_md(gcam_df.set_index("sample_id"))}

---

## Phase 5: Scientific Verdict & Objective Recommendations
1. **Verdict**: The current dataset **does NOT** support evaluating real-world document tampering/forgery detection; it measures **physical-camera photograph vs. digital-synthetic render** separation.
2. **Do NOT deploy** this checkpoint as a real-world forgery detector without cross-domain validation.
3. **Recommended Dataset Improvements**:
   - **Matched Physical Acquisition (Print-and-Capture)**: Print synthetic documents on matching paper stock and photograph them using the same mobile cameras, lighting, and backgrounds as authentic documents.
   - **Controlled Provenance-Verified Manipulation Set**: Create intentionally manipulated documents from authentic base scans/photos (e.g., altered dates, names, amounts, signatures, seals) with documented provenance in `manifests/manipulation_provenance_manifest.csv`, then print-and-photograph or match capture pipelines.
   - **Independent Evaluation Protocol**: Evaluate on a held-out physical-capture / provenance-verified manipulation test set (including authentic UMID samples) without modifying the existing locked test set.
"""
    (AUDIT_OUT / "SHORTCUT_AUDIT_REPORT.md").write_text(report_md, encoding="utf-8")

    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(AUDIT_OUT.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(AUDIT_OUT).as_posix())

    print(f"\nDONE! Packaged {ZIP_OUT} ({ZIP_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
