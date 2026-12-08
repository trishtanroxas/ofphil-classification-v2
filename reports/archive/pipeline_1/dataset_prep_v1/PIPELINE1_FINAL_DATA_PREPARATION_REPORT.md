# OFPHIL — Pipeline 1 Final Centralized Dataset Preparation & Readiness Report

Generated: `2026-12-04T19:50:25.098532` | Registry SHA-256: `e6a1309de843d06d...`

## 1. Final Unified Dataset Distribution (Chapter 4-Ready Table)

| Document Category (Backend Idx) | Total Raw | Authentic | Synthetic | Unique Groups | Annotated | S1 Train | S1 Val | S1 Test |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0: government_id` | 512 | 222 | 290 | 469 | 372 | 358 | 71 | 75 |
| `1: certificate_of_indigency` | 200 | 100 | 100 | 113 | 200 | 133 | 31 | 33 |
| `2: electricity_bill` | 200 | 100 | 100 | 134 | 175 | 139 | 21 | 20 |
| `3: water_bill` | 175 | 75 | 100 | 103 | 155 | 107 | 19 | 48 |
| `4: medical_certificate` | 200 | 100 | 100 | 191 | 124 | 141 | 29 | 29 |
| **Total** | **1287** | **597** | **690** | **1010** | **1026** | **878** | **171** | **205** |

## 2. Final Readiness Verdicts by Pipeline 1 Stage

| Pipeline 1 Stage | Verdict | Usable Samples | Unique Sources | Key Findings & Next Action |
| :--- | :--- | :---: | :---: | :--- |
| Stage 1 — ResNet-50 (Doc Classification) | **READY FOR TRAINING** | 1254 | 1009 | 0 cross-split leakage; exact backend 5-class mapping; 100 Auth + 100 Synth medical_certificate & electricity_bill. |
| Stage 2A — PaddleOCR Printed | **READY WITH DOCUMENTED LIMITATIONS** | 10460 | 755 | 1436 empty/null transcriptions flagged; source-group-aligned splits created. |
| Stage 2B — PaddleOCR Handwritten | **READY WITH DOCUMENTED LIMITATIONS** | 1902 | 440 | Prioritize real handwritten entries in evaluation; exclude unverifiable transcriptions. |
| Stage 3 — YOLO11n Element Localization | **REQUIRES TARGETED CORRECTION** | 68 | 56 | Element counts: {'SEAL': 57, 'SIGNATURE': 6, 'THUMBMARK': 5}. Preserve 3 classes (SIGNATURE, SEAL_OR_STAMP, LOGO). |
| Stage 4A — EfficientNetV2-S (ID Forgery) | **ON HOLD** | 512 | 469 | Retain V3 calibrated baseline (97.96% acc, 0.0367 ECE). Acquisition-domain gap (camera JPG vs synthetic PNG) & unverified physical ID-holder provenance. |
| Stage 4B — EfficientNetV2-S (Doc Manip) | **ON HOLD** | 775 | 540 | Retain V4 calibrated baseline (100% synthetic benchmark). Do not retrain until matched-acquisition paired manipulations exist. |
| Stage 4C — Random Forest (Element Auth) | **INSUFFICIENT VERIFIED DATA** | 68 | 0 | Do not inherit parent-document authenticity labels as element-level truth; requires element-level verified labels. |