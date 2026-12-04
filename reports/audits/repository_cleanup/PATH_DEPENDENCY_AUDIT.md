# Path Dependency Audit

- All active dataset paths (`data/raw/`, `data/interim/document_processing/ground_truth_annotations/`, `data/processed/pipeline1_final_v2/`) were **preserved in place** so zero CSV manifests, annotation references, or training scripts broke.
- All active checkpoint paths (`models/phase_01/`, `models/phase_04/`, `models/pipeline_3_unified*`) were **preserved in place** and indexed in `models/registry/active_model_registry.json`.
- `16` loose root-level reports in `reports/` were relocated into canonical `reports/pipeline_1/` and `reports/audits/` subdirectories with verified SHA-256 integrity.
