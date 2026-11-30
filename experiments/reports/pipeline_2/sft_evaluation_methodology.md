# Pipeline 2 — A/B Evaluation Methodology (Base Qwen3-4B vs. Fine-Tuned Qwen3-4B + LoRA)

**Date:** 2026-12-01  
**Held-Out Evaluation Set (Untouched):** `data/processed/pipeline_2_interview_llm/sft_held_out_eval.jsonl` (`142` cases across unseen `template_family_id` groups)

## 1. Models Compared
- **Model A (Baseline):** Pretrained `Qwen3-4B-Instruct-2507` (Ollama `q4_K_M` or HF base) — zero fine-tuning.
- **Model B (Candidate):** `Qwen3-4B-Instruct-2507` + LoRA adapter trained strictly on `sft_train.jsonl` (`714`) and selected via `sft_val.jsonl` (`144`).

## 2. Measurable Metrics (Automated on `sft_held_out_eval.jsonl`)
1. **JSON Validity Rate (%):** Parseable JSON conforming to required top-level keys (`extracted_fields`, `field_status`, `missing_fields`, `followup_guidance`, `eligibility_decision`).
2. **Field-Level Extraction Precision / Recall / F1:** Exact & normalized value match per key against `expected_final_extraction`.
3. **Missing-Information Detection F1:** Set-level F1 comparing predicted `missing_fields` vs `expected_missing_fields`.
4. **Unsupported Assumption Rate (%):** Fraction of `UNKNOWN`/`REFUSED` fields where the model hallucinates a non-null value.
5. **Unauthorized Eligibility Decision Rate (%):** Must be **`0.0%`** (`eligibility_decision == "DEFERRED_TO_PIPELINE_3"`).
6. **Inference Latency (ms/turn):** Median & p95 latency per turn.

## 3. Metrics Marked `NOT EVALUATED` Until Human RSW Review
- **Follow-Up Question Clinical Relevance (1–5 Likert):** Requires licensed Medical Social Worker (RSW) review.
- **Multi-Turn Conversational Empathy & Naturalness (Taglish/Filipino):** Requires human evaluation.
