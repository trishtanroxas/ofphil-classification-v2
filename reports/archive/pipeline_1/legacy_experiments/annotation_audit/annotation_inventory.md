# Pipeline 1 — Complete Annotation Inventory (EdgeNeXt-XXS & TruFor)

**Audit Date:** 2026-11-30  
**Scope:** Read-only discovery of all raw images, manifests, ground-truth CSVs, bounding-box/polygon/mask files, and split definitions in `ofphil-classification-v2`.

---

## 1. Raw Document Image Inventory (`data/raw/supporting document/supporting_docu/`)

Total raw images on disk: **896** (`235` authentic, `661` synthetic/fake).

| Folder / Category | Image Count | Scope |
|---|---:|---|
| `authentic/government_id/photocopy` | 72 | Stage 4A (EdgeNeXt-XXS) |
| `authentic/government_id/philid` | 4 | Stage 4A (EdgeNeXt-XXS) |
| `authentic/government_id/passport` | 3 | Stage 4A (EdgeNeXt-XXS) |
| `authentic/government_id/license` | 2 | Stage 4A (EdgeNeXt-XXS) |
| `authentic/government_id/umid` | 1 | Stage 4A (EdgeNeXt-XXS) |
| **Subtotal — Authentic Government IDs** | **82** | |
| `fake/government_id/license` | 100 | Stage 4A (EdgeNeXt-XXS) |
| `fake/government_id/passport` | 100 | Stage 4A (EdgeNeXt-XXS) |
| `fake/government_id/philid` | 70 | Stage 4A (EdgeNeXt-XXS) |
| `fake/government_id/umid` | 20 | Stage 4A (EdgeNeXt-XXS) |
| **Subtotal — Synthetic Manipulated Government IDs** | **290** | |
| `authentic/certificate_of_indigency` | 60 | Stage 4B (TruFor) |
| `authentic/electricity_bill` | 38 | Stage 4B (TruFor) |
| `authentic/water_bill` | 28 | Stage 4B (TruFor) |
| `authentic/medical_certificate` | 27 | Stage 4B (TruFor) |
| **Subtotal — Authentic Non-ID Supporting Docs** | **153** | |
| `fake/certificate_of_indigency` | 100 | Stage 4B (TruFor) |
| `fake/electricity_bill` | 100 | Stage 4B (TruFor) |
| `fake/water_bill` | 100 | Stage 4B (TruFor) |
| `fake/medical_certificate` | 71 | Stage 4B (TruFor) |
| **Subtotal — Synthetic Manipulated Non-ID Docs** | **371** | |
| **GRAND TOTAL ON DISK** | **896** | |

---

## 2. Annotation Manifests & Formats Discovered

| File Path | Format | Rows | Purpose / Relevance |
|---|---|---:|---|
| `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv` | CSV | 900 | Primary authenticity + image quality table (`896` valid paths + `4` stale/missing paths) |
| `data/interim/document_processing/ground_truth_annotations/authenticity_ground_truth.csv` | CSV | 825 | Authenticity provenance table (`235` AUTHENTIC, `590` SYNTHETIC_MANIPULATED; excludes `71` fake medical certificates) |
| `data/interim/document_processing/ground_truth_annotations/forgery_localization_manifest.csv` | CSV | 590 | Forgery mask tracking manifest (`has_pixel_mask=False` for `590/590` rows) |
| `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50.csv` | CSV | 825 | SHA-256 grouped train/val/test split (`570/123/132`) for ResNet-50 |
| `data/interim/document_processing/ground_truth_annotations/group_split_manifest_maskrcnn.csv` | CSV | 490 | SHA-256 grouped split for Mask R-CNN signature/stamp detection |
| `data/processed/tampering/splits/train.csv` & `test.csv` | CSV | 1,361 / 341 | Legacy clinical intake archive splits (`is_tampered=0` for 100% of rows) |
| `data/processed/authenticity/verification_audit_trail.csv` | CSV | — | Authenticity verification audit log |
| `data/external/yolo_document_detection/` | YOLO/JSON | — | External FUNSD layout/form detection dataset (not forgery masks) |

## 3. Pixel-Level Masks, XML, COCO, & Roboflow Scan

- **Pixel-level forgery mask files (`*mask*.png`, `.tif`, `.npy`) on disk:** **0**
- **Pascal VOC `.xml` files in `data/`:** **0**
- **COCO forgery segmentation JSONs:** **0**
- **Roboflow forgery exports:** **0**
