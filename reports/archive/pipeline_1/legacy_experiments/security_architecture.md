# Pipeline 1 Cross-Cutting Security & Privacy Architecture

The **Security and Privacy Layer** (`backend/security/`) operates as a **cross-cutting layer across Stages 1–6** (not Stage 7):

- **Stage 1 (ResNet-50):** RBAC (`pipeline:execute`, `raw_document:read`), path traversal guard, SHA-256 original integrity hash.
- **Stage 2 (PaddleOCR):** Raw OCR text redacted from logs (`redact_ocr_for_log`), PII masking (`mask_sensitive_text`).
- **Stage 3 (Mask R-CNN):** Controlled Zone B temporary workspace (`SecureTempWorkspace`) with automatic cleanup.
- **Stage 4 (EdgeNeXt-XXS / TruFor):** Checkpoint integrity hashing (`compute_sha256` / `verify_sha256`), restricted `checkpoint:write` (`Admin` only).
- **Stage 5 (Supporting Forensics):** Original evidence immutability verified via pre/post SHA-256 comparison.
- **Stage 6 (Weighted Aggregation & Human Review):** `human_review:write` restricted to `MSW`/`Admin`; structured JSONL audit logging to `security/audit_logs/security_audit.log`.
