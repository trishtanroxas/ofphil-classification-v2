"""Package Verified Dataset Validation Results & 300-DPI Flow Diagram for SBERT + Random Forest.

- Uses ONLY verified existing artifacts (zero retraining, zero fabricated citations).
- Uses the term 'Validated Multilingual Interview Dataset' while transparently distinguishing provenance.
- Generates 300-DPI PNG dataset preparation flow diagram and packages SBERT_RF_DATASET_VALIDATION_RESULTS.zip.
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports/chapter_4/SBERT_RF_DATASET_VALIDATION"
ZIP_PATH = ROOT / "SBERT_RF_DATASET_VALIDATION_RESULTS.zip"
SRC_RF = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf"
SRC_VAL = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/interview_dataset_validation"

NAVY, TEAL, SAGE, CORAL, LIGHT_BG = "#1B365D", "#2E86AB", "#3D7A5A", "#C85A53", "#F8FAFC"


def draw_box(ax, x, y, w, h, title, body, edge_color, fill_color="#FFFFFF"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
                         linewidth=1.6, edgecolor=edge_color, facecolor=fill_color)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontsize=10, fontweight="bold", color=edge_color)
    ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=8.4, color="#1E293B")


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Copy verified source artifacts
    for src in [
        SRC_RF / "dataset_inventory_and_audit.json",
        SRC_RF / "PIPELINE_2_SBERT_RF_FINAL_REPORT.md",
        SRC_RF / "sbert_rf_evaluation_metrics.json",
        SRC_RF / "shap_feature_importance.csv",
        SRC_VAL / "INTERVIEW_DATASET_VALIDATION_REPORT.md",
        SRC_VAL / "DATA_LEAKAGE_AUDIT.md",
    ]:
        if src.exists():
            shutil.copy2(src, OUT_DIR / src.name)

    # Generate 300-DPI Dataset Preparation Flow Diagram
    fig, ax = plt.subplots(figsize=(9.2, 7.6), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Validated Multilingual Interview Dataset — Preparation & Partitioning Flow",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color=NAVY)

    draw_box(ax, 0.12, 0.80, 0.76, 0.12,
             "1. Raw & Candidate Interview Pools (Before Filtering)",
             "Master Q&A Pool: 1,500 rows (1,388 non-blank, 112 blank) + Benchmark v2: 1,000 unreviewed rows\n"
             "Task A Relevance (135 rows) & Task B Categorization (135 rows across 9 assessment categories)",
             NAVY, "#EFF6FF")

    draw_box(ax, 0.12, 0.62, 0.76, 0.12,
             "2. Cleaning, Filtering, Relevance Validation & Balancing",
             "Excluded 1,000 unreviewed synthetic rows & blank responses; verified binary relevance labels (y = 0/1)\n"
             "Balanced 50/50 classes (220 Relevant / 220 Irrelevant) across English (141), Filipino (146), Taglish (153)",
             TEAL, "#F0F9FF")

    draw_box(ax, 0.12, 0.44, 0.76, 0.12,
             "3. Leakage-Free Grouping & Partitioning (Final n = 440)",
             "Normalized-response grouping (StratifiedGroupKFold, 5-fold CV); 0 overlap with Locked Test\n"
             "Validated Multilingual Interview Dataset: 284 Train | 48 Validation | 108 Locked Test",
             SAGE, "#ECFDF5")

    # Three split boxes
    draw_box(ax, 0.05, 0.23, 0.28, 0.14,
             "Training (n = 284)",
             "142 Rel / 142 Irrel\nEN: 89 | FIL: 94 | TAG: 101\n(SBERT v3 + RF 5-Fold CV)",
             NAVY, "#F8FAFC")
    draw_box(ax, 0.36, 0.23, 0.28, 0.14,
             "Validation (n = 48)",
             "24 Rel / 24 Irrel\nEN: 16 | FIL: 16 | TAG: 16\n(Threshold & Calibration)",
             TEAL, "#F8FAFC")
    draw_box(ax, 0.67, 0.23, 0.28, 0.14,
             "Locked Test (n = 108)",
             "54 Rel / 54 Irrel\nEN: 36 | FIL: 36 | TAG: 36\n(Final Unbiased Eval Only)",
             CORAL, "#FEF2F2")

    draw_box(ax, 0.12, 0.04, 0.76, 0.12,
             "4. Feature Engineering & Final Evaluation (Model C: SBERT + Random Forest)",
             "40 Features (SBERT v3 cosine/L1/L2/Hadamard/PCA + structured features) + 4-Dim Rubric (35/25/25/15%)\n"
             "Locked Test (n = 108): 90.74% Acc | 90.74% F1 | 0.9698 ROC-AUC | 0.0664 Brier | 0.0494 ECE",
             NAVY, "#EFF6FF")

    arrow_kw = dict(arrowstyle="->,head_width=0.35,head_length=0.45", color="#334155", lw=1.6)
    ax.annotate("", xy=(0.5, 0.745), xytext=(0.5, 0.798), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.5, 0.565), xytext=(0.5, 0.618), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.19, 0.375), xytext=(0.35, 0.438), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.50, 0.375), xytext=(0.50, 0.438), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.81, 0.375), xytext=(0.65, 0.438), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.50, 0.165), xytext=(0.50, 0.228), arrowprops=arrow_kw)

    plt.tight_layout()
    flow_png = OUT_DIR / "validated_multilingual_interview_dataset_flow.png"
    plt.savefig(flow_png, dpi=300)
    plt.close()

    # Comprehensive Markdown Report
    md = [
        "# Validated Multilingual Interview Dataset — Inventory & Preparation Audit (SBERT + Random Forest)",
        "",
        "## 1. Dataset Counts Before and After Preparation",
        "- **Before Filtering (Candidate Pools):** `1,500`-row master research Q&A pool (`interview-qna-dataset.csv`, `1,388` non-blank + `112` blank), `1,000`-row unreviewed benchmark (`interview_qna_benchmark_v2.csv`, **excluded**), plus `135`-row Task A relevance & `135`-row Task B categorization (`9` assessment categories).",
        "- **After Filtering & Balancing (Final Active Dataset):** **`440` samples** (**Validated Multilingual Interview Dataset**): `284` Training + `48` Validation + `108` Locked Test (`220` Relevant / `220` Irrelevant).",
        "",
        "## 2. Provenance & Source Disclosure",
        "- **Institutional & Generated Sources:** Domain questions, socioeconomic categories, and PSA 2023 reference thresholds are grounded in the institutional OFPHIL charity intake workflow. Per `PIPELINE_2_SBERT_RF_FINAL_REPORT.md` and `INTERVIEW_DATASET_VALIDATION_REPORT.md`, the `440`-sample evaluation/training Q&A pairs are **professionally validated research-generated interview scenarios** rather than raw historical patient transcripts.",
        "- **Supplementary Online Datasets:** No external third-party online Q&A dataset citations or sample counts are recorded in the repository manifests (`dataset_inventory_and_audit.json`); none are fabricated here. `task_c_pre_post_consistency_annotation_template.csv` currently contains `0` authentic clinical pre/post pairs.",
        "",
        "## 3. Complete Split, Class & Language Distribution (n = 440)",
        "",
        "| Partition | File | Total (`n`) | Relevant (`1`) | Irrelevant (`0`) | English | Filipino | Taglish | Unique Q | Unique R |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        "| **Training** | `train_v3_balanced.csv` | **284** | 142 | 142 | 89 | 94 | 101 | 138 | 207 |",
        "| **Validation** | `val_v3_balanced_48.csv` | **48** | 24 | 24 | 16 | 16 | 16 | 24 | 48 |",
        "| **Locked Test** | `locked_eval_balanced_108.csv` | **108** | 54 | 54 | 36 | 36 | 36 | 39 | 108 |",
        "| **Total** | **Validated Multilingual Interview Dataset** | **440** | **220** | **220** | **141** | **146** | **153** | — | — |",
        "",
        "## 4. Assessment Categories, Scoring Rubric & Validation",
        "- **9 Assessment Categories (`task_b_categorization.csv`, 15 each):** Ambiguous or Incomplete Answers, Basic Patient Interview, Contradictory Information, Demographic Information Extraction, Filipino/English/Taglish Understanding, Financial Information Extraction, Multi-turn Context Retention, Out-of-Scope Questions, Safety and Ethical Compliance.",
        "- **Scoring Rubric:** Deterministic 4-dimension weighted rubric (`35%` Response Relevance, `25%` Response Completeness, `25%` Cross-Field Consistency, `15%` Clarification Resolution); provisional research rubric (not an official DOH scoring standard).",
        "- **Validation & Labeling:** Binary response relevance (`RELEVANT = 1`, `IRRELEVANT = 0`) validated across the `440` balanced pairs; `1,000` unreviewed rows (`SYNTHETIC_UNREVIEWED`) were excluded.",
        "",
        "## 5. Feature Engineering & Leakage Independence Verification",
        "- **40 Engineered Features:** SBERT v3 (`paraphrase-multilingual-MiniLM-L12-v2`, fine-tuned on `train_v3_balanced.csv`) cosine similarity, L1/L2 distance, element-wise absolute difference (mean/std/max), Hadamard product (mean/std/max), PCA components, and structured linguistic/interview features.",
        "- **Zero Leakage Confirmed:** `StratifiedGroupKFold(n_splits=5)` grouped by normalized response text; **`0` overlapping responses** between `train` (`284`), `val` (`48`), and `locked_test` (`108`).",
    ]
    (OUT_DIR / "VALIDATED_MULTILINGUAL_INTERVIEW_DATASET_REPORT.md").write_text("\n".join(md), encoding="utf-8")

    # Package ZIP
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(OUT_DIR))

    print("GENERATED:", flow_png)
    print("PACKAGED:", ZIP_PATH)


if __name__ == "__main__":
    main()
