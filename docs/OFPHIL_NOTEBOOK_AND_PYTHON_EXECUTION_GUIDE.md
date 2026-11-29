# OFPHIL — Complete Notebook and Python Execution Manual

**Last Verified:** 2026-11-29  
**Repository:** `ofphil-classification-v2`  
**Environment:** Windows PowerShell + Python virtual environment (`venv312`) + Node.js (`frontend/`)  
**Scope:** Verified inventory of all 85 `.ipynb` notebooks, all Python scripts and backend modules, on-disk model checkpoints, pipeline readiness, Qwen3/Ollama verification, one-time training workflow, daily startup workflow, and validation/troubleshooting commands.

> **Important:** All file paths, checkpoint sizes, model tags, and service statuses in this manual were verified directly against the workspace on disk. Do **not** retrain already validated models unless a documented data, label, or architecture change requires it.

---

## 1. Complete Notebook Inventory (85 `.ipynb` Files)

Every `.ipynb` file in the repository is classified into one of seven categories:

- `RUN_MANUALLY` — Interactive analysis/setup notebook executed manually when needed.
- `RUN_ONCE_FOR_TRAINING` — One-time data preparation, feature engineering, or model training notebook. Do **not** rerun daily.
- `RUN_FOR_VALIDATION` — Evaluation, audit, or held-out test validation notebook.
- `RUN_FOR_INFERENCE` — Batch inference or feature-export notebook.
- `OPTIONAL_UTILITY` — Reporting, artifact export, or optional helper notebook.
- `DO_NOT_RUN_MANUALLY` — External third-party notebook or helper not part of OFPHIL execution.
- `ARCHIVED_OR_OBSOLETE` — Superseded experiment archived under `experiments/archive/`. Do **not** run.

**Repository Breakdown:** `38` active notebooks under `experiments/notebooks/` + `46` archived notebooks under `experiments/archive/` + `1` external dataset notebook under `data/external/` = **`85` total `.ipynb` files**.

### 1.1 Active Notebooks (`experiments/notebooks/` — 38 Files)

#### Phase 01 — Data Collection (`experiments/notebooks/01_data_collection/`)

| Exact Repository Path | Classification | Purpose | Pipeline / Model Covered | Required Preceding Steps | Expected Output / Checkpoint | Needs GPU | Execute Again? |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `experiments/notebooks/01_data_collection/01_source_and_patient_record_inventory.ipynb` | `RUN_ONCE_FOR_TRAINING` | Inventory raw patient records and source schemas. | Centralized Data / Pipeline 3 | Raw source files in `data/raw/` | Inventory tables & summary stats | No | No (only if raw data changes) |
| `experiments/notebooks/01_data_collection/02_supporting_document_inventory.ipynb` | `RUN_ONCE_FOR_TRAINING` | Inventory raw supporting documents and file formats. | Pipeline 1 (Document Screening) | Raw document files in `data/raw/` | Document inventory manifest | No | No (only if document corpus changes) |

#### Phase 02 — Data Preparation (`experiments/notebooks/02_data_preparation/`)

| Exact Repository Path | Classification | Purpose | Pipeline / Model Covered | Required Preceding Steps | Expected Output / Checkpoint | Needs GPU | Execute Again? |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `experiments/notebooks/02_data_preparation/01_data_quality_and_verification.ipynb` | `RUN_ONCE_FOR_TRAINING` | Audit missingness, duplicates, and schema integrity. | Centralized Data / Pipeline 3 | `01_data_collection/01_*` | Data quality audit outputs | No | No (already executed) |
| `experiments/notebooks/02_data_preparation/02_taxonomy_and_category_mapping.ipynb` | `RUN_ONCE_FOR_TRAINING` | Map raw categorical fields to standardized OFPHIL taxonomy. | Centralized Data / Pipeline 3 | `02_data_preparation/01_*` | Standardized category mappings | No | No (already executed) |
| `experiments/notebooks/02_data_preparation/03_data_cleaning_and_missing_values.ipynb` | `RUN_ONCE_FOR_TRAINING` | Clean tabular records and handle missing values. | Centralized Data / Pipeline 3 | `02_data_preparation/02_*` | Cleaned interim tabular dataset | No | No (already executed) |
| `experiments/notebooks/02_data_preparation/04_patient_document_linkage_audit.ipynb` | `RUN_FOR_VALIDATION` | Audit patient-to-document linkage readiness. | Centralized Data / Pipeline 1 | `01_data_collection/02_*`, `02_data_preparation/03_*` | Linkage audit report | No | Only if new documents are linked |
| `experiments/notebooks/02_data_preparation/05_encoding_and_numerical_preprocessing.ipynb` | `RUN_ONCE_FOR_TRAINING` | Encode categoricals and preprocess numerical predictors. | Pipeline 3 (Tabular ML) | `02_data_preparation/03_*` | Preprocessed modeling dataset | No | No (already executed) |
| `experiments/notebooks/02_data_preparation/06_prepared_dataset_validation.ipynb` | `RUN_FOR_VALIDATION` | Validate prepared dataset schema and distributions. | Pipeline 3 (Tabular ML) | `02_data_preparation/05_*` | Dataset validation checks | No | Only if dataset is regenerated |

#### Phase 03 — Feature Engineering (`experiments/notebooks/03_feature_engineering/`)

| Exact Repository Path | Classification | Purpose | Pipeline / Model Covered | Required Preceding Steps | Expected Output / Checkpoint | Needs GPU | Execute Again? |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `experiments/notebooks/03_feature_engineering/01_feature_extraction_and_creation.ipynb` | `RUN_ONCE_FOR_TRAINING` | Create engineered socioeconomic predictors. | Pipeline 3 (Tabular ML) | `02_data_preparation/06_*` | Engineered feature table | No | No (already executed) |
| `experiments/notebooks/03_feature_engineering/02_feature_transformation.ipynb` | `RUN_ONCE_FOR_TRAINING` | Apply scaling/transformations to engineered features. | Pipeline 3 (Tabular ML) | `03_feature_engineering/01_*` | Transformed feature dataset | No | No (already executed) |
| `experiments/notebooks/03_feature_engineering/03_feature_selection_and_leakage_review.ipynb` | `RUN_FOR_VALIDATION` | Verify 27 approved predictors and zero target leakage. | Pipeline 3 (Tabular ML) | `03_feature_engineering/02_*` | Leakage review & exclusion policy | No | Only if feature set changes |
| `experiments/notebooks/03_feature_engineering/04_feature_schema_validation.ipynb` | `RUN_FOR_VALIDATION` | Validate final 27-predictor schema before Phase 05. | Pipeline 3 (Tabular ML) | `03_feature_engineering/03_*` | Validated feature schema | No | Only if feature set changes |

