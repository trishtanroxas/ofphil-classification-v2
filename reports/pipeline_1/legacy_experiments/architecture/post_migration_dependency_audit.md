# OFPHIL Pipeline 1 — Post-Migration Dependency & Integrity Audit

**Audit Date:** 2026-11-30  
**Mode:** Read-only post-migration verification (no source files, datasets, annotations, or checkpoints modified or deleted; no full training executed).

---

## 1. NoisePrint++ Checkpoint Dependency Audit

| Finding | Evidence (File Path & Symbol) | Status | Recommended Action |
|---|---|---|---|
| `models/phase_04/trufor/trufor.pth.tar` is **genuinely required** by Stage 5A NoisePrint++. It is the official GRIP-UNINA TruFor checkpoint (`268.46 MB`), from which NoisePrint++ extracts **only** the `dncnn.*` weights (17-layer `DnCNN`, `3 -> 64 -> 1`) and ignores TruFor's CmNeXt/SegFormer/localization heads. | `backend/app/services/document_screening/forgery_detection/noiseprint_pp.py` (`DEFAULT_TRUFOR_CHECKPOINT`, `DnCNN`, `NoisePrintPlusPlusExtractor.load()`, `extract()`) | **VERIFIED** | Retain `models/phase_04/trufor/trufor.pth.tar` untouched as the NoisePrint++ weight source. |
| Live NoisePrint++ checkpoint load and GPU inference succeeded on a non-sensitive 256×256 synthetic JPEG (`residual_shape=[1, 1, 256, 256]`, `residual_mean=-0.061709`). | `NoisePrintPlusPlusExtractor.extract()` | **VERIFIED** | No action required. |
| Active Stage 5 scripts import **zero** archived TruFor integration code (`experiments/archive/legacy_stage4_edgenext_trufor/`). | `experiments/scripts/pipeline_1_document_processing/forensic_evidence/run_noiseprint.py` | **VERIFIED** | No action required. |

---

## 2. Active Stage 4 Architecture Audit

| Finding | Evidence (File Path & Symbol) | Status | Recommended Action |
|---|---|---|---|
| Stage 4A (`EfficientNetV2SIDClassifier`) and Stage 4B (`EfficientNetV2SDocumentClassifier`) independently initialize `torchvision.models.efficientnet_v2_s` (`20,180,050` params each, `0=AUTHENTIC`, `1=SYNTHETIC_MANIPULATED`) with separate YAML configs, training scripts, and checkpoint directories. | `experiments/models/pipeline_1_document_processing/forgery_detection/efficientnetv2s_classifier.py`, `stage4a_efficientnetv2s_id.yaml`, `stage4b_efficientnetv2s_documents.yaml`, `train_efficientnetv2s_id.py`, `train_efficientnetv2s_documents.py` | **VERIFIED** | Proceed with controlled training only after dataset/modality readiness review. |
| `pipeline_1_config.yaml` and `experiments/scripts/pipeline_1_document_processing/forgery_detection/` reference only EfficientNetV2-S for Stage 4A/4B. | `experiments/configs/pipeline_1/pipeline_1_config.yaml` | **VERIFIED** | No action required. |
| Legacy `edgenext`/`trufor` references remain in `run_pipeline_1.py` and `backend/app/services/document_screening/forgery_detection/edgedoc_service.py` (retained for backward compatibility with `backend/tests/test_pipeline1_stage6_and_integration.py`). | `experiments/scripts/pipeline_1_document_processing/run_pipeline_1.py`, `backend/app/services/document_screening/forgery_detection/edgedoc_service.py` | **ISSUE FOUND** (Minor / Non-blocking) | Wire `run_pipeline_1.py` to load trained Stage 4A/4B EfficientNetV2-S checkpoints once Stage 4 training is completed, and update backend integration tests in the same PR. |
| `stage6_evidence_weights.yaml` mentions `edgenext`/`trufor` only under `legacy_reference_weights` for historical traceability. | `experiments/configs/pipeline_1_document_processing/stage6_evidence_weights.yaml` | **VERIFIED** (Harmless historical reference) | Keep as documentation reference. |

---

## 3. Stage 5 & Stage 6 Controlled Verification

Executed on a non-sensitive synthetic 256×256 JPEG (`quality=90`):

| Finding | Evidence (File Path & Symbol) | Status | Recommended Action |
|---|---|---|---|
| Stage 5A NoisePrint++ produced valid residual (`shape=[1, 1, 256, 256]`, `mean=-0.061709`). | `backend/app/services/document_screening/forgery_detection/noiseprint_pp.py` | **VERIFIED** | None. |
| Stage 5B ORB + RANSAC ran cleanly (`status=OK`, `keypoints=785`, `filtered_matches=0`, `ransac_inliers=0`). | `experiments/scripts/pipeline_1_document_processing/forensic_evidence/run_orb_ransac.py` (`analyze_orb_ransac`) | **VERIFIED** | None. |
| Stage 5C Metadata Analysis returned `status=NOT_APPLICABLE` (`fields_found=0`) for stripped EXIF rather than zero risk. | `experiments/scripts/pipeline_1_document_processing/forensic_evidence/run_metadata_analysis.py` (`analyze_metadata`) | **VERIFIED** | None. |
| Stage 5D ELA ran cleanly (`ela_mean=0.392415`, `ela_reliability=STANDARD_JPEG`). | `experiments/models/pipeline_1_document_processing/forgery_detection/forensic_preprocessing.py` (`compute_ela_map`) | **VERIFIED** | None. |
| Stage 6 dynamic normalization excluded `UNAVAILABLE` and `NOT_APPLICABLE` sources from denominator: partial test gave `R = 0.718182` (`applicable_weight_sum=0.55`, `HIGH_RISK`); all-missing test gave `aggregate_risk_score=null`, `preliminary_outcome=INCONCLUSIVE`. | `experiments/scripts/pipeline_1_document_processing/evaluation/evaluate_stage6.py` (`aggregate_stage6_evidence`) | **VERIFIED** | None. |

---

## 4. Data Integrity Audit

| Finding | Evidence (File Path & Symbol) | Status | Recommended Action |
|---|---|---|---|
| All **372** verified ID images (`290 SYNTHETIC_MANIPULATED`, `82 AUTHENTIC`) are accessible on disk (`364` unique SHA-256 hashes -> `8` duplicate groups). | `train_efficientnetv2s_id.py` (`load_verified_id_dataframe`) | **VERIFIED** | Enforce SHA-256 + dHash group splitting and address photocopy-vs-color confound before final thesis training. |
| All **524** verified supporting-document images (`371 SYNTHETIC_MANIPULATED`, `153 AUTHENTIC`) are accessible on disk (`500` unique SHA-256 hashes -> `24` duplicate groups). | `train_efficientnetv2s_documents.py` (`load_verified_supporting_docs`) | **VERIFIED** | Enforce SHA-256 + dHash group splitting during training. |
| **`0`** cross-dataset SHA-256 overlap between Stage 4A (IDs) and Stage 4B (supporting documents). | `image_quality_authenticity_annotations.csv` | **VERIFIED** | Keep datasets strictly separated. |
""",Overwrite:true,Path: