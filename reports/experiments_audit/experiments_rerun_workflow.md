# Reproducible Experiments Rerun Workflow

**Working Directory:** `C:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2`  
**Python Environment:** `.\venv312\Scripts\Activate.ps1` (Python 3.12.10, PyTorch 2.5.1+cu121, RTX 3050 Laptop GPU)

---

## 1. Environment Activation & Pre-Flight Check

```powershell
Set-Location "C:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2"
.\venv312\Scripts\Activate.ps1
$env:PYTHONPATH = "backend"
pytest backend\tests\test_annotator_port.py -v
```

---

## 2. Recommended Notebook Validation Order (Data Prep & Integrity Only)

1. **Pipeline 1:** `01_document_inventory_and_validation.ipynb` → `02_document_preprocessing.ipynb` → `06_document_extraction_validation.ipynb` → `07_image_forgery_screening.ipynb` → `08_signature_and_stamp_screening.ipynb`
2. **Pipeline 2:** `01_qwen_model_selection_and_setup.ipynb` → `04_structured_response_extraction_and_validation.ipynb` → `05_llm_interview_assistant_evaluation.ipynb`
3. **Pipeline 3:** `01_source_and_patient_record_inventory.ipynb` → `01_data_quality_and_verification.ipynb` → `03_feature_selection_and_leakage_review.ipynb` → `04_feature_schema_validation.ipynb` → `01_training_data_setup.ipynb`

---

## 3. Verified Execution Commands (Current Paths — Before Migration)

### Pipeline 1 — Document Processing
- **ResNet-50 (5-Class Document Classifier):**
  ```powershell
  # Back up existing checkpoint first to avoid overwriting
  Copy-Item models\phase_04\resnet50\best_model.pt models\phase_04\resnet50\best_model.pt.bak
  .\venv312\Scripts\python.exe backend\scripts\train_resnet50_classifier.py
  ```
  - *Inputs:* `data/raw/supporting document/supporting_docu/`
  - *Outputs:* `models/phase_04/resnet50/best_model.pt`, `training_metrics.json`

- **Mask R-CNN (Signature & Stamp Localization):**
  ```powershell
  Copy-Item models\phase_04\maskrcnn\maskrcnn_sig_stamp_best.pt models\phase_04\maskrcnn\maskrcnn_sig_stamp_best.pt.bak
  .\venv312\Scripts\python.exe backend\scripts\train_maskrcnn_sig_stamp.py
  ```
  - *Inputs:* `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv`, `data/raw/supporting document/supporting_docu/`
  - *Outputs:* `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`, `training_metrics.json`

- **EdgeDoc-Inspired Forgery Detection:** *No training command yet* — blocked until `image_quality_authenticity_annotations.csv` has verified labels and training script is implemented.
- **PaddleOCR PP-OCRv6:** Detection is inference-only; recognition config is at `models/phase_04/paddleocr_recognition/config.yaml` (no standalone Python training script in repo).

### Pipeline 2 — Interview LLM (Inference-Only)
```powershell
ollama list  # Verify qwen3:4b-instruct-2507-q4_K_M is installed
```

### Pipeline 3 — ML Eligibility Classification
- Currently executed via `experiments/notebooks/05_model_selection_and_training/` (`01` through `07`).
- MSW validation evaluation scripts:
  ```powershell
  .\venv312\Scripts\python.exe experiments\scripts\export_msw_validation_packet.py
  .\venv312\Scripts\python.exe experiments\scripts\compute_rsw_validation_agreement.py
  ```

---

## 4. Troubleshooting
- **`ModuleNotFoundError: No module named 'app'`:** Set `$env:PYTHONPATH = "backend"` before running backend scripts or pytest.
- **CUDA OOM on RTX 3050 (4 GB VRAM):** Keep `batch_size=16` (ResNet-50), `batch_size=2` (Mask R-CNN), and `batch_size=4` + `grad_accum_steps=4` (EdgeDoc template).
- **Ollama unreachable:** Ensure `ollama serve` is running on `http://localhost:11434` and `qwen3:4b-instruct-2507-q4_K_M` is pulled.