#### Phase 04 — Document Processing, OCR, Forensics & ResNet-50 (`experiments/notebooks/04_document_processing_and_ocr/`)

| Exact Repository Path | Classification | Purpose | Pipeline / Model Covered | Required Preceding Steps | Expected Output / Checkpoint | Needs GPU | Execute Again? |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `experiments/notebooks/04_document_processing_and_ocr/01_document_inventory_and_validation.ipynb` | `RUN_FOR_VALIDATION` | Validate document image corpus and ground-truth manifests. | Pipeline 1 (Document Screening) | `01_data_collection/02_*` | Validated document inventory | No | Only if document corpus changes |
| `experiments/notebooks/04_document_processing_and_ocr/02_document_preprocessing.ipynb` | `RUN_ONCE_FOR_TRAINING` | Standardize/preprocess document images for OCR and vision models. | Pipeline 1 (Preprocessing) | `04_document_processing_and_ocr/01_*` | Preprocessed document images | No | No (already executed) |
| `experiments/notebooks/04_document_processing_and_ocr/04_paddleocr_text_extraction.ipynb` | `RUN_MANUALLY` | Run PaddleOCR PP-OCRv6 text extraction experiments & config setup. | Pipeline 1 (PaddleOCR) | `04_document_processing_and_ocr/02_*` | OCR extraction outputs / `models/phase_04/paddleocr_recognition/config.yaml` | Optional (GPU speeds up) | Only for OCR experiments |
| `experiments/notebooks/04_document_processing_and_ocr/05_document_classification_and_linkage.ipynb` | `RUN_FOR_INFERENCE` | Run document classification and patient-document linkage checks. | Pipeline 1 (ResNet-50 + Linkage) | Trained `models/phase_04/resnet50/best_model.pt` | Classification & linkage outputs | Optional | Optional (currently unexecuted) |
| `experiments/notebooks/04_document_processing_and_ocr/06_document_extraction_validation.ipynb` | `RUN_FOR_VALIDATION` | Validate OCR field extraction accuracy against ground truth. | Pipeline 1 (PaddleOCR) | `04_document_processing_and_ocr/04_*` | Extraction validation metrics | No | Optional (currently unexecuted) |
| `experiments/notebooks/04_document_processing_and_ocr/07_image_forgery_screening.ipynb` | `RUN_FOR_VALIDATION` | Experiment with ELA and ORB/SIFT copy-move forgery screening. | Pipeline 1 (Digital Forensics) | `04_document_processing_and_ocr/02_*` | Forensic screening plots/metrics | No | Optional (backend service already tested) |
| `experiments/notebooks/04_document_processing_and_ocr/08_signature_and_stamp_screening.ipynb` | `RUN_FOR_VALIDATION` | Experiment with signature and stamp localization screening. | Pipeline 1 (Mask R-CNN) | `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` | Signature/stamp screening outputs | Optional | Optional (only if re-evaluating Mask R-CNN) |
| `experiments/notebooks/04_document_processing_and_ocr/resnet50/01_resnet50_dataset_preparation.ipynb` | `RUN_ONCE_FOR_TRAINING` | Build stratified train/val/test split for 5-class ResNet-50. | Pipeline 1 (ResNet-50) | `04_document_processing_and_ocr/01_*` | ResNet-50 dataset split manifests | No | No (model already trained & validated) |
| `experiments/notebooks/04_document_processing_and_ocr/resnet50/02_resnet50_image_preprocessing_and_augmentation.ipynb` | `RUN_ONCE_FOR_TRAINING` | Configure ImageNet preprocessing & training-only augmentation. | Pipeline 1 (ResNet-50) | `resnet50/01_*` | `models/phase_04/resnet50/preprocessing_config.json` | Optional | No (already executed) |
| `experiments/notebooks/04_document_processing_and_ocr/resnet50/03_resnet50_feature_extraction.ipynb` | `RUN_ONCE_FOR_TRAINING` | Notebook companion for ResNet-50 supervised training & 2048-d features. | Pipeline 1 (ResNet-50) | `resnet50/02_*` | `models/phase_04/resnet50/best_model.pt` *(production checkpoint trained via `backend/scripts/train_resnet50_classifier.py`)* | Yes (CUDA recommended) | No (checkpoint already validated: 88.89% acc) |
| `experiments/notebooks/04_document_processing_and_ocr/resnet50/04_resnet50_evaluation.ipynb` | `RUN_FOR_VALIDATION` | Held-out test evaluation for ResNet-50 5-class classifier. | Pipeline 1 (ResNet-50) | `models/phase_04/resnet50/best_model.pt` | Evaluation metrics & confusion matrix | Yes (CUDA recommended) | Only if re-evaluating a new checkpoint |
| `experiments/notebooks/04_document_processing_and_ocr/resnet50/05_resnet50_inference_and_feature_export.ipynb` | `RUN_FOR_INFERENCE` | Batch inference and 2048-d feature export using trained ResNet-50. | Pipeline 1 (ResNet-50) | `models/phase_04/resnet50/best_model.pt` | Exported predictions & feature embeddings | Yes (CUDA recommended) | Only when batch-exporting features |

#### Phase 05 — Tabular ML Training, Ensemble & LLM Interview Assistant (`experiments/notebooks/05_model_selection_and_training/`)

| Exact Repository Path | Classification | Purpose | Pipeline / Model Covered | Required Preceding Steps | Expected Output / Checkpoint | Needs GPU | Execute Again? |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `experiments/notebooks/05_model_selection_and_training/01_training_data_setup.ipynb` | `RUN_ONCE_FOR_TRAINING` | Create patient-grouped leakage-free splits & 27-predictor schema. | Pipeline 3 (Tabular ML) | `03_feature_engineering/04_*` | `models/phase_05/phase05_split_and_schema.json`, `feature_exclusion_policy.json` | No | No (already executed & validated) |
| `experiments/notebooks/05_model_selection_and_training/02_logistic_regression.ipynb` | `RUN_ONCE_FOR_TRAINING` | Train Logistic Regression baseline (10-fold patient-grouped CV). | Pipeline 3 (Logistic Regression) | `05_model_selection_and_training/01_*` | `models/phase_05/logistic_regression_baseline.joblib`, `lr_metrics.json`, `lr_oof_probs.npy` | No | No (already trained & validated) |
| `experiments/notebooks/05_model_selection_and_training/03_catboost.ipynb` | `RUN_ONCE_FOR_TRAINING` | Train CatBoost classifier (10-fold patient-grouped CV). | Pipeline 3 (CatBoost) | `05_model_selection_and_training/01_*` | `models/trained/gradient_boosting/catboost_model.joblib`, `catboost_metrics.json`, `cb_oof_probs.npy` | No | No (already trained & validated) |
| `experiments/notebooks/05_model_selection_and_training/04_explainable_boosting_machine.ipynb` | `RUN_ONCE_FOR_TRAINING` | Train InterpretML EBM (10-fold patient-grouped CV). | Pipeline 3 (EBM) | `05_model_selection_and_training/01_*` | `models/trained/interpretable/ebm_model.joblib`, `ebm_metrics.json`, `ebm_oof_probs.npy` | No | No (already trained & validated) |
| `experiments/notebooks/05_model_selection_and_training/05_soft_voting_ensemble.ipynb` | `RUN_ONCE_FOR_TRAINING` | Evaluate equal-weight `(1/3)` Soft Voting Ensemble of LR + CatBoost + EBM. | Pipeline 3 (Soft Voting Ensemble) | `05_model_selection_and_training/02_*` to `04_*` | `models/phase_05/ensemble_metrics.json`, `ensemble_oof_probs.npy` | No | No (already validated) |
| `experiments/notebooks/05_model_selection_and_training/06_model_comparison_and_tuning.ipynb` | `RUN_FOR_VALIDATION` | Compare all 4 active tabular models (LR, CatBoost, EBM, Ensemble). | Pipeline 3 (All 4 Models) | `05_model_selection_and_training/05_*` | `models/trained/model_comparison_summary.json` | No | Only if models are retrained |
| `experiments/notebooks/05_model_selection_and_training/07_final_model_evaluation.ipynb` | `RUN_FOR_VALIDATION` | Final evaluation on untouched authentic patient-disjoint test set. | Pipeline 3 (All 4 Models) | `05_model_selection_and_training/06_*` | `models/trained/final_test_evaluation_report.json`, `models/phase_05/final_test_predictions.csv` | No | Only if models are retrained |
| `experiments/notebooks/05_model_selection_and_training/08_llm_interview_assistant/01_qwen_model_selection_and_setup.ipynb` | `RUN_MANUALLY` | Verify Qwen3-4B-Instruct-2507 setup and Ollama runtime config. | Pipeline 2 (Qwen3) | Install Ollama & `ollama pull qwen3:4b-instruct-2507` | Runtime verification output | Optional (Ollama uses GPU if present) | Yes, after Ollama is installed |
| `experiments/notebooks/05_model_selection_and_training/08_llm_interview_assistant/02_interview_prompt_engineering.ipynb` | `RUN_MANUALLY` | Test bilingual (Filipino/English) intake prompts & safety guardrails. | Pipeline 2 (Qwen3) | `08_llm_interview_assistant/01_*` | Prompt guardrail test results | Optional | Only when tuning prompts |
| `experiments/notebooks/05_model_selection_and_training/08_llm_interview_assistant/03_interview_conversation_and_followup_generation.ipynb` | `RUN_MANUALLY` | Test multi-turn interview dialogue and follow-up generation. | Pipeline 2 (Qwen3) | `08_llm_interview_assistant/02_*` | Multi-turn dialogue transcripts | Optional | Only when testing live Ollama |
| `experiments/notebooks/05_model_selection_and_training/08_llm_interview_assistant/04_structured_response_extraction_and_validation.ipynb` | `RUN_FOR_VALIDATION` | Validate structured extraction and Python schema checks. | Pipeline 2 (Qwen3 + Extraction) | `08_llm_interview_assistant/03_*` | Extraction validation report | No | Only when updating extractor |
| `experiments/notebooks/05_model_selection_and_training/08_llm_interview_assistant/05_llm_interview_assistant_evaluation.ipynb` | `RUN_FOR_VALIDATION` | End-to-end evaluation of Pipeline 2 interview assistant. | Pipeline 2 (Qwen3) | `08_llm_interview_assistant/04_*` + live Ollama | Evaluation summary | Optional | Yes, after Ollama is installed |

#### Phase 06 — Artifacts & Reporting (`experiments/notebooks/06_model_artifacts_and_reporting/`)

| Exact Repository Path | Classification | Purpose | Pipeline / Model Covered | Required Preceding Steps | Expected Output / Checkpoint | Needs GPU | Execute Again? |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `experiments/notebooks/06_model_artifacts_and_reporting/01_model_artifact_export.ipynb` | `OPTIONAL_UTILITY` | Verify and export model artifact manifests. | Pipeline 3 / Reporting | `05_model_selection_and_training/07_*` | Artifact export summary | No | Only after retraining |
| `experiments/notebooks/06_model_artifacts_and_reporting/02_experiment_results_summary.ipynb` | `OPTIONAL_UTILITY` | Consolidate experiment results for thesis reporting. | All Pipelines / Reporting | `06_model_artifacts_and_reporting/01_*` | Consolidated experiment tables | No | Only when regenerating report tables |

---

### 1.2 Archived & Obsolete Notebooks (`experiments/archive/` — 46 Files)

All 46 notebooks below are classified as **`ARCHIVED_OR_OBSOLETE`**. They belong to superseded architectures (Random Forest, YOLO, SBERT, XGBoost, SVM, Decision Tree, EasyOCR/TrOCR benchmarks, and earlier Phase 04/05 iterations). **Do not run them.**

