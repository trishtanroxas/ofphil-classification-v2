# OFPHIL Pipeline 1 — Repository-Wide Legacy Cleanup Inventory

**Date:** 2026-11-30  
**Policy:** Complete inventory created prior to any archiving, modification, or removal. Source datasets, authentic/synthetic images, annotations, `backend/security/`, and Stage 5A NoisePrint++ dependencies are strictly preserved.

---

## Inventory & Classification Table

| Exact File Path | Purpose | Current Dependencies / References | Action | Reason |
|---|---|---|---|---|
| `models/phase_04/trufor/trufor.pth.tar` | Official TruFor checkpoint containing `dncnn.*` weights | **Required by** `backend/app/services/document_screening/forgery_detection/noiseprint_pp.py` | **REQUIRED** | NoisePrint++ (Stage 5A) loads its DnCNN residual extractor weights directly from this checkpoint. Must NOT be deleted. |
| `backend/app/services/document_screening/forgery_detection/noiseprint_pp.py` | Independent NoisePrint++ DnCNN residual extractor | Stage 5A forensic evidence & Stage 4 ablation | **REQUIRED** | Independent Stage 5A supporting forensic method retained in final architecture. |
| `experiments/reports/pipeline_1/annotation_audit/edgenext_annotation_audit.md` | Historical audit report | Thesis audit evidence | **ARCHIVE (Keep in place)** | Documents why real-world counterfeit EdgeNeXt was blocked. |
| `experiments/reports/pipeline_1/annotation_audit/trufor_mask_audit.md` | Historical audit report | Thesis audit evidence | **ARCHIVE (Keep in place)** | Documents `0` pixel masks and missing GRIP-UNINA decoder. |
| `experiments/reports/pipeline_1/annotation_audit/previews/*.png` | PII-redacted audit previews | Referenced by annotation audit reports | **ARCHIVE (Keep in place)** | Historical research & audit evidence (PII-redacted). |
| `experiments/scripts/pipeline_1_document_processing/forgery_detection/train_edgenext.py` | Legacy EdgeNeXt safety-gate script | No active Stage 4A dependency | **ARCHIVE** | Superseded by `train_efficientnetv2s_id.py`; move to `experiments/archive/legacy_stage4_edgenext_trufor/`. |
| `experiments/scripts/pipeline_1_document_processing/forgery_detection/check_edgenext_readiness.py` | Legacy EdgeNeXt readiness CLI | No active Stage 4A dependency | **ARCHIVE** | Superseded by EfficientNetV2-S Stage 4A; move to archive. |
| `experiments/scripts/pipeline_1_document_processing/forgery_detection/evaluate_edgenext.py` | Legacy EdgeNeXt stub evaluator | No active Stage 4A dependency | **ARCHIVE** | Superseded by `evaluate_efficientnetv2s_id.py`; move to archive. |
| `experiments/scripts/pipeline_1_document_processing/forgery_detection/check_trufor_readiness.py` | Legacy TruFor readiness CLI | No active Stage 4B dependency | **ARCHIVE** | Superseded by EfficientNetV2-S Stage 4B; move to archive. |
| `experiments/scripts/pipeline_1_document_processing/forgery_detection/trufor/run_trufor.py` | Legacy TruFor wrapper CLI | No active Stage 4B dependency | **ARCHIVE** | Superseded by `run_noiseprint.py` (Stage 5A) and EfficientNetV2-S (Stage 4B); move to archive. |
| `experiments/reports/evaluation/trufor_heatmaps/ind_p_001_noiseprint_heatmap.png` | Legacy temporary TruFor heatmap output | None | **ARCHIVE** | Move to `experiments/archive/legacy_stage4_edgenext_trufor/visuals/` to keep active evaluation dir clean. |
| `experiments/configs/pipeline_1/pipeline_1_config.yaml` | Active Pipeline 1 master config | `run_pipeline_1.py` | **REPLACE** | Update Stage 4A and Stage 4B active model definitions to `EfficientNetV2-S`. |
| `experiments/scripts/pipeline_1_document_processing/run_pipeline_1.py` | Main Pipeline 1 orchestrator | Active pipeline entrypoint | **REPLACE** | Update Stage 4A/4B active routing metadata to `EfficientNetV2-S` while preserving `backend/security/` integration. |
| `experiments/configs/pipeline_1_document_processing/stage6_evidence_weights.yaml` | Stage 6 weights config | `evaluate_stage6.py`, Notebook 08 | **REQUIRED** | Already uses revised EfficientNetV2-S weights while keeping legacy weights documented as reference only. |
| `backend/app/services/document_screening/forgery_detection/edgedoc_prep.py`, `edgedoc_service.py` | Legacy backend service modules | Referenced by `backend/tests/test_pipeline1_stage6_and_integration.py` | **ARCHIVE / RETAIN FOR COMPAT** | Preserved to avoid breaking existing backend integration tests; no longer active in Pipeline 1 Stage 4A/4B routing. |
| `models/phase_04/edgedoc/edgenext_xxs_metadata.json`, `training_config_template.yaml` | Historical metadata files | None | **ARCHIVE (Keep in `models/phase_04/edgedoc/`)** | Preserved as historical phase_04 record; never loaded by active Stage 4A. |
""",Overwrite:true,Path: