# Pipeline 2 — Updated SFT + LoRA Architecture Documentation

**Date:** 2026-12-01  
**Base Model:** `Qwen3-4B-Instruct-2507`  
**Current Runtime Status:** `inference_only` via Ollama (`qwen3:4b-instruct-2507-q4_K_M`) — **preserved untouched**.

## Target Upgrade Flow (Phase 2 — External GPU Execution)
1. **Dataset Preparation (Completed in Phase 1):** `prepare_sft_dataset_v2.py` transforms `interview-qna-dataset.csv` into leakage-free `sft_train.jsonl` (`714`), `sft_val.jsonl` (`144`), and untouched `sft_held_out_eval.jsonl` (`142`).
2. **External QLoRA Fine-Tuning (Phase 2, Colab/Kaggle 16 GB+ GPU):** Train LoRA adapters (`r=16, alpha=32`) using `experiments/configs/pipeline_2/qwen3_sft_lora_config.yaml`, saving adapters to `experiments/checkpoints/pipeline_2/qwen3_4b_lora_v2/`.
3. **A/B Evaluation:** Compare Base Qwen3-4B vs. Qwen3-4B + LoRA on `sft_held_out_eval.jsonl` using `sft_evaluation_methodology.md`.
4. **Local Integration (Only if LoRA beats Base):** Merge LoRA adapter → convert to GGUF `Q4_K_M` → register custom Ollama model tag in `pipeline_2_config.yaml` without altering `qwen_client.py` API contracts or allowing eligibility decisions (strictly delegated to Pipeline 3).
