# OFPHIL Pipeline 1 — Final Consolidated Fine-Tuning Configuration

**Date:** 2026-11-30  
**Target GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM, PyTorch `2.5.1+cu121`, sequential execution)  
**Policy:** Configuration validation and dry-run audit only. Full training is NOT launched automatically. All existing datasets, annotations, production checkpoints (`models/phase_04/`), historical reports, and `backend/security/` modules are preserved untouched.

---

## 1. Complete Model Comparison Table

| Stage | Model | Max Epochs | Patience | Input Resolution | Batch Size | Optimizer | LR | Weight Decay | Scheduler | AMP | Status |
|---|---|---:|---:|---|---:|---|---:|---:|---|---|---|
| **Stage 1** | **ResNet-50** | 20 (`PROPOSED`) | 5 (`PROPOSED`) | `224 × 224` RGB (`VERIFIED`) | 16 (`VERIFIED`) | AdamW (`VERIFIED`) | `0.0001` (`PROPOSED`; prev test: `0.0002`) | `0.0001` (`VERIFIED`) | Cosine Annealing (`PROPOSED`) | Enabled (`VERIFIED`, `1,040.22 MB` peak) | **VERIFIED / READY** |
| **Stage 2A** | **PaddleOCR Detection** (`PP-OCRv6_medium_det`, DBNet) | 20 (`PROPOSED`) | 5 (`PROPOSED`) | Native DBNet (`NOT_APPLICABLE`) | Native (`NOT_APPLICABLE`) | Native PaddleOCR (`NOT_APPLICABLE`) | Native (`NOT_APPLICABLE`) | Native (`NOT_APPLICABLE`) | Native (`NOT_APPLICABLE`) | Native (`NOT_APPLICABLE`) | **BLOCKED** (No full-page det polygons / no standalone runner) |
| **Stage 2B** | **PaddleOCR Recognition** (`PP-OCRv6_medium_rec`, LCNetV4+SVTR+CTC) | 20 (`PROPOSED`; cfg: `10`) | 5 (`PROPOSED`; cfg: `4`) | `48 × 640` (`CONFIGURED`) | 8 (`CONFIGURED`) | Native PaddleOCR (`CONFIGURED`) | `5.0e-05` (`CONFIGURED`) | `0.0001` (`CONFIGURED`) | Native cosine/min_lr `1.0e-06` (`CONFIGURED`) | Native (`CONFIGURED`) | **BLOCKED** (No standalone PaddleOCR training runner in repo) |
| **Stage 3** | **Mask R-CNN + ResNet-50-FPN** | 20 (`PROPOSED`) | 5 (`PROPOSED`) | Max dim `800` (`VERIFIED`) | 2 (`PROPOSED`; prev test: `1`) | SGD (`VERIFIED`, mom `0.9`) | `0.005` (`PROPOSED`; prev test: `0.0025`) | `0.0001` (`VERIFIED`) | StepLR (`PROPOSED`) | Conditional (`PROPOSED`; test ran FP32 at `1,663.61 MB`) | **VERIFIED / READY (BBox Detection Only)** |
| **Stage 4A** | **EfficientNetV2-S (ID Forgery)** | 20 (`CONFIGURED`) | 5 (`CONFIGURED`) | `384 × 384` RGB (`CONFIGURED`) | 2 (`CONFIGURED`, grad accum 4) | AdamW (`CONFIGURED`) | `0.0001` (`CONFIGURED`) | `0.0001` (`CONFIGURED`) | CosineAnnealingLR (`CONFIGURED`) | Enabled (`VERIFIED`, `578.56 MB` peak) | **CONDITIONALLY_READY** (Modality confound noted) |
| **Stage 4B** | **EfficientNetV2-S (Supporting Docs)** | 20 (`CONFIGURED`) | 5 (`CONFIGURED`) | `384 × 384` RGB (`CONFIGURED`) | 2 (`CONFIGURED`, grad accum 4) | AdamW (`CONFIGURED`) | `0.0001` (`CONFIGURED`) | `0.0001` (`CONFIGURED`) | CosineAnnealingLR (`CONFIGURED`) | Enabled (`VERIFIED`, `578.56 MB` peak) | **CONFIGURED / READY** |
| **Stage 5** | **NoisePrint++, ORB+RANSAC, Metadata, ELA** | `NOT_APPLICABLE` | `NOT_APPLICABLE` | Native / EXIF-aligned | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | **VERIFIED** (Inference / deterministic) |
| **Stage 6** | **Dynamic Weighted Evidence Aggregation** | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | **VERIFIED** |

---

## 2. Dataset Statistics, Split Readiness & Quality Controls

