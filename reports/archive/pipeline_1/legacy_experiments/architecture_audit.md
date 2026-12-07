# Pipeline 1 Architecture Audit

- **Architecture:** Six-stage Document Processing Pipeline within the Three-Pipeline, 10-Model OFPHIL System.
- **Stage 1:** ResNet-50 (5-class document classification) — `TRAINED_AND_EVALUATED` / `INFERENCE_VERIFIED`.
- **Stage 2:** PaddleOCR PP-OCRv6 (`PP-OCRv6_medium_det` + `PP-OCRv6_medium_rec`, independently trainable) — `IMPLEMENTED` / `CONFIGURED`.
- **Stage 3:** Mask R-CNN + ResNet-50-FPN (Signature & Stamp localization) — `TRAINED_AND_EVALUATED` / `INFERENCE_VERIFIED`.
- **Stage 4A:** EdgeNeXt-XXS (ID Forgery Detection) — `CONFIGURED` / `BLOCKED`.
- **Stage 4B:** TruFor with integrated NoisePrint++ (Document Forgery Detection; NoisePrint++ not counted separately) — `CONFIGURED` (integrated `NoisePrint++`: `INFERENCE_VERIFIED`).
- **Stage 5:** Supporting Digital Forensics (ORB Copy-Move, Metadata Analysis, ELA optional diagnostic) — `IMPLEMENTED` / `INFERENCE_VERIFIED`.
- **Stage 6:** Weighted Evidence Aggregation (`R = sum(w_i * s_i) / sum(w_i for i in A)`) + Document Validation Gates + Human Verification — `IMPLEMENTED` / `INFERENCE_VERIFIED`.