| # | Exact Repository Path | Classification | Reason Archived |
| :---: | :--- | :--- | :--- |
| 1 | `experiments/archive/obsolete_random_forest/02_random_forest.ipynb` | `ARCHIVED_OR_OBSOLETE` | Random Forest removed from active Pipeline 3 |
| 2 | `experiments/archive/obsolete_yolo_and_sbert/03_yolo_document_detection/01_yolo_document_dataset_preparation.ipynb` | `ARCHIVED_OR_OBSOLETE` | YOLO replaced by ResNet-50 + Mask R-CNN |
| 3 | `experiments/archive/obsolete_yolo_and_sbert/03_yolo_document_detection/02_yolo_annotation_and_label_validation.ipynb` | `ARCHIVED_OR_OBSOLETE` | YOLO replaced by ResNet-50 + Mask R-CNN |
| 4 | `experiments/archive/obsolete_yolo_and_sbert/03_yolo_document_detection/03_yolo_model_training.ipynb` | `ARCHIVED_OR_OBSOLETE` | YOLO replaced by ResNet-50 + Mask R-CNN |
| 5 | `experiments/archive/obsolete_yolo_and_sbert/03_yolo_document_detection/04_yolo_model_evaluation.ipynb` | `ARCHIVED_OR_OBSOLETE` | YOLO replaced by ResNet-50 + Mask R-CNN |
| 6 | `experiments/archive/obsolete_yolo_and_sbert/03_yolo_document_detection/05_yolo_inference_and_region_extraction.ipynb` | `ARCHIVED_OR_OBSOLETE` | YOLO replaced by ResNet-50 + Mask R-CNN |
| 7 | `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/01_sbert_model_selection_and_setup.ipynb` | `ARCHIVED_OR_OBSOLETE` | SBERT removed from active architecture |
| 8 | `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/02_text_preprocessing_and_embedding_generation.ipynb` | `ARCHIVED_OR_OBSOLETE` | SBERT removed from active architecture |
| 9 | `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/03_semantic_similarity_analysis.ipynb` | `ARCHIVED_OR_OBSOLETE` | SBERT removed from active architecture |
| 10 | `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/04_interview_text_representation.ipynb` | `ARCHIVED_OR_OBSOLETE` | SBERT removed from active architecture |
| 11 | `experiments/archive/obsolete_yolo_and_sbert/08_sbert_semantic_text_processing/05_sbert_evaluation.ipynb` | `ARCHIVED_OR_OBSOLETE` | SBERT removed from active architecture |
| 12 | `experiments/archive/phase_04_obsolete/04_ocr_extraction_and_text_recognition.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active Phase 04 PaddleOCR notebook |
| 13 | `experiments/archive/phase_04_obsolete/05_ocr_model_benchmarks/01_paddleocr_cer_wer_benchmark.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical OCR engine benchmark |
| 14 | `experiments/archive/phase_04_obsolete/05_ocr_model_benchmarks/02_easyocr_cer_wer_benchmark.ipynb` | `ARCHIVED_OR_OBSOLETE` | EasyOCR not selected for production |
| 15 | `experiments/archive/phase_04_obsolete/05_ocr_model_benchmarks/03_trocr_cer_wer_benchmark.ipynb` | `ARCHIVED_OR_OBSOLETE` | TrOCR not selected for production |
| 16 | `experiments/archive/phase_04_obsolete/05_ocr_model_benchmarks/04_paddleocr_finetuning_on_ofphil.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded Phase 04 OCR fine-tuning experiment |
| 17 | `experiments/archive/phase_04_obsolete/05_ocr_model_benchmarks/05_trocr_finetuning_on_ofphil.ipynb` | `ARCHIVED_OR_OBSOLETE` | TrOCR not selected for production |
| 18 | `experiments/archive/phase_04_obsolete/05_ocr_model_benchmarks/06_ocr_engines_comparative_summary.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical OCR benchmark summary |
| 19 | `experiments/archive/phase_04_obsolete/06_document_tampering_detection/01_authenticity_dataset_preparation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded tampering experiment (Siamese removed) |
| 20 | `experiments/archive/phase_04_obsolete/06_document_tampering_detection/02_image_forensic_analysis.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `07_image_forgery_screening.ipynb` |
| 21 | `experiments/archive/phase_04_obsolete/06_document_tampering_detection/03_tampering_detection_model_benchmark.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded tampering model benchmark |
| 22 | `experiments/archive/phase_04_obsolete/06_document_tampering_detection/04_tampering_localization.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded tampering localization experiment |
| 23 | `experiments/archive/phase_04_obsolete/06_document_tampering_detection/05_tampering_detection_evaluation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded tampering evaluation |
| 24 | `experiments/archive/phase_04_obsolete/07_document_authenticity_verification.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active Phase 04 & backend Stage 6 |
| 25 | `experiments/archive/phase_04_obsolete/08_document_classification_and_linkage.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `05_document_classification_and_linkage.ipynb` |
| 26 | `experiments/archive/phase_04_obsolete/09_document_extraction_validation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `06_document_extraction_validation.ipynb` |
| 27 | `experiments/archive/phase_04_obsolete/10_cer_wer_diagnostic/01_ocr_baseline_and_error_analysis.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical CER/WER diagnostic |
| 28 | `experiments/archive/phase_04_obsolete/10_cer_wer_diagnostic/02_cer_wer_normalization_validation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical CER/WER diagnostic |
| 29 | `experiments/archive/phase_04_obsolete/10_cer_wer_diagnostic/03_ocr_error_classification.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical CER/WER diagnostic |
| 30 | `experiments/archive/phase_04_obsolete/10_cer_wer_diagnostic/04_domain_dictionary_preparation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical CER/WER diagnostic |
| 31 | `experiments/archive/phase_04_obsolete/10_cer_wer_diagnostic/05_assisted_dictionary_correction.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical CER/WER diagnostic |
| 32 | `experiments/archive/phase_04_obsolete/10_cer_wer_diagnostic/06_ocr_optimization_comparison.ipynb` | `ARCHIVED_OR_OBSOLETE` | Historical CER/WER diagnostic |
| 33 | `experiments/archive/phase_05_obsolete/02_baseline_models/01_logistic_regression.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active leakage-free `05_model_selection_and_training/02_logistic_regression.ipynb` |
| 34 | `experiments/archive/phase_05_obsolete/02_baseline_models/02_decision_tree.ipynb` | `ARCHIVED_OR_OBSOLETE` | Decision Tree removed from active Pipeline 3 |
| 35 | `experiments/archive/phase_05_obsolete/02_baseline_models/03_random_forest.ipynb` | `ARCHIVED_OR_OBSOLETE` | Random Forest removed from active Pipeline 3 |
| 36 | `experiments/archive/phase_05_obsolete/02_baseline_models/04_svm.ipynb` | `ARCHIVED_OR_OBSOLETE` | SVM removed from active Pipeline 3 |
| 37 | `experiments/archive/phase_05_obsolete/03_gradient_boosting_models/01_xgboost.ipynb` | `ARCHIVED_OR_OBSOLETE` | XGBoost removed from active Pipeline 3 |
| 38 | `experiments/archive/phase_05_obsolete/03_gradient_boosting_models/02_catboost.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `05_model_selection_and_training/03_catboost.ipynb` |
| 39 | `experiments/archive/phase_05_obsolete/04_interpretable_models/01_explainable_boosting_machine.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `05_model_selection_and_training/04_explainable_boosting_machine.ipynb` |
| 40 | `experiments/archive/phase_05_obsolete/06_llm_interview_assistant/01_llm_model_selection_and_setup.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `08_llm_interview_assistant/01_*` |
| 41 | `experiments/archive/phase_05_obsolete/06_llm_interview_assistant/02_interview_prompt_engineering.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `08_llm_interview_assistant/02_*` |
| 42 | `experiments/archive/phase_05_obsolete/06_llm_interview_assistant/03_interview_conversation_and_followup_generation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `08_llm_interview_assistant/03_*` |
| 43 | `experiments/archive/phase_05_obsolete/06_llm_interview_assistant/04_structured_response_extraction_and_validation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `08_llm_interview_assistant/04_*` |
| 44 | `experiments/archive/phase_05_obsolete/06_llm_interview_assistant/05_llm_interview_assistant_evaluation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `08_llm_interview_assistant/05_*` |
| 45 | `experiments/archive/phase_05_obsolete/07_model_comparison_and_tuning.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `05_model_selection_and_training/06_model_comparison_and_tuning.ipynb` |
| 46 | `experiments/archive/phase_05_obsolete/08_final_model_evaluation.ipynb` | `ARCHIVED_OR_OBSOLETE` | Superseded by active `05_model_selection_and_training/07_final_model_evaluation.ipynb` |

