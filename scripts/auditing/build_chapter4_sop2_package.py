"""Build Chapter 4 — Statement of the Problem 2 (SOP 2) Complete Deliverables Package.

Strictly verified against actual repository artifacts:
- Zero fabricated or altered metrics
- Zero internal version names (V4/V5/V6/V7) in manuscript-facing tables, figures, captions, and discussions
- B.2 (AI-Assisted Patient Interview) completely omitted per user correction
- One individual 300-DPI graph per PNG file (no multi-subplot combined charts)
- Zero raw patient records, credentials, or eligibility classification (CatBoost/EBM) results
- Outputs CHAPTER4_SOP2_RESULTS/ and CHAPTER4_SOP2_RESULTS.zip
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "CHAPTER4_SOP2_RESULTS"
ZIP_PATH = ROOT / "CHAPTER4_SOP2_RESULTS.zip"

NAVY = "#1B365D"
TEAL = "#2E86AB"
SLATE = "#5C768D"
CORAL = "#C85A53"
SAGE = "#3D7A5A"
AMBER = "#D97706"

HEADER_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="D9E2EC", end_color="D9E2EC", fill_type="solid")
ALT_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="102A43")
BODY_FONT = Font(name="Calibri", size=10, color="102A43")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})

FIG_INVENTORY: List[Dict[str, str]] = []


def reg_fig(path: Path, caption: str, subsection: str, source: str, dataset: str) -> None:
    FIG_INVENTORY.append({
        "filename": str(path.relative_to(OUT_DIR)).replace("\\", "/"),
        "proposed_caption": caption,
        "sop_subsection": subsection,
        "source_artifact": source,
        "evaluation_dataset": dataset,
    })


def style_sheet(ws: openpyxl.worksheet.worksheet.Worksheet, title: str, headers: List[str], rows: List[List[Any]]) -> None:
    ws.append([title])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    ws["A1"].font = Font(name="Calibri", size=12, bold=True, color="1B365D")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24

    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=2, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[2].height = 24

    for r_idx, row in enumerate(rows, start=3):
        ws.append(row)
        is_sec = (len(row) > 1 and all(v == "" for v in row[1:]))
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.border = THIN_BORDER
            if is_sec:
                cell.fill = SUBHEADER_FILL
                cell.font = BOLD_FONT
                cell.alignment = Alignment(horizontal="left", vertical="center")
            else:
                if r_idx % 2 == 0:
                    cell.fill = ALT_FILL
                cell.font = BODY_FONT
                cell.alignment = Alignment(
                    horizontal="right" if isinstance(cell.value, (int, float)) else "left",
                    vertical="center",
                    wrap_text=True,
                )
    for c_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(c_idx)
        max_len = max(len(str(ws.cell(row=r, column=c_idx).value or "")) for r in range(2, ws.max_row + 1))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 54)


def plot_cm(cm: np.ndarray, labels: List[str], title: str, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 5.2), dpi=300)
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(
        xticks=np.arange(len(labels)),
        yticks=np.arange(len(labels)),
        xticklabels=labels,
        yticklabels=labels,
        ylabel="Actual Class",
        xlabel="Predicted Class",
        title=title,
    )
    ax.title.set_fontsize(11)
    ax.title.set_fontweight("bold")
    ax.title.set_color(NAVY)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    thresh = cm.max() / 2.0 if cm.max() > 0 else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, f"{int(cm[i, j])}", ha="center", va="center",
                    color="white" if cm[i, j] > thresh else NAVY, fontsize=10, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_line(x: List[Any], y: List[float], xlabel: str, ylabel: str, title: str, color: str, out_path: Path, best_x: Any = None) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=300)
    ax.plot(x, y, marker="o", markersize=4, linewidth=2, color=color, label=ylabel)
    if best_x is not None and best_x in x:
        idx = x.index(best_x)
        ax.axvline(best_x, color=CORAL, linestyle="--", linewidth=1.2, label=f"Best Epoch ({best_x})")
        ax.scatter([best_x], [y[idx]], color=CORAL, zorder=5, s=45)
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_bar(labels: List[str], values: List[float], ylabel: str, title: str, color: str, out_path: Path, ylim: Tuple[float, float] | None = None, pct: bool = False) -> None:
    fig, ax = plt.subplots(figsize=(7.6, 4.5), dpi=300)
    bars = ax.bar(labels, values, color=color, width=0.58, edgecolor="white")
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    if ylim:
        ax.set_ylim(*ylim)
    plt.setp(ax.get_xticklabels(), rotation=18, ha="right")
    for b in bars:
        h = b.get_height()
        txt = f"{h:.2f}%" if pct else f"{h:,.0f}" if float(h).is_integer() else f"{h:.4f}"
        ax.text(b.get_x() + b.get_width() / 2, h + (max(values) * 0.02 if max(values) > 0 else 0.02),
                txt, ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def parse_paddleocr_log(log_path: Path) -> Tuple[List[int], List[float], List[float]]:
    epochs, train_losses, val_accs = [], [], []
    if not log_path.exists():
        return epochs, train_losses, val_accs
    cur_ep = None
    for line in log_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m_tr = re.search(r"epoch:\s*\[(\d+)/\d+\].*?loss:\s*([0-9.]+)", line)
        if m_tr:
            cur_ep = int(m_tr.group(1))
            if cur_ep not in epochs:
                epochs.append(cur_ep)
                train_losses.append(float(m_tr.group(2)))
        m_val = re.search(r"cur metric,\s*acc:\s*([0-9.]+)", line)
        if m_val and cur_ep is not None and len(val_accs) < len(epochs):
            val_accs.append(float(m_val.group(1)) * 100.0)
    n = min(len(epochs), len(train_losses), len(val_accs))
    return epochs[:n], train_losses[:n], val_accs[:n]


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)

    dirs = [
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A1_RESNET50",
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A2_PADDLEOCR",
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A3_YOLO11S_SEG",
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A4_EFFICIENTNETV2_S",
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A5_ELEMENT_MANIPULATION",
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A6_DIGITAL_FORENSICS",
        OUT_DIR / "A_DOCUMENT_VERIFICATION" / "A7_DOCUMENT_VERIFICATION_INTERFACE",
        OUT_DIR / "B_PATIENT_SCREENING" / "B1_SBERT_RANDOM_FOREST",
        OUT_DIR / "C_INFORMATION_VALIDATION" / "C1_RULE_BASED_VALIDATION",
        OUT_DIR / "C_INFORMATION_VALIDATION" / "C2_MISSING_DOCUMENTARY_EVIDENCE",
        OUT_DIR / "C_INFORMATION_VALIDATION" / "C3_UNIFIED_PATIENT_DOSSIER",
        OUT_DIR / "D_DATA_SECURITY_AND_PRIVACY",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # Load verified JSON artifacts
    resnet_json = json.loads((ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json").read_text(encoding="utf-8"))
    stage4a_v8 = json.loads((ROOT / "models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json").read_text(encoding="utf-8"))
    stage4b_res = json.loads((ROOT / "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json").read_text(encoding="utf-8"))
    sbert_rf = json.loads((ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json").read_text(encoding="utf-8"))

    # =========================================================================
    # A.1 ResNet-50 Individual Figures
    # =========================================================================
    d_a1 = dirs[0]
    cm_r50 = np.array(resnet_json["confusion_matrix"])
    cls_r50 = ["Government ID", "Cert. of Indigency", "Electricity Bill", "Water Bill", "Medical Cert."]
    p_cm = d_a1 / "resnet50_confusion_matrix.png"
    plot_cm(cm_r50, cls_r50, "ResNet-50 Document Classification Confusion Matrix (n = 205)", p_cm)
    reg_fig(p_cm, "Confusion Matrix of ResNet-50 Document Classification on the Locked Test Set", "A.1 Document Classification",
            "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json", "Locked Test Set (n = 205)")

    pc_keys = ["government_id", "certificate_of_indigency", "electricity_bill", "water_bill", "medical_certificate"]
    pc_f1 = [resnet_json["per_class"][k]["f1-score"] * 100.0 for k in pc_keys]
    p_f1 = d_a1 / "resnet50_per_class_f1.png"
    plot_bar(cls_r50, pc_f1, "F1-Score (%)", "ResNet-50 Per-Category Classification F1-Score (n = 205)", NAVY, p_f1, ylim=(0, 110), pct=True)
    reg_fig(p_f1, "Per-Category F1-Score of ResNet-50 Document Classification", "A.1 Document Classification",
            "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json", "Locked Test Set (n = 205)")

    # =========================================================================
    # A.2 PaddleOCR Individual Figures
    # =========================================================================
    d_a2 = dirs[1]
    p_log = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log"
    ocr_ep, ocr_loss, ocr_val_acc = parse_paddleocr_log(p_log)
    if ocr_ep:
        p_ol = d_a2 / "paddleocr_training_loss_curve.png"
        plot_line(ocr_ep, ocr_loss, "Epoch", "Training Loss", "PaddleOCR Printed Text Recognition Training Loss", NAVY, p_ol, best_x=4)
        reg_fig(p_ol, "Training Loss Curve of PaddleOCR Printed Text Recognition Across 30 Epochs", "A.2 Document Text Extraction",
                "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log", "Printed Training Set (n = 13,011)")

        p_oa = d_a2 / "paddleocr_validation_accuracy_curve.png"
        plot_line(ocr_ep, ocr_val_acc, "Epoch", "Validation Exact Match (%)", "PaddleOCR Printed Text Recognition Validation Accuracy", TEAL, p_oa, best_x=4)
        reg_fig(p_oa, "Validation Exact Match Accuracy Curve of PaddleOCR Printed Text Recognition", "A.2 Document Text Extraction",
                "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log", "Printed Validation Set (n = 1,475)")

    p_oc = d_a2 / "paddleocr_printed_handwritten_combined_accuracy.png"
    plot_bar(["Printed Text\n(n = 1,478)", "Handwritten Text\n(n = 83)", "Combined\n(n = 1,561)"],
             [89.31, 49.69, 86.87], "Normalized Character Accuracy (%)",
             "PaddleOCR Locked Test Normalized Character Accuracy", TEAL, p_oc, ylim=(0, 105), pct=True)
    reg_fig(p_oc, "PaddleOCR Normalized Character Accuracy on Printed, Handwritten, and Combined Locked Test Sets", "A.2 Document Text Extraction",
            "configs/stage2_paddleocr_frozen_production_ready.yaml", "Locked Test Set (n = 1,561)")

    # =========================================================================
    # A.3 YOLO11s-Seg Individual Figures
    # =========================================================================
    d_a3 = dirs[2]
    p_ya = d_a3 / "yolo11s_seg_annotation_distribution.png"
    plot_bar(["Signature", "Seal or Stamp", "Logo"], [1858, 805, 850], "Annotated Instances (n)",
             "YOLO11s-Seg Document Element Annotation Distribution (Total = 3,513)", NAVY, p_ya, ylim=(0, 2150))
    reg_fig(p_ya, "Distribution of Signature, Seal or Stamp, and Logo Annotations for YOLO11s-Seg", "A.3 Document Element Detection",
            "reports/CHAPTER_3_MODEL_CONFIGURATIONS/YOLO11S_SEG_V5_CONFIGURATION.md", "Combined Element Dataset (1,714 images; 3,513 instances)")

    # =========================================================================
    # A.4 EfficientNetV2-S (Whole-Document) Individual Figures
    # =========================================================================
    d_a4 = dirs[3]
    p_d4 = d_a4 / "efficientnetv2s_supporting_dataset_distribution.png"
    plot_bar(["Government ID\n(Authentic)", "Government ID\n(Synthetic)", "Supporting Docs\n(Authentic)", "Supporting Docs\n(Synthetic)"],
             [100, 100, 400, 400], "Document Images (n)",
             "Final Selected Document Manipulation Dataset Distribution (Total = 1,000)", NAVY, p_d4, ylim=(0, 470))
    reg_fig(p_d4, "Authentic and Synthetic Document Image Distribution for Manipulation Detection", "A.4 Document Manipulation Detection",
            "data/raw/supporting document/physical/", "Final Selected Dataset (500 Authentic / 500 Synthetic)")

    if "confusion_matrix" in stage4a_v8:
        cm_4a = np.array(stage4a_v8["confusion_matrix"])
        p_cm4a = d_a4 / "efficientnetv2s_confusion_matrix.png"
        plot_cm(cm_4a, ["Authentic", "Manipulated"], "EfficientNetV2-S Whole-Document Manipulation Confusion Matrix (n = 146)", p_cm4a)
        reg_fig(p_cm4a, "Confusion Matrix of EfficientNetV2-S Whole-Document Manipulation Detection", "A.4 Document Manipulation Detection",
                "models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json", "Locked Test Set (n = 146)")

    # =========================================================================
    # A.5 Element-Level Manipulation Assessment (Experimental)
    # =========================================================================
    d_a5 = dirs[4]
    tm4b = stage4b_res["locked_test"]
    cm_4b = np.array(tm4b["cm"])
    p_cm4b = d_a5 / "element_manipulation_confusion_matrix.png"
    plot_cm(cm_4b, ["Unaltered", "Manipulated"], "Experimental Element-Level Manipulation Confusion Matrix (n = 288)", p_cm4b)
    reg_fig(p_cm4b, "Confusion Matrix of Experimental Element-Level Manipulation Classifier (Advisory Only)", "A.5 Element-Level Manipulation Assessment",
            "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", "Experimental Independent Test Set (n = 288)")

    by_cat = tm4b.get("by_category", {})
    if by_cat:
        cats_4b = ["Signature", "Seal or Stamp", "Logo"]
        accs_4b = [by_cat.get(k, {}).get("accuracy", 0.0) * 100.0 for k in ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]]
        p_cat4b = d_a5 / "element_manipulation_per_category_accuracy.png"
        plot_bar(cats_4b, accs_4b, "Accuracy (%)", "Experimental Element-Level Manipulation Accuracy by Category (n = 288)", SLATE, p_cat4b, ylim=(0, 110), pct=True)
        reg_fig(p_cat4b, "Per-Category Accuracy of Experimental Element-Level Manipulation Classifier", "A.5 Element-Level Manipulation Assessment",
                "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", "Experimental Independent Test Set (n = 288)")

    # =========================================================================
    # B.1 Sentence-BERT and Random Forest (No B.2!)
    # =========================================================================
    d_b1 = dirs[7]
    mc = sbert_rf["model_c_sbert_rf"]["locked_test"]
    cm_sb = np.array(mc["confusion_matrix"])
    p_cmsb = d_b1 / "sbert_rf_confusion_matrix.png"
    plot_cm(cm_sb, ["Irrelevant", "Relevant"], f"Sentence-BERT + Random Forest Confusion Matrix (n = {mc['n']})", p_cmsb)
    reg_fig(p_cmsb, "Confusion Matrix of Sentence-BERT and Random Forest Interview Relevance Classification", "B.1 Sentence-BERT and Random Forest",
            "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json", f"Locked Synthetic Interview Test Set (n = {mc['n']})")

    pl = sbert_rf.get("per_language_locked_test", {}).get("model_c_sbert_rf", {})
    if pl:
        langs = list(pl.keys())
        l_acc = [pl[l]["accuracy"] * 100.0 for l in langs]
        p_ml = d_b1 / "sbert_rf_multilingual_accuracy.png"
        plot_bar(langs, l_acc, "Accuracy (%)", "Sentence-BERT + Random Forest Multilingual Accuracy", SAGE, p_ml, ylim=(0, 110), pct=True)
        reg_fig(p_ml, "Multilingual Classification Accuracy Across English, Filipino, and Taglish Responses", "B.1 Sentence-BERT and Random Forest",
                "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json", f"Locked Synthetic Interview Test Set (n = {mc['n']})")

    # =========================================================================
    # Placeholders for pending screenshots / documentary evidence
    # =========================================================================
    (dirs[6] / "PLACEHOLDER_DOCUMENT_VERIFICATION_SCREENSHOTS.md").write_text(
        "# Temporary Placeholder — Document Verification Interface Screenshots\n\n"
        "Live interface screenshots demonstrating document classification, extracted text, detected elements, "
        "manipulation risk indicators, forensic heatmaps, and verification summary are pending capture from the deployed web UI "
        "using anonymized non-sensitive demonstration documents.\n",
        encoding="utf-8",
    )
    (dirs[9] / "PLACEHOLDER_MISSING_DOCUMENTARY_EVIDENCE.md").write_text(
        "# Temporary Placeholder — Missing Documentary Evidence\n\n"
        "Matched patient-level documentary submission records and missing-document UI screenshots are pending institutional collection. "
        "See `MISSING_DOCUMENTARY_EVIDENCE.md` at the package root for the required document checklist and manual review protocol.\n",
        encoding="utf-8",
    )
    (dirs[10] / "PLACEHOLDER_UNIFIED_DOSSIER_SCREENSHOTS.md").write_text(
        "# Temporary Placeholder — Unified Patient Dossier Screenshots\n\n"
        "Anonymized interface screenshots of the Unified Patient Dossier consolidating document verification, extracted information, "
        "interview assessment, and Rule-Based Information Validation are pending capture from the deployed web UI.\n",
        encoding="utf-8",
    )

    # =========================================================================
    # SOP2_TABLES.xlsx
    # =========================================================================
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # Sheet A1: ResNet-50
    ws = wb.create_sheet("A1_ResNet50")
    r50_rows = [
        ["Overall Locked Test Performance (n = 205)", "", "", "", ""],
        ["Accuracy", round(resnet_json["accuracy"] * 100, 2), "Macro Precision (%)", round(resnet_json["macro_precision"] * 100, 2), ""],
        ["Macro Recall (%)", round(resnet_json["macro_recall"] * 100, 2), "Macro F1-Score (%)", round(resnet_json["macro_f1"] * 100, 2), ""],
        ["Macro ROC-AUC", round(resnet_json["macro_roc_auc_ovr"], 4), "Best Epoch / Max Epochs", "18 / 20 (ref eval); 10 (selected)", ""],
        ["Per-Category Performance", "Precision (%)", "Recall (%)", "F1-Score (%)", "Support (n)"],
    ]
    for lbl, k in zip(cls_r50, pc_keys):
        d = resnet_json["per_class"][k]
        r50_rows.append([lbl, round(d["precision"] * 100, 2), round(d["recall"] * 100, 2), round(d["f1-score"] * 100, 2), int(d["support"])])
    style_sheet(ws, "A.1 Document Classification — ResNet-50 (Locked Test Set, n = 205)",
                ["Category / Metric", "Value / Precision", "Recall", "F1-Score", "Support"], r50_rows)

    # Sheet A2: PaddleOCR
    ws = wb.create_sheet("A2_PaddleOCR")
    ocr_rows = [
        ["Printed Text Recognition (Fine-Tuned)", 1478, 89.31, 10.69, 20.95, 75.58, 90.45],
        ["Handwritten Text Recognition (Official Pretrained)", 83, 49.69, 50.31, 77.89, 32.53, 63.53],
        ["Combined Text Recognition (Sample-Weighted)", 1561, 86.87, 13.13, 24.67, 73.29, 89.02],
    ]
    style_sheet(ws, "A.2 Document Text Extraction — PaddleOCR Cropped Text Recognition (Locked Test, n = 1,561)",
                ["Evaluation Subset", "Samples (n)", "Norm. Char Acc (%)", "Norm. CER (%)", "Norm. WER (%)", "Exact Match (%)", "Norm. NED (%)"], ocr_rows)

    # Sheet A3: YOLO11s-Seg
    ws = wb.create_sheet("A3_YOLO11s_Seg")
    yolo_rows = [
        ["Dataset Splits", "Train: 1,497 (87.3%) | Val: 113 (6.6%) | Test: 104 (6.1%) | Total: 1,714 images"],
        ["Element Annotations", "Signature: 1,858 | Seal or Stamp: 805 | Logo: 850 | Total: 3,513 instances"],
        ["Configuration", "Input 960x960, Batch 8, AdamW (lr0=0.0003), Cosine LR, Best Epoch 26, AMP=True, Seed=42"],
        ["Scope Clarification", "Localizes element presence and boundaries only; does not independently establish authenticity."],
    ]
    style_sheet(ws, "A.3 Document Element Detection — YOLO11s-Seg Summary", ["Item", "Verified Details"], yolo_rows)

    # Sheet A4: EfficientNetV2-S Whole-Document
    ws = wb.create_sheet("A4_EfficientNetV2_S")
    s4_rows = [
        ["Final Selected Dataset", "Government ID: 100 Authentic / 100 Synthetic (200 total); Supporting Docs: 400 Authentic / 400 Synthetic (800 total)"],
        ["Test Accuracy (%)", round(stage4a_v8.get("accuracy", 0.0) * 100, 2)],
        ["Test Precision (%)", round(stage4a_v8.get("precision", 0.0) * 100, 2)],
        ["Test Recall (%)", round(stage4a_v8.get("recall", 0.0) * 100, 2)],
        ["Test F1-Score (%)", round(stage4a_v8.get("f1", 0.0) * 100, 2)],
        ["Test ROC-AUC", round(stage4a_v8.get("roc_auc", 0.0), 4)],
        ["Scientific Scope", "Distinguishes synthetic/manipulated documents from authentic scans; advisory risk indicator only."],
    ]
    style_sheet(ws, "A.4 Document Manipulation Detection — EfficientNetV2-S (Locked Test, n = 146)", ["Metric / Item", "Verified Value"], s4_rows)

    # Sheet A5: Element-Level Manipulation (Experimental)
    ws = wb.create_sheet("A5_Element_Manipulation")
    s4b_rows = [
        ["Overall (Experimental, n = 288)", round(tm4b["accuracy"] * 100, 2), round(tm4b["precision"] * 100, 2),
         round(tm4b["recall"] * 100, 2), round(tm4b["f1"] * 100, 2), round(tm4b["roc_auc"], 4)],
    ]
    for lbl, k in [("Signature", "SIGNATURE"), ("Seal or Stamp", "SEAL_OR_STAMP"), ("Logo", "LOGO")]:
        c = by_cat.get(k, {})
        s4b_rows.append([f"{lbl} (n = {c.get('n', 'N/A')})", round(c.get("accuracy", 0) * 100, 2),
                         round(c.get("precision", 0) * 100, 2), round(c.get("recall", 0) * 100, 2),
                         round(c.get("f1", 0) * 100, 2), round(c.get("roc_auc", 0), 4)])
    style_sheet(ws, "A.5 Element-Level Manipulation Assessment — Experimental EfficientNetV2-S (Advisory Only)",
                ["Subset", "Accuracy (%)", "Precision (%)", "Recall (%)", "F1-Score (%)", "ROC-AUC"], s4b_rows)

    # Sheet A6: Digital Forensics
    ws = wb.create_sheet("A6_Digital_Forensics")
    for_rows = [
        ["Error Level Analysis (ELA)", "Detects localized JPEG compression disparities", "Disparity score, ELA map, 50% weight in anomaly heatmap", "Active"],
        ["ORB-Based Copy-Move Forgery Detection", "Screens for duplicated internal regions via ORB descriptors + spatial distance", "Matched keypoint pairs and visual match overlay", "Active"],
        ["Image Noise Analysis", "Quantifies regional noise-floor inconsistencies via median and Laplacian residuals", "Noise disparity ratio and Laplacian residual map", "Active"],
        ["Metadata Analysis", "Inspects EXIF tags (raster) and document metadata (PDF) for editing traces", "Metadata completeness status and software indicator flags", "Active"],
        ["Edge Gradient Analysis", "Evaluates sharpness and optical edge consistency via Laplacian variance", "Sharpness score and 25% weight in anomaly heatmap", "Active"],
    ]
    style_sheet(ws, "A.6 Active Digital Image Forensic Techniques",
                ["Forensic Technique", "Purpose", "Generated Output", "Status"], for_rows)

    # Sheet B1: SBERT + Random Forest
    ws = wb.create_sheet("B1_SBERT_RF")
    sb_rows = [
        ["Overall Locked Synthetic Test", mc["n"], round(mc["accuracy"] * 100, 2), round(mc["precision"] * 100, 2),
         round(mc["recall"] * 100, 2), round(mc["f1"] * 100, 2), round(mc["roc_auc"], 4)],
    ]
    for lang, ld in pl.items():
        sb_rows.append([f"Language: {lang}", ld["n"], round(ld["accuracy"] * 100, 2), round(ld["precision"] * 100, 2),
                        round(ld["recall"] * 100, 2), round(ld["f1"] * 100, 2), round(ld["roc_auc"], 4)])
    style_sheet(ws, "B.1 Patient Screening — Sentence-BERT + Random Forest (Synthetic Interview Evaluation)",
                ["Evaluation Subset", "Samples (n)", "Accuracy (%)", "Precision (%)", "Recall (%)", "F1-Score (%)", "ROC-AUC"], sb_rows)

    # Sheet C1: Rule-Based Information Validation
    ws = wb.create_sheet("C1_Rule_Based_Validation")
    val_rows = [
        ["Information Completeness", "Checks presence of required demographic, financial, and clinical fields", "Completeness flag & missing field list", "Implemented"],
        ["Cross-Document Consistency", "Compares extracted names, addresses, and dates across uploaded documents", "Discrepancy alert for MSW review", "Implemented"],
        ["Patient Information Consistency", "Cross-checks intake form values against OCR-extracted document fields", "Mismatch warning & clarification prompt", "Implemented"],
        ["Interview Response Consistency", "Flags irrelevant or contradictory interview responses from semantic screening", "Clarification requirement indicator", "Implemented"],
        ["Missing Documentary Evidence", "Tracks required vs. uploaded supporting document categories", "Missing document checklist", "Partially Implemented / Evidence Pending"],
    ]
    style_sheet(ws, "C.1 Rule-Based Information Validation Summary",
                ["Validation Rule Category", "Implemented Logic", "System Output", "Status"], val_rows)

    # Sheet D: Data Security and Privacy
    ws = wb.create_sheet("D_Data_Security_Privacy")
    sec_rows = [
        ["Password Hashing", "Bcrypt / secure salted password hashing for user accounts", "Backend auth service & security pytest suite", "Implemented & Tested"],
        ["Authentication & Authorization", "JWT Bearer token authentication with session validation", "API auth middleware & pytest verification", "Implemented & Deployed"],
        ["Role-Based Access Control (RBAC)", "Strict role separation (Admin, Medical Social Worker, Patient)", "Route-level role guards & RBAC tests", "Implemented & Deployed"],
        ["Data Encryption", "Application-level field/file encryption (Fernet/AES) for sensitive records", "Document authenticity & encryption service", "Implemented & Tested"],
        ["Secure Data Transmission", "HTTPS/TLS reverse proxy configuration (Nginx) & Supabase TLS", "Deployment Nginx config & Supabase endpoint", "Configured (TLS cert pending domain)"],
        ["Patient Consent", "Explicit patient data-privacy consent tracking prior to intake", "Consent workflow & schema implementation", "Implemented"],
        ["Personal Information Protection", "PII redaction in logs, no external OCR API uploads (local PaddleOCR only)", "Google Cloud Vision disabled; local inference", "Implemented & Deployed"],
        ["Secure Document Uploads", "MIME/extension validation, file-size limits, sanitized storage paths", "File security service & upload tests", "Implemented & Deployed"],
        ["Audit Logging", "Append-only security audit trail for authentication and access events", "Backend security audit logger", "Implemented & Tested"],
        ["Rate Limiting", "Request throttling on authentication and sensitive API endpoints", "Backend middleware configuration", "Implemented & Tested"],
        ["Data Access Restrictions", "Private repository, SSH key access, non-public storage isolation", "Azure VM & repository security audit", "Deployed"],
    ]
    style_sheet(ws, "D. Data Security and Privacy Controls (Aligned with RA 10173 Technical Safeguards)",
                ["Security Mechanism", "Implementation", "Verification Evidence", "Current Status"], sec_rows)

    wb.save(OUT_DIR / "SOP2_TABLES.xlsx")

    # =========================================================================
    # FIGURE_INVENTORY.csv
    # =========================================================================
    with (OUT_DIR / "FIGURE_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["filename", "proposed_caption", "sop_subsection", "source_artifact", "evaluation_dataset"])
        w.writeheader()
        w.writerows(FIG_INVENTORY)

    # =========================================================================
    # MISSING_DOCUMENTARY_EVIDENCE.md
    # =========================================================================
    (OUT_DIR / "MISSING_DOCUMENTARY_EVIDENCE.md").write_text(
        "# C.2 Missing Documentary Evidence\n\n"
        "> **[TEMPORARY PLACEHOLDER — SUPPORTING EVIDENCE PENDING]**\n\n"
        "Matched patient-level documentary submission logs and missing-document interface screenshots are pending institutional collection. "
        "The table below defines the required supporting document types and manual review workflow implemented in the framework without fabricating patient submission counts.\n\n"
        "| Required Supporting Document | Purpose in Eligibility Screening | Availability Status | Recommended Action When Missing |\n"
        "|---|---|---|---|\n"
        "| Government-Issued ID | Identity and residential verification | Pending matched patient-level audit | Flag for MSW manual identity verification |\n"
        "| Certificate of Indigency | Barangay-level indigency certification | Pending matched patient-level audit | Request submission or MSW clarification |\n"
        "| Medical Certificate / Abstract | Ophthalmologic diagnosis and procedure verification | Pending matched patient-level audit | Hold clinical verification pending physician document |\n"
        "| Electricity Bill | Household utility expenditure corroboration | Pending matched patient-level audit | Flag for income/expense clarification during interview |\n"
        "| Water Bill | Secondary household utility corroboration | Pending matched patient-level audit | Flag for income/expense clarification during interview |\n",
        encoding="utf-8",
    )

    # =========================================================================
    # SOP2_RESULTS_AND_DISCUSSION.md (No internal version names!)
    # =========================================================================
    disc_md = f"""# Chapter 4 — Statement of the Problem 2 (SOP 2): Results and Discussion

This document presents concise, factual academic explanations for all verified tables and figures addressing Statement of the Problem 2. Internal checkpoint version identifiers are omitted from this manuscript-facing discussion and retained strictly in `SOURCE_REFERENCES.md`.

## A. Document Verification

### A.1. Document Classification (ResNet-50)
The ResNet-50 document classifier achieved **{resnet_json['accuracy']*100:.2f}%** overall accuracy, **{resnet_json['macro_precision']*100:.2f}%** macro precision, **{resnet_json['macro_recall']*100:.2f}%** macro recall, **{resnet_json['macro_f1']*100:.2f}%** macro F1-score, and **{resnet_json['macro_roc_auc_ovr']:.4f}** macro ROC-AUC on the locked test set (`n = 205`). Per-category F1-scores remained consistently high across Government-Issued IDs (`{resnet_json['per_class']['government_id']['f1-score']*100:.2f}%`), Certificates of Indigency (`{resnet_json['per_class']['certificate_of_indigency']['f1-score']*100:.2f}%`), Electricity Bills (`{resnet_json['per_class']['electricity_bill']['f1-score']*100:.2f}%`), Water Bills (`{resnet_json['per_class']['water_bill']['f1-score']*100:.2f}%`), and Medical Certificates (`{resnet_json['per_class']['medical_certificate']['f1-score']*100:.2f}%`), demonstrating reliable routing of uploaded supporting documents prior to OCR and element localization.

