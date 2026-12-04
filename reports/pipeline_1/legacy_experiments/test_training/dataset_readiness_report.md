# Pipeline 1 — Dataset Readiness Report

**Date:** 2026-11-30

| Model | Manifest / Data Source | Split Counts | Held-Out Test Untouched | Readiness |
| :--- | :--- | :--- | :---: | :---: |
| **ResNet-50** | `group_split_manifest_resnet50.csv` | `train=570`, `val=123`, `test=132` (`0` SHA-256 leakage) | Yes | `READY` |
| **Mask R-CNN** | `group_split_manifest_maskrcnn.csv` | `train_annotated=186`, `val=69`, `test=77` (`0` SHA-256 leakage) | Yes | `READY (Detection Only)` |
| **PaddleOCR Det** | Recognition crops only (no det polygons) | N/A | Yes | `BLOCKED` |
| **PaddleOCR Rec** | 15,043 / 3,536 / 2,778 crops (no standalone runner) | N/A | Yes | `BLOCKED` |
| **EdgeNeXt-XXS** | `verified_authentic=230`, `verified_counterfeit=0` | N/A | Yes | `BLOCKED` |
| **TruFor + NoisePrint++** | `0` pixel-level manipulation masks | N/A | Yes | `BLOCKED` |
