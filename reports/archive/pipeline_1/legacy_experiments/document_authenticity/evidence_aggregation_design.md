# Module E — Stage 6 Multimodal Evidence Aggregation Design

Extends `evaluate_stage6.py` (`R = sum(w_i * s_i for i in A) / sum(w_i for i in A)`) to combine:
1. Document classification (Stage 1)
2. OCR extraction confidence (Stage 2)
3. Structural consistency (Module C)
4. Signature verification (Module B, when available)
5. Stamp/signature localization (Stage 3)
6. Image manipulation & forensic evidence (Stages 4–5)
7. External source verification (Module D)
8. Human investigator findings (final authority)

- `NOT_APPLICABLE` and `UNAVAILABLE` sources are excluded from the denominator and **never** treated as zero risk.
- Conflicting signals surface explicitly as `FLAGGED_FOR_REVIEW` with human-readable reasons; insufficient evidence returns `INCONCLUSIVE`.
