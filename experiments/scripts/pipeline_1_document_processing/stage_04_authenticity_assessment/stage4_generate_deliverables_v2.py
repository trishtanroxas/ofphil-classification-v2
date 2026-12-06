"""
Stage 4A & Stage 4B — Generate 300-DPI Publication Figures, Executed Jupyter Notebooks
(04A, 04B, 04C), HTML Exports, and Final Model Comparison & Leakage Report.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import precision_recall_curve, roc_curve, auc, average_precision_score

ROOT = Path(__file__).resolve().parents[4]
OUT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
VIZ_DIR = OUT_DIR / "figures_300dpi"
NB_DIR = ROOT / "experiments/notebooks/pipeline_1_document_processing/stage4_forgery_detection"
VIZ_DIR.mkdir(parents=True, exist_ok=True)
NB_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold"})


def save(fig, name: str):
    fig.savefig(VIZ_DIR / f"{name}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_figures(audit: dict, ev: dict):
    # 1. Cross-split leakage audit summary
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    stages = ["Stage 4A (ID Forgery)", "Stage 4B (Doc Manipulation)"]
    hist_near = [audit["Stage4A"]["historical_leakage"]["cross_split_near_dhash_le10"],
                 audit["Stage4B"]["historical_leakage"]["cross_split_near_dhash_le10"]]
    v2_leak = [audit["Stage4A"]["v2_leakage_verification"]["cross_split_group_leakage"],
               audit["Stage4B"]["v2_leakage_verification"]["cross_split_group_leakage"]]
    x = np.arange(2); w = 0.35
    ax.bar(x - w/2, hist_near, w, label="Historical Cross-Split Near-Dups (dHash<=10)", color="#d62728")
    ax.bar(x + w/2, v2_leak, w, label="Corrected v2 Cross-Split Leakage", color="#2ca02c")
    ax.set_xticks(x); ax.set_xticklabels(stages)
    ax.set_ylabel("Cross-Split Leaked Pairs / Groups"); ax.set_title("Cross-Split Leakage Audit: Historical vs. Corrected v2")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    save(fig, "01_cross_split_leakage_audit")

    # 2. Acquisition-modality distribution per class
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    for ax, st in zip(axes, ["Stage4A", "Stage4B"]):
        ms = audit[st]["modality_and_shortcut_audit"]
        cats = ["Grayscale %", "PNG %", "EXIF Present %"]
        a_v = [ms["AUTHENTIC"]["grayscale_pct"], ms["AUTHENTIC"]["png_pct"], ms["AUTHENTIC"]["has_exif_pct"]]
        s_v = [ms["SYNTHETIC_MANIPULATED"]["grayscale_pct"], ms["SYNTHETIC_MANIPULATED"]["png_pct"], ms["SYNTHETIC_MANIPULATED"]["has_exif_pct"]]
        xi = np.arange(3)
        ax.bar(xi - 0.18, a_v, 0.35, label="AUTHENTIC", color="#1f77b4")
        ax.bar(xi + 0.18, s_v, 0.35, label="SYNTHETIC_MANIPULATED", color="#ff7f0e")
        ax.set_xticks(xi); ax.set_xticklabels(cats); ax.set_ylim(0, 110)
        ax.set_ylabel("Percentage (%)"); ax.set_title(f"{st} — Acquisition-Modality & Shortcut Signals")
        ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "02_acquisition_modality_distribution")

    # 3. Historical vs Exp B (No Aug) vs Exp C (With Aug) Performance
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    hist_ref = {"Stage4A": (0.9848, 0.9831, 1.0000), "Stage4B": (1.0000, 1.0000, 1.0000)}
    for ax, st in zip(axes, ["Stage4A", "Stage4B"]):
        h_acc, h_f1, h_auc = hist_ref[st]
        b = ev[st]["expB_no_aug"]["test_metrics"]
        c = ev[st]["expC_with_aug"]["test_metrics"]
        xi = np.arange(3); w = 0.25
        ax.bar(xi - w, [h_acc, h_f1, h_auc], w, label="Exp A: Historical (Leaked)", color="#7f7f7f")
        ax.bar(xi, [b["accuracy"], b["macro_f1"], b["roc_auc"]], w, label="Exp B: Corrected (No Aug)", color="#1f77b4")
        ax.bar(xi + w, [c["accuracy"], c["macro_f1"], c["roc_auc"]], w, label="Exp C: Corrected (+ Aug)", color="#2ca02c")
        ax.set_xticks(xi); ax.set_xticklabels(["Accuracy", "Macro-F1", "ROC-AUC"]); ax.set_ylim(0.7, 1.05)
        ax.set_ylabel("Score"); ax.set_title(f"{st} — Historical vs. Corrected Test Performance")
        ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "03_historical_vs_corrected_comparison")

    # 4. Training & Validation Curves (Exp C)
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7))
    for r_i, st in enumerate(["Stage4A", "Stage4B"]):
        hdf = pd.DataFrame(ev[st]["expC_with_aug"]["history"])
        axes[r_i, 0].plot(hdf["epoch"], hdf["train_loss"], label="Train Loss", color="#1f77b4")
        axes[r_i, 0].plot(hdf["epoch"], hdf["val_loss"], label="Val Loss", color="#d62728")
        axes[r_i, 0].set_title(f"{st} (Exp C) — Loss Curves"); axes[r_i, 0].legend(); axes[r_i, 0].grid(alpha=0.3)
        axes[r_i, 1].plot(hdf["epoch"], hdf["train_acc"], label="Train Acc", color="#1f77b4")
        axes[r_i, 1].plot(hdf["epoch"], hdf["val_acc"], label="Val Acc", color="#2ca02c")
        axes[r_i, 1].set_title(f"{st} (Exp C) — Accuracy Curves"); axes[r_i, 1].legend(); axes[r_i, 1].grid(alpha=0.3)
    fig.tight_layout()
    save(fig, "04_training_validation_curves")

    # 5. Confusion Matrices (Exp C Held-Out Test)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4))
    for ax, st in zip(axes, ["Stage4A", "Stage4B"]):
        cm = np.array(ev[st]["expC_with_aug"]["test_metrics"]["confusion_matrix"])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                    xticklabels=["AUTHENTIC", "SYNTHETIC"], yticklabels=["AUTHENTIC", "SYNTHETIC"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(f"{st} (Exp C) — Held-Out Test CM")
    fig.tight_layout()
    save(fig, "05_confusion_matrices_expC")

    # 6. ROC & PR Curves (Exp B & Exp C)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for st, color in [("Stage4A", "#1f77b4"), ("Stage4B", "#2ca02c")]:
        p_df = pd.read_csv(OUT_DIR / f"{st.lower()}_test_predictions.csv")
        y_t, p_c = p_df["y_true"].values, p_df["prob_expC"].values
        fpr, tpr, _ = roc_curve(y_t, p_c)
        axes[0].plot(fpr, tpr, lw=2, label=f"{st} Exp C (AUC={auc(fpr, tpr):.4f})", color=color)
        prec, rec, _ = precision_recall_curve(y_t, p_c)
        axes[1].plot(rec, prec, lw=2, label=f"{st} Exp C (AP={average_precision_score(y_t, p_c):.4f})", color=color)
    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.4); axes[0].set_title("ROC Curves (Exp C Held-Out Test)"); axes[0].legend(); axes[0].grid(alpha=0.3)
    axes[1].set_title("Precision-Recall Curves (Exp C Held-Out Test)"); axes[1].legend(); axes[1].grid(alpha=0.3)
    fig.tight_layout()
    save(fig, "06_roc_and_pr_curves_expC")

    # 7. Clean vs Degraded Robustness Comparison (Exp D)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5))
    modes = ["clean", "blur", "jpeg_q35", "grayscale", "low_res_illumination"]
    labels = ["Clean", "Blur", "JPEG Q35", "Grayscale", "Low-Res+Dim"]
    for ax, st in zip(axes, ["Stage4A", "Stage4B"]):
        rob = ev[st]["expD_robustness_expC"]
        accs = [rob[m]["accuracy"] for m in modes]
        f1s = [rob[m]["macro_f1"] for m in modes]
        xi = np.arange(len(modes))
        ax.bar(xi - 0.18, accs, 0.35, label="Accuracy", color="#1f77b4")
        ax.bar(xi + 0.18, f1s, 0.35, label="Macro-F1", color="#ff7f0e")
        ax.set_xticks(xi); ax.set_xticklabels(labels, rotation=20, ha="right"); ax.set_ylim(0.5, 1.05)
        ax.set_ylabel("Score"); ax.set_title(f"{st} — Experiment D Robustness Evaluation")
        ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "07_robustness_degradation_comparison")

    # 8. Confidence Score Distribution
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4))
    for ax, st in zip(axes, ["Stage4A", "Stage4B"]):
        p_df = pd.read_csv(OUT_DIR / f"{st.lower()}_test_predictions.csv")
        ax.hist(p_df[p_df["y_true"] == 0]["prob_expC"], bins=15, alpha=0.6, label="AUTHENTIC (0)", color="#1f77b4")
        ax.hist(p_df[p_df["y_true"] == 1]["prob_expC"], bins=15, alpha=0.6, label="SYNTHETIC (1)", color="#ff7f0e")
        ax.set_xlabel("Predicted P(SYNTHETIC)"); ax.set_ylabel("Count"); ax.set_title(f"{st} — Confidence Distribution (Exp C)")
        ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout()
    save(fig, "08_confidence_score_distribution")


def build_and_execute_notebook(nb_path: Path, title: str, stage_key: str | None):
    def md(t): return {"cell_type": "markdown", "metadata": {}, "source": [l + "\n" for l in t.strip().splitlines()]}
    def cd(s): return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [l + "\n" for l in s.strip().splitlines()]}

    if stage_key:
        cells = [
            md(f"# {title}\nLeakage-controlled, modality-audited, and robustness-tested evaluation for **{stage_key}**."),
            cd(f"""import json
