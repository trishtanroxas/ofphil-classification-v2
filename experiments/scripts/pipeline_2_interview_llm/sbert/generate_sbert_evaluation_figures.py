"""Generate 300-DPI SBERT Dataset & Evaluation Figures from Verified Artifacts."""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
DATA_DIR = ROOT / "data/processed/pipeline_2_sbert"
REP_DIR = ROOT / "experiments/reports/pipeline_2/sbert"
FIG_DIR = REP_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 300, "font.size": 10})


def main() -> None:
    df = pd.read_csv(DATA_DIR / "task_a_relevance.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    df["split"].value_counts().plot(kind="bar", ax=ax1, color="#1f77b4", title="SBERT Dataset Split Distribution")
    df["language"].value_counts().plot(kind="bar", ax=ax2, color="#2ca02c", title="SBERT Language Distribution")
    ax1.grid(axis="y", alpha=0.3); ax2.grid(axis="y", alpha=0.3)
    plt.tight_layout(); plt.savefig(FIG_DIR / "01_sbert_split_and_language_distribution.png", dpi=300); plt.close(fig)

    df_b = pd.read_csv(DATA_DIR / "task_b_categorization.csv")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    df_b["category_label"].value_counts().plot(kind="barh", ax=ax, color="#ff7f0e", title="SBERT Response Category Distribution")
    ax.invert_yaxis(); ax.grid(axis="x", alpha=0.3)
    plt.tight_layout(); plt.savefig(FIG_DIR / "02_sbert_category_distribution.png", dpi=300); plt.close(fig)
    print(f"Saved 300-DPI figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
