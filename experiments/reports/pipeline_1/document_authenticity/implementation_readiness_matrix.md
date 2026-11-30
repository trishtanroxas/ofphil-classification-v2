# Master Document Authenticity — Implementation Readiness Matrix

**Date:** 2026-11-30

| Component | Current Status | Available Data | Missing Data / Prerequisites | Technical Limitations | Recommendation |
|---|---|---|---|---|---|
| **Stage 1: ResNet-50** | `READY_FOR_FULL_TRAINING_REVIEW` | `825` grouped docs | None | None | Ready for 20-ep review |
| **Stage 2A: Text Detection** | `BLOCKED` | `0` full-page polygons | Full-page polygon annotations + `tools/train.py` | Cannot substitute rec crops | Keep `BLOCKED` |
| **Stage 2B: TrOCR Printed & Handwritten** | `CLEAN_WITH_LIMITATIONS` | `8,034` printed / `314` handwritten crops | `BS=1` + grad checkpointing for 4 GB VRAM | `BS=2` spills ~1 GB to shared RAM | Approve with `BS=1` guard |
| **Stage 3: Mask R-CNN** | `READY_FOR_FULL_TRAINING_REVIEW` | `490` grouped docs | True polygon masks (if Mask AP needed) | BBox-only supervision | Ready for 20-ep detection |
| **Stage 4A/4B: EfficientNetV2-S** | `CLEAN_WITH_LIMITATIONS` | `372` IDs / `524` supporting docs | Real-world print-and-scan counterfeit data | Modality/framing gap (camera vs render) | Approve with explicit thesis caveat |
| **Module A/B: Signature Verification** | `BLOCKED` (Design Complete) | `465` authentic sig crops (`39` med cert, `90` indigency) | Verified multi-specimen genuine clusters per signer + questioned signatures | Static images only (no dynamic biometrics) | Curate signer-grouped dataset first |
| **Module C: Structural Consistency** | `READY_FOR_PROTOTYPE` | `235` authentic docs across 5 types | Multi-template institutional rules | Must allow legitimate layout variations | Implement deterministic rule prototype next |
| **Module D: External Source Verification** | `READY_FOR_MANUAL_WORKFLOW` | OCR doctor/barangay fields | Authorized PRC/LGU APIs (none public) | No scraping / CAPTCHA bypass permitted | Implement manual-assisted audit workflow UI |
| **Module E: Multimodal Stage 6** | `DESIGN_COMPLETE` | Existing `evaluate_stage6.py` | Module B/C/D outputs | Requires calibrated weights | Extend Stage 6 after Module C/D prototypes |
