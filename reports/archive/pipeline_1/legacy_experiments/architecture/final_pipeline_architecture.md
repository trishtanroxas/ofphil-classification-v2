# OFPHIL — Final Pipeline 1 Architecture

**Date:** 2026-11-30  
**Status:** Architecture, Models, Scripts, Configs, Notebooks, and Unit Tests Implemented (`15/15` passed). Stage 4A & 4B full training NOT yet executed.

---

## Final Pipeline Diagram

```mermaid
flowchart TD
    IN["Uploaded Document (EXIF-Aware Loader + Security Layer)"] --> S1["Stage 1: ResNet-50 Document Classification"]
    S1 -->|"Government ID"| S4A["Stage 4A: EfficientNetV2-S (ID Forgery: AUTHENTIC vs SYNTHETIC_MANIPULATED)"]
    S1 -->|"Supporting Document"| S2["Stage 2: PaddleOCR PP-OCRv6 (Text Detection & Recognition, PII-Redacted Logs)"]
    S1 -->|"Supporting Document"| S3["Stage 3: Mask R-CNN + ResNet-50-FPN (SIGNATURE & STAMP_OR_SEAL BBoxes)"]
    S2 -->|"OCR Text BBoxes"| S4B["Stage 4B: EfficientNetV2-S (Supporting Doc Manipulation + Region Crops)"]
    S3 -->|"Signature & Stamp BBoxes"| S4B
    S3 -->|"Detected Regions"| S5["Stage 5: Supporting Forensic Evidence (NoisePrint++, ORB+RANSAC, Metadata, ELA)"]
    S4A --> S6["Stage 6: Dynamic Weighted Evidence Aggregation & Human Verification"]
    S4B --> S6
    S5 --> S6
    S4A -.-> GC["Grad-CAM Explainability (Non-Localization Visualization)"]
    S4B -.-> GC
    SEC["Cross-Cutting: backend/security/ (AES-256-GCM, SHA-256, RBAC, PII Masking, Audit Logs)"] -.-> S1
    SEC -.-> S6
```

## Stage Summary

| Stage | Architecture | Status |
|---|---|---|
| Stage 1 | ResNet-50 | Retained (verified checkpoint) |
| Stage 2 | PaddleOCR PP-OCRv6 | Retained (EXIF-aware, PII-safe) |
| Stage 3 | Mask R-CNN + ResNet-50-FPN | Retained (object-detection bbox mode) |
| Stage 4A | EfficientNetV2-S (ID Forgery) | Implemented (not trained yet) |
| Stage 4B | EfficientNetV2-S (Supporting Docs) | Implemented (not trained yet) |
| Stage 5 | NoisePrint++, ORB+RANSAC, Metadata, ELA | Implemented & verified |
| Stage 6 | Dynamic Weighted Evidence Aggregation | Implemented & verified |
| Cross-Cutting | `backend/security/` | Preserved untouched |
