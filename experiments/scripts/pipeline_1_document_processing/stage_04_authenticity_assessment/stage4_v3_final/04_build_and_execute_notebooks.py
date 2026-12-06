"""
Stage 4A & Stage 4B — Step 4: Build, Fully Execute, and Export to HTML
the three final evaluation notebooks (Stage 4A, Stage 4B, Combined Comparative).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
V3_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final"
NB_DIR = V3_DIR / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)


def md_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": [line + "\n" for line in text.strip().splitlines()]}


def code_cell(code: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [line + "\n" for line in code.strip().splitlines()]}


def make_nb(cells: list) -> dict:
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def build_stage_notebook(stage: str, title: str, nb_name: str):
    st_key = stage
    st_low = stage.lower()
    cells = [
        md_cell(f"""# {title} — Final Leakage-Controlled Evaluation (v3)

## 1. Research Objective & Model Architecture
- **Objective:** Finalize a scientifically defensible, leakage-controlled **EfficientNetV2-S** binary screening model (`0 = AUTHENTIC`, `1 = SYNTHETIC_MANIPULATED`) for OFPHIL Pipeline 1.
- **Architecture:** Fresh ImageNet-pretrained `torchvision.models.efficientnet_v2_s` with partial fine-tuning (`features[5:]` + `classifier`, Dropout `0.3`), AdamW (`lr=1e-4`, `weight_decay=1e-4`), Class-Weighted Cross-Entropy, CosineAnnealingLR, AMP, max 20 epochs, early stopping patience 5, best checkpoint by Validation Macro-F1.
- **Augmentation Methodology:** Training-only conservative document augmentation (rotation ±5°, brightness/contrast jitter, p=0.35 grayscale, p=0.25 mild blur, p=0.25 downscale/upscale, p=0.50 JPEG Q60–90). Zero random augmentation on validation/test.
"""),
        code_cell(f"""import json, pandas as pd
from pathlib import Path
from IPython.display import display, Image as IPImage

V3_DIR = Path(r"{V3_DIR}")
summary = json.loads((V3_DIR / "stage4_v3_final_summary.json").read_text(encoding="utf-8"))
st = summary["{st_key}"]
print("Stage:", st["stage"])
print("Best Epoch:", st["best_epoch"], "| Train Duration (s):", st["train_duration_sec"], "| Peak GPU (MB):", st["peak_gpu_memory_mb"], "| Model Size (MB):", st["model_size_mb"])
print("Val-Selected Threshold:", st["val_optimal_threshold"], "| Latency (ms/img):", st["inference_latency_ms_per_image"])
"""),
        md_cell("## 2. Dataset Validation, Leakage Prevention & Class Imbalance"),
        code_cell(f"""manifest_info = summary["manifests"]["{st_key}"]
print(json.dumps(manifest_info, indent=2))
for fn in ["fig01_dataset_distributions.png", "fig02_leakage_audit_comparison.png", "fig03_class_distribution.png", "fig04_independent_group_distribution.png", "fig05_acquisition_modality_distribution.png", "fig06_augmentation_examples.png"]:
    display(IPImage(filename=str(V3_DIR / "figures" / fn), width=760))
"""),
        md_cell("## 3. Actual Training Outputs & Evaluation Metrics (Default 0.50 vs. Val-Selected Threshold)"),
        code_cell(f"""hist_df = pd.read_csv(V3_DIR / "{st_low}/training_history.csv")
display(hist_df)
metrics_df = pd.DataFrame([
    {{"Eval": "Val @0.50", **st["val_metrics_at_050"]}},
    {{"Eval": f"Val @{{st['val_optimal_threshold']}}", **st["val_metrics_at_opt"]}},
    {{"Eval": "Test @0.50", **st["test_metrics_at_050"]}},
    {{"Eval": f"Test @{{st['val_optimal_threshold']}}", **st["test_metrics_at_opt"]}},
])
display(metrics_df[["Eval", "n_samples", "accuracy", "balanced_accuracy", "precision", "recall", "macro_f1", "roc_auc", "pr_auc", "mcc", "brier_score", "ece", "tp", "tn", "fp", "fn"]])
for fn in ["fig07_training_validation_loss.png", "fig08_training_validation_accuracy.png", "fig09_val_macro_f1_per_epoch.png", "fig10_confusion_matrices.png", "fig12_13_roc_and_pr_curves.png"]:
    display(IPImage(filename=str(V3_DIR / "figures" / fn), width=760))