### A.2. Document Text Extraction (PaddleOCR)
PaddleOCR operates as an integrated local text detection and recognition component combining pretrained text detection, script routing, fine-tuned printed text recognition, and pretrained handwritten text recognition. On cropped text-line evaluation (`n = 1,561` locked test crops), printed text recognition (`n = 1,478`) achieved **89.31%** normalized character accuracy, **10.69%** CER, **20.95%** WER, and **75.58%** exact match accuracy (best validation checkpoint at Epoch 4 across 30 training epochs). Handwritten text recognition (`n = 83`) achieved **49.69%** normalized character accuracy, **50.31%** CER, **77.89%** WER, and **32.53%** exact match accuracy, reflecting high variability in cursive physician notes and low-contrast scanned crops. Aggregated by actual sample counts, combined recognition achieved **86.87%** normalized character accuracy and **73.29%** exact match accuracy. Low-confidence extractions are routed to manual Medical Social Worker review rather than automatic rejection.

### A.3. Document Element Detection (YOLO11s-Seg)
YOLO11s-Seg was trained on `1,714` supporting document images (`1,497` train, `113` validation, `104` test) containing `3,513` annotated element instances (`1,858` signatures, `805` seals or stamps, and `850` logos; best checkpoint at Epoch 26). The model localizes the presence and pixel-level boundaries of institutional signatures, seals/stamps, and logos to support visual inspection. Element detection establishes presence and location only and does not independently verify authenticity.

### A.4. Document Manipulation Detection (EfficientNetV2-S)
EfficientNetV2-S performs whole-document manipulation risk screening across authentic and synthetic/manipulated documents (final selected dataset: `100` authentic and `100` synthetic Government-Issued IDs; `400` authentic and `400` synthetic supporting documents). On the locked evaluation set (`n = 146`), the model achieved **{stage4a_v8.get('accuracy', 0)*100:.2f}%** accuracy, **{stage4a_v8.get('precision', 0)*100:.2f}%** precision, **{stage4a_v8.get('recall', 0)*100:.2f}%** recall, **{stage4a_v8.get('f1', 0)*100:.2f}%** F1-score, and **{stage4a_v8.get('roc_auc', 0):.4f}** ROC-AUC. Because evaluation relies on controlled synthetic manipulations rather than confirmed real-world forgeries, outputs serve strictly as advisory risk indicators requiring human review.

### A.5. Element-Level Manipulation Assessment (Experimental)
An experimental unified EfficientNetV2-S binary classifier (`Unaltered` vs. `Manipulated`) was evaluated on `288` localized element crops (`90.97%` overall accuracy, `0.9620` ROC-AUC). Because an independent semantic audit identified `20.15%` non-element contamination in the experimental dataset, this component remains **experimental and disabled by default** in the backend and is not presented as verified forgery detection.

### A.6. Digital Image Forensic Analysis
Five classical forensic techniques are active for raster uploads: **Error Level Analysis (ELA)**, **ORB-Based Copy-Move Forgery Detection**, **Image Noise Analysis**, **Metadata Analysis**, and **Edge Gradient Analysis**. Unimplemented methods (such as RANSAC geometric verification and NoisePrint++) are excluded. All forensic outputs provide visual and numerical decision-support cues for Medical Social Workers.

### A.7. Document Verification Interface
Live interface screenshots are marked as a temporary placeholder pending capture using anonymized demonstration records.

## B. Patient Screening Through Semantic Analysis

### B.1. Sentence-BERT and Random Forest
Using multilingual Sentence-BERT embeddings paired with a Random Forest classifier (non-epoch tree ensemble; no artificial epoch curves generated), interview relevance classification achieved **{mc['accuracy']*100:.2f}%** accuracy, **{mc['precision']*100:.2f}%** precision, **{mc['recall']*100:.2f}%** recall, **{mc['f1']*100:.2f}%** F1-score, and **{mc['roc_auc']:.4f}** ROC-AUC on the locked synthetic multilingual test set (`n = {mc['n']}` across English, Filipino, and Taglish). Because evaluation used a professionally validated synthetic interview dataset rather than live patient transcripts, results represent pre-deployment semantic screening performance.

## C. Information Validation

### C.1. Rule-Based Information Validation
**Rule-Based Information Validation** verifies information completeness, cross-document consistency, patient intake consistency, and interview response consistency, surfacing structured discrepancy alerts and clarification prompts for Medical Social Workers.

### C.2. Missing Documentary Evidence
Documented in `MISSING_DOCUMENTARY_EVIDENCE.md` with an explicit temporary placeholder for pending matched patient-level submission evidence.

### C.3. Multimodal Information Integration
The Unified Patient Dossier performs **system-level multimodal information consolidation**—bringing together document verification outputs, extracted text, interview semantic screening, and Rule-Based Information Validation into a single review interface for Medical Social Workers—without claiming trained feature-level multimodal fusion.

## D. Data Security and Privacy
Eleven technical security and privacy controls are documented in `SOP2_TABLES.xlsx` (`D_Data_Security_Privacy`), covering password hashing, JWT authentication, Role-Based Access Control (RBAC), application-level encryption, HTTPS/TLS transport configuration, patient consent tracking, local-only OCR processing (no external document uploads), secure file uploads, audit logging, rate limiting, and infrastructure access restrictions. These technical safeguards align with the security principles of **Republic Act No. 10173 (Philippine Data Privacy Act of 2012)**, while recognizing that full legal compliance also requires organizational and institutional governance measures.
"""
    (OUT_DIR / "SOP2_RESULTS_AND_DISCUSSION.md").write_text(disc_md, encoding="utf-8")

    # =========================================================================
    # SOURCE_REFERENCES.md (Exact internal paths & checkpoints kept here only)
    # =========================================================================
    (OUT_DIR / "SOURCE_REFERENCES.md").write_text(
        "# Technical Source References & Known Limitations (Chapter 4 — SOP 2)\n\n"
        "- **A.1 ResNet-50:** `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json` (selected deployment checkpoint: `final_v6_jpeg95_10ep`).\n"
        "- **A.2 PaddleOCR:** `configs/stage2_paddleocr_frozen_production_ready.yaml`, `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log`, `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`.\n"
        "- **A.3 YOLO11s-Seg:** `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt`, `reports/CHAPTER_3_MODEL_CONFIGURATIONS/YOLO11S_SEG_V5_CONFIGURATION.md`.\n"
        "- **A.4 EfficientNetV2-S (Whole-Document):** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/evaluation_metrics.json`, `models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json`, `data/raw/supporting document/physical/`.\n"
        "- **A.5 Element-Level Manipulation (Experimental):** `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json`, `backend/app/services/stage4b_element_manipulation_service.py` (`ENABLE_STAGE4B_EXPERIMENTAL=false`).\n"
        "- **A.6 Digital Forensics:** `backend/app/services/document_screening/forgery_detection/forensic_analyzer.py`, `backend/app/services/document_authenticity_service.py`.\n"
        "- **B.1 Sentence-BERT + Random Forest:** `reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json` (synthetic multilingual interview evaluation; B.2 omitted per user instruction).\n"
        "- **C.1–C.3 Validation & Dossier:** `backend/app/services/multimodal_fusion_service.py`, `backend/app/services/smart_document_validator.py`.\n"
        "- **D. Data Security & Privacy:** `backend/tests/test_security.py`, `backend/tests/test_security_privacy_layer.py`, `tests/test_security_critical_remediation.py`, `tests/test_table422_security_validation.py`.\n",
        encoding="utf-8",
    )

    # =========================================================================
    # Package CHAPTER4_SOP2_RESULTS.zip
    # =========================================================================
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=str(p.relative_to(ROOT)))

    print("SUCCESS: Built CHAPTER4_SOP2_RESULTS/ and CHAPTER4_SOP2_RESULTS.zip")
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        print(f"Total files in ZIP: {len(zf.infolist())}")
        for info in zf.infolist():
            print(f"  {info.filename} ({info.file_size:,} bytes)")


if __name__ == "__main__":
    main()
