# OFPHIL Pipeline 1 — Master Document Authenticity Architecture

**Date:** 2026-11-30  
**Scope:** Multimodal, evidence-based document authenticity assessment extending existing Pipeline 1 (Stages 1–6 + `backend/security/`) with Modules A–E.

## Assessment Outcome Categories (Decision Support Only — Not Legal Determinations)
- `CONSISTENT`
- `FLAGGED_FOR_REVIEW`
- `INCONCLUSIVE`
- `EXTERNAL_VERIFICATION_UNAVAILABLE`

## Integrated Architecture

```mermaid
flowchart TD
    DOC["Uploaded Document + backend/security/"] --> S1["Stage 1: ResNet-50 Doc Classification"]
    S1 --> S2["Stage 2: OCR (PaddleOCR / TrOCR Printed & Handwritten)"]
    S1 --> S3["Stage 3: Mask R-CNN (SIGNATURE & STAMP_OR_SEAL BBoxes)"]
    S1 --> S4["Stage 4A/4B: EfficientNetV2-S Manipulation Classifiers"]
    S1 --> S5["Stage 5: NoisePrint++, ORB+RANSAC, Metadata, ELA"]
    S2 --> MC["Module C: Document Structural Consistency"]
    S3 --> MC
    S3 --> MB["Module B: Signatory-Aware Signature Verification (Future Siamese)"]
    S2 --> MD["Module D: Authorized External Source Verification (PRC / LGU Manual-Assisted)"]
    S4 --> S6["Stage 6 / Module E: Dynamic Evidence Aggregation + Explainable Human Review"]
    S5 --> S6
    MC --> S6
    MB --> S6
    MD --> S6
```
