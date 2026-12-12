"""
OFPHIL Complete Research Experiment Archive Builder (Read-Only on Source Repo).

Creates:
  - C:/Users/ASUS TUF/Desktop/OFPHIL_COMPLETE_RESEARCH_ARCHIVE/
  - C:/Users/ASUS TUF/Desktop/OFPHIL_COMPLETE_RESEARCH_ARCHIVE.zip

Strictly read-only on the source repository. Excludes secrets, .env, raw patient
documents/PII, raw locked test records, caches, venvs, and large binary weights
(all checkpoints are inventoried with path, size, and SHA-256 in CHECKPOINT_INVENTORY.csv).
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = Path(r"C:\Users\ASUS TUF\Desktop")
ARCHIVE_NAME = "OFPHIL_COMPLETE_RESEARCH_ARCHIVE"
ARCHIVE_DIR = DESKTOP / ARCHIVE_NAME
ARCHIVE_ZIP = DESKTOP / f"{ARCHIVE_NAME}.zip"

# Strict exclusions (privacy, security, binary weights, caches)
EXCLUDED_DIR_NAMES = {
    ".git", "node_modules", "venv312", "venv_paddle", "__pycache__",
    ".pytest_cache", ".vscode", "storage", "raw", "crops", "images", "labels",
    "PaddleOCR", "dbnet_annotator", "deploy",
}
BINARY_WEIGHT_EXTS = {
    ".pt", ".pth", ".pdparams", ".pdopt", ".pdstates", ".safetensors",
    ".onnx", ".joblib", ".pkl", ".bin", ".h5", ".ckpt", ".zip", ".tar", ".gz",
}
ALLOWED_ARTIFACT_EXTS = {
    ".md", ".json", ".yaml", ".yml", ".csv", ".txt", ".log", ".png", ".py",
}
SENSITIVE_NAME_PATTERNS = [
    r"\.env", r"secret", r"token", r"password", r"credential",
    r"charity-patient", r"worksheet_244", r"locked_test_predictions",
    r"raw_patient", r"pii", r"\.db$", r"\.sqlite", r"\.pem$", r"\.key$",
    r"error_analysis_top50", r"before_after", r"val_check_",
]
SENSITIVE_RE = re.compile("|".join(SENSITIVE_NAME_PATTERNS), re.IGNORECASE)

# Skeleton directories required by specification
REQUIRED_DIRS = [
    "00_MASTER_INDEX",
    "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/ResNet50",
    "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/EdgeNeXt_XXS",
    "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/MODEL_COMPARISON",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/01_TEXT_DETECTION/PP_OCRv5_DBNet",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/02_SCRIPT_ROUTING/Heuristic_Router",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/02_SCRIPT_ROUTING/MobileNetV3_Small",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/03_PRINTED_RECOGNITION/PaddleOCR_Official",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/03_PRINTED_RECOGNITION/PaddleOCR_Handoff_V7",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/03_PRINTED_RECOGNITION/PaddleOCR_Printed_V4",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/Official_Pretrained",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/Handoff_V7",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/V4_Run3",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/V4_FP16",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/V4_FP32",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/05_HISTORICAL_OCR/TrOCR",
    "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/06_MODEL_COMPARISON",
    "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/Mask_RCNN",
    "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLOv8s_Seg",
    "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11n_Seg",
    "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11s_Seg",
    "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/MODEL_COMPARISON",
    "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/EfficientNetV2_S",
    "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/InceptionV3",
    "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/Other_Experiments",
    "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/MODEL_COMPARISON",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/SBERT_V4",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/SBERT_V5",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/SBERT_V6",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/SBERT_V7",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/Multilingual_Evaluation",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/Shortcut_Audits",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/Human_Validation",
    "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/MODEL_COMPARISON",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Logistic_Regression",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Random_Forest",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/CatBoost",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/EBM",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Soft_Voting_Ensemble",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Historical_Experiments",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Cross_Validation",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Calibration",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Label_Permutation",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Feature_Engineering",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/SHAP_Explainability",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Fairness_Audits",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Leakage_Audits",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Cohort_Finalization",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Locked_Test_Status",
    "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/MODEL_COMPARISON",
    "03_DATASET_DOCUMENTATION/Document_Classification",
    "03_DATASET_DOCUMENTATION/OCR_Datasets",
    "03_DATASET_DOCUMENTATION/Element_Localization",
    "03_DATASET_DOCUMENTATION/Manipulation_Detection",
    "03_DATASET_DOCUMENTATION/Interview_Datasets",
    "03_DATASET_DOCUMENTATION/Eligibility_Datasets",
    "03_DATASET_DOCUMENTATION/Synthetic_Dataset_Inventory",
    "03_DATASET_DOCUMENTATION/Dataset_Split_Reports",
    "03_DATASET_DOCUMENTATION/Dataset_Quality_Audits",
    "03_DATASET_DOCUMENTATION/Dataset_Provenance",
    "04_RESEARCH_VALIDATION/Data_Leakage",
    "04_RESEARCH_VALIDATION/Selection_Bias",
    "04_RESEARCH_VALIDATION/Target_Circularity",
    "04_RESEARCH_VALIDATION/Shortcut_Learning",
    "04_RESEARCH_VALIDATION/Statistical_Validation",
    "04_RESEARCH_VALIDATION/Reproducibility",
    "04_RESEARCH_VALIDATION/Known_Limitations",
    "05_MANUSCRIPT_AND_FIGURES/Chapter_1",
    "05_MANUSCRIPT_AND_FIGURES/Chapter_2",
    "05_MANUSCRIPT_AND_FIGURES/Chapter_3",
    "05_MANUSCRIPT_AND_FIGURES/Chapter_4",
    "05_MANUSCRIPT_AND_FIGURES/Tables",
    "05_MANUSCRIPT_AND_FIGURES/Figures",
    "05_MANUSCRIPT_AND_FIGURES/Manuscript_Alignment_Audit",
    "06_SYSTEM_ARCHITECTURE/Architecture_Documentation",
    "06_SYSTEM_ARCHITECTURE/Pipeline_Diagrams",
    "06_SYSTEM_ARCHITECTURE/Model_Integration",
    "06_SYSTEM_ARCHITECTURE/Production_Configurations",
    "07_PENDING_EXPERIMENTS/MobileNetV3_Script_Router",
    "07_PENDING_EXPERIMENTS/DBNet_Full_Document_Evaluation",
    "07_PENDING_EXPERIMENTS/SBERT_V7_Human_Validation",
    "07_PENDING_EXPERIMENTS/Eligibility_Locked_Test",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def route_artifact(rel_posix: str) -> str:
    low = rel_posix.lower()
    # Manuscript / Chapter 4
    if "chapter_4" in low or "chapter4" in low:
        return "05_MANUSCRIPT_AND_FIGURES/Chapter_4"
    if "defense" in low:
        return "05_MANUSCRIPT_AND_FIGURES/Figures" if low.endswith(".png") else "05_MANUSCRIPT_AND_FIGURES/Manuscript_Alignment_Audit"
    # Validation / Audits
    if "leakage" in low:
        return "04_RESEARCH_VALIDATION/Data_Leakage"
    if "watermark" in low or "bias" in low or "fairness" in low:
        return "04_RESEARCH_VALIDATION/Selection_Bias"
    # Stage 1
    if "resnet50" in low or "stage_01" in low or "stage1" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/ResNet50"
    if "edgenext" in low or "edgedoc" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/EdgeNeXt_XXS"
    # Stage 2
    if "dbnet" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/01_TEXT_DETECTION/PP_OCRv5_DBNet"
    if "mobilenetv3" in low or "script_router" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/02_SCRIPT_ROUTING/MobileNetV3_Small"
    if "trocr" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/05_HISTORICAL_OCR/TrOCR"
    if "handwritten" in low and ("paddle" in low or "ocr" in low or "stage_02" in low):
        if "run3" in low:
            return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/V4_Run3"
        if "fp32" in low:
            return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/V4_FP32"
        return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/Official_Pretrained"
    if "printed" in low and ("paddle" in low or "ocr" in low or "stage_02" in low):
        return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/03_PRINTED_RECOGNITION/PaddleOCR_Printed_V4"
    if "stage2" in low or "stage_02" in low or "paddleocr" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/06_MODEL_COMPARISON"
    # Stage 3
    if "maskrcnn" in low or "mask_rcnn" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/Mask_RCNN"
    if "yolov8" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLOv8s_Seg"
    if "yolo11n" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11n_Seg"
    if "yolo11s" in low or "stage_03" in low or "stage3" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11s_Seg"
    # Stage 4
    if "inceptionv3" in low or "stage4b_signature" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/InceptionV3"
    if "efficientnet" in low or "stage_04" in low or "stage4" in low:
        return "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/EfficientNetV2_S"
    # Pipeline 2 Part A
    if "part_a" in low or "sbert" in low or "interview" in low:
        if "v4" in low:
            return "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/SBERT_V4"
        if "v5" in low:
            return "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/SBERT_V5"
        return "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/MODEL_COMPARISON"
    # Pipeline 2 Part B
    if "pipeline_2" in low or "pipeline2" in low or "eligib" in low or "sop1" in low or "smotenc" in low:
        if "feature" in low:
            return "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Feature_Engineering"
        if "smotenc" in low or "cv" in low:
            return "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Cross_Validation"
        if "244" in low or "cohort" in low or "msw" in low:
            return "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Cohort_Finalization"
        return "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/MODEL_COMPARISON"
    # Configs & Docs
    if rel_posix.startswith("configs/"):
        return "06_SYSTEM_ARCHITECTURE/Production_Configurations"
    if rel_posix.startswith("docs/"):
        return "06_SYSTEM_ARCHITECTURE/Architecture_Documentation"
    return "05_MANUSCRIPT_AND_FIGURES/Manuscript_Alignment_Audit"


def write_master_index(stats: dict, checkpoint_rows: list, ref_rows: list) -> None:
    idx = ARCHIVE_DIR / "00_MASTER_INDEX"

    # 1. MASTER_EXPERIMENT_INVENTORY.csv
    inv_headers = [
        "Experiment_ID", "Pipeline", "Stage_or_Part", "Model", "Version", "Experiment_Date",
        "Dataset_Version", "Training_Count", "Validation_Count", "Testing_Count", "Evaluation_Type",
        "Primary_Metric", "Primary_Metric_Value", "Experiment_Status", "Selection_Reason",
        "Known_Limitations", "Original_Source_Path", "Archived_Path",
    ]
    inv_rows = [
        ["P1-S1-01", "Pipeline 1", "Stage 1 Doc Classification", "ResNet-50", "final_v6_jpeg95_10ep", "2026-12-08", "OFPHIL Doc Classification", "NOT_AVAILABLE", "NOT_AVAILABLE", "NOT_AVAILABLE", "Held-out Test", "Accuracy / Macro F1", "See Stage 1 reports", "PRODUCTION_SELECTED", "Best JPEG95-hardened document classifier", "Watermark/synthetic domain gap documented", "models/pipeline_1/stage_01_document_classification/resnet50/final_v6_jpeg95_10ep/best_model.pt", "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/ResNet50"],
        ["P1-S1-02", "Pipeline 1", "Stage 1 Doc Classification", "EdgeNeXt-XXS", "in1k_metadata_only", "NOT_AVAILABLE", "NOT_AVAILABLE", "0", "0", "0", "NONE", "NONE", "NOT_AVAILABLE", "UNTRAINED_METADATA_STUB", "Explored as lightweight candidate only", "No OFPHIL training or evaluation", "models/archive/edgedoc/edgenext_xxs_metadata.json", "01_PIPELINE_1_DOCUMENT_SCREENING/01_STAGE_1_DOCUMENT_CLASSIFICATION/EdgeNeXt_XXS"],
        ["P1-S2-01", "Pipeline 1", "Stage 2A Text Detection", "PP-OCRv5_mobile_det (DBNet)", "official_pretrained", "2026-12-12", "Pending 30-val / 30-test full-doc GT", "0", "30 (pending)", "30 (pending)", "Standalone Detection", "Hmean @ IoU 0.50", "NOT_AVAILABLE", "PRODUCTION_ACTIVE_EVAL_PENDING", "Official DBNet (PPLCNetV3+RSEFPN+DBHead)", "No independent full-doc polygon GT annotated yet", "configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml", "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/01_TEXT_DETECTION/PP_OCRv5_DBNet"],
        ["P1-S2-02", "Pipeline 1", "Stage 2B Script Routing", "Visual Heuristic Router", "non_training_v1", "2026-12-12", "OCR Crops (Printed+HW)", "0", "1554", "1564", "Crop Classification", "Handwritten F1 / Recall", "10.88% F1 / 19.28% Recall", "REJECTED_LOW_HW_RECALL", "Insufficient handwritten recall under 13.6:1 imbalance", "Replaced by MobileNetV3-Small (pending training)", "reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_script_router_eval.json", "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/02_SCRIPT_ROUTING/Heuristic_Router"],
        ["P1-S2-03", "Pipeline 1", "Stage 2B Script Routing", "MobileNetV3-Small", "v1_prepared", "2026-12-12", "OCR Crops (Printed+HW)", "7458", "1554", "1564 (diagnostic)", "Crop Classification", "Macro F1 + HW Recall", "PENDING_TRAINING", "PENDING_MANUAL_TRAINING", "Balanced sampler + standard CE; 120.8 MiB VRAM", "Awaiting manual launch; locked test is diagnostic only", "configs/stage2_mobilenetv3_small_script_router.yaml", "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/02_SCRIPT_ROUTING/MobileNetV3_Small"],
        ["P1-S2-04", "Pipeline 1", "Stage 2C Printed Rec", "PaddleOCR PP-OCRv5 Mobile", "v4_ep04_best_acc", "2026-12-12", "OFPHIL Printed Crops", "6948", "1475", "1478", "Locked Test (Cropped)", "Norm Char Acc / Exact Match", "89.31% / 75.58%", "PRODUCTION_FROZEN", "Beats Official (70.37% EM) & Handoff V7 (59.47% EM)", "Cropped-text only; 3 long >120-char crops excluded", "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams", "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/03_PRINTED_RECOGNITION/PaddleOCR_Printed_V4"],
        ["P1-S2-05", "Pipeline 1", "Stage 2C Handwritten Rec", "PaddleOCR PP-OCRv5 Mobile", "official_pretrained", "2026-12-12", "OFPHIL Handwritten Crops", "0", "98", "83", "Locked Test (Cropped)", "Norm Char Acc / Exact Match", "49.69% / 32.53%", "PRODUCTION_FROZEN", "Best val EM (17.35%); fine-tuning degraded EM (12.24-14.29%)", "Low handwritten exact match; routes failures to MSW review", "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams", "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/04_HANDWRITTEN_RECOGNITION/Official_Pretrained"],
        ["P1-S2-06", "Pipeline 1", "Stage 2C Combined Rec", "Hybrid Frozen Stage 2", "v4_printed + official_hw", "2026-12-12", "Locked Test Combined", "6948", "1573", "1561", "Locked Test (Cropped)", "Norm Char Acc / Norm EM", "86.87% / 73.29%", "PRODUCTION_FROZEN", "Aggregated exact edit distances across all 1,561 crops", "Recognition-only; NOT end-to-end det+rec accuracy", "reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_ocr_frozen_verification.json", "01_PIPELINE_1_DOCUMENT_SCREENING/02_STAGE_2_OCR/06_MODEL_COMPARISON"],
        ["P1-S3-01", "Pipeline 1", "Stage 3 Element Localization", "Mask R-CNN (ResNet-50-FPN)", "legacy_2class", "NOT_AVAILABLE", "Legacy Weak-Box Split", "112", "33", "35", "Held-out Test", "Signature / Seal F1", "47.30% / 20.00%", "HISTORICAL_SUPERSEDED", "Replaced by YOLO11s-Seg for speed & true polygon masks", "Small n=35 split, weak rectangular masks", "models/archive/maskrcnn/training_metrics.json", "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/Mask_RCNN"],
        ["P1-S3-02", "Pipeline 1", "Stage 3 Element Localization", "YOLO11n", "final_v5_1024", "2026-12-08", "V5 Test Split", "NOT_AVAILABLE", "NOT_AVAILABLE", "NOT_AVAILABLE", "Held-out Test", "Box mAP50", "73.29%", "HISTORICAL_SUPERSEDED", "Superseded by YOLO11s-Seg V5 with segmentation masks", "Box-only detection, weaker SEAL_OR_STAMP (45.28%)", "reports/pipeline_1/stage_03_element_localization/yolo11n_final_v5/v5_test_1024.json", "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11n_Seg"],
        ["P1-S3-03", "Pipeline 1", "Stage 3 Element Localization", "YOLO11s-Seg", "v5_colab_best", "2026-12-12", "V6 Institutional Val", "743", "113", "104", "Institutional Val", "Box / Mask mAP50", "76.79% / 74.87%", "STAGED_PRODUCTION_READY", "Best Box & Mask mAP50; beats V6 10-ep (74.18% / 73.26%)", "SIGNATURE Box mAP50 67.59%; V7 P2+CLAHE prepared", "models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt", "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11s_Seg"],
        ["P1-S3-04", "Pipeline 1", "Stage 3 Element Localization", "YOLO11s-Seg P2+CLAHE", "v7_boosted_prepared", "2026-12-12", "V6 Institutional", "743", "113", "104", "Prepared", "Box / Mask mAP50", "PENDING_TRAINING", "READY_FOR_MANUAL_EXECUTION", "P2 small-object head + LAB-CLAHE + V5 59% weight transfer", "Awaiting manual training execution", "configs/yolo11s_seg_v7_boosted.yaml", "01_PIPELINE_1_DOCUMENT_SCREENING/03_STAGE_3_ELEMENT_LOCALIZATION/YOLO11s_Seg"],
        ["P1-S4-01", "Pipeline 1", "Stage 4 Manipulation Det", "EfficientNetV2-S", "v8_clean_imagenet", "2026-12-11", "Stage 4 Clean Split", "NOT_AVAILABLE", "NOT_AVAILABLE", "NOT_AVAILABLE", "Held-out Test", "Accuracy / ROC-AUC", "See Stage 4 reports", "PRODUCTION_SELECTED", "Clean ImageNet init mitigating watermark shortcuts", "Synthetic manipulation domain gap", "models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/best_model.pt", "01_PIPELINE_1_DOCUMENT_SCREENING/04_STAGE_4_MANIPULATION_DETECTION/EfficientNetV2_S"],
        ["P2-PA-01", "Pipeline 2", "Part A Interview Assessment", "SBERT + 4-Feature RF", "locked_test_253", "2026-12-12", "Part A Locked Test", "1013", "NOT_AVAILABLE", "253", "Locked Test", "Accuracy / Macro F1 / ROC-AUC", "84.19% / 84.17% / 0.9237", "EVALUATED_PENDING_HUMAN_VAL", "Zero template-family overlap; strong ROC-AUC", "pid_overlap=124; weaker Filipino language accuracy", "reports/pipeline_2/part_a_final_evaluation/part_a_locked_test_253_metrics.json", "02_PIPELINE_2_PATIENT_SCREENING/01_PART_A_INTERVIEW_ASSESSMENT/MODEL_COMPARISON"],
        ["P2-PB-01", "Pipeline 2", "Part B Eligibility (16-Feat)", "CatBoost + EBM Soft-Voting", "dev_10fold_oof", "2026-12-12", "Part B 16-Feat Dev (332)", "332 (10-fold)", "332 (OOF)", "83 (locked)", "10-fold StratifiedGroupKFold", "OOF Acc / F1 / ROC-AUC", "96.99% / 97.25% / 0.9839", "BLOCKED_AWAITING_MSW_244_SIGNOFF", "Zero patient leakage; 16 panel-compliant predictors", "Locked test & N=244 SOP1 final training pending MSW sign-off", "reports/pipeline_2/final_pretraining_verification/smotenc_dev_benchmark.json", "02_PIPELINE_2_PATIENT_SCREENING/02_PART_B_ELIGIBILITY_CLASSIFICATION/Soft_Voting_Ensemble"],
    ]
    with (idx / "MASTER_EXPERIMENT_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(inv_headers)
        w.writerows(inv_rows)

    # 2. MASTER_MODEL_COMPARISON.csv
    with (idx / "MASTER_MODEL_COMPARISON.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Stage", "Selected_Model", "Selected_Metric", "Baseline_or_Alt", "Alt_Metric", "Status", "Protocol_Note"])
        w.writerows([
            ["P1 Stage 2 Printed OCR", "PaddleOCR V4 Fine-Tuned", "89.31% CA / 75.58% EM", "Official Pretrained / Handoff V7", "88.90% / 70.37% | 85.38% / 59.47%", "READY_FOR_COMPARISON", "Identical 1,478 locked test crops"],
            ["P1 Stage 2 Handwritten OCR", "Official PP-OCRv5 Mobile", "49.69% CA / 32.53% EM (test); 17.35% EM (val)", "V4 Run3 / V4 FP32", "14.29% EM / 12.24% EM (val n=98)", "READY_FOR_COMPARISON", "Identical CPU eval protocol"],
            ["P1 Stage 2 Script Router", "MobileNetV3-Small (Pending)", "PENDING", "Non-Training Heuristic", "83.25% Acc / 19.28% HW Rec / 10.88% HW F1", "RETRAINING_REQUIRED", "Heuristic rejected; MobileNetV3 ready"],
            ["P1 Stage 3 Element Loc", "YOLO11s-Seg V5", "76.79% Box / 74.87% Mask mAP50", "YOLO11s-Seg V6 / YOLO11n V5 / Mask R-CNN", "74.18%/73.26% | 73.29% Box | 47.3% Sig F1", "READY_FOR_COMPARISON (V5 vs V6)", "Mask R-CNN used legacy n=35 weak-box split"],
            ["P2 Part B Eligibility", "CatBoost + EBM Soft-Voting", "96.99% Acc / 97.25% F1 / 0.9839 AUC", "CatBoost / EBM standalone", "96.39%/96.72% | 96.99%/97.25%/0.9884 AUC", "READY_FOR_COMPARISON (Dev OOF)", "Final N=244 training blocked on MSW sign-off"],
        ])

    # 3. CHECKPOINT_INVENTORY.csv
    with (idx / "CHECKPOINT_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Original_Path", "Size_MB", "SHA256", "Included_In_ZIP"])
        w.writerows(checkpoint_rows)

    # 4. SOURCE_ARTIFACT_REFERENCES.csv
    with (idx / "SOURCE_ARTIFACT_REFERENCES.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Original_Source_Path", "Archived_Path", "Size_Bytes", "SHA256", "Status"])
        w.writerows(ref_rows)

    # 5. Markdown Master Index files
    (idx / "README.md").write_text(
        "# OFPHIL Complete Research Experiment Archive\n\n"
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        "**Mode:** Read-only sanitized portable research archive (zero PII, zero secrets, zero binary weights).\n\n"
        "Start with `MASTER_RESEARCH_AUDIT.md`, `MASTER_EXPERIMENT_INVENTORY.csv`, and `EXPERIMENT_TIMELINE.md`.\n",
        encoding="utf-8",
    )
    (idx / "MASTER_RESEARCH_AUDIT.md").write_text(
        "# OFPHIL Master Research Audit\n\n"
        f"- **Total Archived Files:** {stats['archived_files']}\n"
        f"- **Checkpoints Inventoried (Excluded from ZIP for portability):** {stats['checkpoints_inventoried']}\n"
        f"- **Duplicate Files Excluded (SHA-256):** {stats['duplicates_excluded']}\n"
        f"- **Sensitive / PII / Raw Files Excluded:** {stats['sensitive_excluded']}\n\n"
        "All original metrics are preserved verbatim from repository artifacts.\n",
        encoding="utf-8",
    )
    (idx / "MASTER_MODEL_RESULTS.md").write_text(
        "# OFPHIL Master Model Results (Verified Repository Artifacts)\n\n"
        "- **Stage 1:** ResNet-50 `final_v6_jpeg95_10ep` (Production Selected).\n"
        "- **Stage 2 OCR (Frozen):** Printed V4 `89.31%` Norm CA / `75.58%` EM (`n=1,478`); Handwritten Official PP-OCRv5 `49.69%` Norm CA / `32.53%` EM (`n=83`); Combined Cropped `86.87%` Norm CA / `73.29%` EM (`n=1,561`, recognition-only).\n"
        "- **Stage 3:** YOLO11s-Seg V5 `76.79%` Box mAP50 / `74.87%` Mask mAP50 (`n=113` V6 val).\n"
        "- **Stage 4:** EfficientNetV2-S `v8_clean_imagenet` (Production Selected).\n"
        "- **Pipeline 2 Part A:** SBERT + 4-Feature RF `84.19%` Acc / `84.17%` Macro F1 / `0.9237` ROC-AUC (`n=253`).\n"
        "- **Pipeline 2 Part B:** 16-Feature CatBoost + EBM Soft-Voting `96.99%` OOF Acc / `97.25%` F1 / `0.9839` ROC-AUC (Dev `n=332`; final `N=244` cohort awaiting MSW sign-off).\n",
        encoding="utf-8",
    )
    (idx / "EXPERIMENT_TIMELINE.md").write_text(
        "# OFPHIL Chronological Research Experiment Timeline\n\n"
        "1. **Early Phase (Phase 04 / Legacy):** ResNet-50 baseline, Mask R-CNN weak-box localization (`n=35`), TrOCR exploration, initial 27/31-feature tabular eligibility models.\n"
        "2. **Mid Phase (Dec 4–8, 2026):** Transition to YOLO11n/YOLO11s-Seg for Stage 3; EfficientNetV2-S watermark/shortcut mitigation (`v3`→`v8`); PaddleOCR unified & printed fine-tuning.\n"
        "3. **Late Phase (Dec 11–12, 2026):** YOLO11s-Seg V5 Colab checkpoint (`76.79%` Box / `74.87%` Mask mAP50) & V6 institutional dataset correction (`743` train, `0` OOB); Hybrid Stage 2 OCR freeze (`86.87%` combined cropped CA across `1,561` crops, Google Cloud Vision disabled); Pipeline 2 Part B SOP 1 panel-compliant 16-feature `N=244` cohort finalization.\n"
        "4. **Current Pending Work:** MobileNetV3-Small script router training, 30-val / 30-test human DBNet polygon annotation, YOLO11s-Seg V7 Boosted (P2+CLAHE), and MSW 244-record sign-off for Part B locked test.\n",
        encoding="utf-8",
    )
    (idx / "FINAL_MODEL_SELECTION.md").write_text(
        "# OFPHIL Final Model Selection Summary\n\n"
        "| Stage | Selected Model | Status |\n|---|---|---|\n"
        "| P1 Stage 1 | ResNet-50 (`final_v6_jpeg95_10ep`) | Selected |\n"
        "| P1 Stage 2 Det | `PP-OCRv5_mobile_det` (DBNet) | Active (Full-doc eval pending) |\n"
        "| P1 Stage 2 Printed | PaddleOCR V4 Fine-Tuned (`best_accuracy.pdparams`) | Frozen |\n"
        "| P1 Stage 2 Handwritten | Official `en_PP-OCRv5_mobile_rec` | Frozen |\n"
        "| P1 Stage 3 | YOLO11s-Seg V5 (`yolo11s_seg_v5_best.pt`) | Staged Production-Ready |\n"
        "| P1 Stage 4 | EfficientNetV2-S (`staging_v8_clean_imagenet`) | Selected |\n"
        "| P2 Part A | SBERT + 4-Feature RF | Pending Human Validation |\n"
        "| P2 Part B | 16-Feature CatBoost + EBM Soft-Voting | Blocked on MSW 244-Record Sign-Off |\n",
        encoding="utf-8",
    )
    (idx / "RESEARCH_LIMITATIONS.md").write_text(
        "# OFPHIL Documented Research Limitations\n\n"
        "- Stage 2 `86.87%` accuracy is cropped-text recognition only (not end-to-end detection+recognition); full-doc DBNet polygon GT is pending.\n"
        "- Non-training script router had `19.28%` handwritten recall and was rejected; MobileNetV3-Small awaits training.\n"
        "- Handwritten OCR exact match remains `32.53%`; failed OCR routes to MSW review and never implies forgery or ineligibility.\n"
        "- Pipeline 2 Part B final training on `N=244` authentic records is blocked pending MSW validation worksheet sign-off and Statistician Certificate.\n"
        "- Synthetic document/tampering samples and small authentic subgroups are explicitly disclosed.\n",
        encoding="utf-8",
    )
    (idx / "MISSING_ARTIFACTS.md").write_text(
        "# Missing / Pending Research Artifacts\n\n"
        "1. Independent human-annotated 30-val and 30-test full-document DBNet text polygons (`stage2_dbnet_*_30_gt_template.json` ready).\n"
        "2. Trained MobileNetV3-Small script router checkpoint (`configs/stage2_mobilenetv3_small_script_router.yaml` ready).\n"
        "3. Signed 244-record MSW eligibility validation worksheet & Statistician Consultation Certificate.\n"
        "4. Actual (non-simulated) ISO/IEC 25010 IT expert, admin, and patient survey responses.\n",
        encoding="utf-8",
    )
    (ARCHIVE_DIR / "07_PENDING_EXPERIMENTS/Remaining_Research_Roadmap.md").write_text(
        "# Remaining Research Roadmap\n\n"
        "1. **MobileNetV3-Small Script Router:** Manual launch ready (`train_stage2_script_router_mobilenetv3.py`).\n"
        "2. **DBNet Full-Document Evaluation:** Annotate 30-val + 30-test via `tools/dbnet_annotator/server.py`, then run `evaluate_stage2_dbnet_detection.py`.\n"
        "3. **YOLO11s-Seg V7 Boosted (P2+CLAHE):** Manual launch ready (`train_yolo11s_seg_v7_boosted.py`).\n"
        "4. **Pipeline 2 Part B Locked Test:** Execute only after 244/244 MSW sign-off & Statistician Certificate.\n",
        encoding="utf-8",
    )


def main() -> None:
    if ARCHIVE_DIR.exists():
        shutil.rmtree(ARCHIVE_DIR)
    for rel_d in REQUIRED_DIRS:
        (ARCHIVE_DIR / rel_d).mkdir(parents=True, exist_ok=True)

    scan_roots = ["reports", "configs", "docs", "experiments", "runs", "output", "models", "scripts/training", "scripts/evaluation"]
    seen_hashes: Dict[str, str] = {}
    checkpoint_rows: List[list] = []
    ref_rows: List[list] = []

    archived_files = 0
    duplicates_excluded = 0
    sensitive_excluded = 0
    logs_count = 0
    reports_count = 0
    figures_count = 0

    for sr in scan_roots:
        base = ROOT / sr
        if not base.exists():
            continue
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in EXCLUDED_DIR_NAMES]
            for fn in fns:
                fp = Path(dp) / fn
                rel_posix = fp.relative_to(ROOT).as_posix()
                ext = fp.suffix.lower()

                if ext in BINARY_WEIGHT_EXTS:
                    sz_mb = round(fp.stat().st_size / (1024 * 1024), 2)
                    # Hash only checkpoints <= 250 MB to keep script fast
                    h = sha256_file(fp) if fp.stat().st_size <= 250 * 1024 * 1024 else "SKIPPED_GT_250MB"
                    checkpoint_rows.append([rel_posix, sz_mb, h, "NO_PORTABILITY"])
                    continue

                if SENSITIVE_RE.search(rel_posix):
                    sensitive_excluded += 1
                    continue

                if ext not in ALLOWED_ARTIFACT_EXTS:
                    continue

                # Skip huge non-figure files (> 25 MB)
                if fp.stat().st_size > 25 * 1024 * 1024:
                    continue

                h = sha256_file(fp)
                if h in seen_hashes:
                    duplicates_excluded += 1
                    ref_rows.append([rel_posix, seen_hashes[h], fp.stat().st_size, h, "DEDUPLICATED_EXACT_COPY"])
                    continue

                dest_dir = ARCHIVE_DIR / route_artifact(rel_posix)
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest_file = dest_dir / fn
                if dest_file.exists():
                    # Disambiguate filename collision with parent folder prefix
                    dest_file = dest_dir / f"{fp.parent.name}__{fn}"

                shutil.copy2(fp, dest_file)
                arch_rel = dest_file.relative_to(ARCHIVE_DIR).as_posix()
                seen_hashes[h] = arch_rel
                ref_rows.append([rel_posix, arch_rel, fp.stat().st_size, h, "ARCHIVED"])
                archived_files += 1
                if ext == ".log":
                    logs_count += 1
                elif ext in {".md", ".json"}:
                    reports_count += 1
                elif ext == ".png":
                    figures_count += 1

    # Add README marker to any otherwise empty folder so nothing is misleadingly empty
    for rel_d in REQUIRED_DIRS:
        dpath = ARCHIVE_DIR / rel_d
        if not any(dpath.iterdir()):
            (dpath / "STATUS_NOTE.md").write_text(
                f"# {dpath.name}\n\nNo standalone sanitized artifacts archived directly in this folder "
                "(either pending execution, historical/untrained, or consolidated in parent/comparison folder).\n",
                encoding="utf-8",
            )

    stats = {
        "archived_files": archived_files,
        "checkpoints_inventoried": len(checkpoint_rows),
        "duplicates_excluded": duplicates_excluded,
        "sensitive_excluded": sensitive_excluded,
        "logs_count": logs_count,
        "reports_count": reports_count,
        "figures_count": figures_count,
    }
    write_master_index(stats, checkpoint_rows, ref_rows)

    # Generate SHA256SUMS.txt across all archived files
    sums_lines = []
    all_files = sorted(p for p in ARCHIVE_DIR.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    for p in all_files:
        sums_lines.append(f"{sha256_file(p)}  {p.relative_to(ARCHIVE_DIR).as_posix()}")
    (ARCHIVE_DIR / "00_MASTER_INDEX/SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    # Compress to Desktop ZIP with single root folder OFPHIL_COMPLETE_RESEARCH_ARCHIVE/
    if ARCHIVE_ZIP.exists():
        ARCHIVE_ZIP.unlink()
    with zipfile.ZipFile(ARCHIVE_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(ARCHIVE_DIR.rglob("*")):
            if p.is_file():
                arcname = f"{ARCHIVE_NAME}/{p.relative_to(ARCHIVE_DIR).as_posix()}"
                zf.write(p, arcname)

    # Verify ZIP integrity
    with zipfile.ZipFile(ARCHIVE_ZIP, "r") as zf:
        bad = zf.testzip()
        zip_count = len(zf.namelist())

    result = {
        "zip_path": str(ARCHIVE_ZIP),
        "zip_size_mb": round(ARCHIVE_ZIP.stat().st_size / (1024 * 1024), 2),
        "zip_total_files": zip_count,
        "zip_integrity_ok": bad is None,
        **stats,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
