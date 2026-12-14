"""Regenerate Combined 300-DPI Thesis Learning Curves from Actual Recorded Training Histories.

- Retains all actual epoch values verbatim (no smoothing, no interpolation, no fabrication).
- Two distinguishable lines (navy solid + circle markers for Training; coral dashed + square markers for Validation).
- Outputs 300-DPI PNG figures into reports/chapter_4/COMBINED_LEARNING_CURVES_300DPI/.
"""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports/chapter_4/COMBINED_LEARNING_CURVES_300DPI"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#1B365D"
CORAL = "#C85A53"
TEAL = "#2E86AB"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.titlesize": 12,
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
})


def plot_pair(
    epochs: pd.Series,
    tr_vals: pd.Series,
    va_vals: pd.Series,
    title: str,
    ylabel: str,
    out_path: Path,
    tr_label: str = "Training",
    va_label: str = "Validation",
    is_pct: bool = False,
) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)
    tr_y = tr_vals * 100.0 if (is_pct and tr_vals.max() <= 1.05) else tr_vals
    va_y = va_vals * 100.0 if (is_pct and va_vals.max() <= 1.05) else va_vals

    ax.plot(epochs, tr_y, color=NAVY, linestyle="-", marker="o", markersize=4.5, linewidth=2.0, label=tr_label)
    ax.plot(epochs, va_y, color=CORAL, linestyle="--", marker="s", markersize=4.5, linewidth=2.0, label=va_label)

    ax.set_title(title, fontweight="bold", pad=10)
    ax.set_xlabel("Epoch")
    ax.set_ylabel(ylabel)
    ax.set_xticks(list(epochs)[:: max(1, len(epochs) // 10)])
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def main() -> None:
    generated = []

    # 1. ResNet-50 (Document Classification — final_v3, 20 epochs)
    r50 = pd.read_csv(ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/training_metrics.csv")
    p1 = OUT_DIR / "resnet50_training_and_validation_loss.png"
    p2 = OUT_DIR / "resnet50_training_and_validation_accuracy.png"
    plot_pair(r50["epoch"], r50["train_loss"], r50["val_loss"], "ResNet-50 Training and Validation Loss", "Cross-Entropy Loss", p1)
    plot_pair(r50["epoch"], r50["train_acc"], r50["val_acc"], "ResNet-50 Training and Validation Accuracy", "Accuracy (%)", p2, is_pct=True)
    generated.extend([p1, p2])

    # 2. EfficientNetV2-S Stage 4B (Supporting Documents — v4, 30 epochs)
    s4b = pd.read_csv(ROOT / "models/pipeline_1/stage_04_authenticity_assessment/supporting_documents/stage4b_efficientnetv2s_v4/training_metrics.csv")
    p3 = OUT_DIR / "efficientnetv2s_stage4b_training_and_validation_loss.png"
    p4 = OUT_DIR / "efficientnetv2s_stage4b_training_and_validation_accuracy.png"
    plot_pair(s4b["epoch"], s4b["train_loss"], s4b["val_loss"], "EfficientNetV2-S (Stage 4B) Training and Validation Loss", "Loss", p3)
    plot_pair(s4b["epoch"], s4b["train_acc"], s4b["val_acc"], "EfficientNetV2-S (Stage 4B) Training and Validation Accuracy", "Accuracy (%)", p4, is_pct=True)
    generated.extend([p3, p4])

    # 3. EfficientNetV2-S Stage 4A (Government ID — v3, 12 epochs; loss has both train & val)
    s4a = pd.read_csv(ROOT / "models/pipeline_1/stage_04_authenticity_assessment/government_id/stage4a_efficientnetv2s_v3/training_metrics.csv")
    p5 = OUT_DIR / "efficientnetv2s_stage4a_training_and_validation_loss.png"
    plot_pair(s4a["epoch"], s4a["train_loss"], s4a["val_loss"], "EfficientNetV2-S (Stage 4A Gov ID) Training and Validation Loss", "Loss", p5)
    generated.append(p5)

    # 4. EfficientNetV2-S Revised Authentic-vs-Synthetic (15 epochs)
    rev = pd.read_csv(ROOT / "experiments/efficientnetv2s_revised_dataset/training_run/training_history.csv")
    p6 = OUT_DIR / "efficientnetv2s_revised_training_and_validation_loss.png"
    p7 = OUT_DIR / "efficientnetv2s_revised_training_and_validation_accuracy.png"
    plot_pair(rev["epoch"], rev["train_loss"], rev["val_loss"], "EfficientNetV2-S (Revised Dataset) Training and Validation Loss", "Loss", p6)
    plot_pair(rev["epoch"], rev["train_acc"], rev["val_acc"], "EfficientNetV2-S (Revised Dataset) Training and Validation Accuracy", "Accuracy (%)", p7, is_pct=True)
    generated.extend([p6, p7])

    # 5. YOLO11s-Seg (Element Localization — v7 boosted, 4 epochs recorded)
    yolo = pd.read_csv(ROOT / "models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v7_boosted_p2_clahe-2/results.csv")
    yolo.columns = [c.strip() for c in yolo.columns]
    if "val/box_loss" in yolo.columns and "train/box_loss" in yolo.columns:
        p8 = OUT_DIR / "yolo11s_seg_training_and_validation_box_loss.png"
        plot_pair(yolo["epoch"], yolo["train/box_loss"], yolo["val/box_loss"], "YOLO11s-Seg Training and Validation Box Loss", "Box Loss", p8)
        generated.append(p8)
    if "metrics/mAP50(B)" in yolo.columns and "metrics/mAP50(M)" in yolo.columns:
        p9 = OUT_DIR / "yolo11s_seg_validation_map50_box_and_mask.png"
        plot_pair(
            yolo["epoch"], yolo["metrics/mAP50(B)"], yolo["metrics/mAP50(M)"],
            "YOLO11s-Seg Validation mAP@50 (Box vs. Mask)", "mAP@50 (%)", p9,
            tr_label="Box mAP@50", va_label="Mask mAP@50", is_pct=True,
        )
        generated.append(p9)

    for p in generated:
        print("GENERATED:", p)


if __name__ == "__main__":
    main()
