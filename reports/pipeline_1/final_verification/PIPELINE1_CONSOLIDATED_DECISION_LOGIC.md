# Pipeline 1 — Consolidated Decision Logic

- Document classification (`ResNet-50`) routes `government_id` strictly to Stage 4A and supporting documents (`certificate_of_indigency`, `medical_certificate`, `electricity_bill`, `water_bill`) strictly to Stage 4B.
- Classification confidence, OCR confidence, Stage 4A/4B manipulation probability, and experimental Stage 4C probabilities are kept strictly separate.
- Failed/unavailable modules return `NOT_EVALUATED`/`UNSUPPORTED_CATEGORY` and never default to `AUTHENTIC`; an inconclusive document screening never automatically disqualifies a patient.
