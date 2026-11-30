# Stage 6 — Weighted Evidence Aggregation & Weight Revision

**Formula:** `R = sum(w_i * s_i for i in A) / sum(w_i for i in A)`

- Preserves legacy reference weights (`25/35/15/10/15`) in `stage6_evidence_weights.yaml` while defining separate reviewed weights for the revised `government_id_workflow` (Stage 4A `0.40` + Stage 5 `0.15` each) and `supporting_document_workflow` (Stage 4B `0.40` + Stage 5 `0.15` each).
- Only the relevant Stage 4 classifier is active per document type (no double-counting).
- `NOT_APPLICABLE` and `UNAVAILABLE` sources are excluded from the denominator and never treated as zero risk; if applicable weight falls below `0.40`, outcome is `INCONCLUSIVE`.
- Human decisions (`CONFIRMED_AUTHENTIC`, `CONFIRMED_COUNTERFEIT`, `UNABLE_TO_DETERMINE`) remain recorded separately.
