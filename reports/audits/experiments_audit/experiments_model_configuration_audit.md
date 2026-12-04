# Complete AI Model Configuration Audit

**Project:** `ofphil-classification-v2`  
**Environment Verified:** Python `3.12.10` | PyTorch `2.5.1+cu121` | Torchvision `0.20.1+cu121` | timm `1.0.31` | scikit-learn `1.9.1` | CatBoost `1.2.10` | interpret `0.7.8` | SHAP `0.54.1` | OpenCV `4.10.0` | PaddleOCR `3.7.0` | CUDA `12.1` | GPU: `NVIDIA GeForce RTX 3050 Laptop GPU`  
**Full Machine-Readable Manifest:** `reports/experiments_audit/experiments_model_configuration_manifest.csv`

---

## Pipeline 1 — Document Processing

### 1. ResNet-50 Document Classifier (`TRAINED_HISTORICAL_324_IMGS`)
- **Source:** `backend/scripts/train_resnet50_classifier.py` | **Checkpoint:** `models/phase_04/resnet50/best_model.pt`
- **Architecture:** `torchvision.models.resnet50(weights=ResNet50_Weights.DEFAULT)`, full fine-tuning, 5 classes (`certificate_of_indigency`, `water_bill`, `government_id`, `electricity_bill`, `medical_certificate`).
- **Hyperparameters:** `AdamW(lr=2e-4, weight_decay=1e-4)`, `epochs=8`, `batch_size=16`, class-weighted `CrossEntropyLoss`, CUDA AMP (`GradScaler`), no scheduler, no early stopping, `seed=42`.
- **Data & Historical Metrics:** Trained on 324 images (223 train / 47 val / 54 test; current disk dataset has 825 images). Best Val Macro-F1 = `0.8580`, Held-out Test Acc = `0.8889`, Test Macro-F1 = `0.8213`.
- **Caveat:** `models/phase_04/resnet50/label_mapping.json` is an obsolete 2-class (`authentic`/`fake`) file and does not match the 5-class checkpoint.

### 2. PaddleOCR PP-OCRv6
- **Detection (`INFERENCE_ONLY_PRETRAINED`):** `PP-OCRv6_medium_det` (DBNet) at `C:\Users\ASUS TUF\.paddlex\official_models\PP-OCRv6_medium_det`. Not fine-tuned.
- **Recognition (`CONFIGURED_NOT_RETRAINED`):** `PP-OCRv6_medium_rec` (`LCNetV4 + EncoderWithLightSVTR + CTC`, 18,710 classes). Config at `models/phase_04/paddleocr_recognition/config.yaml`: `max_epochs=10`, `batch_size=8` (eval `16`), `lr=5e-5`, `min_lr=1e-6`, `weight_decay=1e-4`, `grad_clip_norm=5.0`, `early_stopping_patience=4`, `48x640`, `seed=42`, `device=gpu:0`. Manifests: `data/interim/document_processing/paddleocr_dataset/rec_gt_{train,val,test}.txt`.

### 3. EdgeDoc-Inspired Forgery Detection (`NOT_TRAINED_TEMPLATE_ONLY`)
- **Architecture:** PyTorch, `timm` `edgenext_xx_small.in1k` (`features_only=True`, channels `[24, 48, 88, 168]`) + frozen NoisePrint++ (`models/phase_04/trufor/trufor.pth.tar`).
- **Template Config:** `models/phase_04/edgedoc/training_config_template.yaml` (`256x256`, `batch_size=4`, `grad_accum=4`, `AdamW`, `lr=2e-4`, `weight_decay=1e-4`, `max_epochs=20`, `AMP`, `seed=42`).
- **Status:** **Not trained.** No training script/DataLoader exists; 0 verified `AUTHENTIC`/`COUNTERFEIT` labels; 0 pixel masks.

### 4. Mask R-CNN Signature & Stamp Localization (`TRAINED_WEAK_BOX_MASKS`)
- **Source:** `backend/scripts/train_maskrcnn_sig_stamp.py` | **Checkpoint:** `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`
- **Architecture:** `maskrcnn_resnet50_fpn(weights=MaskRCNN_ResNet50_FPN_Weights.DEFAULT)`, 3 classes (`0=background`, `1=SIGNATURE`, `2=STAMP_OR_SEAL`).
- **Hyperparameters:** `AdamW(lr=1e-4, weight_decay=1e-4)`, `batch_size=2`, `max_dim=800`, `seed=42`.
- **Supervision & Metrics:** Uses **rectangular weak-supervision masks** derived from bounding boxes in `text_detection_annotations.csv` (not polygon masks). Split: 112 train / 33 val / 35 test. Held-out Test: `SIGNATURE` F1=`0.473` (mIoU=`0.64`), `STAMP_OR_SEAL` F1=`0.200` (mIoU=`0.8017`).

### 5. Digital Image Forensics & Evidence Aggregation (`NOT_APPLICABLE_DETERMINISTIC`)
- **Forensics (`forensic_analyzer.py`):** Deterministic OpenCV/PIL checks (ELA `quality=90`, `ela_suspicious_std=8.0`, `ela_disparity_ratio_thresh=3.2`, Laplacian noise `thresh=4.0`, chromatic `thresh=650.0`, ORB copy-move, Canny edge, EXIF metadata, min resolution `200x200`). No learned weights.
- **Evidence Aggregation (`evidence_aggregation.py`):** Deterministic rule-based aggregator; never labels `Authentic` from absence of anomalies alone.

---

## Pipeline 2 — Interview LLM (`INFERENCE_ONLY_PRETRAINED`)
- **Client:** `backend/app/services/interview_assistant/llm/qwen_client.py`
- **Model:** `qwen3:4b-instruct-2507-q4_K_M` via Ollama (`http://localhost:11434/api/chat`).
- **Runtime Config:** `temperature=0.2`, `stream=False`, `timeout=30s`, fixed clinical intake `SYSTEM_PROMPT`. `top_p`, `top_k`, `repeat_penalty`, `num_ctx`, `num_predict` use Ollama defaults (not overridden in code).
- **Fine-Tuning Status:** **None** (pretrained quantized inference only). Deterministic validation/scoring handled separately in `assessment_validator.py` and `interview_scoring_service.py`.

---

## Pipeline 3 — ML Eligibility Classification (`TRAINED_CURRENT`)
- **Dataset & Protocol:** `data/processed/tabular/ofphil_authentic_patients.csv` (119 patients: 95 train/dev, 24 held-out test) + `ofphil_synthetic_augmentation.csv` (688 train-eligible for Track B). **27 approved predictors** (7 numeric, 20 categorical). **10-Fold StratifiedGroupKFold** (`seed=42`).
- **Preprocessing (`ColumnTransformer`):** Numeric = `SimpleImputer(median)` + `StandardScaler()`; Categorical = `SimpleImputer(constant='UNRECORDED')` + `OneHotEncoder(handle_unknown='ignore', min_frequency=3)`.
- **Logistic Regression (`models/phase_05/logistic_regression_baseline.joblib`):** `C=0.5`, `solver='lbfgs'`, `class_weight='balanced'`, `max_iter=1000`, `random_state=42`. Track A OOF: Acc=`0.9474`, F1=`0.9593`, ROC-AUC=`0.9538`.
- **CatBoost (`models/trained/gradient_boosting/catboost_model.joblib`):** `iterations=250`, `depth=4`, `learning_rate=0.04`, `loss_function='Logloss'`, `l2_leaf_reg=5`, `auto_class_weights='Balanced'`, `random_seed=42`. Track A OOF: Acc=`0.9474`, F1=`0.9593`, ROC-AUC=`0.9600`.
- **EBM (`models/trained/interpretable/ebm_model.joblib`):** `learning_rate=0.02`, `max_leaves=2`, `interactions=3`, `outer_bags=4`, `inner_bags=0`, `validation_size=0.15`, `smoothing_rounds=75`, `max_rounds=1500`, `early_stopping_rounds=100`, `random_state=42`. Track A OOF: Acc=`0.9263`, F1=`0.9421`, ROC-AUC=`0.9476`.
- **Equal Soft Voting Ensemble (`models/phase_05/ensemble_metrics.json`):** Equal-weight probability average. Track A OOF: Acc=`0.9474`, F1=`0.9593`, ROC-AUC=`0.9538`, Brier=`0.0528`.
- **SHAP:** `shap==0.54.1` used for global/local feature attribution in Phase 5 evaluation notebooks.
