# OFPHIL — Scan to Physical/Authentic Consolidation Report

- **Completed**: 2026-12-04 16:32:58
- **Backup Snapshot**: `data\interim\document_processing\ground_truth_annotations\backups\pre_scan_consolidation_20261204_163257`
- **Rollback & Capture Provenance Manifest**: `audit_reports/SCAN_TO_PHYSICAL_MIGRATION_MANIFEST.csv`

## 1. Image Migration Summary (SHA-256 Verified)

| Category | Physical Before | Moved from `scan/` | Physical After | Collisions |
|---|---:|---:|---:|---:|
| `certificate_of_indigency` | 60 | 60 | 120 | 0 |
| `electricity_bill` | 38 | 37 | 75 | 0 |
| `medical_certificate` | 27 | 27 | 54 | 0 |
| `water_bill` | 28 | 27 | 55 | 0 |
| **Total** | **153** | **151** | **304** | **0** |

- **SHA-256 hash mismatches**: **0** (151 / 151 verified identical)
- **Empty `scan/` directory removed**: **True**

## 2. Annotation & Path Reference Integrity

- **Total `text_detection_annotations.csv` rows preserved**: **13,333**
- **Total `ocr_transcription_annotations.csv` rows preserved**: **13,258**
- **Total path references updated atomically**: **4,933** across **3** file(s):
  - `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv`: 295 reference(s)
  - `data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv`: 2,319 reference(s)
  - `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv`: 2,319 reference(s)

- **Annotator live load verification (`ind_s_001.jpg`)**: loaded **11** boxes cleanly (`revision=5432afe469c6ceef`).
