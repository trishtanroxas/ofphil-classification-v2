# OFPHIL Pipeline 1 — Training Execution Guide

**Date:** 2026-11-30  
**Environment:** Windows, Python 3.12 (`venv312`), NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM)  
**Launcher:** `experiments/scripts/pipeline_1_document_processing/run_training.py`

---

## 1. Environment Activation (`venv312`)

Open PowerShell in the repository root and activate `venv312`:

```powershell
cd "C:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2"
.\venv312\Scripts\Activate.ps1
```

---

## 2. Exact Paths & Readiness Matrix

| Stage ID | Model | Readiness | Training Status | Config Path (`experiments/configs/pipeline_1_document_processing/`) | Script Path (`experiments/scripts/pipeline_1_document_processing/`) | Checkpoint Dir (`experiments/checkpoints/pipeline_1/`) | Report Dir (`experiments/reports/pipeline_1/training/`) |
|---|---|---|---|---|---|---|---|
| `stage1` | ResNet-50 | **READY** | Test-trained (8 ep); 20-ep NOT YET RUN | `resnet50.yaml` | `classification/train_resnet50.py` | `stage1_resnet50/` | `stage1_resnet50/` |
| `stage2a` | PaddleOCR Detection | **BLOCKED** | NOT TRAINED | `paddleocr_detection.yaml` | `ocr/train_paddleocr_detection.py` | `stage2_paddleocr_detection/` | `stage2_paddleocr_detection/` |
| `stage2b` | PaddleOCR Recognition | **BLOCKED** | NOT TRAINED | `paddleocr_recognition.yaml` | `ocr/train_paddleocr_recognition.py` | `stage2_paddleocr_recognition/` | `stage2_paddleocr_recognition/` |
| `stage3` | Mask R-CNN + ResNet-50-FPN | **READY** (BBox only) | Short-run (5 ep); 20-ep NOT YET RUN | `maskrcnn.yaml` | `localization/train_maskrcnn.py` | `stage3_maskrcnn/` | `stage3_maskrcnn/` |
| `stage4a` | EfficientNetV2-S (ID Forgery) | **READY** (Modality confound noted) | NOT YET TRAINED | `stage4a_efficientnetv2s_id.yaml` | `forgery_detection/train_efficientnetv2s_id.py` | `stage4a_efficientnetv2s_id/` | `stage4a_efficientnetv2s_id/` |
| `stage4b` | EfficientNetV2-S (Supporting Docs) | **READY** | NOT YET TRAINED | `stage4b_efficientnetv2s_documents.yaml` | `forgery_detection/train_efficientnetv2s_documents.py` | `stage4b_efficientnetv2s_documents/` | `stage4b_efficientnetv2s_documents/` |

---

## 3. Exact PowerShell Commands

```powershell
# Inspect readiness of all stages
python experiments/scripts/pipeline_1_document_processing/run_training.py --list

# Dry-run validation across all READY stages (no training)
python experiments/scripts/pipeline_1_document_processing/run_training.py --dry-run

# Train an individual READY stage
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage4b
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage4a
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage1
python experiments/scripts/pipeline_1_document_processing/run_training.py --stage stage3

# Train ALL READY stages sequentially (skips BLOCKED stages automatically)
python experiments/scripts/pipeline_1_document_processing/run_training.py --all-ready
```

---

## 4. GPU Memory & Troubleshooting (RTX 3050 4 GB VRAM)

- **Always run stages sequentially** (never launch two GPU training jobs simultaneously).
- Verified peak VRAM: EfficientNetV2-S (`578.56 MB` at `BS=2`, `384×384`, `AMP=True`), ResNet-50 (`1,040.22 MB` at `BS=16`), Mask R-CNN (`1,663.61 MB` at `BS=1`).
- If CUDA OOM occurs on `stage3` (`BS=2`) or `stage4a`/`stage4b` (`BS=2`), reduce `batch_size` to `1` in the corresponding YAML file (`oom_fallback_batch_size: 1`) and close GPU-heavy desktop apps (browsers/Electron).
- Held-out test sets are **never** used for training, early stopping, or checkpoint selection.
""",Overwrite:true,Path: