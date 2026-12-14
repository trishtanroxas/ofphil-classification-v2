"""Regenerate PaddleOCR Chapter 4 Figures (300 DPI PNG, Consistent with ResNet-50 Style).

Generates ONLY the 3 requested figures from actual recorded logs and verified locked-test metrics:
1. paddleocr_training_loss.png (Fine-tuned Printed Recognition Model, 30 epochs, Epoch 4 marked)
2. paddleocr_validation_exact_match_accuracy.png (Fine-tuned Printed Recognition Model, 30 epochs, Epoch 4 marked)
3. paddleocr_overall_text_recognition_performance.png (Combined Locked Test n=1,561: CER, WER, Norm Char Acc, Exact Match Acc)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports/chapter_4/PADDLEOCR_REVISED_FIGURES_300DPI"
OUT_DIR.mkdir(parents=True, exist_ok=True)

LOG_PATH = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log"
VERIF_PATH = ROOT / "reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_ocr_frozen_verification.json"

NAVY = "#1B365D"
CORAL = "#C85A53"
TEAL = "#2E86AB"
SAGE = "#3D7A5A"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.titlesize": 11.5,
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.2,
})


def main() -> None:
    txt = LOG_PATH.read_text(encoding="utf-8", errors="ignore")
    ep_loss, ep_acc = {}, {}
    for line in txt.splitlines():
        m = re.search(r"epoch:\s*\[(\d+)/\d+\].*?loss:\s*([0-9.]+)", line)
        if m:
            ep_loss[int(m.group(1))] = float(m.group(2))
        m2 = re.search(r"cur metric.*?acc:\s*([0-9.]+)", line)
        if m2 and ep_loss:
            ep_acc[max(ep_loss.keys())] = float(m2.group(1)) * 100.0

    epochs = sorted(ep_loss.keys())
    losses = [ep_loss[e] for e in epochs]
    accs = [ep_acc[e] for e in epochs]

    # 1. PaddleOCR Training Loss (Fine-Tuned Printed Recognition Model)
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)
    ax.plot(epochs, losses, color=NAVY, linestyle="-", marker="o", markersize=4.2, linewidth=2.0, label="Training Loss (CTC)")
    ax.axvline(4, color=CORAL, linestyle="--", linewidth=1.6, label="Selected Checkpoint (Epoch 4)")
    ax.scatter([4], [ep_loss[4]], color=CORAL, s=65, zorder=5)
    ax.annotate(f"Epoch 4\n({ep_loss[4]:.2f})", xy=(4, ep_loss[4]), xytext=(6.2, ep_loss[4] + 0.35),
                arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.1), fontsize=8.8, fontweight="bold", color=CORAL)
    ax.set_title("PaddleOCR Training Loss\n(Fine-Tuned Printed Recognition Model)", fontweight="bold", pad=10)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("CTC Training Loss")
    ax.set_xticks(range(1, max(epochs) + 1, 3))
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", loc="upper right")
    plt.tight_layout()
    p1 = OUT_DIR / "paddleocr_training_loss.png"
    plt.savefig(p1, dpi=300)
    plt.close()

    # 2. PaddleOCR Validation Exact Match Accuracy (Fine-Tuned Printed Recognition Model)
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)
    ax.plot(epochs, accs, color=TEAL, linestyle="-", marker="s", markersize=4.2, linewidth=2.0, label="Validation Exact Match Accuracy")
    ax.axvline(4, color=CORAL, linestyle="--", linewidth=1.6, label=f"Selected Checkpoint (Epoch 4: {ep_acc[4]:.2f}%)")
    ax.scatter([4], [ep_acc[4]], color=CORAL, s=65, zorder=5)
    ax.annotate(f"Epoch 4\n({ep_acc[4]:.2f}%)", xy=(4, ep_acc[4]), xytext=(6.5, ep_acc[4] + 0.3),
                arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.1), fontsize=8.8, fontweight="bold", color=CORAL)
    ax.set_title("PaddleOCR Validation Exact Match Accuracy\n(Fine-Tuned Printed Recognition Model)", fontweight="bold", pad=10)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Exact Match Accuracy (%)")
    ax.set_xticks(range(1, max(epochs) + 1, 3))
    ax.set_ylim(min(accs) - 1.5, max(accs) + 1.8)
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", loc="lower right")
    plt.tight_layout()
    p2 = OUT_DIR / "paddleocr_validation_exact_match_accuracy.png"
    plt.savefig(p2, dpi=300)
    plt.close()

    # 3. PaddleOCR Overall Text Recognition Performance (Combined Locked Test n = 1,561)
    verif = json.loads(VERIF_PATH.read_text(encoding="utf-8"))
    comb = verif["locked_test_aggregated_metrics"]["combined_1561"]
    labels = [
        "Character Error\nRate (CER)\n(Lower is Better)",
        "Word Error\nRate (WER)\n(Lower is Better)",
        "Normalized\nCharacter Accuracy\n(Higher is Better)",
        "Exact Match\nAccuracy\n(Higher is Better)",
    ]
    vals = [
        comb["norm_cer"] * 100.0,
        comb["norm_wer"] * 100.0,
        comb["norm_char_acc"] * 100.0,
        comb["norm_exact_match"] * 100.0,
    ]
    colors = [CORAL, "#D9822B", NAVY, SAGE]

    fig, ax = plt.subplots(figsize=(8.0, 4.8), dpi=300)
    bars = ax.bar(labels, vals, color=colors, width=0.55, edgecolor="#334155", linewidth=0.7)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2.0, v + 1.8, f"{v:.2f}%", ha="center", va="bottom", fontsize=10, fontweight="bold", color="#1E293B")
    ax.set_ylim(0, 102)
    ax.set_ylabel("Percentage (%)")
    ax.set_title("PaddleOCR Overall Text Recognition Performance\n(Combined Locked Test Set, n = 1,561: 1,478 Printed + 83 Handwritten)", fontweight="bold", pad=10)
    ax.grid(axis="y", linestyle=":", alpha=0.55)
    plt.tight_layout()
    p3 = OUT_DIR / "paddleocr_overall_text_recognition_performance.png"
    plt.savefig(p3, dpi=300)
    plt.close()

    print("GENERATED:", p1)
    print("GENERATED:", p2)
    print("GENERATED:", p3)


if __name__ == "__main__":
    main()
