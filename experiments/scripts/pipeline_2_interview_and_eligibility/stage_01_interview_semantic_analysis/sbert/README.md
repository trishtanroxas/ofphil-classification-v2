# Pipeline 2 — SBERT Pre-Interview & Post-Interview Module

Lightweight multilingual semantic analysis using `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` + explicit rule-based numerical/categorical consistency checking (English, Filipino, Taglish). Preserves Qwen3-4B as historical baseline.

## Manual Execution Steps (PowerShell)

```powershell
# 1. Activate environment
.\venv312\Scripts\Activate.ps1

# 2. (Optional) Verify/install dependencies
.\venv312\Scripts\python.exe -m pip install -r experiments\scripts\pipeline_2_interview_llm\sbert\requirements_sbert.txt

# 3. Prepare datasets (CPU)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\prepare_sbert_dataset.py

# 4. Validate dataset & audit leakage (CPU)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\validate_sbert_dataset.py
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\audit_sbert_data_leakage.py

# 5. Evaluate pretrained SBERT baseline (Validation)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\evaluate_sbert.py --split val

# 6. Manual SBERT fine-tuning (RTX 3050 4GB safe / CPU fallback)
.\venv312\Scripts\python.exe -u experiments\scripts\pipeline_2_interview_llm\sbert\train_sbert.py

# 7. Evaluate fine-tuned checkpoint
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\evaluate_sbert.py --model-path experiments\checkpoints\pipeline_2\sbert_multilingual_minilm\best_model --split test

# 8. Generate 300-DPI figures & run Pre/Post demo
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\generate_sbert_evaluation_figures.py
.\venv312\Scripts\python.exe experiments\scripts\pipeline_2_interview_llm\sbert\run_sbert_inference.py
```