### 1.3 External Third-Party Notebook (`data/external/` — 1 File)

| Exact Repository Path | Classification | Purpose | Execute Again? |
| :--- | :--- | :--- | :---: |
| `data/external/multilingual_llm/raw/seadialogues/repository/codes/dataset_construction/push_to_hf.ipynb` | `DO_NOT_RUN_MANUALLY` | Upstream Hugging Face upload script bundled inside the cloned SEADialogues external dataset repository. | Never |

---

## 2. Complete Python Script Inventory

Python files are split into **Directly Executed Scripts** (run manually via PowerShell/`pytest`/`uvicorn`) and **Automatically Imported Modules** (loaded by FastAPI or notebooks; do **not** run directly with `python <file>.py`).

### 2.1 Training Scripts (Run Directly — One-Time Only)

| Path | Execution | Purpose | Output Checkpoint |
| :--- | :--- | :--- | :--- |
| `backend/scripts/train_resnet50_classifier.py` | Direct (`python`) | Trains 5-class ResNet-50 document classifier on CUDA/CPU. | `models/phase_04/resnet50/best_model.pt` |
| `backend/scripts/train_maskrcnn_sig_stamp.py` | Direct (`python`) | Trains Mask R-CNN (ResNet-50-FPN) signature & stamp localizer. | `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` |

### 2.2 Validation Scripts (Run Directly)

| Path | Execution | Purpose |
| :--- | :--- | :--- |
| `backend/scripts/validate_all_notebooks.py` | Direct (`python`) | Validates structure and integrity across active notebooks. |
| `backend/scripts/validate_phase05_notebooks.py` | Direct (`python`) | Validates Phase 05 tabular ML notebooks and artifacts. |
| `backend/scripts/check_notebooks.py` | Direct (`python`) | Quick notebook syntax/JSON sanity check. |
| `experiments/scripts/compute_rsw_validation_agreement.py` | Direct (`python`) | Computes inter-rater agreement for Registered Social Worker (RSW) validation. |
| `experiments/scripts/export_msw_validation_packet.py` | Direct (`python`) | Exports validation packets for MSW clinical review. |

### 2.3 Testing Scripts (Run Directly via `pytest` or `python`)

All 22 `test_*.py` files under `backend/tests/` are executed via `pytest` (with `$env:PYTHONPATH="backend"`):

- **Core Pipeline & ML Tests:**
  - `backend/tests/test_pipeline1_phase2_validation.py` (Pipeline 1 ResNet-50, Forensics, Mask R-CNN, EdgeDoc, Stage 6)
  - `backend/tests/test_documents_authenticity.py` (Document authenticity & forensics API)
  - `backend/tests/test_ml_integration.py` (Pipeline 3 LR, CatBoost, EBM, Soft Voting Ensemble, SHAP)
  - `backend/tests/test_modular_pipelines.py` (Modular pipeline integration)
  - `backend/tests/test_interview_percentage_scoring.py` (Pipeline 2 4-dimension `35/25/25/15%` scoring)
  - `backend/tests/test_stage2_interview.py` (Stage 2 interview workflow)
- **Application, API, Database & Security Tests:**
  - `backend/tests/test_api.py`, `backend/tests/test_prototype_api.py`, `backend/tests/test_database.py`, `backend/tests/test_security.py`, `backend/tests/test_settings.py`
  - `backend/tests/test_assessments_workflow.py`, `backend/tests/test_classification.py`, `backend/tests/test_patient_dynamic_classification.py`, `backend/tests/test_patient_id_generation.py`
  - `backend/tests/test_financial_referral_workflow.py`, `backend/tests/test_inquiries_system.py`, `backend/tests/test_msw_notifications_and_dossier.py`, `backend/tests/test_msw_patient_dossier.py`
  - `backend/tests/test_annotator_port.py`, `backend/tests/test_contact_change.py`, `backend/tests/test_password_recovery.py`
- **Standalone Evaluation Runner:**
  - `backend/tests/run_evaluation.py` (Direct `python` evaluation harness)

### 2.4 Utility & Data Generation Scripts (Run Directly Only When Needed)

| Path | Execution | Purpose |
| :--- | :--- | :--- |
| `backend/scripts/generate_calibrated_synthetic_data.py` | Direct (`python`) | Generates calibrated synthetic tabular records for development/testing. |
| `backend/scripts/inspect_08_keys.py` | Direct (`python`) | Inspects JSON/dict keys in Phase 05 evaluation artifacts. |
| `backend/scripts/inspect_fold_df.py` | Direct (`python`) | Inspects cross-validation fold DataFrames. |

### 2.5 API Entrypoints & Startup Commands (Loaded via `uvicorn`)

| Path | Execution | Purpose |
| :--- | :--- | :--- |
| `backend/app/main.py` | Loaded by `uvicorn app.main:app --app-dir backend` | FastAPI application entrypoint (`/` health root, `/docs`, `/api/v1`). |
| `backend/app/api/v1/router.py` | Imported automatically by `main.py` | Aggregates all v1 API routers. |
| `backend/app/api/v1/endpoints/*.py` | Imported automatically by `router.py` | Endpoint modules: `annotator.py`, `assessments.py`, `auth_recovery.py`, `classification.py`, `documents.py`, `endpoints.py`, `inquiries.py`, `ml.py`, `prototype.py`, `settings.py`. |

### 2.6 Backend Services & Inference Modules (Imported Automatically — Do Not Run Directly)

- **Pipeline 1 (Document Screening, OCR, Forensics & Evidence Aggregation):**
  - `backend/app/services/document_authenticity_service.py` (Main Pipeline 1 orchestrator)
  - `backend/app/services/document_screening/pipeline.py`
  - `backend/app/services/document_screening/classification/resnet_classifier.py` (Loads `models/phase_04/resnet50/best_model.pt`)
  - `backend/app/services/document_screening/ocr/paddle_ocr.py` & `field_extractor.py` (PaddleOCR PP-OCRv6 runtime)
  - `backend/app/services/document_screening/forgery_detection/edgedoc_service.py` (EdgeDoc Stage 3 wrapper; checks `models/phase_04/edgedoc/edgedoc_weights.pth`)
  - `backend/app/services/document_screening/forgery_detection/forensic_analyzer.py`, `copy_move_detection.py`, `feature_matching.py`
  - `backend/app/services/document_screening/image_processing/preprocessing.py`
  - `backend/app/services/document_screening/signature_screening/signature_verification_service.py` (Loads `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`)
  - `backend/app/services/document_screening/stamp_seal_screening/stamp_verification_service.py` (Loads `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`)
  - `backend/app/services/document_screening/validation/document_validator.py`, `evidence_aggregation.py` & `backend/app/services/evidence_aggregation_engine.py`
- **Pipeline 2 (LLM Interview Assistant & Scoring):**
  - `backend/app/services/interview_assistant/llm/qwen_client.py` (Live Ollama `/api/chat` + `/api/tags` client)
  - `backend/app/services/interview_assistant/pipeline.py`, `extraction/structured_extraction.py`, `validation/assessment_validator.py`
  - `backend/app/services/interview_scoring_service.py` (Deterministic 4-dimension `35/25/25/15%` scoring)
- **Pipeline 3 (Tabular Eligibility Classification & SHAP):**
  - `backend/app/services/ml_prediction_service.py` (Loads LR, CatBoost, EBM `.joblib` models + computes Soft Voting Ensemble & SHAP)
  - `backend/app/services/eligibility_classification/pipeline.py`, `preprocessing/preprocessor.py`, `models/catboost_model.py`, `models/ebm_model.py`
- **Core Platform, Consolidation & Shared Libraries:**
  - `backend/app/services/`: `assessment_service.py`, `classification_service.py`, `annotator_service.py`, `inquiry_service.py`, `patient_id_service.py`, `prototype_system_service.py`, `referral_service.py`, `recovery_service.py`, `settings_service.py`, `file_security.py`, `email_service.py`, `sms_service.py`, `mock_store.py`
  - `backend/app/core/`: `config.py`, `paths.py`, `security.py`, `rbac.py`, `audit.py`
  - `backend/app/database/`: `connection.py`, `models/entities.py`, `repositories/repositories.py`
  - `backend/app/schemas/*.py` & `backend/app/shared/` (`configuration/settings.py`, `logging/logger.py`, `schemas/pipeline_schemas.py`)
  - `src/document_processing/ocr_correction.py`, `src/document_processing/ocr_evaluation.py`, `src/tabular_evaluation.py` (Reusable research/evaluation modules imported by notebooks)

### 2.7 Deprecated / One-Off Migration Scripts (Do Not Run)

- `backend/app/services/document_screening/detection/yolo_detector.py` — Legacy YOLO11s detector wrapper (superseded by ResNet-50 + Mask R-CNN).
- `backend/app/services/eligibility_classification/models/random_forest.py` — Legacy Random Forest wrapper (removed from active Pipeline 3).
- `backend/scripts/reconstruct_01.py`, `reconstruct_02_baselines.py`, `reconstruct_03_gradient_boosting.py`, `reconstruct_04_ebm.py`, `reconstruct_07_08.py` — Historical one-off notebook reconstruction scripts.
- `backend/scripts/update_01_setup.py`, `update_02_baselines.py`, `update_03_gradient_boosting.py`, `update_04_ebm.py`, `update_07_comparison.py`, `update_08_final_eval.py`, `update_baselines.py`, `update_boosting.py`, `update_comparison.py`, `update_ebm.py`, `update_final_eval.py` — Historical one-off notebook patch scripts.
- `backend/shared/` (`configuration/settings.py`, `logging/logger.py`, `schemas/pipeline_schemas.py`) — Duplicate legacy mirror of `backend/app/shared/`.

---

## 3. Verified Checkpoint & Runtime Inventory

All paths and file sizes below were verified directly on disk.