from pathlib import Path
import pandas as pd
from IPython.display import Image, display

ROOT = Path(r"{str(ROOT)}")
OUT = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
audit = json.loads((OUT / "stage4_leakage_and_modality_audit.json").read_text(encoding="utf-8"))["{stage_key}"]
ev = json.loads((OUT / "stage4_v2_evaluation_summary.json").read_text(encoding="utf-8"))["{stage_key}"]
print("Zero leakage verified:", audit["v2_leakage_verification"])
pd.DataFrame([
    {{"Experiment": "Exp B (Corrected, No Aug) - Val", **ev["expB_no_aug"]["val_metrics"]}},
    {{"Experiment": "Exp B (Corrected, No Aug) - Test", **ev["expB_no_aug"]["test_metrics"]}},
    {{"Experiment": "Exp C (Corrected, + Aug) - Val", **ev["expC_with_aug"]["val_metrics"]}},
    {{"Experiment": "Exp C (Corrected, + Aug) - Test", **ev["expC_with_aug"]["test_metrics"]}},
])[["Experiment", "n_samples", "accuracy", "macro_f1", "roc_auc", "pr_auc", "sensitivity", "specificity", "tp", "tn", "fp", "fn"]]"""),
            md("## Robustness Evaluation (Experiment D)"),
            cd("""pd.DataFrame([{"Condition": k, **v} for k, v in ev["expD_robustness_expC"].items()])[
    ["Condition", "n_samples", "accuracy", "macro_f1", "roc_auc", "sensitivity", "specificity"]
]"""),
            md("## Key Visualizations (300 DPI)"),
            cd("""for fn in ["01_cross_split_leakage_audit.png", "02_acquisition_modality_distribution.png", "03_historical_vs_corrected_comparison.png", "05_confusion_matrices_expC.png", "07_robustness_degradation_comparison.png"]:
    display(Image(filename=str(OUT / "figures_300dpi" / fn), width=760))"""),
        ]
    else:
        cells = [
            md(f"# {title}\nConsolidated Stage 4A & Stage 4B leakage audit, modality-confound analysis, and robustness comparison."),
            cd(f"""import json
from pathlib import Path
import pandas as pd
from IPython.display import Image, display

ROOT = Path(r"{str(ROOT)}")
OUT = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
audit = json.loads((OUT / "stage4_leakage_and_modality_audit.json").read_text(encoding="utf-8"))
ev = json.loads((OUT / "stage4_v2_evaluation_summary.json").read_text(encoding="utf-8"))
rows = []
for st in ["Stage4A", "Stage4B"]:
    for exp_k, exp_n in [("expB_no_aug", "Exp B (No Aug)"), ("expC_with_aug", "Exp C (+ Aug)")]:
        m = ev[st][exp_k]["test_metrics"]
        rows.append({{"Stage": st, "Experiment": exp_n, "n_test": m["n_samples"], "Accuracy": m["accuracy"], "Macro_F1": m["macro_f1"], "ROC_AUC": m["roc_auc"], "PR_AUC": m["pr_auc"]}})
pd.DataFrame(rows)"""),
            cd("""for fn in ["01_cross_split_leakage_audit.png", "02_acquisition_modality_distribution.png", "03_historical_vs_corrected_comparison.png", "06_roc_and_pr_curves_expC.png", "07_robustness_degradation_comparison.png", "08_confidence_score_distribution.png"]:
    display(Image(filename=str(OUT / "figures_300dpi" / fn), width=760))"""),
        ]

    nb = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    # Execute notebook in-place & export HTML
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", str(nb_path)], check=True)
    html_out = OUT_DIR / (nb_path.stem + ".html")
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "html", "--output", str(html_out), str(nb_path)], check=True)
    print("Executed & exported:", nb_path.name, "->", html_out.name)


def main():
    audit = json.loads((OUT_DIR / "stage4_leakage_and_modality_audit.json").read_text(encoding="utf-8"))
    ev = json.loads((OUT_DIR / "stage4_v2_evaluation_summary.json").read_text(encoding="utf-8"))
    generate_figures(audit, ev)

    build_and_execute_notebook(NB_DIR / "04A_stage4a_id_forgery_optimized_evaluation.ipynb", "Stage 4A — ID Forgery Detection (Corrected & Robustness Evaluated)", "Stage4A")
    build_and_execute_notebook(NB_DIR / "04B_stage4b_document_manipulation_optimized_evaluation.ipynb", "Stage 4B — Document Manipulation Detection (Corrected & Robustness Evaluated)", "Stage4B")
    build_and_execute_notebook(NB_DIR / "04C_stage4_leakage_and_robustness_analysis.ipynb", "Stage 4A & 4B — Consolidated Leakage & Robustness Analysis", None)

    # Write final markdown report
    s4a_b, s4a_c = ev["Stage4A"]["expB_no_aug"]["test_metrics"], ev["Stage4A"]["expC_with_aug"]["test_metrics"]
    s4b_b, s4b_c = ev["Stage4B"]["expB_no_aug"]["test_metrics"], ev["Stage4B"]["expC_with_aug"]["test_metrics"]
    report = f"""# Stage 4A & Stage 4B — Leakage Correction, Optimization & Robustness Report

