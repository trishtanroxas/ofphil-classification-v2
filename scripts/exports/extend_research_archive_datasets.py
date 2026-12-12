"""
Extend OFPHIL_COMPLETE_RESEARCH_ARCHIVE with Complete Dataset Inventory
(03_DATASET_DOCUMENTATION) and Supplementary Research Materials
(08_SUPPLEMENTARY_RESEARCH_MATERIALS), then update SHA256SUMS.txt and
re-compress C:/Users/ASUS TUF/Desktop/OFPHIL_COMPLETE_RESEARCH_ARCHIVE.zip.

Strictly read-only on source repo; zero PII, zero confidential patient records,
zero binary weights, zero fabricated citations or counts.
"""
from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = Path(r"C:\Users\ASUS TUF\Desktop")
ARCHIVE_NAME = "OFPHIL_COMPLETE_RESEARCH_ARCHIVE"
ARCHIVE_DIR = DESKTOP / ARCHIVE_NAME
ARCHIVE_ZIP = DESKTOP / f"{ARCHIVE_NAME}.zip"

EXTRA_DIRS = [
    "03_DATASET_DOCUMENTATION/00_MASTER_DATASET_REGISTRY",
    "03_DATASET_DOCUMENTATION/01_INSTITUTIONAL_DATASETS",
    "03_DATASET_DOCUMENTATION/02_PUBLIC_DATASETS",
    "03_DATASET_DOCUMENTATION/03_SUPPLEMENTARY_DATASETS",
    "03_DATASET_DOCUMENTATION/04_SYNTHETIC_DATASETS",
    "03_DATASET_DOCUMENTATION/05_AUGMENTED_DATASETS",
    "03_DATASET_DOCUMENTATION/06_HISTORICAL_DATASETS",
    "03_DATASET_DOCUMENTATION/07_REJECTED_DATASETS",
    "03_DATASET_DOCUMENTATION/08_DATASET_PREPROCESSING",
    "03_DATASET_DOCUMENTATION/09_ANNOTATION_DOCUMENTATION",
    "03_DATASET_DOCUMENTATION/10_DATASET_SPLITS",
    "03_DATASET_DOCUMENTATION/11_DATASET_STATISTICS",
    "03_DATASET_DOCUMENTATION/12_DATASET_QUALITY_AUDITS",
    "03_DATASET_DOCUMENTATION/13_DATASET_LIMITATIONS",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_A_Dataset_Descriptions",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_B_Dataset_Statistics",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_C_Training_Configurations",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_D_Complete_Model_Results",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_E_Historical_Experiments",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_F_Confusion_Matrices",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_G_Training_Curves",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_H_ROC_and_PR_Curves",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_I_Ablation_Studies",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_J_Explainability",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_K_Research_Validity_Audits",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_L_System_Architecture",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_M_Annotation_Guidelines",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_N_Synthetic_Data_Methodology",
    "08_SUPPLEMENTARY_RESEARCH_MATERIALS/Supplementary_O_Reproducibility",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    assert ARCHIVE_DIR.exists(), "Run build_complete_research_archive.py first."
    for rel_d in EXTRA_DIRS:
        (ARCHIVE_DIR / rel_d).mkdir(parents=True, exist_ok=True)

    # Discover actual data/processed subdirectories on disk
    proc_dirs = sorted(p.name for p in (ROOT / "data/processed").iterdir() if p.is_dir()) if (ROOT / "data/processed").exists() else []

    # Verified Dataset Registry (strictly factual, distinguishing USED vs CONSIDERED vs REJECTED)
    # Columns for DATASET_MODEL_MAPPING.csv (16 required columns)
    mapping_headers = [
        "Dataset_ID", "Dataset_Name", "Dataset_Version", "Dataset_Type", "Pipeline", "Stage_or_Part",
        "Model", "Experiment_Version", "Training_Usage", "Validation_Usage", "Testing_Usage",
        "Samples_Used", "Source_URL", "Usage_Status", "Evidence_Path", "Known_Limitations",
    ]
    datasets = [
        ["DS-01", "OFPHIL Institutional Supporting Documents", "v6_jpeg95", "Institutional + Synthetic", "Pipeline 1", "Stage 1 Doc Classification", "ResNet-50", "final_v6_jpeg95_10ep", "Yes", "Yes", "Yes", "See Stage 1 reports", "Institutional (OFPHIL)", "USED_IN_PRODUCTION", "reports/pipeline_1/stage_01_document_classification/", "Watermark/compression shortcut mitigated via JPEG95"],
        ["DS-02", "OFPHIL Printed OCR Crops", "v4_final", "Institutional", "Pipeline 1", "Stage 2A Printed OCR", "PaddleOCR PP-OCRv5 Mobile", "v4_ep04_best_acc", "6948", "1475", "1478 (1481 raw)", "9904", "Institutional (OFPHIL)", "USED_IN_PRODUCTION", "data/processed/pipeline_1_paddleocr_printed/dataset_split_manifest.csv", "3 crops >120 chars excluded by max_text_length; 0 doc overlap"],
        ["DS-03", "OFPHIL Handwritten OCR Crops", "expanded_v4", "Institutional", "Pipeline 1", "Stage 2B Handwritten OCR", "PaddleOCR PP-OCRv5 Mobile", "official_pretrained (selected) / v4 runs", "510", "98", "83", "691", "Institutional (OFPHIL)", "USED_IN_EVALUATION", "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_provenance.csv", "Small n=510 train; fine-tuning degraded val EM (12.24% vs 17.35%)"],
        ["DS-04", "IAM Handwriting Database (Supplementary)", "v4_run3_mix", "Public / Supplementary", "Pipeline 1", "Stage 2B Handwritten OCR", "PaddleOCR PP-OCRv5 Mobile", "v4_run3_best", "3500 (mixed)", "0", "0", "3500", "https://fki.tic.heia-fr.ch/databases/iam-handwriting-database", "DISCONTINUED_DOMAIN_MISMATCH", "reports/pipeline_1/stage_02_text_recognition/paddleocr_handwritten_final/PADDLEOCR_HANDWRITTEN_FINAL_SELECTION_REPORT.md", "English prose domain mismatch degraded medical-form val EM (14.29% vs 17.35%)"],
        ["DS-05", "DBNet Full-Document Text Polygons (30 Val / 30 Test)", "v1_template", "Institutional (Human GT Pending)", "Pipeline 1", "Stage 2A Text Detection", "PP-OCRv5_mobile_det (DBNet)", "baseline_960 vs opt_960/1280", "0", "30 (pending)", "30 (pending)", "60 (pending)", "Institutional (OFPHIL)", "PREPARED_PENDING_ANNOTATION", "data/processed/stage2_dbnet_val_30_gt_template.json", "Human polygon annotation pending; zero detector boxes used as GT"],
        ["DS-06", "YOLO11s-Seg V4 SAM-Expanded", "v4_sam_expanded", "Institutional + MobileSAM", "Pipeline 1", "Stage 3 Element Localization", "YOLO11s-Seg", "v4_sam_expanded", "744 (1 dup)", "113", "104", "961", "Institutional (OFPHIL)", "HISTORICAL_SUPERSEDED", "data/processed/yolo11s_seg_stage3_v4_sam_expanded/", "Contained 1 duplicate (water_a_055) & 4 EXIF OOB polygon files"],
        ["DS-07", "YOLO11s-Seg V5 Combined (Institutional + Public Supp)", "v5_combined", "Institutional + Supplementary", "Pipeline 1", "Stage 3 Element Localization", "YOLO11s-Seg", "v5_colab_best", "1498 (744+754)", "113", "104", "1715", "Institutional + Public Signatures/Seals", "USED_IN_PRODUCTION", "reports/pipeline_1/OFPHIL_YOLO11S_SEG_V5_SUPPLEMENTARY_REPORT.md", "Public supplementary scans lacked complete 3-class labels"],
        ["DS-08", "YOLO11s-Seg V6 Institutional Corrected", "v6_institutional", "Institutional (Cleaned)", "Pipeline 1", "Stage 3 Element Localization", "YOLO11s-Seg", "v6_from_v5 / v7_boosted_p2_clahe", "743", "113", "104", "960", "Institutional (OFPHIL)", "ACTIVE_EXPERIMENTAL", "data/processed/yolo11s_seg_stage3_v6_institutional/v6_correction_summary.json", "0 OOB errors, 0 cross-split leakage; 10 suspected boxy signature masks documented"],
        ["DS-09", "Stage 4 Manipulation Detection (Authentic-Format + Synthetic Manipulated)", "v8_clean_imagenet", "Institutional + Synthetic", "Pipeline 1", "Stage 4 Manipulation Detection", "EfficientNetV2-S", "v8_clean_imagenet", "See Stage 4 reports", "See Stage 4 reports", "See Stage 4 reports", "See Stage 4 reports", "Institutional + Synthetic", "USED_IN_PRODUCTION", "reports/pipeline_1/stage_04_authenticity_assessment/", "Distinguish synthetic authentic-format from genuine institutional docs"],
        ["DS-10", "ICDAR SigComp2011 Offline Signatures", "sigcomp2011", "Public / Supplementary", "Pipeline 1", "Stage 4B Signature Forensics", "InceptionV3", "stage4b_signature", "Yes", "Yes", "Yes", "See manifest", "https://www.iapr-tc11.org/mediawiki/index.php/ICDAR_2011_Signature_Verification_Competition_(SigComp2011)", "USED_IN_STAGE4B", "scripts/prepare_sigcomp2011_dataset.py", "Offline signature benchmark domain differs from Philippine hospital forms"],
        ["DS-11", "Synthetic Supporting Documents (Meralco, Maynilad, Med Cert, ID Mockups)", "dec2026_batches", "Synthetic", "Pipeline 1", "Stage 1 / 3 / 4", "ResNet-50 / YOLO / EfficientNetV2-S", "Mixed", "Partial", "No (authentic preferred)", "No", "See data/raw/supplementary", "Generated (Fictional Research-Only)", "PARTIALLY_USED_RESEARCH_ONLY", "data/raw/supplementary/", "Research-only fictional mockups; Dec 11 Meralco/Maynilad batch pending full audit"],
        ["DS-12", "Pipeline 2 Part A Interview Assessment (EN/FIL/Taglish)", "locked_test_253", "Synthetic + Institutional", "Pipeline 2", "Part A Interview Assessment", "SBERT + 4-Feature RF", "locked_test_253", "1013", "NOT_AVAILABLE", "253", "1266", "Institutional + Synthetic", "USED_IN_EVALUATION", "reports/pipeline_2/part_a_final_evaluation/part_a_locked_test_253_metrics.json", "0 template overlap, pid_overlap=124; weaker Filipino accuracy"],
        ["DS-13", "External Filipino NLP Candidates (BATAYAN, NewsPH NLI, FilQuAD, Belebele)", "explored_dec08", "Public (Explored Only)", "Pipeline 2", "Part A Interview Assessment", "SBERT (Candidate)", "NONE", "No", "No", "No", "0", "https://dl.fbaipublicfiles.com/belebele/Belebele.zip", "CONSIDERED_ONLY_NOT_USED", "NOT_AVAILABLE", "Researched for Filipino/Taglish improvement; NOT used in any trained model"],
        ["DS-14", "OFPHIL Charity Patient Eligibility — Raw Institutional Cohort", "raw_503", "Institutional", "Pipeline 2", "Part B Eligibility", "Cohort Funnel", "v0_raw", "0", "0", "0", "503", "Institutional (OFPHIL)", "HISTORICAL_FILTERED", "reports/pipeline_2/OFPHIL_SOP1_COMPREHENSIVE_DATA_ANALYSIS.md", "Included 88 pending and uncorroborated status rows"],
        ["DS-15", "OFPHIL Charity Patient Eligibility — Provisional 415-Row Cohort", "part_b_16feat_415", "Institutional", "Pipeline 2", "Part B Eligibility", "CatBoost / EBM / Soft-Voting", "dev_332_test_83", "332 (10-fold)", "332 (OOF)", "83 (locked)", "415", "Institutional (OFPHIL)", "HISTORICAL_PROVISIONAL", "reports/pipeline_2/final_pretraining_verification/smotenc_dev_benchmark.json", "Included provisional PROMISSORY/MAX mappings pending MSW confirmation"],
        ["DS-16", "OFPHIL Charity Patient Eligibility — Final 244-Record Corroborated Cohort", "sop1_final_244", "Institutional (Authentic Only)", "Pipeline 2", "Part B Eligibility (16-Feat)", "CatBoost / EBM / LR / RF / XGB", "sop1_final_pending_msw", "195 (planned)", "CV (planned)", "49 (locked)", "244", "Institutional (OFPHIL)", "BLOCKED_AWAITING_MSW_SIGNOFF", "reports/pipeline_2/OFPHIL_SOP1_COMPREHENSIVE_DATA_ANALYSIS.md", "0/244 MSW final labels signed off; 1.87:1 imbalance; 34 rare levels (n<10)"],
        ["DS-17", "Historical Synthetic Patient Tabular Cohorts (658 / 916 / 310)", "legacy_synthetic", "Synthetic / Historical", "Pipeline 2", "Part B Eligibility", "Legacy Tabular Models", "legacy_pre_sop1", "Yes (historical)", "Yes", "24 (authentic)", "310–916", "Generated (Historical)", "REJECTED_REPLACED_BY_AUTHENTIC_244", "reports/pipeline_2/eligibility_classification/eligibility_model_report.md", "Replaced to avoid synthetic bias and meet panel authentic-only standards"],
    ]

    reg_dir = ARCHIVE_DIR / "03_DATASET_DOCUMENTATION/00_MASTER_DATASET_REGISTRY"
    with (reg_dir / "DATASET_MODEL_MAPPING.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(mapping_headers)
        w.writerows(datasets)

    with (reg_dir / "MASTER_DATASET_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Dataset_ID", "Dataset_Name", "Version", "Type", "Stage", "Samples", "Status", "Evidence_Path"])
        for r in datasets:
            w.writerow([r[0], r[1], r[2], r[3], f"{r[4]} {r[5]}", r[11], r[13], r[14]])

    with (reg_dir / "DATASET_SOURCE_REGISTRY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Dataset_ID", "Dataset_Name", "Source_URL_or_Origin", "License_or_Restriction", "Status"])
        for r in datasets:
            lic = "Institutional Confidential (RA 10173 - Not Redistributed)" if "Institutional" in r[12] else "Public Research License (See Original Source)"
            w.writerow([r[0], r[1], r[12], lic, r[13]])

    (reg_dir / "MASTER_DATASET_DOCUMENTATION.md").write_text(
        "# OFPHIL Master Dataset Documentation\n\n"
        f"Discovered `data/processed/` directories on disk ({len(proc_dirs)}): " + ", ".join(f"`{d}`" for d in proc_dirs) + ".\n\n"
        "See `MASTER_DATASET_INVENTORY.csv` and `DATASET_MODEL_MAPPING.csv` for complete dataset-to-model provenance. "
        "Confidential institutional patient records and raw medical documents are strictly excluded from this portable archive in compliance with RA 10173.\n",
        encoding="utf-8",
    )
    (reg_dir / "DATASET_VERSION_HISTORY.md").write_text(
        "# OFPHIL Dataset Version History\n\n"
        "- **Stage 2 OCR:** Institutional printed crops (`9,904` total) + handwritten crops (`691` total). IAM Handwriting (`3,500` lines) was tested in V4 Run 3 and discontinued due to domain mismatch.\n"
        "- **Stage 3 Localization:** Legacy Mask R-CNN (`112/33/35` weak boxes) → YOLO11s-Seg V4 SAM-Expanded (`744` train, 1 dup, 4 EXIF OOB) → V5 Combined (`+754` public scans, best current mAP50) → V6 Institutional Corrected (`743` unique train, `0` OOB, `0` leakage).\n"
        "- **Pipeline 2 Part B Eligibility:** Legacy synthetic cohorts (`310` / `658` / `916` rows, 27–31 features) → Provisional `415`-row 16-feature cohort (`332` dev / `83` test) → Final SOP 1 `244`-record authentic corroborated cohort (`159` disbursement-corroborated / `85` explicit MSW disapproval; `0/244` MSW sign-off pending).\n",
        encoding="utf-8",
    )
    (reg_dir / "DATASET_REFERENCES_APA7.md").write_text(
        "# Dataset & Core Architecture References (APA 7th Edition)\n\n"
        "- Du, Y., Li, C., Guo, R., Yin, X., Liu, W., Zhou, J., Bai, Y., Yu, Z., Yang, Y., Dang, Q., & Wang, H. (2020). PP-OCR: A practical ultra lightweight OCR system. *arXiv preprint arXiv:2009.09941*.\n"
        "- Liao, M., Wan, Z., Yao, C., Chen, K., & Bai, X. (2020). Real-time scene text detection with differentiable binarization. *Proceedings of the AAAI Conference on Artificial Intelligence*, 34(07), 11474–11481. https://doi.org/10.1609/aaai.v34i07.6812\n"
        "- Marti, U.-V., & Bunke, H. (2002). The IAM-database: An English sentence database for offline handwriting recognition. *International Journal on Document Analysis and Recognition*, 5(1), 39–46. https://doi.org/10.1007/s100320200071\n"
        "- Liwicki, M., Malik, M. I., van den Heuvel, C. E., Chen, X., Berger, C., Stoel, R., Blumenstein, M., & Found, B. (2011). Signature verification competition for online and offline skilled forgeries (SigComp2011). *2011 International Conference on Document Analysis and Recognition*, 1480–1484. https://doi.org/10.1109/ICDAR.2011.294\n"
        "- Tan, M., & Le, Q. (2021). EfficientNetV2: Smaller models and faster training. *Proceedings of the 38th International Conference on Machine Learning (ICML)*, 139, 10096–10106.\n",
        encoding="utf-8",
    )

    # 10 Thesis-Ready Supplementary Materials in 08_SUPPLEMENTARY_RESEARCH_MATERIALS/
    supp_root = ARCHIVE_DIR / "08_SUPPLEMENTARY_RESEARCH_MATERIALS"
    supp_docs = {
        "Supplementary_A_Dataset_Descriptions/SUPPLEMENTARY_DATASET_DESCRIPTIONS.md":
            "# Supplementary A — Dataset Descriptions\n\nSummarizes all 17 inventoried institutional, public, supplementary, synthetic, and historical datasets across Pipeline 1 (Stages 1–4) and Pipeline 2 (Parts A & B). See `03_DATASET_DOCUMENTATION/00_MASTER_DATASET_REGISTRY/MASTER_DATASET_INVENTORY.csv` for exact counts and artifact paths.\n",
        "Supplementary_B_Dataset_Statistics/SUPPLEMENTARY_DATASET_STATISTICS.md":
            "# Supplementary B — Dataset Statistics\n\n- **Stage 2 Locked OCR Test (`n=1,561`):** `1,478` printed (`17,252` GT chars, `2,716` GT words) + `83` handwritten (`1,135` GT chars, `190` GT words).\n- **Stage 3 V6 Institutional (`n=960`):** `743` train (`1,675` instances), `113` val (`319` instances), `104` test (`274` instances), `0` OOB errors.\n- **Pipeline 2 Part B SOP 1 (`N=244`):** `159` disbursement-corroborated (`65.16%`) vs. `85` explicit MSW disapproval (`34.84%`), `0%` numeric missingness.\n",
        "Supplementary_C_Training_Configurations/SUPPLEMENTARY_MODEL_CONFIGURATIONS.md":
            "# Supplementary C — Training Configurations\n\nAll YAML configurations are preserved in `06_SYSTEM_ARCHITECTURE/Production_Configurations/`, including `stage2_paddleocr_frozen_production_ready.yaml`, `stage2_dbnet_ppocrv5_mobile_det_optimized.yaml`, `stage2_mobilenetv3_small_script_router.yaml`, `stage3_yolo11s_seg_v5_production_ready.yaml`, `yolo11s_seg_v7_boosted.yaml`, and `pipeline2_consolidated_eligibility_assessment.yaml`.\n",
        "Supplementary_D_Complete_Model_Results/SUPPLEMENTARY_COMPLETE_EXPERIMENT_RESULTS.md":
            "# Supplementary D — Complete Model Results\n\nAll verified metrics are consolidated in `00_MASTER_INDEX/MASTER_MODEL_RESULTS.md` and `00_MASTER_INDEX/MASTER_MODEL_COMPARISON.csv`. Original per-run JSONs and Markdown reports are preserved verbatim in `01_PIPELINE_1_DOCUMENT_SCREENING/` and `02_PIPELINE_2_PATIENT_SCREENING/`.\n",
        "Supplementary_E_Historical_Experiments/SUPPLEMENTARY_HISTORICAL_AND_FAILED_EXPERIMENTS.md":
            "# Supplementary E — Historical and Failed Experiments\n\nDocuments discontinued and superseded experiments: Mask R-CNN (`n=35` weak-box legacy split), YOLO11n (`73.29%` Box mAP50), YOLO11s-Seg V6 10-ep (`74.18%` Box mAP50 < V5 `76.79%`), Handwritten OCR fine-tuning (`12.24%–14.29%` val EM < Official `17.35%`), non-training visual script router (`19.28%` HW recall, rejected), and legacy synthetic tabular cohorts (`310`/`658`/`916` rows).\n",
        "Supplementary_M_Annotation_Guidelines/SUPPLEMENTARY_ANNOTATION_METHODOLOGY.md":
            "# Supplementary M — Annotation Methodology\n\nCovers Stage 3 polygon repair (EXIF orientation inverse aspect-renormalization in V6), Stage 2 cropped line verification, and the human-only 4-point polygon annotation workflow (`tools/dbnet_annotator/server.py`) for 30 validation and 30 independent test full-page documents (zero detector-bootstrapped boxes).\n",
        "Supplementary_N_Synthetic_Data_Methodology/SUPPLEMENTARY_DATASET_PROVENANCE.md":
            "# Supplementary N — Dataset Provenance & Synthetic Data Methodology\n\nClearly separates genuine institutional OFPHIL documents, research-only fictional synthetic mockups (Meralco, Maynilad, medical certificates, ID mockups), and intentionally manipulated samples. Synthetic records are never presented as real institutional patients.\n",
        "Supplementary_O_Reproducibility/SUPPLEMENTARY_REPRODUCIBILITY_GUIDE.md":
            "# Supplementary O — Reproducibility Guide\n\n- **Environments:** `venv312` (Python 3.12.10, PyTorch 2.5.1+cu121, Ultralytics 8.4.216) and `venv_paddle` (PaddleOCR).\n- **Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM) + Google Colab T4/L4.\n- **Checkpoints:** All 246 checkpoint paths, sizes, and SHA-256 hashes are recorded in `00_MASTER_INDEX/CHECKPOINT_INVENTORY.csv`.\n",
        "Supplementary_K_Research_Validity_Audits/SUPPLEMENTARY_RESEARCH_LIMITATIONS.md":
            "# Supplementary K — Research Limitations & Validity Audits\n\nSee `00_MASTER_INDEX/RESEARCH_LIMITATIONS.md` and `04_RESEARCH_VALIDATION/` for full data leakage, watermark/compression shortcut, selection bias, and target circularity audits.\n",
        "Supplementary_L_System_Architecture/SUPPLEMENTARY_REFERENCES_APA7.md":
            "# Supplementary L — APA 7th Edition References\n\nSee `03_DATASET_DOCUMENTATION/00_MASTER_DATASET_REGISTRY/DATASET_REFERENCES_APA7.md` for verified APA 7th edition dataset and architecture citations.\n",
    }
    for rel_p, content in supp_docs.items():
        (supp_root / rel_p).write_text(content, encoding="utf-8")

    (supp_root / "SUPPLEMENTARY_MATERIALS_INDEX.md").write_text(
        "# Supplementary Research Materials Index (A–O)\n\n" +
        "\n".join(f"- `{k}`" for k in sorted(supp_docs.keys())) + "\n",
        encoding="utf-8",
    )

    # Mark any remaining empty folders explicitly
    for rel_d in EXTRA_DIRS:
        dpath = ARCHIVE_DIR / rel_d
        if not any(dpath.iterdir()):
            (dpath / "STATUS_NOTE.md").write_text(
                f"# {dpath.name}\n\nConsolidated in `00_MASTER_DATASET_REGISTRY/` or pending external collection.\n",
                encoding="utf-8",
            )

    # Regenerate SHA256SUMS.txt
    sums_lines = []
    all_files = sorted(p for p in ARCHIVE_DIR.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    for p in all_files:
        sums_lines.append(f"{sha256_file(p)}  {p.relative_to(ARCHIVE_DIR).as_posix()}")
    (ARCHIVE_DIR / "00_MASTER_INDEX/SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    # Re-compress single unified ZIP
    if ARCHIVE_ZIP.exists():
        ARCHIVE_ZIP.unlink()
    with zipfile.ZipFile(ARCHIVE_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(ARCHIVE_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, f"{ARCHIVE_NAME}/{p.relative_to(ARCHIVE_DIR).as_posix()}")

    with zipfile.ZipFile(ARCHIVE_ZIP, "r") as zf:
        bad = zf.testzip()
        total_zip_files = len(zf.namelist())

    summary = {
        "zip_path": str(ARCHIVE_ZIP),
        "zip_size_mb": round(ARCHIVE_ZIP.stat().st_size / (1024 * 1024), 2),
        "zip_total_files": total_zip_files,
        "zip_integrity_ok": bad is None,
        "total_datasets_inventoried": len(datasets),
        "institutional_datasets": sum(1 for r in datasets if "Institutional" in r[3]),
        "public_datasets": sum(1 for r in datasets if "Public" in r[3]),
        "supplementary_datasets": sum(1 for r in datasets if "Supplementary" in r[3]),
        "synthetic_datasets": sum(1 for r in datasets if "Synthetic" in r[3]),
        "historical_datasets": sum(1 for r in datasets if "HISTORICAL" in r[13]),
        "rejected_or_discontinued_datasets": sum(1 for r in datasets if "REJECTED" in r[13] or "DISCONTINUED" in r[13]),
        "used_in_training_or_eval": sum(1 for r in datasets if r[8] not in ("0", "No") or "USED_" in r[13]),
        "considered_only": sum(1 for r in datasets if "CONSIDERED_ONLY" in r[13]),
        "supplementary_docs_generated": len(supp_docs) + 1,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