| Model / Component | Artifact Type | Exact On-Disk Path | Verified Size | Status | Retrain? |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **ResNet-50 (5-Class)** | Existing Checkpoint | `models/phase_04/resnet50/best_model.pt` *(+ `label_mapping.json`, `preprocessing_config.json`, `training_metrics.json`)* | `94,391,934` bytes (~90.0 MB) | **VALIDATED** (Held-out Test Acc `88.89%`, Macro-F1 `0.8213`) | **No** |
| **Mask R-CNN (Sig/Stamp)** | Existing Checkpoint | `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` *(+ `training_metrics.json`)* | `176,252,156` bytes (~168.1 MB) | **PARTIAL** (SIG F1 `0.4730`, STAMP F1 `0.2000`; weak rectangular box masks) | Only if pixel-polygon masks & more stamp annotations are added |
| **EdgeDoc-Inspired (EdgeNeXt-XXS + NoisePrint++)** | Missing Weights | `models/phase_04/edgedoc/edgedoc_weights.pth` | *Missing* | **NOT_CONFIGURED** (PyTorch `EdgeNeXt-XXS` + `NoisePrint++`; implementation, dataset compatibility, weights & training config require verification) | Pending dataset & config verification |
| **Logistic Regression** | Existing Checkpoint | `models/phase_05/logistic_regression_baseline.joblib` *(Track B: `logistic_regression_trackB.joblib`)* | `14,362` bytes | **VALIDATED** (27 predictors; live prob verified) | **No** |
| **CatBoost** | Existing Checkpoint | `models/trained/gradient_boosting/catboost_model.joblib` *(Track B: `catboost_model_trackB.joblib`)* | `101,305` bytes | **VALIDATED** (27 predictors + `ShapValues` verified) | **No** |
| **EBM (InterpretML)** | Existing Checkpoint | `models/trained/interpretable/ebm_model.joblib` *(Track B: `ebm_model_trackB.joblib`)* | `197,357` bytes | **VALIDATED** (27 predictors + local explanations verified) | **No** |
| **Soft Voting Ensemble** | Runtime Ensemble | Computed in `ml_prediction_service.py` from LR + CatBoost + EBM *(metrics: `models/phase_05/ensemble_metrics.json`)* | N/A (uses 3 `.joblib` files) | **VALIDATED** (Equal-weight `1/3` average; pytest & E2E passed) | **No** |
| **PaddleOCR PP-OCRv6** | Pretrained Runtime | PaddleOCR `3.7.0` / PaddleX `3.7.2` pretrained runtime *(config: `models/phase_04/paddleocr_recognition/config.yaml`)* | Pretrained cache | **IMPLEMENTED_AND_TESTED** (Custom fine-tuning pending) | Only when custom OCR dataset is ready |
| **Qwen3-4B-Instruct-2507** | External Local LLM Runtime | Ollama local service (`http://localhost:11434`, approved tag: `qwen3:4b-instruct-2507-q4_K_M`) | `2.5 GB` (`ollama list` verified) | **NOT_YET_VALIDATED** (Installed in Ollama; `qwen_client.py` default tag mismatch & live `/api/chat` verification pending) | N/A |

---

## 4. Qwen3 / Ollama Verification

Verified directly from `backend/app/services/interview_assistant/llm/qwen_client.py` (lines 21–22) and `ollama list`:

- **Configured Endpoint:** `DEFAULT_OLLAMA_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")`
- **Locked Approved Model Tag:** `qwen3:4b-instruct-2507-q4_K_M`
- **Current Code Default in `qwen_client.py`:** `qwen3:4b-instruct-2507` *(⚠️ Unresolved code-vs-config discrepancy: set `QWEN_MODEL_TAG=qwen3:4b-instruct-2507-q4_K_M` in `.env` or update the default in `qwen_client.py` before live testing).*
- **Live Host Verification:**
  - `ollama list` → **`qwen3:4b-instruct-2507-q4_K_M`** (`ID: 0edcdef34593`, `2.5 GB`) is **downloaded and present** in Ollama.
  - `GET http://localhost:11434/api/tags` → timed out during read-only check; start `ollama serve` and verify `/api/tags` + live `/api/chat` generation before marking Pipeline 2 complete.

---

## 5. Pipeline Readiness & Implementation Status

| Pipeline / Component | Status | Verified Details |
| :--- | :---: | :--- |
| **Pipeline 1 — Document Classification (ResNet-50)** | `IMPLEMENTED_AND_TESTED` | Trained checkpoint loaded on CUDA/CPU; Test Acc `88.89%`, Macro-F1 `0.8213`; pytest passed. |
| **Pipeline 1 — OCR (PaddleOCR PP-OCRv6)** | `IMPLEMENTED_AND_TESTED` | Pretrained runtime active in `document_authenticity_service.py`; E2E verified. |
| **Pipeline 1 — Digital Forensics (ELA, ORB/SIFT)** | `IMPLEMENTED_AND_TESTED` | 6 spatial forensic PNGs generated; EXIF excluded from heatmap; pytest passed. |
| **Pipeline 1 — Evidence Aggregation (Stage 6)** | `IMPLEMENTED_AND_TESTED` | All 10 Stage 6 rules (A–J) verified in `test_pipeline1_phase2_validation.py`. |
| **Pipeline 1 — Signature & Stamp (Mask R-CNN)** | `PARTIALLY_IMPLEMENTED` | Checkpoint exists & runs; SIG F1 `0.4730`, STAMP F1 `0.2000` (weak rectangular masks; below `F1 >= 0.75` target). |
| **Pipeline 1 — ID Forgery (EdgeDoc)** | `NOT_CONFIGURED` | Wrapper & 4-ID scope (PhilHealth excluded) implemented; missing `models/phase_04/edgedoc/edgedoc_weights.pth` → returns `MODEL_NOT_CONFIGURED`. |
| **Pipeline 2 — Qwen3 Interview Assistant** | `NOT_CONFIGURED` | `QwenInterviewClient` implemented; Ollama CLI is not installed on this host (`OLLAMA_UNREACHABLE`). |
| **Pipeline 2 — Deterministic Interview Scoring** | `IMPLEMENTED_AND_TESTED` | 4-dimension `35/25/25/15%` scoring verified in `test_interview_percentage_scoring.py`. |
| **Pipeline 3 — LR, CatBoost, EBM, Ensemble & SHAP** | `IMPLEMENTED_AND_TESTED` | All 4 models + SHAP verified on exact 27 predictors via `test_ml_integration.py` using **10-Fold StratifiedGroupKFold (Patient-Grouped) CV**. |
| **Centralized Patient Data Consolidation & Verification** | `NOT_YET_VALIDATED` | Backend endpoints, SQLite/JSON storage, and 6-tab frontend modal compile cleanly (`tsc --noEmit` = 0 errors; note that TypeScript compilation does **not** verify live browser functionality). Live interactive browser QA and institutional 4-tier validation sign-off (`AWAITING_4TIER_VALIDATION`) are still pending. |

> **Pipeline 3 Validation Methodology Reconciliation:** Verified directly from `models/phase_05/phase05_split_and_schema.json` (`cv_folds` count = `10`), `models/phase_05/lr_metrics.json`, `models/phase_05/ensemble_metrics.json`, `models/trained/gradient_boosting/catboost_metrics.json`, `models/trained/interpretable/ebm_metrics.json`, and active Phase 05 notebooks (`02`–`04`): the final implemented and recorded protocol is **10-Fold StratifiedGroupKFold (Authentic Patients)** (not 5-fold).

