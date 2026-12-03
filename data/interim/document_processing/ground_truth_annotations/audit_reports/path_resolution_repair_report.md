# Pipeline 1 — Image Path Resolution & Leakage-Safe Split Report

**Date:** 2026-11-29  

## 1. Before / After Path Resolution Summary

| CSV File | Total Rows | Unresolved Before | Repaired (Exact Match) | Unresolved After (In Exceptions CSV) | Backup Created |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `text_detection_annotations.csv` | 5315 | 943 | **916** | 27 | `data/interim/document_processing/ground_truth_annotations/backups/text_detection_annotations_pre_path_repair_20261129_190640.csv` |
| `ocr_transcription_annotations.csv` | 5315 | 943 | **916** | 27 | `data/interim/document_processing/ground_truth_annotations/backups/ocr_transcription_annotations_pre_path_repair_20261129_190640.csv` |
| `document_elements_manifest.csv` | 70 | 5 | **5** | 0 | `data/interim/document_processing/ground_truth_annotations/backups/document_elements_manifest_pre_path_repair_20261129_190640.csv` |

## 2. Leakage-Safe SHA-256 Group Split Verification
- **ResNet-50 Manifest (`group_split_manifest_resnet50.csv`):** `825` images (`train=570`, `val=123`, `test=132`) · **Cross-split SHA-256 leakage: `0`**
- **Mask R-CNN Manifest (`group_split_manifest_maskrcnn.csv`):** `475` annotated images (`train=329`, `val=69`, `test=77`) · **Cross-split SHA-256 leakage: `0`**
