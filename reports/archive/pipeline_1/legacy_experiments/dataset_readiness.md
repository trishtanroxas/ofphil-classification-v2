# Pipeline 1 Dataset Readiness Report

- **Raw Supporting Documents:** `data/raw/supporting document/supporting_docu/` — **825 images** across 5 approved categories.
- **Detection & OCR Annotations:** `text_detection_annotations.csv` & `ocr_transcription_annotations.csv` — **8,581 rows** (with 943 legacy stale `relative_path` entries and 78 pending OCR rows).
- **OCR Recognition Manifests:** `data/interim/document_processing/paddleocr_dataset/rec_gt_{train,val,test}.txt` (preserved; held-out test never used in training).
- **Image Quality & Authenticity Metadata:** `image_quality_authenticity_annotations.csv` — **349 rows**, **22 verified `AUTHENTIC`**, **0 verified `COUNTERFEIT`** (`UNVERIFIED` strictly excluded).
- **Forgery Localization Masks:** `forgery_localization_manifest.csv` — **0 pixel-level manipulation masks** (`NOT_AVAILABLE_ANNOTATOR_BBOX_ONLY`).
- **Exact Duplicates:** `dataset_duplicate_report.csv` — **31 SHA-256 duplicate groups (62 rows)** pending human review before canonical grouped re-splitting.
