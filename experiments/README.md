# OFPHIL Experiments Workspace

**Thesis:** *A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*  
**Environment:** `venv312` (Python 3.12.10, PyTorch 2.5.1+cu121, RTX 3050 Laptop GPU 4 GB VRAM)

---

## 1. Quick Start (Environment Activation & Pre-Run Validation)

```powershell
Set-Location "C:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2"
.\venv312\Scripts\Activate.ps1
.\venv312\Scripts\python.exe experiments\validation\pre_run\validate_experiment.py --pipeline all
```

---

## 2. Three Approved Pipelines Index

| Pipeline | Guide | Runnable Scripts | Notebooks | Status |
|---|---|---|---|---|
| **Pipeline 1 — Document Processing** | [Pipeline 1 README](scripts/pipeline_1_document_processing/README.md) | ResNet-50 (`classification/train_resnet50_classifier.py`), Mask R-CNN (`localization/train_maskrcnn_sig_stamp.py`) | `notebooks/pipeline_1_document_processing/` (12 notebooks) | **PARTIALLY READY** (ID Forgery Detection `EdgeNeXt-XXS` + `NoisePrint++` **BLOCKED**) |
| **Pipeline 2 — Interview LLM** | [Pipeline 2 README](scripts/pipeline_2_interview_llm/README.md) | Inference via Ollama (`qwen3:4b-instruct-2507-q4_K_M`) in `backend/app/services/interview_assistant/` | `notebooks/pipeline_2_interview_llm/` (5 notebooks) | **READY** (when Ollama is running) |
| **Pipeline 3 — ML Eligibility Classification** | [Pipeline 3 README](scripts/pipeline_3_ml_eligibility/README.md) | Brier/Calibration (`ensemble/evaluate_brier_and_calibration.py`), MSW Validation (`evaluation/`) | `notebooks/pipeline_3_ml_eligibility/` (21 notebooks) | **READY** |

---

## 3. Preserved Data, Annotation & Checkpoint Locations

- **Raw Supporting Documents:** `data/raw/supporting document/supporting_docu/` (825 images)
- **Ground-Truth Annotations:** `data/interim/document_processing/ground_truth_annotations/`
  - `text_detection_annotations.csv` (5,315 rows)
  - `ocr_transcription_annotations.csv` (5,315 rows)
  - `image_quality_authenticity_annotations.csv` (human-verified image quality & authenticity)
  - `authenticity_ground_truth.csv` (825 rows, `PENDING_HUMAN_REVIEW`)
  - `dataset_duplicate_report.csv` (31 SHA-256 duplicate groups)
- **Processed Tabular Data:** `data/processed/tabular/ofphil_authentic_patients.csv` (119 patients, 27 predictors)
- **Model Checkpoints:** `models/phase_04/`, `models/phase_05/`, `models/trained/`
- **Audit & Migration Records:** `reports/experiments_audit/`
- **Archived Historical Work:** `experiments/archive/scripts/` & `experiments/archive/notebooks/`
