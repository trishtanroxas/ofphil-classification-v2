"""
Build, execute, and export 03C_pipeline1_stage3_yolo11n_evaluation.ipynb -> HTML.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parents[5]
NB_OUT = PROJECT_ROOT / "experiments" / "notebooks" / "defense_final" / "03C_pipeline1_stage3_yolo11n_evaluation.ipynb"
HTML_OUT = NB_OUT.with_suffix(".html")
EXP_REP_DIR = PROJECT_ROOT / "experiments" / "runs" / "stage3_yolo11n" / "reports"
EXP_REP_DIR.mkdir(parents=True, exist_ok=True)


def md(text: str):
    return nbf.v4.new_markdown_cell(text)


def code(src: str):
    return nbf.v4.new_code_cell(src)


def build_notebook() -> None:
    nb = nbf.v4.new_notebook()
    cells = [
        md("""# Pipeline 1 — Stage 3: YOLO11n Document Feature Localization Evaluation

**Thesis Project:** OFPHIL Classification v2  
**Defense Date:** December 3, 2026  
**Task:** Bounding-box localization of `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO` on supporting documents (no pixel-level segmentation claimed).  
**Experiment Directory:** `experiments/runs/stage3_yolo11n/`"""),

        md("""## 1. Model Architecture & Research Objectives
- **Architecture:** Ultralytics **YOLO11n** (nano, pretrained `yolo11n.pt`, 3 foreground classes: `0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO`).
- **Research Objective:** Determine whether YOLO11n provides improved localization performance, faster training, lower computational requirements, and lower inference latency compared with the historical 3-epoch Mask R-CNN (ResNet-50-FPN) baseline on an NVIDIA RTX 3050 (4 GB VRAM)."""),

        code("""import json
from pathlib import Path
import pandas as pd
from IPython.display import display, Image as IPImage, Markdown

EXP_DIR = Path("../../runs/stage3_yolo11n").resolve()
AUDIT_JSON = EXP_DIR / "audit" / "leakage_audit_summary.json"
TRAIN_JSON = EXP_DIR / "logs" / "training_summary.json"
EVAL_JSON = EXP_DIR / "evaluation" / "yolo11n_evaluation_metrics.json"
EPOCH_CSV = EXP_DIR / "logs" / "epoch_metrics.csv"
PER_CLS_CSV = EXP_DIR / "evaluation" / "per_class_metrics.csv"
FIG_DIR = EXP_DIR / "figures"

audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
train_sum = json.loads(TRAIN_JSON.read_text(encoding="utf-8"))
eval_sum = json.loads(EVAL_JSON.read_text(encoding="utf-8"))
ep_df = pd.read_csv(EPOCH_CSV)
per_cls_df = pd.read_csv(PER_CLS_CSV)

print("Loaded experiment artifacts from:", EXP_DIR)
print(f"YOLO11n Parameters: {eval_sum['parameters']:,} | Size: {eval_sum['model_size_mb']} MB | Latency: {eval_sum['avg_inference_latency_ms']} ms/img")"""),

        md("## 2. Mandatory Pre-Training Data Leakage Audit & Dataset Preparation"),
        code("""print("=== DATA LEAKAGE AUDIT SUMMARY ===")
for k, v in audit.items():
    if k != "split_distribution":
        print(f"  {k}: {v}")

dist_df = pd.DataFrame(audit["split_distribution"]).T
display(dist_df)
display(IPImage(filename=str(FIG_DIR / "01_dataset_class_distribution.png"), width=750))
display(IPImage(filename=str(FIG_DIR / "02_data_leakage_audit_summary.png"), width=750))"""),

        md("""## 3. Document-Appropriate Augmentation Methodology & Training Configuration
- **Training-only conservative augmentations:** mild rotation (`±5°`), small translation (`5%`), mild scaling (`±15%`), mild perspective (`0.0005`), mild HSV brightness/contrast variation.
- **Disabled:** horizontal flip, vertical flip, MixUp, Mosaic, Copy-Paste, Random Erasing.
- **Training Setup:** 30 epochs, `imgsz=640`, `batch=4`, CUDA AMP enabled, `patience=10`, `optimizer=auto`, cosine LR, `seed=42`, checkpoint saved every epoch, best selected by Validation `mAP50-95`."""),
        code("""print("=== TRAINING SUMMARY ===")
for k, v in train_sum.items():
    print(f"  {k}: {v}")
display(IPImage(filename=str(FIG_DIR / "03_original_vs_augmented_samples.png"), width=800))"""),

        md("## 4. Actual Training Results & Live Epoch Curves"),
        code("""display(ep_df.tail(10))
for fig_name in [
    "04_train_val_box_loss_curves.png",
    "05_train_val_cls_loss_curves.png",
    "06_dfl_loss_curves.png",
    "07_precision_recall_epoch_curves.png",
    "10_map50_per_epoch.png",
    "11_map50_95_per_epoch.png",
]:
    display(IPImage(filename=str(FIG_DIR / fig_name), width=750))"""),

        md("## 5. Validation & Test-Set Evaluation Metrics"),
        code("""print("=== CONFIDENCE-RANKED mAP (ULTRALYTICS) ===")
print("Validation:", eval_sum["val_ultralytics"])
print("Test:      ", eval_sum["test_ultralytics"])
print("\\n=== OPERATIONAL TEST METRICS (conf>=0.25, IoU>=0.50) ===")
t50 = eval_sum["test_operational_iou50"]
print(f"Macro Precision: {t50['macro_precision']:.4f} | Macro Recall: {t50['macro_recall']:.4f} | Macro F1: {t50['macro_f1']:.4f} | Mean IoU: {t50['overall_mean_iou']:.4f}")
display(per_cls_df)

for fig_name in [
    "08_f1_confidence_curve.png",
    "09_precision_recall_curve.png",
    "12_detection_confusion_matrix.png",
    "13_per_class_precision_recall_f1.png",
    "14_per_class_average_precision.png",
    "15_mean_iou_comparison.png",
]:
    display(IPImage(filename=str(FIG_DIR / fig_name), width=750))"""),

        md("## 6. Sample Predictions & Error Analysis"),
        code("""for fig_name in [
    "16_gt_vs_predicted_bboxes.png",
    "17_successful_detection_examples.png",
    "18_fp_and_missed_detection_examples.png",
]:
    display(IPImage(filename=str(FIG_DIR / fig_name), width=850))"""),

        md("## 7. Mask R-CNN vs. YOLO11n Comparative Analysis"),
        code("""for fig_name in [
    "19_maskrcnn_vs_yolo11n_performance.png",
    "20_training_duration_comparison.png",
    "21_inference_latency_comparison.png",
    "22_model_size_gpu_memory_comparison.png",
]:
    display(IPImage(filename=str(FIG_DIR / fig_name), width=750))"""),

        md("""## 8. Research Limitations & Conclusion
1. **Split Comparability Disclosure:** The pre-training data leakage audit identified 8 cross-split group leaks in the historical Mask R-CNN manifest and unified `_p_`/`_s_` physical/scan counterparts and perceptual near-duplicates into 475 leak-free groups. Consequently, YOLO11n was trained and evaluated on the corrected leak-free split; historical 3-epoch Mask R-CNN metrics are presented as reference benchmarks rather than a split-identical controlled comparison.
2. **Test-Set Reuse Disclosure:** Because the underlying 586-image document pool overlaps with images previously used in Stage 3 development, future deployment should validate on a newly collected independent batch of applicant documents.
3. **Bounding-Box Localization Only:** YOLO11n outputs bounding boxes only and does not claim pixel-level segmentation.
4. **Conclusion:** YOLO11n demonstrates substantial computational efficiency gains (smaller model footprint, lower VRAM usage, faster training per epoch, and dramatically lower inference latency) while providing transparent, leak-free bounding-box localization metrics for `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO`."""),
    ]

    nb["cells"] = cells
    NB_OUT.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, str(NB_OUT))
    print(f"[INFO] Wrote notebook: {NB_OUT}")

    # Execute and export to HTML
    cmd = [
        sys.executable, "-m", "jupyter", "nbconvert",
        "--to", "notebook", "--execute", "--inplace",
        str(NB_OUT),
    ]
    subprocess.run(cmd, check=True)
    print(f"[INFO] Executed notebook in-place: {NB_OUT}")

    cmd_html = [
        sys.executable, "-m", "jupyter", "nbconvert",
        "--to", "html",
        str(NB_OUT),
    ]
    subprocess.run(cmd_html, check=True)
    print(f"[INFO] Exported HTML: {HTML_OUT}")

    shutil.copy2(NB_OUT, EXP_REP_DIR / NB_OUT.name)
    shutil.copy2(HTML_OUT, EXP_REP_DIR / HTML_OUT.name)
    print(f"[SUCCESS] Copied notebook and HTML to {EXP_REP_DIR}")


if __name__ == "__main__":
    build_notebook()
