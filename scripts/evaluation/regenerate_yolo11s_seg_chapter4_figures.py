"""Regenerate YOLO11s-Seg Chapter 4 Figures (300 DPI PNG, Consistent with ResNet-50 & PaddleOCR Style).

Generates verified figures strictly from the selected checkpoint evaluated on 113 val images (319 instances):
1. yolo11s_seg_annotation_distribution.png
2. yolo11s_seg_box_and_mask_pr_curves.png (side-by-side (a) Bounding Box and (b) Segmentation Mask)

Does NOT fabricate or mix mismatched staging training histories.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports/chapter_4/YOLO11S_SEG_REVISED_FIGURES_300DPI"
OUT_DIR.mkdir(parents=True, exist_ok=True)

VAL_LBL_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v5_combined/labels/val"
SOP2_YOLO_DIR = ROOT / "reports/chapter_4/CHAPTER4_SOP2_RESULTS/03_YOLO11S_SEG"

NAVY, TEAL, CORAL = "#1B365D", "#2E86AB", "#C85A53"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.titlesize": 11.5,
    "axes.labelsize": 10.5,
})


def main() -> None:
    # 1. Exact Annotation Distribution on the 113 validation images (319 instances)
    c = Counter()
    n_imgs = 0
    for f in VAL_LBL_DIR.glob("*.txt"):
        n_imgs += 1
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                c[int(line.split()[0])] += 1

    total = sum(c.values())
    classes = ["Signature", "Logo", "Seal or Stamp"]
    counts = [c[0], c[2], c[1]]
    colors = [NAVY, TEAL, CORAL]

    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)
    bars = ax.bar(classes, counts, color=colors, width=0.52, edgecolor="#334155", linewidth=0.7)
    for bar, cnt in zip(bars, counts):
        pct = cnt / total * 100.0
        ax.text(bar.get_x() + bar.get_width() / 2.0, cnt + 3.5, f"{cnt}\n({pct:.1f}%)",
                ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#1E293B")
    ax.set_ylim(0, max(counts) + 28)
    ax.set_ylabel("Number of Annotated Instances")
    ax.set_title(f"YOLO11s-Seg Document Element Annotation Distribution\n(Validation Set: {n_imgs} Images, {total} Annotated Instances)", fontweight="bold", pad=10)
    ax.grid(axis="y", linestyle=":", alpha=0.55)
    plt.tight_layout()
    p1 = OUT_DIR / "yolo11s_seg_annotation_distribution.png"
    plt.savefig(p1, dpi=300)
    plt.close()

    # 2. Combined Side-by-Side (a) Bounding Box and (b) Segmentation Mask PR Curves
    im_box = Image.open(SOP2_YOLO_DIR / "yolo11s_seg_boxpr_curve.png").convert("RGB")
    im_mask = Image.open(SOP2_YOLO_DIR / "yolo11s_seg_maskpr_curve.png").convert("RGB")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=300)
    ax1.imshow(im_box)
    ax1.axis("off")
    ax1.set_title("(a) Bounding Box Precision–Recall Curve\n(mAP@50 = 75.92%)", fontweight="bold", fontsize=11, pad=8)

    ax2.imshow(im_mask)
    ax2.axis("off")
    ax2.set_title("(b) Segmentation Mask Precision–Recall Curve\n(mAP@50 = 74.00%)", fontweight="bold", fontsize=11, pad=8)

    fig.suptitle("YOLO11s-Seg Precision–Recall Curves (Validation Set: 113 Images, 319 Instances)", fontweight="bold", fontsize=12.5, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    p2 = OUT_DIR / "yolo11s_seg_box_and_mask_pr_curves.png"
    plt.savefig(p2, dpi=300)
    plt.close()

    print("GENERATED:", p1)
    print("GENERATED:", p2)


if __name__ == "__main__":
    main()