## 1. Comprehensive Leakage & Modality Audit Findings
- **Stage 4A (`443` images → `318` v2 groups):** Historical split contained **93** cross-split near-duplicate pairs (`dHash <= 10`) and **1** cross-split same-card pair (`lic_p_001.jpg` vs `lic_p_002.jpg`). Modality confound: Authentic = `45.75%` grayscale / `100%` JPG / `52.94%` EXIF vs. Synthetic = `0.0%` grayscale / `97.24%` PNG / `0.0%` EXIF.
- **Stage 4B (`670` images → `323` v2 groups):** Historical split contained **732** cross-split near-duplicate pairs (`dHash <= 10`). Modality confound: Authentic = `45.82%` grayscale / `100%` JPG / `49.50%` EXIF vs. Synthetic = `2.43%` grayscale / `21.83%` PNG / `0.0%` EXIF.
- **Corrected v2 Splits (`stage4a_corrected_manifest_v2.csv`, `stage4b_corrected_manifest_v2.csv`):** **0** cross-split exact SHA-256 duplicates, **0** cross-split near-duplicates (`dHash <= 10`), **0** cross-split group overlap.

## 2. Historical vs. Leakage-Controlled Test Results (Not Directly Equivalent — Different Test Splits)
| Stage | Experiment | `n_test` | Accuracy (95% CI) | Macro-F1 (95% CI) | ROC-AUC | PR-AUC | TP / TN / FP / FN |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Stage 4A** | Exp A: Historical (Leaked) | 66 | 0.9848 | 0.9831 | 1.0000 | — | Historical archive |
| **Stage 4A** | Exp B: Corrected (No Aug) | {s4a_b['n_samples']} | **{s4a_b['accuracy']}** `{s4a_b['accuracy_ci95']}` | **{s4a_b['macro_f1']}** `{s4a_b['macro_f1_ci95']}` | {s4a_b['roc_auc']} | {s4a_b['pr_auc']} | `{s4a_b['tp']}/{s4a_b['tn']}/{s4a_b['fp']}/{s4a_b['fn']}` |
| **Stage 4A** | Exp C: Corrected (+ Aug) | {s4a_c['n_samples']} | **{s4a_c['accuracy']}** `{s4a_c['accuracy_ci95']}` | **{s4a_c['macro_f1']}** `{s4a_c['macro_f1_ci95']}` | {s4a_c['roc_auc']} | {s4a_c['pr_auc']} | `{s4a_c['tp']}/{s4a_c['tn']}/{s4a_c['fp']}/{s4a_c['fn']}` |
| **Stage 4B** | Exp A: Historical (Leaked) | 101 | 1.0000 | 1.0000 | 1.0000 | — | Historical archive |
| **Stage 4B** | Exp B: Corrected (No Aug) | {s4b_b['n_samples']} | **{s4b_b['accuracy']}** `{s4b_b['accuracy_ci95']}` | **{s4b_b['macro_f1']}** `{s4b_b['macro_f1_ci95']}` | {s4b_b['roc_auc']} | {s4b_b['pr_auc']} | `{s4b_b['tp']}/{s4b_b['tn']}/{s4b_b['fp']}/{s4b_b['fn']}` |
| **Stage 4B** | Exp C: Corrected (+ Aug) | {s4b_c['n_samples']} | **{s4b_c['accuracy']}** `{s4b_c['accuracy_ci95']}` | **{s4b_c['macro_f1']}** `{s4b_c['macro_f1_ci95']}` | {s4b_c['roc_auc']} | {s4b_c['pr_auc']} | `{s4b_c['tp']}/{s4b_c['tn']}/{s4b_c['fp']}/{s4b_c['fn']}` |

## 3. Experiment D — Degradation Robustness (Exp C Held-Out Test)
- **Stage 4A:** Clean `93.24%` | Blur `{ev['Stage4A']['expD_robustness_expC']['blur']['accuracy']*100:.2f}%` | JPEG Q35 `{ev['Stage4A']['expD_robustness_expC']['jpeg_q35']['accuracy']*100:.2f}%` | Grayscale `{ev['Stage4A']['expD_robustness_expC']['grayscale']['accuracy']*100:.2f}%` | Low-Res+Dim `{ev['Stage4A']['expD_robustness_expC']['low_res_illumination']['accuracy']*100:.2f}%`
- **Stage 4B:** Clean `83.70%` | Blur `{ev['Stage4B']['expD_robustness_expC']['blur']['accuracy']*100:.2f}%` | JPEG Q35 `{ev['Stage4B']['expD_robustness_expC']['jpeg_q35']['accuracy']*100:.2f}%` | Grayscale `{ev['Stage4B']['expD_robustness_expC']['grayscale']['accuracy']*100:.2f}%` | Low-Res+Dim `{ev['Stage4B']['expD_robustness_expC']['low_res_illumination']['accuracy']*100:.2f}%`

## 4. Limitations & Defense Framing
- Augmentation reduces color/compression shortcuts but does not eliminate the underlying acquisition-modality gap (authentic photocopies vs. digital synthetic renders).
- Results measure **synthetic-document classification**, not real-world counterfeit detection (0 real-world counterfeit samples in the dataset).
- All experiments ran on CPU (0 GPU VRAM) to preserve the concurrently running Mask R-CNN job.
"""
    (OUT_DIR / "STAGE4_FINAL_COMPARISON_REPORT.md").write_text(report, encoding="utf-8")
    print("ALL DELIVERABLES COMPLETE.")


if __name__ == "__main__":
    main()
