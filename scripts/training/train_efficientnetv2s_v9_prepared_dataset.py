"""
OFPHIL Pipeline 1 Stage 4 — Final EfficientNetV2-S Training Script (Prepared 975-Image Dataset).

Task Definition:
    Authentic-versus-Synthetic Supporting Document Classification
    (0 = authentic_institutional_document, 1 = synthetic_research_document).
    NOTE: This experiment evaluates authentic-versus-synthetic document classification,
    NOT provenance-verified intentional manipulation detection.

Key Integrity & Experimental Safeguards:
    - Initialization: Fresh ImageNet1K pretrained weights (EfficientNet_V2_S_Weights.IMAGENET1K_V1).
      NEVER warm-started from V6, V7, or V8 checkpoints.
    - Dataset: data/prepared/efficientnet_document_dataset/manifests/efficientnet_training_manifest.csv
      (975 images; group-aware stratified 70/15/15 split; 0 cross-split group/hash overlap).
    - Training-only positive class weight: pos_weight = 1.3423 (349 Authentic / 260 Synthetic in train)
      applied strictly to training BCEWithLogitsLoss; validation and test metrics are unweighted.
    - Best checkpoint selection: Validation Macro F1 (early stopping on Validation Macro F1).
    - Threshold calibration: Selected strictly on Validation probabilities (maximizing Validation Macro F1),
      then frozen and applied to Test.
    - Staging output: models/pipeline_1/stage_04_authenticity/staging_v9_prepared_dataset/
      (preserves all existing production checkpoints).

Documented Dataset Limitations:
    - Previous test exposure: 54 samples in the 217-sample test set appeared in V8 train (and 12 in V8 val)
      because repeated-template clusters containing pinned V8 locked_test members were moved intact to test.
      Therefore, existing V6/V7/V8 checkpoints must NOT be evaluated on this test set; this fresh IMAGENET1K_V1
      run has zero prior exposure to any test sample.
    - Authentic UMID test absence: government_id/umid authentic has 16 train / 4 val / 0 test samples
      (category-level stratification with pinned V8 locked_test IDs).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = (
    PROJECT_ROOT
    / "data"
    / "prepared"
    / "efficientnet_document_dataset"
    / "manifests"
    / "efficientnet_training_manifest.csv"
)
DEFAULT_OUT = (
    PROJECT_ROOT
    / "models"
    / "pipeline_1"
    / "stage_04_authenticity"
    / "staging_v9_prepared_dataset"
)


class PreparedDocDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform):
        self.df = df.reset_index(drop=True)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        img_path = PROJECT_ROOT / row["image_path"]
        with Image.open(img_path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            x = self.transform(im)
        y = torch.tensor(float(row["label"]), dtype=torch.float32)
        return x, y, str(row["category"]), str(row["subcategory"]), str(row["sample_id"])


def compute_metrics(y_true: np.ndarray, probs: np.ndarray, thr: float) -> dict:
    yhat = (probs >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, yhat, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    roc_auc = float(roc_auc_score(y_true, probs)) if len(np.unique(y_true)) > 1 else float("nan")
    pr_auc = float(average_precision_score(y_true, probs)) if len(np.unique(y_true)) > 1 else float("nan")
    return {
        "n": int(len(y_true)),
        "n_authentic": int((y_true == 0).sum()),
        "n_synthetic": int((y_true == 1).sum()),
        "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(y_true, yhat)), 4),
        "precision": round(float(precision_score(y_true, yhat, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, yhat, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, yhat, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, yhat, average="macro", zero_division=0)), 4),
        "specificity": round(specificity, 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, yhat)), 4),
        "roc_auc": round(roc_auc, 4) if not np.isnan(roc_auc) else None,
        "pr_auc": round(pr_auc, 4) if not np.isnan(pr_auc) else None,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def calibrate_threshold_on_val(y_val: np.ndarray, p_val: np.ndarray) -> float:
    best_thr, best_f1 = 0.5, -1.0
    for thr in np.linspace(0.05, 0.95, 91):
        yhat = (p_val >= thr).astype(int)
        mf1 = float(f1_score(y_val, yhat, average="macro", zero_division=0))
        if mf1 > best_f1:
            best_f1 = mf1
            best_thr = float(thr)
    return round(best_thr, 4)


@torch.no_grad()
def predict_loader(model, loader, device: str):
    model.eval()
    ys, probs, cats, subcats, sids = [], [], [], [], []
    criterion_eval = nn.BCEWithLogitsLoss()
    total_loss, total_n = 0.0, 0
    for x, y, c, sc, sid in loader:
        x = x.to(device)
        y_dev = y.to(device)
        with torch.amp.autocast("cuda", enabled=(device == "cuda")):
            logits = model(x).squeeze(1)
            loss = criterion_eval(logits, y_dev)
            p = torch.sigmoid(logits)
        total_loss += float(loss.item()) * len(y)
        total_n += len(y)
        ys.extend(y.numpy().astype(int).tolist())
        probs.extend(p.cpu().numpy().astype(float).tolist())
        cats.extend(list(c))
        subcats.extend(list(sc))
        sids.extend(list(sid))
    avg_loss = total_loss / max(total_n, 1)
    return avg_loss, np.array(ys, dtype=int), np.array(probs, dtype=float), cats, subcats, sids


def export_evaluation_plots(y_test: np.ndarray, p_test: np.ndarray, thr: float, history_df: pd.DataFrame, out_dir: Path):
    plt.rcParams.update({"font.size": 11, "figure.dpi": 180})

    # 1. Confusion Matrix
    yhat = (p_test >= thr).astype(int)
    cm = confusion_matrix(y_test, yhat, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Authentic (0)", "Synthetic (1)"])
    ax.set_yticklabels(["Authentic (0)", "Synthetic (1)"])
    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("True Label")
    ax.set_title(f"Test Confusion Matrix (thr={thr:.2f})", fontweight="bold")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i, j]}", ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=14, fontweight="bold")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(out_dir / "confusion_matrix_test.png")
    plt.close(fig)

    # 2. ROC Curve
    fpr, tpr, _ = roc_curve(y_test, p_test)
    auc_val = roc_auc_score(y_test, p_test)
    fig, ax = plt.subplots(figsize=(6.0, 4.8))
    ax.plot(fpr, tpr, color="#2B6CB0", lw=2, label=f"EfficientNetV2-S (AUC = {auc_val:.4f})")
    ax.plot([0, 1], [0, 1], color="gray", lw=1, linestyle="--")
    ax.set_xlabel("False Positive Rate (1 - Specificity)")
    ax.set_ylabel("True Positive Rate (Recall)")
    ax.set_title("Test ROC Curve (Authentic vs. Synthetic)", fontweight="bold")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "roc_curve_test.png")
    plt.close(fig)

    # 3. Precision-Recall Curve
    prec, rec, _ = precision_recall_curve(y_test, p_test)
    ap_val = average_precision_score(y_test, p_test)
    fig, ax = plt.subplots(figsize=(6.0, 4.8))
    ax.plot(rec, prec, color="#D97706", lw=2, label=f"EfficientNetV2-S (AP = {ap_val:.4f})")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Test Precision–Recall Curve (Authentic vs. Synthetic)", fontweight="bold")
    ax.legend(loc="lower left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "pr_curve_test.png")
    plt.close(fig)

    # 4. Training & Validation History Curves
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.2))
    axes[0].plot(history_df["epoch"], history_df["train_loss"], marker="o", label="Train Loss (weighted)")
    axes[0].plot(history_df["epoch"], history_df["val_loss"], marker="s", label="Val Loss (unweighted)")
    axes[0].set_title("Loss per Epoch", fontweight="bold")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("BCE Loss")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(history_df["epoch"], history_df["val_macro_f1"], marker="o", color="#2B6CB0", label="Val Macro F1")
    axes[1].plot(history_df["epoch"], history_df["val_balanced_accuracy"], marker="s", color="#D97706", label="Val Balanced Acc")
    axes[1].set_title("Validation Metrics per Epoch", fontweight="bold")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Score")
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "training_curves.png")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="OFPHIL EfficientNetV2-S V9 Training — Prepared 975-Image Dataset (Fresh IMAGENET1K_V1)"
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--pos-weight", type=float, default=1.3423, help="Training-only positive class weight (349/260)")
    parser.add_argument("--patience", type=int, default=4, help="Early stopping patience on Validation Macro F1")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dry-run", action="store_true", help="Verify manifest, splits, and model init without training")
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    df = pd.read_csv(args.manifest)
    tr_df = df[df["split"] == "train"].reset_index(drop=True)
    va_df = df[df["split"] == "val"].reset_index(drop=True)
    te_df = df[df["split"] == "test"].reset_index(drop=True)

    assert len(df) == 975, f"Expected 975 samples, found {len(df)}"
    assert len(set(tr_df["group_id"]) & set(va_df["group_id"])) == 0, "Leakage: train/val group overlap!"
    assert len(set(tr_df["group_id"]) & set(te_df["group_id"])) == 0, "Leakage: train/test group overlap!"
    assert len(set(va_df["group_id"]) & set(te_df["group_id"])) == 0, "Leakage: val/test group overlap!"

    print(f"Device: {device} | Manifest: {args.manifest}")
    print(f"Splits: train={len(tr_df)}, val={len(va_df)}, test={len(te_df)} | pos_weight={args.pos_weight}")

    if args.dry_run:
        # Verify 1 image per split loads cleanly and fresh IMAGENET1K_V1 architecture constructs cleanly
        for name, sub in [("train", tr_df), ("val", va_df), ("test", te_df)]:
            p = PROJECT_ROOT / sub.iloc[0]["image_path"]
            assert p.exists(), f"Missing {p}"
            with Image.open(p) as im:
                im.verify()
        print("DRY RUN PASS: Manifest, group-disjoint splits, and image loading verified. No training started.")
        return

    args.output_dir.mkdir(parents=True, exist_ok=True)

    train_tf = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=5),
        transforms.ColorJitter(brightness=0.12, contrast=0.12, saturation=0.08),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(
        PreparedDocDataset(tr_df, train_tf),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=(device == "cuda"),
    )
    va_loader = DataLoader(
        PreparedDocDataset(va_df, eval_tf),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=(device == "cuda"),
    )
    te_loader = DataLoader(
        PreparedDocDataset(te_df, eval_tf),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=(device == "cuda"),
    )

    # Fresh IMAGENET1K_V1 pretrained weights (NEVER V6/V7/V8 warm-start)
    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model = model.to(device)

    pos_w = torch.tensor([args.pos_weight], dtype=torch.float32, device=device)
    criterion_train = nn.BCEWithLogitsLoss(pos_weight=pos_w)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))

    best_val_mf1 = -1.0
    best_epoch = 0
    no_improve = 0
    best_ckpt_path = args.output_dir / "best_efficientnetv2s_v9_prepared.pt"
    history = []

    t0 = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        tr_loss_sum, tr_n = 0.0, 0
        for x, y, _, _, _ in tr_loader:
            x = x.to(device)
            y = y.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                logits = model(x).squeeze(1)
                loss = criterion_train(logits, y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            tr_loss_sum += float(loss.item()) * len(y)
            tr_n += len(y)
        scheduler.step()
        tr_loss = tr_loss_sum / max(tr_n, 1)

        val_loss, y_val, p_val, _, _, _ = predict_loader(model, va_loader, device)
        val_metrics = compute_metrics(y_val, p_val, thr=0.5)
        val_mf1 = val_metrics["macro_f1"]

        row = {
            "epoch": epoch,
            "lr": float(optimizer.param_groups[0]["lr"]),
            "train_loss": round(tr_loss, 5),
            "val_loss": round(val_loss, 5),
            "val_accuracy": val_metrics["accuracy"],
            "val_precision": val_metrics["precision"],
            "val_recall": val_metrics["recall"],
            "val_f1_score": val_metrics["f1_score"],
            "val_macro_f1": val_mf1,
            "val_specificity": val_metrics["specificity"],
            "val_balanced_accuracy": val_metrics["balanced_accuracy"],
            "val_roc_auc": val_metrics["roc_auc"],
        }
        history.append(row)
        print(
            f"Epoch {epoch:02d}/{args.epochs} | train_loss={tr_loss:.4f} | val_loss={val_loss:.4f} "
            f"| val_macro_f1={val_mf1:.4f} | val_bal_acc={val_metrics['balanced_accuracy']:.4f} "
            f"| val_auc={val_metrics['roc_auc']}"
        )

        if val_mf1 > best_val_mf1:
            best_val_mf1 = val_mf1
            best_epoch = epoch
            no_improve = 0
            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "val_macro_f1": best_val_mf1,
                    "weights_init": "EfficientNet_V2_S_Weights.IMAGENET1K_V1",
                    "pos_weight": args.pos_weight,
                    "seed": args.seed,
                },
                best_ckpt_path,
            )
        else:
            no_improve += 1
            if no_improve >= args.patience:
                print(f"Early stopping triggered at epoch {epoch} (best epoch {best_epoch}, val_macro_f1={best_val_mf1:.4f})")
                break

    history_df = pd.DataFrame(history)
    history_df.to_csv(args.output_dir / "training_history.csv", index=False)
    with open(args.output_dir / "training_history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    # Load best checkpoint and calibrate threshold strictly on validation set
    ckpt = torch.load(best_ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state_dict"])

    _, y_val, p_val, _, _, _ = predict_loader(model, va_loader, device)
    cal_thr = calibrate_threshold_on_val(y_val, p_val)
    val_final = compute_metrics(y_val, p_val, thr=cal_thr)

    _, y_test, p_test, c_test, sc_test, sid_test = predict_loader(model, te_loader, device)
    test_final = compute_metrics(y_test, p_test, thr=cal_thr)

    # Save test predictions
    pred_df = pd.DataFrame({
        "sample_id": sid_test,
        "category": c_test,
        "subcategory": sc_test,
        "y_true": y_test,
        "prob_synthetic": p_test,
        "y_pred": (p_test >= cal_thr).astype(int),
    })
    pred_df.to_csv(args.output_dir / "test_predictions.csv", index=False)

    # Per-category test performance
    cat_rows = []
    for cat, sub in pred_df.groupby("category"):
        m = compute_metrics(sub["y_true"].values, sub["prob_synthetic"].values, thr=cal_thr)
        m["category"] = cat
        cat_rows.append(m)
    cat_df = pd.DataFrame(cat_rows)
    cat_df.to_csv(args.output_dir / "per_category_test_metrics.csv", index=False)

    # Per-subcategory Government ID test performance
    gov_rows = []
    gov_sub = pred_df[pred_df["category"] == "government_id"]
    for sc, sub in gov_sub.groupby("subcategory"):
        m = compute_metrics(sub["y_true"].values, sub["prob_synthetic"].values, thr=cal_thr)
        m["subcategory"] = sc
        gov_rows.append(m)
    pd.DataFrame(gov_rows).to_csv(args.output_dir / "per_subcategory_govid_test_metrics.csv", index=False)

    export_evaluation_plots(y_test, p_test, cal_thr, history_df, args.output_dir)

    summary = {
        "task_definition": "authentic_versus_synthetic_document_classification",
        "not_manipulation_detection_note": (
            "Evaluates authentic_institutional_document (0) vs synthetic_research_document (1); "
            "not provenance-verified intentional manipulation detection."
        ),
        "weights_initialization": "EfficientNet_V2_S_Weights.IMAGENET1K_V1 (fresh, no V6/V7/V8 warm-start)",
        "manifest": str(args.manifest),
        "seed": args.seed,
        "pos_weight_train_only": args.pos_weight,
        "best_epoch": best_epoch,
        "calibrated_threshold_val_only": cal_thr,
        "elapsed_seconds": round(time.time() - t0, 1),
        "val_metrics_calibrated": val_final,
        "test_metrics_calibrated": test_final,
        "per_category_test_metrics": cat_rows,
        "documented_limitations": {
            "previous_test_exposure": (
                "54 samples in the 217-sample test set appeared in V8 train (and 12 in V8 val) due to "
                "template-cluster grouping with pinned V8 locked_test members. Existing V6/V7/V8 checkpoints "
                "must NOT be evaluated on this test set; this fresh IMAGENET1K_V1 run has zero prior exposure."
            ),
            "authentic_umid_test_absence": (
                "government_id/umid authentic has 16 train, 4 val, and 0 test samples under category-level "
                "stratification with pinned V8 locked_test IDs."
            ),
        },
    }
    with open(args.output_dir / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== FINAL TEST EVALUATION (Calibrated Threshold from Val Only) ===")
    print(json.dumps(test_final, indent=2))
    print(f"All artifacts saved to: {args.output_dir}")


if __name__ == "__main__":
    main()
