# Pipeline 2 — Leakage & Split Verification Report

**Date:** 2026-12-01  
**Generator Script:** `experiments/scripts/pipeline_2_interview_llm/prepare_sft_dataset_v2.py`  
**Seed:** `42` | **Grouping Key:** `template_family_id` (`207` unique families)

## Partition Summary

| Split | Records | Share | Purpose |
|---|---:|---:|---|
| `sft_train.jsonl` | `714` | `71.4%` | LoRA SFT training only |
| `sft_val.jsonl` | `144` | `14.4%` | Validation loss & checkpoint selection |
| `sft_held_out_eval.jsonl` | `142` | `14.2%` | Untouched final A/B evaluation (Base vs LoRA) |
| **Total** | **`1,000`** | **`100.0%`** | |

## Leakage Verification Results
- `cross_split_template_leakage`: **`0`**
- `cross_split_exact_text_leakage`: **`0`**
- **Prompt Isolation:** Expected extractions, ground truth, and validation criteria are strictly excluded from user prompts during inference/evaluation.
- **Original Baseline Preserved:** `experiments/reports/pipeline_2/pipeline_2_evaluation_summary.json` remains untouched.