| Model | Dataset / Manifest | Verified Samples | Split & Grouping Status | Key Caveats / Prerequisites |
|---|---|---:|---|---|
| **Stage 1: ResNet-50** | `group_split_manifest_resnet50.csv` | `825` (`570 train / 123 val / 132 test`) | `VERIFIED` (`0` SHA-256 & `0` dHash cross-split leakage) | Held-out test (`132`) never used for tuning/selection. |
| **Stage 2A: PaddleOCR Det** | None (`15,043/3,536/2,778` are rec crops) | `0` full-page det polygons | `BLOCKED` | Requires full-page polygon annotations + official PaddleOCR `tools/train.py`. |
| **Stage 2B: PaddleOCR Rec** | `data/interim/document_processing/paddleocr_dataset/` | `15,043 train / 3,536 val / 2,778 test` (`114` chars) | `VERIFIED` (held-out test untouched) | Requires official PaddleOCR training runner (`tools/train.py`). |
| **Stage 3: Mask R-CNN** | `group_split_manifest_maskrcnn.csv` | `490` (`69 val / 77 test`) | `VERIFIED` (`0` SHA-256 leakage) | Rectangular bbox annotations only (`SIGNATURE`, `STAMP_OR_SEAL`); do not claim pixel-accurate Mask AP. |
| **Stage 4A: EfficientNetV2-S ID** | `image_quality_authenticity_annotations.csv` (`government_id`) | `372` (`82 AUTHENTIC` / `290 SYNTHETIC_MANIPULATED`) | `CONFIGURED` (`364` unique SHA-256 -> `8` dup groups) | **Modality Confound:** `72/82` (**87.8%**) authentic IDs are photocopies vs. `100%` digital color renders for synthetic IDs. `0` verified real-world counterfeits. |
| **Stage 4B: EfficientNetV2-S Docs** | `image_quality_authenticity_annotations.csv` (non-ID) | `524` (`153 AUTHENTIC` / `371 SYNTHETIC_MANIPULATED`) | `CONFIGURED` (`500` unique SHA-256 -> `24` dup groups; `0` overlap with 4A) | Evaluate overall AND per supporting-document type (`certificate_of_indigency`, `electricity_bill`, `water_bill`, `medical_certificate`). |

### Mandatory Quality & Validation Controls (All Trainable Models)
- Fixed random seed (`seed = 42`), EXIF-aware loading (`PIL.ImageOps.exif_transpose`), grouped document-level splitting (SHA-256 + dHash), class-weighted loss or class-aware sampling, best checkpoint selection by validation Macro-F1 (or detection F1@0.50 for Stage 3), early stopping with `patience = 5`, full per-epoch logging (loss, accuracy, precision, recall, Macro-F1, confusion matrix, LR, duration, peak VRAM), and strict held-out test isolation.

---

## 3. Recommended Sequential Training Execution Order (RTX 3050 4 GB VRAM)

1. **Stage 4B — EfficientNetV2-S Supporting Documents** (`524` samples, `578.56 MB` peak VRAM, no modality confound)
2. **Stage 4A — EfficientNetV2-S ID Forgery** (`372` samples, `578.56 MB` peak VRAM, clearly labeled synthetic manipulation experiment with photocopy-vs-color caveat)
3. **Stage 1 — ResNet-50** (optional 20-epoch cosine-annealing rerun if replacing the verified 8-epoch experimental checkpoint `val_macro_f1=0.9724`)
4. **Stage 3 — Mask R-CNN + ResNet-50-FPN** (20-epoch detection run; verify BS=2 VRAM stability vs BS=1 fallback)
5. **Stage 2B — PaddleOCR Recognition** (only after installing official PaddleOCR training runner)
6. **Stage 2A — PaddleOCR Detection** (remains `BLOCKED` until full-page polygon annotations exist)

---

## 4. Exact Commands for Controlled Dry-Run & Training

```powershell
# 1. Dry-run configuration & dataset verification (NO training)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\forgery_detection\train_efficientnetv2s_documents.py --dry-run
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\forgery_detection\train_efficientnetv2s_id.py --dry-run

# 2. Controlled Stage 4B training (run ONLY when explicitly approved)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\forgery_detection\train_efficientnetv2s_documents.py --config experiments\configs\pipeline_1_document_processing\stage4b_efficientnetv2s_documents.yaml

# 3. Controlled Stage 4A training (run ONLY when explicitly approved)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\forgery_detection\train_efficientnetv2s_id.py --config experiments\configs\pipeline_1_document_processing\stage4a_efficientnetv2s_id.yaml
```
""",Overwrite:true,Path: