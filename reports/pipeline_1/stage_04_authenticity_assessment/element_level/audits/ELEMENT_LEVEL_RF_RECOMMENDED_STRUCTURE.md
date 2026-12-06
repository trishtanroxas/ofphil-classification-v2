# Element-Level Random Forest (Stage 4C) — Recommended Authoritative Directory Structure

To keep **Pipeline 1 Stage 4C (Element-Level Random Forest)** strictly separate from **Pipeline 2 Stage 01 (Interview Random Forest)**:

```text
data/
  raw/supporting document/                                   # Original document images (read-only)
  interim/document_processing/
    ground_truth_annotations/                                # Authoritative CSV/JSON annotations
    element_masks/{signature,logo,ink_seal,dry_seal,stamp}/  # Binary segmentation masks & crops
  processed/stage4c_element_level/                           # Authoritative manifests & extracted features
    stage4c_full_reconciled_manifest.csv
    stage4c_deduplicated_unique_manifest.csv
    stage4c_manual_verification_queue.csv
    stage4c_element_features.csv                             # (Future extracted geometric/stroke/texture features)

experiments/scripts/pipeline_1_document_processing/stage_04_authenticity_assessment/element_level/
  dataset_preparation/                                       # Manifest reconciliation & deduplication
  segmentation_masks/                                        # Signature stroke segmentation & skeletonization
  feature_extraction/                                        # Element-level feature extraction
  random_forest/                                             # Stage 4C RF training & evaluation (separate from Pipeline 2 RF)

models/pipeline_1/stage_04_authenticity_assessment/element_level/
  random_forest/                                             # Future trained Stage 4C RF checkpoints

reports/pipeline_1/stage_04_authenticity_assessment/element_level/
  audits/                                                    # Audit & readiness reports
  preparation/                                               # Dataset preparation reports
  evaluation/                                                # Future evaluation metrics & figures
```
