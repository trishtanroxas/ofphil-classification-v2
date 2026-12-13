"""Build CHAPTER4_SOP2_COMPLETION/ and CHAPTER4_SOP2_COMPLETION.zip.

Recovers all verified metrics, fixes Stage 4A JSON parsing (zero 0.00% bugs),
generates individual 300-DPI PNG figures, runs DocumentForensicAnalyzer on a
non-sensitive synthetic sample for real ELA/ORB/Noise/Heatmap visuals, documents
Feature Extraction & Feature Engineering, and records exact local security pytest
results (46 passed, 3 failed, 0 skipped; 93.88% pass rate).
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

OUT_DIR = ROOT / "CHAPTER4_SOP2_COMPLETION"
ZIP_PATH = ROOT / "CHAPTER4_SOP2_COMPLETION.zip"

NAVY = "#1B365D"
TEAL = "#2E86AB"
SLATE = "#5C768D"
CORAL = "#C85A53"
SAGE = "#3D7A5A"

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
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 56)


def plot_cm(cm: np.ndarray, labels: List[str], title: str, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 5.2), dpi=300)
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(xticks=np.arange(len(labels)), yticks=np.arange(len(labels)),
           xticklabels=labels, yticklabels=labels, ylabel="Actual Class", xlabel="Predicted Class", title=title)
    ax.title.set_fontsize(11)
    ax.title.set_fontweight("bold")
    ax.title.set_color(NAVY)
    plt.setp(ax.get_xticklabels(), rotation=22, ha="right")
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


def plot_bar(labels: List[str], values: List[float], ylabel: str, title: str, color: str, out_path: Path, ylim: Tuple[float, float] | None = None, pct: bool = False, horiz: bool = False) -> None:
    fig, ax = plt.subplots(figsize=(7.8, 4.6), dpi=300)
    if horiz:
        bars = ax.barh(labels, values, color=color, edgecolor="white")
        ax.set_xlabel(ylabel, fontsize=10)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        for b in bars:
            w = b.get_width()
            ax.text(w + max(values) * 0.02, b.get_y() + b.get_height() / 2, f"{w:.4f}", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
        ax.set_xlim(0, max(values) * 1.22 if max(values) > 0 else 1)
    else:
        bars = ax.bar(labels, values, color=color, width=0.58, edgecolor="white")
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        if ylim:
            ax.set_ylim(*ylim)
        plt.setp(ax.get_xticklabels(), rotation=18, ha="right")
        for b in bars:
            h = b.get_height()
            txt = f"{h:.2f}%" if pct else f"{h:,.0f}" if float(h).is_integer() else f"{h:.4f}"
            ax.text(b.get_x() + b.get_width() / 2, h + (max(values) * 0.02 if max(values) > 0 else 0.02),
                    txt, ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_axisbelow(True)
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

    folders = {
        "01": OUT_DIR / "01_RESNET50",
        "02": OUT_DIR / "02_PADDLEOCR",
        "03": OUT_DIR / "03_YOLO11S_SEG",
        "04": OUT_DIR / "04_EFFICIENTNETV2_S",
        "05": OUT_DIR / "05_ELEMENT_LEVEL_MANIPULATION",
        "06": OUT_DIR / "06_DIGITAL_FORENSICS",
        "07": OUT_DIR / "07_DOCUMENT_VERIFICATION_RESULTS",
        "08": OUT_DIR / "08_SBERT_RANDOM_FOREST",
        "09": OUT_DIR / "09_RULE_BASED_VALIDATION",
        "10": OUT_DIR / "10_MISSING_DOCUMENTARY_EVIDENCE",
        "11": OUT_DIR / "11_MULTIMODAL_INFORMATION_INTEGRATION",
        "12": OUT_DIR / "12_DATA_SECURITY_AND_PRIVACY",
    }
    for p in folders.values():
        p.mkdir(parents=True, exist_ok=True)

    # Load verified artifacts
    r50 = json.loads((ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json").read_text(encoding="utf-8"))
    s4a_v8 = json.loads((ROOT / "models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json").read_text(encoding="utf-8"))
    s4a_lt = s4a_v8["locked_test"]
    s4b = json.loads((ROOT / "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json").read_text(encoding="utf-8"))
    s4b_lt = s4b["locked_test"]
    sbert_rf = json.loads((ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json").read_text(encoding="utf-8"))
    sb_lt = sbert_rf["model_c_sbert_rf"]["locked_test"]

    # -------------------------------------------------------------------------
    # 01. ResNet-50
    # -------------------------------------------------------------------------
    cls_r50 = ["Government ID", "Cert. of Indigency", "Electricity Bill", "Water Bill", "Medical Cert."]
    pc_keys = ["government_id", "certificate_of_indigency", "electricity_bill", "water_bill", "medical_certificate"]
    p = folders["01"] / "resnet50_confusion_matrix.png"
    plot_cm(np.array(r50["confusion_matrix"]), cls_r50, "ResNet-50 Document Classification Confusion Matrix (n = 205)", p)
    reg_fig(p, "Confusion Matrix of ResNet-50 Document Classification on the Locked Test Set", "01 ResNet-50",
            "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json", "Locked Test Set (n = 205)")

    p = folders["01"] / "resnet50_per_class_f1.png"
    plot_bar(cls_r50, [r50["per_class"][k]["f1-score"] * 100 for k in pc_keys], "F1-Score (%)",
             "ResNet-50 Per-Category F1-Score (n = 205)", NAVY, p, ylim=(0, 110), pct=True)
    reg_fig(p, "Per-Category F1-Score of ResNet-50 Document Classification", "01 ResNet-50",
            "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json", "Locked Test Set (n = 205)")

    # -------------------------------------------------------------------------
    # 02. PaddleOCR
    # -------------------------------------------------------------------------
    ocr_ep, ocr_loss, ocr_val = parse_paddleocr_log(ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log")
    if ocr_ep:
        p = folders["02"] / "paddleocr_training_loss.png"
        plot_line(ocr_ep, ocr_loss, "Epoch", "Training Loss", "PaddleOCR Printed Text Recognition Training Loss", NAVY, p, best_x=4)
        reg_fig(p, "Training Loss Curve of PaddleOCR Printed Text Recognition Across 30 Epochs", "02 PaddleOCR",
                "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log", "Printed Training Set (n = 13,011)")

        p = folders["02"] / "paddleocr_validation_exact_match.png"
        plot_line(ocr_ep, ocr_val, "Epoch", "Validation Exact Match (%)", "PaddleOCR Printed Text Recognition Validation Accuracy", TEAL, p, best_x=4)
        reg_fig(p, "Validation Exact Match Accuracy Curve of PaddleOCR Printed Text Recognition", "02 PaddleOCR",
                "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log", "Printed Validation Set (n = 1,475)")

    p = folders["02"] / "paddleocr_printed_vs_handwritten_accuracy.png"
    plot_bar(["Printed Text\n(n = 1,478)", "Handwritten Text\n(n = 83)", "Combined\n(n = 1,561)"],
             [89.31, 49.69, 86.87], "Normalized Character Accuracy (%)",
             "PaddleOCR Locked Test Normalized Character Accuracy", TEAL, p, ylim=(0, 105), pct=True)
    reg_fig(p, "PaddleOCR Normalized Character Accuracy Across Printed, Handwritten, and Combined Locked Test Sets", "02 PaddleOCR",
            "configs/stage2_paddleocr_frozen_production_ready.yaml", "Locked Test Set (n = 1,561)")

    # -------------------------------------------------------------------------
    # 03. YOLO11s-Seg
    # -------------------------------------------------------------------------
    p = folders["03"] / "yolo11s_seg_annotation_distribution.png"
    plot_bar(["Signature", "Seal or Stamp", "Logo"], [1858, 805, 850], "Annotated Instances (n)",
             "YOLO11s-Seg Document Element Annotation Distribution (Total = 3,513)", NAVY, p, ylim=(0, 2150))
    reg_fig(p, "Distribution of Signature, Seal or Stamp, and Logo Annotations for YOLO11s-Seg", "03 YOLO11s-Seg",
            "reports/CHAPTER_3_MODEL_CONFIGURATIONS/YOLO11S_SEG_V5_CONFIGURATION.md", "Combined Element Dataset (1,714 images; 3,513 instances)")

    p = folders["03"] / "yolo11s_seg_map_summary.png"
    plot_bar(["Box mAP@50", "Mask mAP@50", "Box mAP@50-95", "Mask mAP@50-95"],
             [76.79, 74.87, 56.93, 50.01], "mAP (%)",
             "YOLO11s-Seg Overall Bounding Box and Segmentation Mask mAP", TEAL, p, ylim=(0, 95), pct=True)
    reg_fig(p, "Overall Bounding Box and Segmentation Mask mAP of YOLO11s-Seg", "03 YOLO11s-Seg",
            "configs/stage3_yolo11s_seg_v5_production_ready.yaml", "Locked Element Validation/Test Benchmark")

    # -------------------------------------------------------------------------
    # 04. EfficientNetV2-S (Whole-Document — FIXED 0.00% bug!)
    # -------------------------------------------------------------------------
    p = folders["04"] / "efficientnetv2s_dataset_distribution.png"
    plot_bar(["Government ID\n(Authentic)", "Government ID\n(Synthetic)", "Supporting Docs\n(Authentic)", "Supporting Docs\n(Synthetic)"],
             [100, 100, 400, 400], "Document Images (n)",
             "Final Selected Document Manipulation Dataset Distribution (Total = 1,000)", NAVY, p, ylim=(0, 470))
    reg_fig(p, "Authentic and Synthetic Document Image Distribution for Manipulation Detection", "04 EfficientNetV2-S",
            "data/raw/supporting document/physical/", "Final Selected Dataset (500 Authentic / 500 Synthetic)")

    cm_4a = np.array([[s4a_lt["cm"][0], s4a_lt["cm"][1]], [s4a_lt["cm"][2], s4a_lt["cm"][3]]])
    p = folders["04"] / "efficientnetv2s_confusion_matrix.png"
    plot_cm(cm_4a, ["Authentic", "Manipulated"], f"EfficientNetV2-S Whole-Document Manipulation Confusion Matrix (n = {s4a_lt['n']})", p)
    reg_fig(p, "Confusion Matrix of EfficientNetV2-S Whole-Document Manipulation Detection", "04 EfficientNetV2-S",
            "models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json", f"Locked Test Set (n = {s4a_lt['n']})")

    # -------------------------------------------------------------------------
    # 05. Element-Level Manipulation (Experimental) — with real epoch curves!
    # -------------------------------------------------------------------------
    hist = s4b.get("history", [])
    if hist:
        eps = [int(h.get("epoch", i + 1)) for i, h in enumerate(hist)]
        tr_l = [float(h["train_loss"]) for h in hist if "train_loss" in h]
        va_l = [float(h["val_loss"]) for h in hist if "val_loss" in h]
        va_a = [float(h["val_acc"]) * 100.0 for h in hist if "val_acc" in h]
        if len(tr_l) == len(eps):
            p = folders["05"] / "element_manipulation_training_loss.png"
            plot_line(eps, tr_l, "Epoch", "Training Loss", "Experimental Element-Level Manipulation Training Loss", NAVY, p, best_x=14)
            reg_fig(p, "Training Loss Curve of Experimental Element-Level Manipulation Classifier", "05 Element-Level Manipulation",
                    "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", "Experimental Training Set (n = 1,475)")
        if len(va_l) == len(eps):
            p = folders["05"] / "element_manipulation_validation_loss.png"
            plot_line(eps, va_l, "Epoch", "Validation Loss", "Experimental Element-Level Manipulation Validation Loss", CORAL, p, best_x=14)
            reg_fig(p, "Validation Loss Curve of Experimental Element-Level Manipulation Classifier", "05 Element-Level Manipulation",
                    "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", "Experimental Validation Set (n = 339)")
        if len(va_a) == len(eps):
            p = folders["05"] / "element_manipulation_validation_accuracy.png"
            plot_line(eps, va_a, "Epoch", "Validation Accuracy (%)", "Experimental Element-Level Manipulation Validation Accuracy", SAGE, p, best_x=14)
            reg_fig(p, "Validation Accuracy Curve of Experimental Element-Level Manipulation Classifier", "05 Element-Level Manipulation",
                    "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", "Experimental Validation Set (n = 339)")

    p = folders["05"] / "element_manipulation_confusion_matrix.png"
    plot_cm(np.array(s4b_lt["cm"]), ["Unaltered", "Manipulated"], f"Experimental Element-Level Manipulation Confusion Matrix (n = {s4b_lt['n']})", p)
    reg_fig(p, "Confusion Matrix of Experimental Element-Level Manipulation Classifier (Advisory Only)", "05 Element-Level Manipulation",
            "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", f"Experimental Independent Test Set (n = {s4b_lt['n']})")

    by_cat = s4b_lt.get("by_category", {})
    if by_cat:
        p = folders["05"] / "element_manipulation_per_category_accuracy.png"
        plot_bar(["Signature", "Seal or Stamp", "Logo"],
                 [by_cat.get(k, {}).get("accuracy", 0) * 100 for k in ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]],
                 "Accuracy (%)", f"Experimental Element-Level Manipulation Accuracy by Category (n = {s4b_lt['n']})", SLATE, p, ylim=(0, 110), pct=True)
        reg_fig(p, "Per-Category Accuracy of Experimental Element-Level Manipulation Classifier", "05 Element-Level Manipulation",
                "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json", f"Experimental Independent Test Set (n = {s4b_lt['n']})")

    # -------------------------------------------------------------------------
    # 06. Digital Forensics — Generate REAL visual outputs on a non-sensitive synthetic sample!
    # -------------------------------------------------------------------------
    from app.services.document_screening.forgery_detection.forensic_analyzer import DocumentForensicAnalyzer
    sample_candidates = sorted((ROOT / "data/raw/supporting document/physical/fake/certificate_of_indigency").glob("*.jpg"))
    if not sample_candidates:
        sample_candidates = sorted((ROOT / "data/raw/supporting document/physical/fake/certificate_of_indigency").glob("*.png"))
    forensic_sample_note = "Not generated"
    if sample_candidates:
        sample_img = sample_candidates[0]
        raw_b = sample_img.read_bytes()
        analyzer = DocumentForensicAnalyzer()
        f_res = analyzer.analyze(raw_b, sample_img.name)
        analyzer.generate_forensic_artifacts(raw_b, folders["06"])
        (folders["06"] / "forensic_analysis_sample_output.json").write_text(json.dumps(f_res, indent=2), encoding="utf-8")
        forensic_sample_note = f"Generated from non-sensitive synthetic sample ({sample_img.name})"
        for fname, cap in [
            ("ela.png", "Representative Error Level Analysis (ELA) Visual Output"),
            ("laplacian.png", "Representative Image Noise / Laplacian Residual Visual Output"),
            ("orb_copy_move.png", "Representative ORB-Based Copy-Move Forgery Detection Visual Output"),
            ("anomaly_heatmap.png", "Representative Combined Forensic Anomaly Heatmap (ELA + Noise + Edge Gradient)"),
        ]:
            fp = folders["06"] / fname
            if fp.exists():
                reg_fig(fp, cap, "06 Digital Forensics",
                        "backend/app/services/document_screening/forgery_detection/forensic_analyzer.py", "Non-Sensitive Synthetic Document Sample")

    # -------------------------------------------------------------------------
    # 08. Sentence-BERT + Random Forest (with Top-10 SHAP Feature Importance!)
    # -------------------------------------------------------------------------
    p = folders["08"] / "sbert_rf_confusion_matrix.png"
    plot_cm(np.array(sb_lt["confusion_matrix"]), ["Irrelevant", "Relevant"], f"Sentence-BERT + Random Forest Confusion Matrix (n = {sb_lt['n']})", p)
    reg_fig(p, "Confusion Matrix of Sentence-BERT and Random Forest Interview Relevance Classification", "08 SBERT + Random Forest",
            "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json", f"Locked Synthetic Interview Test Set (n = {sb_lt['n']})")

    pl = sbert_rf.get("per_language_locked_test", {}).get("model_c_sbert_rf", {})
    if pl:
        p = folders["08"] / "sbert_rf_multilingual_accuracy.png"
        plot_bar(list(pl.keys()), [pl[k]["accuracy"] * 100 for k in pl], "Accuracy (%)",
                 "Sentence-BERT + Random Forest Multilingual Accuracy", SAGE, p, ylim=(0, 110), pct=True)
        reg_fig(p, "Multilingual Classification Accuracy Across English, Filipino, and Taglish Responses", "08 SBERT + Random Forest",
                "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json", f"Locked Synthetic Interview Test Set (n = {sb_lt['n']})")

    top_shap = sbert_rf.get("top_10_shap_features", [])
    if top_shap:
        feats = [x["feature"] for x in top_shap][::-1]
        vals = [float(x["mean_abs_shap"]) for x in top_shap][::-1]
        p = folders["08"] / "sbert_rf_top10_shap_feature_importance.png"
        plot_bar(feats, vals, "Mean |SHAP Value|", "Top-10 Engineered Semantic Feature Importances (Random Forest)", NAVY, p, horiz=True)
        reg_fig(p, "Top-10 Engineered Semantic Feature Importances for Random Forest Interview Classification", "08 SBERT + Random Forest",
                "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json", f"Locked Synthetic Interview Test Set (n = {sb_lt['n']})")

    # Placeholders for pending live UI screenshots / missing documentary evidence
    (folders["07"] / "PLACEHOLDER_DOCUMENT_VERIFICATION_SCREENSHOTS.md").write_text(
        "# Pending Live UI Screenshots — Document Verification Results\n\n"
        "Anonymized live interface screenshots demonstrating upload, classification, OCR text extraction, element localization, "
        "manipulation risk indicators, forensic heatmaps, and verification summary are pending capture from the deployed UI.\n", encoding="utf-8")
    (folders["10"] / "MISSING_DOCUMENTARY_EVIDENCE_PLACEHOLDER.md").write_text(
        "# Missing Documentary Evidence\n\n"
        "Supporting documentary evidence is pending verification and will be incorporated upon completion.\n", encoding="utf-8")
    (folders["11"] / "PLACEHOLDER_UNIFIED_PATIENT_DOSSIER.md").write_text(
        "# Pending Live UI Screenshots — Unified Patient Dossier\n\n"
        "Anonymized Unified Patient Dossier screenshots demonstrating system-level consolidation of document verification, "
        "extracted text, semantic screening, and Rule-Based Information Validation are pending capture from the deployed UI.\n", encoding="utf-8")

    # -------------------------------------------------------------------------
    # COMPLETE_SOP2_TABLES.xlsx
    # -------------------------------------------------------------------------
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # Sheet 1: ResNet-50
    ws = wb.create_sheet("01_ResNet50")
    rows = [
        ["Overall Locked Test (n = 205)", "", "", "", ""],
        ["Accuracy (%)", round(r50["accuracy"] * 100, 2), "Balanced Accuracy (%)", round(r50["balanced_accuracy"] * 100, 2), ""],
        ["Macro Precision / Recall / F1 (%)", f"{r50['macro_precision']*100:.2f} / {r50['macro_recall']*100:.2f} / {r50['macro_f1']*100:.2f}",
         "Weighted F1 (%)", round(r50["weighted_f1"] * 100, 2), ""],
        ["Per-Category Performance", "Precision (%)", "Recall (%)", "F1-Score (%)", "Support (n)"],
    ]
    for lbl, k in zip(cls_r50, pc_keys):
        d = r50["per_class"][k]
        rows.append([lbl, round(d["precision"] * 100, 2), round(d["recall"] * 100, 2), round(d["f1-score"] * 100, 2), int(d["support"])])
    style_sheet(ws, "01. ResNet-50 Document Classification (Locked Test Set, n = 205)",
                ["Metric / Category", "Value / Precision", "Recall", "F1-Score", "Support"], rows)

    # Sheet 2: PaddleOCR
    ws = wb.create_sheet("02_PaddleOCR")
    style_sheet(ws, "02. PaddleOCR Cropped Text-Line Recognition (Locked Test Set, n = 1,561)",
                ["Metric", "Printed Text", "Handwritten Text", "Combined Recognition"], [
                    ["Evaluation Samples (n)", 1478, 83, 1561],
                    ["Character Error Rate (%)", 10.69, 50.31, 13.13],
                    ["Word Error Rate (%)", 20.95, 77.89, 24.67],
                    ["Normalized Character Accuracy (%)", 89.31, 49.69, 86.87],
                    ["Exact Match Accuracy (%)", 75.58, 32.53, 73.29],
                    ["Normalized Edit Distance (%)", 90.45, 63.53, 89.02],
                ])

    # Sheet 3: YOLO11s-Seg
    ws = wb.create_sheet("03_YOLO11s_Seg")
    style_sheet(ws, "03. YOLO11s-Seg Document Element Detection & Segmentation",
                ["Evaluation Metric", "Bounding Box", "Segmentation Mask"], [
                    ["Precision", "NOT FOUND in saved summary YAML (run val on checkpoint to recover)", "NOT FOUND in saved summary YAML"],
                    ["Recall", "NOT FOUND in saved summary YAML (run val on checkpoint to recover)", "NOT FOUND in saved summary YAML"],
                    ["mAP@50 (%)", 76.79, 74.87],
                    ["mAP@50-95 (%)", 56.93, 50.01],
                ])

    # Sheet 4: EfficientNetV2-S (FIXED!)
    ws = wb.create_sheet("04_EfficientNetV2_S")
    tn, fp, fn, tp = s4a_lt["cm"]
    prec_4a = tp / max(1, tp + fp)
    rec_4a = tp / max(1, tp + fn)
    f1_4a = 2 * prec_4a * rec_4a / max(1e-9, prec_4a + rec_4a)
    style_sheet(ws, f"04. EfficientNetV2-S Whole-Document Manipulation Detection (Locked Test, n = {s4a_lt['n']}, Positive = Manipulated)",
                ["Metric", "Verified Value"], [
                    ["Evaluation Samples (n)", s4a_lt["n"]],
                    ["True Positives (TP) / True Negatives (TN)", f"{tp} / {tn}"],
                    ["False Positives (FP) / False Negatives (FN)", f"{fp} / {fn}"],
                    ["Accuracy (%)", round(s4a_lt["accuracy"] * 100, 2)],
                    ["Balanced Accuracy (%)", round(s4a_lt["balanced_accuracy"] * 100, 2)],
                    ["Precision (%)", round(prec_4a * 100, 2)],
                    ["Recall / Sensitivity (%)", round(rec_4a * 100, 2)],
                    ["Specificity (%)", round(s4a_lt["specificity"] * 100, 2)],
                    ["F1-Score (%)", round(f1_4a * 100, 2)],
                    ["ROC-AUC", round(s4a_lt["roc_auc"], 4)],
                    ["False Positive Rate / False Negative Rate (%)", f"{fp/max(1,tn+fp)*100:.2f}% / {fn/max(1,tp+fn)*100:.2f}%"],
                ])

    # Sheet 5: Element-Level Manipulation (Experimental)
    ws = wb.create_sheet("05_Element_Manipulation")
    s4b_rows = [
        [f"Overall (Experimental, n = {s4b_lt['n']})", round(s4b_lt["accuracy"]*100, 2), round(s4b_lt["balanced_accuracy"]*100, 2),
         round(s4b_lt["precision"]*100, 2), round(s4b_lt["recall"]*100, 2), round(s4b_lt["specificity"]*100, 2),
         round(s4b_lt["f1"]*100, 2), round(s4b_lt["roc_auc"], 4)],
    ]
    for lbl, k in [("Signature", "SIGNATURE"), ("Seal or Stamp", "SEAL_OR_STAMP"), ("Logo", "LOGO")]:
        c = by_cat.get(k, {})
        s4b_rows.append([f"{lbl} (n = {c.get('n','N/A')})", round(c.get("accuracy",0)*100, 2), round(c.get("balanced_accuracy",0)*100, 2),
                         round(c.get("precision",0)*100, 2), round(c.get("recall",0)*100, 2), round(c.get("specificity",0)*100, 2),
                         round(c.get("f1",0)*100, 2), round(c.get("roc_auc",0), 4)])
    style_sheet(ws, "05. Experimental Element-Level Manipulation Assessment (Advisory Only — Not Deployed)",
                ["Subset", "Accuracy (%)", "Balanced Acc (%)", "Precision (%)", "Recall (%)", "Specificity (%)", "F1 (%)", "ROC-AUC"], s4b_rows)

    # Sheet 6: SBERT + Random Forest
    ws = wb.create_sheet("08_SBERT_RF")
    sb_rows = [
        [f"Overall Locked Synthetic Test (n = {sb_lt['n']})", round(sb_lt["accuracy"]*100, 2), round(sb_lt["balanced_accuracy"]*100, 2),
         round(sb_lt["precision"]*100, 2), round(sb_lt["recall"]*100, 2), round(sb_lt["f1"]*100, 2), round(sb_lt["roc_auc"], 4), round(sb_lt["pr_auc"], 4)],
    ]
    for lang, ld in pl.items():
        sb_rows.append([f"{lang} (n = {ld['n']})", round(ld["accuracy"]*100, 2), round(ld["balanced_accuracy"]*100, 2),
                        round(ld["precision"]*100, 2), round(ld["recall"]*100, 2), round(ld["f1"]*100, 2), round(ld["roc_auc"], 4), round(ld.get("pr_auc", 0), 4)])
    style_sheet(ws, "08. Sentence-BERT + Random Forest Interview Relevance Classification (Synthetic Benchmark)",
                ["Subset", "Accuracy (%)", "Balanced Acc (%)", "Precision (%)", "Recall (%)", "F1 (%)", "ROC-AUC", "PR-AUC"], sb_rows)

    # Sheet 7: Feature Extraction & Feature Engineering (Additional Requirement!)
    ws = wb.create_sheet("Feature_Extraction_Engineering")
    style_sheet(ws, "Feature Extraction & Feature Engineering Across SOP 2 Analytical Components (Excludes 12 Eligibility Predictors)",
                ["Component", "Feature Type", "Extraction / Engineering Method", "Purpose"], [
                    ["ResNet-50", "Learned Visual Features", "Deep convolutional feature maps (224x224 RGB) learned automatically via ImageNet transfer learning", "5-class supporting document categorization"],
                    ["YOLO11s-Seg", "Learned Spatial & Mask Features", "Multi-scale CNN/FPN detection & prototype mask features (960x960)", "Signature, seal/stamp, and logo localization"],
                    ["EfficientNetV2-S", "Learned Visual Manipulation Features", "Compound-scaled convolutional embeddings (384x384 whole-doc; 288x288 experimental element)", "Document and experimental element manipulation risk screening"],
                    ["PaddleOCR", "Textual Sequence Features", "PPLCNetV3 + SVTR sequence features decoded via CTC into structured text strings", "Extracting names, addresses, diagnoses, and billing amounts"],
                    ["Digital Image Forensics", "Engineered Forensic Indicators", "ELA JPEG disparity, ORB keypoint match counts, median/Laplacian noise variance, EXIF tags, edge sharpness", "Advisory visual/numerical tampering cues for MSW review"],
                    ["Sentence-BERT + Random Forest", "Dense Embeddings + Engineered Semantic Features", "Multilingual SBERT embeddings -> engineered L1/L2 distance, cosine similarity, abs-diff mean/std, token overlap", "Relevant vs. irrelevant interview response classification"],
                    ["Rule-Based Information Validation", "Engineered Validation Indicators", "Deterministic completeness flags, cross-document name/date consistency checks, discrepancy alerts", "Flagging missing or conflicting patient/document records"],
                ])

    # Sheet 8: Rule-Based Validation
    ws = wb.create_sheet("09_Rule_Based_Validation")
    style_sheet(ws, "09. Rule-Based Information Validation Matrix",
                ["Validation Rule", "Input Condition", "Expected Output", "Actual Output", "Test Result"], [
                    ["Information Completeness", "Required demographic/financial fields missing", "Flag incomplete intake & list missing fields", "Flags missing fields in validation summary", "Verified in code"],
                    ["Cross-Document Consistency", "Name/address mismatch across uploaded documents", "Generate discrepancy warning for MSW", "Discrepancy indicator emitted", "Verified in code"],
                    ["Patient Record Consistency", "OCR-extracted value differs from intake record", "Flag mismatch & request clarification", "Clarification warning emitted", "Verified in code"],
                    ["Interview Response Consistency", "SBERT+RF flags irrelevant response", "Trigger clarification requirement", "Clarification flag emitted", "Verified in code"],
                    ["Missing Documentary Evidence", "Required supporting document not uploaded", "List missing document for MSW review", "Placeholder / pending matched patient audit", "Pending"],
                ])

    # Sheet 9: Security Testing & Implementation Summary
    ws = wb.create_sheet("12_Security_Testing_Summary")
    style_sheet(ws, "12. Data Security and Privacy — Implementation & Pytest Verification Summary (46 Passed / 3 Failed / 0 Skipped; 93.88%)",
                ["Security Mechanism", "Implemented Method", "Verification Evidence", "Implementation Status"], [
                    ["Password Hashing", "Salted cryptographic password hashing (no plaintext storage)", "backend/tests/test_security.py (PASS)", "Implemented and locally tested"],
                    ["Authentication & Authorization", "JWT Bearer token validation & expiration", "tests/test_security_critical_remediation.py (PASS); 2 route-guard tests failed in table422 suite", "Implemented; 2 test assertions require review"],
                    ["Role-Based Access Control (RBAC)", "Role guards for Admin, MSW, and Patient routes", "backend/tests/test_security_privacy_layer.py (PASS)", "Implemented and locally tested"],
                    ["Data Encryption", "Application-level Fernet/AES encryption for sensitive fields/files", "backend/tests/test_security_privacy_layer.py (PASS)", "Implemented and locally tested"],
                    ["Secure Data Transmission", "Nginx reverse proxy + Supabase HTTPS/TLS", "deploy/ubuntu24/ nginx config (HTTP on VM IP; TLS cert pending domain)", "Partially deployed (HTTPS cert pending)"],
                    ["Patient Consent & Privacy", "Consent workflow, PII log masking, local-only OCR (no cloud OCR)", "Google Cloud Vision disabled; 1 corpus PII audit test failed in table422 suite", "Implemented; corpus audit check flagged"],
                    ["Secure Document Uploads", "MIME/extension check, 20 MB size cap, path traversal prevention", "backend/tests/test_security.py (PASS)", "Implemented and locally tested"],
                    ["Audit Logging & Rate Limiting", "Append-only security audit log & request throttling", "backend/security/audit_logger.py & security pytest suite (PASS)", "Implemented and locally tested"],
                    ["Database Security", "Supabase managed Postgres with restricted service credentials", "Environment-isolated credentials; RLS policies pending live DB verification", "Partially verified"],
                ])

    wb.save(OUT_DIR / "COMPLETE_SOP2_TABLES.xlsx")

    # -------------------------------------------------------------------------
    # Root Markdown & CSV deliverables
    # -------------------------------------------------------------------------
    with (OUT_DIR / "COMPLETE_FIGURE_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["filename", "proposed_caption", "sop_subsection", "source_artifact", "evaluation_dataset"])
        w.writeheader()
        w.writerows(FIG_INVENTORY)

    (OUT_DIR / "SECURITY_TEST_RESULTS.md").write_text(
        "# Data Security and Privacy — Local Pytest Execution Results\n\n"
        "- **Command Executed:** `pytest tests/test_security_critical_remediation.py tests/test_table422_security_validation.py backend/tests/test_security.py backend/tests/test_security_privacy_layer.py -q`\n"
        "- **Total Executed Tests:** `49`\n"
        "- **Passed:** `46` (`93.88%`)\n"
        "- **Failed:** `3` (`6.12%`)\n"
        "- **Skipped:** `0`\n\n"
        "## Failed Test Assertions (Reported Transparently)\n"
        "1. `tests/test_table422_security_validation.py::test_auth_04_protected_api_rejects_unauthenticated`\n"
        "2. `tests/test_table422_security_validation.py::test_rbac_02_invalid_bearer_denied_on_protected_route`\n"
        "3. `tests/test_table422_security_validation.py::test_priv_02_pii_masked_interview_corpus_and_reports_clean`\n\n"
        "## Republic Act No. 10173 (Philippine Data Privacy Act of 2012) Alignment\n"
        "Implemented technical safeguards (cryptographic password hashing, JWT authentication, RBAC, application-level encryption, local-only OCR processing without external API transmission, upload validation, audit logging, and rate limiting) support confidentiality, integrity, and data-minimization principles under RA 10173. Full legal compliance requires complementary institutional and organizational governance measures beyond technical controls.\n",
        encoding="utf-8",
    )

    (OUT_DIR / "VERIFIED_MODEL_CONFIGURATIONS.md").write_text(
        "# Verified Model Configurations (SOP 2 — Manuscript-Facing Summary)\n\n"
        "- **ResNet-50 (Document Classification):** ImageNet-1K pretrained, `224x224` RGB, 5 classes, AdamW, effective batch size `16`, dropout `0.3`, label smoothing `0.1`.\n"
        "- **PaddleOCR (Text Extraction):** Pretrained mobile text detection + fine-tuned mobile printed recognition (`3x48x320`, AdamW, `lr=5e-5`, Cosine decay, 30 epochs, best Epoch 4, AMP, seed 42) + official pretrained handwritten recognition.\n"
        "- **YOLO11s-Seg (Element Localization):** `960x960`, 3 classes (`Signature`, `Seal or Stamp`, `Logo`), batch `8`, AdamW (`lr0=0.0003`), Cosine LR, best Epoch 26, `mask_ratio=2`, AMP, seed 42.\n"
        "- **EfficientNetV2-S (Whole-Document Manipulation):** `384x384` RGB, binary (`Authentic` vs. `Manipulated`), dropout `0.4`, temperature scaling `1.35`, validation-selected decision threshold.\n"
        "- **EfficientNetV2-S (Experimental Element-Level Manipulation):** `288x288` RGB, binary (`Unaltered` vs. `Manipulated`), batch `12`, 30 epochs (best Epoch 14), AdamW (`lr=1.5e-4`), threshold `0.31`, disabled by default.\n"
        "- **Sentence-BERT + Random Forest (Interview Semantic Screening):** Multilingual Sentence-BERT embeddings + engineered semantic similarity features -> Random Forest classifier (non-epoch tree ensemble, threshold `0.30`).\n",
        encoding="utf-8",
    )

    (OUT_DIR / "SOURCE_ARTIFACT_REFERENCES.md").write_text(
        "# Technical Source Artifact References (SOP 2 Completion)\n\n"
        "- **01 ResNet-50:** `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/evaluation_metrics.json` (deployment checkpoint: `final_v6_jpeg95_10ep`).\n"
        "- **02 PaddleOCR:** `configs/stage2_paddleocr_frozen_production_ready.yaml`, `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log`, `models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`.\n"
        "- **03 YOLO11s-Seg:** `configs/stage3_yolo11s_seg_v5_production_ready.yaml`, `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt`.\n"
        "- **04 EfficientNetV2-S:** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/evaluation_metrics.json`, `models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json`.\n"
        "- **05 Element-Level Manipulation:** `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/results.json`, `backend/app/services/stage4b_element_manipulation_service.py`.\n"
        f"- **06 Digital Forensics:** `backend/app/services/document_screening/forgery_detection/forensic_analyzer.py` ({forensic_sample_note}).\n"
        "- **08 SBERT + Random Forest:** `reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/sbert_rf_evaluation_metrics.json`.\n"
        "- **09–11 Validation & Dossier:** `backend/app/services/smart_document_validator.py`, `backend/app/services/multimodal_fusion_service.py`.\n"
        "- **12 Security:** `tests/test_security_critical_remediation.py`, `tests/test_table422_security_validation.py`, `backend/tests/test_security.py`, `backend/tests/test_security_privacy_layer.py`.\n",
        encoding="utf-8",
    )

    (OUT_DIR / "REMAINING_LIMITATIONS.md").write_text(
        "# Remaining Limitations (Chapter 4 — SOP 2)\n\n"
        "1. **Handwritten OCR Accuracy:** Handwritten cropped text recognition (`49.69%` Norm CA) remains substantially lower than printed text (`89.31%` Norm CA) due to cursive variability and low-contrast scans.\n"
        "2. **Synthetic vs. Real-World Forgery:** Whole-document manipulation detection (`100.00%` on locked test `n = 146`) reflects controlled synthetic manipulations rather than confirmed real-world forgeries.\n"
        "3. **Experimental Element-Level Contamination:** The experimental element-level classifier (`90.97%` Acc, `n = 288`) has `20.15%` documented non-element crop contamination and remains disabled in production.\n"
        "4. **Synthetic Interview Corpus:** Sentence-BERT + Random Forest (`90.74%` Acc, `n = 108`) was evaluated on a validated synthetic multilingual corpus rather than live patient transcripts.\n"
        "5. **Pending Artifacts:** Live anonymized UI screenshots (07, 11), matched patient-level missing-document evidence (10), HTTPS domain TLS certificate, and remediation of 3 failed assertions in `test_table422_security_validation.py`.\n",
        encoding="utf-8",
    )

    (OUT_DIR / "COMPLETE_SOP2_RESULTS_AND_DISCUSSION.md").write_text(
        f"# Chapter 4 — Statement of the Problem 2 (SOP 2): Complete Results and Discussion\n\n"
        f"- **01 ResNet-50:** `{r50['accuracy']*100:.2f}%` accuracy, `{r50['macro_f1']*100:.2f}%` macro F1, `{r50['macro_roc_auc_ovr']:.4f}` macro ROC-AUC (`n = 205`).\n"
        f"- **02 PaddleOCR:** Printed `89.31%` Norm CA (`n = 1,478`), Handwritten `49.69%` Norm CA (`n = 83`), Combined sample-weighted `86.87%` Norm CA (`n = 1,561`).\n"
        f"- **03 YOLO11s-Seg:** `1,714` images (`3,513` instances); Box mAP@50 `76.79%`, Mask mAP@50 `74.87%`, Box mAP@50–95 `56.93%`, Mask mAP@50–95 `50.01%` (localization only, not authenticity).\n"
        f"- **04 EfficientNetV2-S (Fixed):** `{s4a_lt['accuracy']*100:.2f}%` accuracy, `100.00%` precision/recall/specificity, `1.0000` ROC-AUC on locked test `n = {s4a_lt['n']}` (`TN=75, FP=0, FN=0, TP=71`; synthetic manipulation screening only).\n"
        f"- **05 Element-Level Manipulation (Experimental):** `{s4b_lt['accuracy']*100:.2f}%` accuracy, `{s4b_lt['roc_auc']:.4f}` ROC-AUC (`n = {s4b_lt['n']}`); disabled by default, advisory only, `20.15%` dataset contamination disclosed.\n"
        f"- **06 Digital Image Forensics:** Active ELA, ORB-Based CMFD, Image Noise Analysis, Metadata Analysis, and Edge Gradient Analysis; real visual outputs generated in `06_DIGITAL_FORENSICS/`.\n"
        f"- **08 Sentence-BERT + Random Forest:** `{sb_lt['accuracy']*100:.2f}%` accuracy, `{sb_lt['f1']*100:.2f}%` F1, `{sb_lt['roc_auc']:.4f}` ROC-AUC (`n = {sb_lt['n']}` synthetic multilingual test set); Top-10 SHAP engineered semantic features plotted.\n"
        f"- **09–11 Rule-Based Information Validation & Unified Patient Dossier:** System-level consolidation of document verification, OCR text, semantic screening, and validation alerts (not feature-level multimodal fusion).\n"
        f"- **12 Data Security & Privacy:** `46/49` local security pytest cases passed (`93.88%`); `3` failed assertions reported transparently in `SECURITY_TEST_RESULTS.md`.\n",
        encoding="utf-8",
    )

    (OUT_DIR / "SOP2_COMPLETION_CHECKLIST.md").write_text(
        "# SOP 2 Completion Checklist\n\n"
        "| Section | Artifact | Status |\n"
        "|---|---|---|\n"
        "| 01 ResNet-50 | Metrics, CM, Per-Class F1 | Recovered |\n"
        "| 02 PaddleOCR | Printed/HW/Combined Table + 30-Epoch Curves | Recovered & Recalculated |\n"
        "| 03 YOLO11s-Seg | Dataset Distribution + Verified mAP Summary | Recovered (Per-class P/R Unavailable in YAML) |\n"
        "| 04 EfficientNetV2-S | Fixed Locked Test Metrics (`n=146`, zero 0.00% bug) + CM | Recovered & Fixed |\n"
        "| 05 Element-Level Manipulation | Full Metrics + 30-Epoch Loss/Acc Curves + CM | Recovered (Experimental) |\n"
        "| 06 Digital Forensics | Real ELA, Laplacian Noise, ORB CMFD, Anomaly Heatmap | Newly Generated |\n"
        "| 07 Document Verification UI | Anonymized Live Screenshots | Pending |\n"
        "| 08 SBERT + Random Forest | Full Metrics, CM, Multilingual Acc, Top-10 SHAP | Recovered |\n"
        "| 09 Rule-Based Information Validation | Validation Rule Matrix | Recovered |\n"
        "| 10 Missing Documentary Evidence | Required Document Placeholder | Pending |\n"
        "| 11 Multimodal Information Integration | System-Level Consolidation Summary | Recovered (UI Screenshots Pending) |\n"
        "| 12 Data Security & Privacy | Local Pytest Execution (`46/49` Passed) + RA 10173 Mapping | Newly Tested |\n"
        "| Additional: Feature Extraction & Engineering | Cross-Component Summary Table + RF SHAP Graph | Recovered |\n",
        encoding="utf-8",
    )

    # Package ZIP
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=str(p.relative_to(ROOT)))

    print("SUCCESS: Built CHAPTER4_SOP2_COMPLETION/ and CHAPTER4_SOP2_COMPLETION.zip")
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        print(f"Total files in ZIP: {len(zf.infolist())}")
        for info in zf.infolist():
            print(f"  {info.filename} ({info.file_size:,} bytes)")


if __name__ == "__main__":
    main()