> **Checkpoint Protection Guarantee:** Daily startup (`uvicorn`, `npm run dev`, `jupyter notebook`) **never** triggers model training. Backend services (`resnet_classifier.py`, `signature_verification_service.py`, `stamp_verification_service.py`, `ml_prediction_service.py`) load existing validated checkpoints read-only from `models/`. Do not overwrite or regenerate validated checkpoints unless a documented dataset or label revision requires it.

---

## 6. One-Time Training Workflow (Reference Only)

> **Do NOT run this workflow daily.** All checkpoints listed below (except EdgeDoc and Ollama/Qwen3) already exist on disk. Only rerun a step if the underlying dataset or labels change.

1. **Tabular Data & Feature Preparation (CPU):**
   Run `experiments/notebooks/01_data_collection/01_*` → `02_data_preparation/01_*` through `06_*` → `03_feature_engineering/01_*` through `04_*`.
2. **Pipeline 3 Tabular ML Training (CPU):**
   Run `experiments/notebooks/05_model_selection_and_training/01_training_data_setup.ipynb` → `02_logistic_regression.ipynb` → `03_catboost.ipynb` → `04_explainable_boosting_machine.ipynb` → `05_soft_voting_ensemble.ipynb` → `06_model_comparison_and_tuning.ipynb` → `07_final_model_evaluation.ipynb`.
3. **Pipeline 1 Vision Training (GPU recommended):**
   ```powershell
   # ResNet-50 5-class document classifier (already trained — do not rerun unless dataset changes)
   .\venv312\Scripts\python.exe backend/scripts/train_resnet50_classifier.py

   # Mask R-CNN signature & stamp localizer (only rerun if polygon masks / more stamp labels are added)
   .\venv312\Scripts\python.exe backend/scripts/train_maskrcnn_sig_stamp.py
   ```
4. **Pipeline 2 Ollama One-Time Setup (when ready to enable Qwen3):**
   ```powershell
   winget install Ollama.Ollama
   ollama pull qwen3:4b-instruct-2507
   ```

---

## 7. Daily Startup Guide (PowerShell + Jupyter Notebook)

Follow this simple workflow each day when developing, demoing, or running validation.

### Step 1: What to Open First
Open **2 PowerShell terminals** (or 3 if using Ollama, plus 1 if opening Jupyter) in the repository root:
```powershell
Set-Location "C:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2"
```

### Step 2: Virtual Environment Activation
- **Option A (Recommended for interactive PowerShell / Jupyter):** Activate `venv312`:
  ```powershell
  .\venv312\Scripts\Activate.ps1
  ```
- **Option B (No activation needed):** Call `.\venv312\Scripts\python.exe` directly in commands (as shown below).

### Step 3: Services to Start
- **Required daily:** FastAPI Backend (`port 8000`) + Next.js Frontend (`port 3000`).
- **Optional (only if testing Pipeline 2 live LLM chat):** Ollama (`port 11434`, requires Ollama to be installed first).
- **Optional (only if inspecting/running notebooks):** Jupyter Notebook (`jupyter notebook`).

### Step 4: Exact Backend Startup Command (Terminal 1 — Project Root)
```powershell
.\venv312\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### Step 5: Exact Frontend Startup Command (Terminal 2)
```powershell
Set-Location frontend
npm run dev
```

### Step 6: Optional Services (Ollama & Jupyter Notebook)
> **Ollama (Terminal 3 — Optional):** Only needed if you are testing live Pipeline 2 Qwen3 chat **after** installing Ollama and pulling `qwen3:4b-instruct-2507`.
```powershell
ollama serve
```

> **Jupyter Notebook (Terminal 4 — Optional, from Project Root):** Only needed if you want to inspect or run active research/validation notebooks. Starting Jupyter does **not** execute any notebook or trigger training.
```powershell
.\venv312\Scripts\jupyter.exe notebook
```

### Step 7: Verify Each Service Is Running
Run in a separate PowerShell window:
```powershell
# 1. Verify FastAPI Backend (expects {"status":"operational", ...})
Invoke-RestMethod http://127.0.0.1:8000/

# 2. Open Swagger API Docs in browser:
#    http://127.0.0.1:8000/docs

# 3. Verify Next.js Frontend (expects HTTP 200)
(Invoke-WebRequest http://localhost:3000 -UseBasicParsing).StatusCode

# 4. Verify Ollama / Qwen3 (only if Ollama is installed & running)
Invoke-RestMethod http://localhost:11434/api/tags
```

### Step 8: What Should NOT Be Rerun Daily
- **Do NOT rerun** `backend/scripts/train_resnet50_classifier.py` or `backend/scripts/train_maskrcnn_sig_stamp.py`.
- **Do NOT rerun** Phase 01–03 data preparation/feature engineering notebooks or Phase 05 training notebooks (`01`–`05`).
- **Do NOT rerun** any of the 46 archived notebooks in `experiments/archive/` or the external `push_to_hf.ipynb` notebook.
- **Do NOT run** backend service `.py` files directly (they are imported automatically by FastAPI).

---

## 8. Validation & Troubleshooting Commands

### Automated Regression & Type Checks
```powershell
# Backend Pipeline 1, Authenticity & Pipeline 3 ML Tests
$env:PYTHONPATH="backend"
.\venv312\Scripts\python.exe -m pytest backend/tests/test_pipeline1_phase2_validation.py backend/tests/test_documents_authenticity.py backend/tests/test_ml_integration.py -v

# Pipeline 2 Scoring Tests
$env:PYTHONPATH="backend"
.\venv312\Scripts\python.exe -m pytest backend/tests/test_interview_percentage_scoring.py backend/tests/test_stage2_interview.py -v

# Frontend TypeScript Check (from Project Root — verifies types only, not live browser UI)
Push-Location frontend; npx tsc --noEmit; Pop-Location
```

### Common Troubleshooting
- **`ModuleNotFoundError: No module named 'app'`**: Set `$env:PYTHONPATH="backend"` before running `pytest`, or pass `--app-dir backend` to `uvicorn`.
- **`OLLAMA_UNREACHABLE` in Pipeline 2**: Ollama is not installed or not running. Install with `winget install Ollama.Ollama`, run `ollama serve`, and pull `ollama pull qwen3:4b-instruct-2507`.
- **`MODEL_NOT_CONFIGURED` in EdgeDoc**: Expected behavior until official EdgeDoc weights are placed at `models/phase_04/edgedoc/edgedoc_weights.pth`.
- **Port 8000 or 3000 already in use**: Check with `Get-NetTCPConnection -LocalPort 8000,3000 -ErrorAction SilentlyContinue` and stop the conflicting process.