"""),
        md_cell("## 4. Threshold Selection, Calibration, Robustness & Error Analysis"),
        code_cell(f"""rob_df = pd.DataFrame([{{"condition": k, **v}} for k, v in st["robustness_at_opt"].items()])
display(rob_df[["condition", "accuracy", "macro_f1", "recall", "specificity", "roc_auc", "brier_score"]])
for fn in ["fig14_confidence_distribution.png", "fig15_validation_threshold_analysis.png", "fig16_calibration_reliability.png", "fig17_robustness_evaluation.png", "fig18_false_positive_examples.png", "fig19_false_negative_examples.png", "fig20_gradcam_attention.png"]:
    display(IPImage(filename=str(V3_DIR / "figures" / fn), width=760))
"""),
        md_cell("""## 5. Research Limitations & Final Conclusion
- **Test-Set Integrity:** Reported as leakage-controlled retrospective evaluation (zero cross-split exact SHA-256, `dHash<=4`, `pHash<=4`, and rotated/flipped `dHash<=4` leaks).
- **Modality Confound & Synthetic Scope:** Authentic samples remain largely camera/photocopy JPEGs with EXIF vs. digital synthetic renders without EXIF. Results validate synthetic manipulation screening rather than real-world counterfeit detection.
- **Grad-CAM:** Visualizes spatial model attention only, not pixel-level forgery localization.
- **Deployment Readiness:** Checkpoint is compact (~81.6 MB), fast, and directly compatible with FastAPI `document_authenticity_service.py`.
"""),
    ]
    nb_path = NB_DIR / nb_name
    nb_path.write_text(json.dumps(make_nb(cells), indent=2), encoding="utf-8")
    return nb_path


def build_comparative_notebook(nb_name: str):
    cells = [
        md_cell("""# Stage 4A & Stage 4B — Combined Comparative Evaluation (Historical vs. v2 vs. Final v3)

> **Important Scientific Note:** Historical (leaked), v2 (frozen linear probe), and v3 (leak-free partial fine-tuning) use different test splits and are presented for longitudinal audit transparency, **not** as directly controlled same-split comparisons.
"""),
        code_cell(f"""import json, pandas as pd
from pathlib import Path
from IPython.display import display, Image as IPImage

V3_DIR = Path(r"{V3_DIR}")
df_m = pd.read_csv(V3_DIR / "stage4_v3_final_metrics.csv")
display(df_m)
for fn in ["fig11_precision_recall_f1_comparison.png", "fig17_robustness_evaluation.png", "fig21_historical_vs_corrected_comparison.png", "fig22_computational_performance.png"]:
    display(IPImage(filename=str(V3_DIR / "figures" / fn), width=760))
"""),
    ]
    nb_path = NB_DIR / nb_name
    nb_path.write_text(json.dumps(make_nb(cells), indent=2), encoding="utf-8")
    return nb_path


def execute_and_export(nb_path: Path):
    cmd = [
        sys.executable, "-m", "jupyter", "nbconvert",
        "--to", "notebook", "--execute", "--inplace",
        "--ExecutePreprocessor.timeout=120",
        str(nb_path),
    ]
    subprocess.run(cmd, check=True)
    cmd_html = [
        sys.executable, "-m", "jupyter", "nbconvert",
        "--to", "html",
        str(nb_path),
    ]
    subprocess.run(cmd_html, check=True)
    print(f"Executed & exported HTML: {nb_path.name}")


def main():
    nbs = [
        build_stage_notebook("Stage4A", "Stage 4A — EfficientNetV2-S Government ID Forgery Detection", "04A_stage4a_id_forgery_final_v3.ipynb"),
        build_stage_notebook("Stage4B", "Stage 4B — EfficientNetV2-S Document Manipulation Detection", "04B_stage4b_document_manipulation_final_v3.ipynb"),
        build_comparative_notebook("04C_stage4a_4b_comparative_final_v3.ipynb"),
    ]
    for nb in nbs:
        execute_and_export(nb)


if __name__ == "__main__":
    main()
