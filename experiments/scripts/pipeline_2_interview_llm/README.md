# Pipeline 2 — Interview LLM (Qwen3-4B-Instruct-2507)

**Approved Model:** `qwen3:4b-instruct-2507-q4_K_M` via Ollama (`http://localhost:11434`) — **Inference-Only (Not Fine-Tuned)**.

| Experiment | Main File | Purpose | Pre-Run Validation | Execution / Evaluation | Status |
|---|---|---|---|---|---|
| **Qwen3 Live Inference Client** | `backend/app/services/interview_assistant/llm/qwen_client.py` | Multi-turn interview inference (`temperature=0.2`) | `python experiments/validation/pre_run/validate_experiment.py --pipeline 2` | `ollama list` + `notebooks/pipeline_2_interview_llm/01_qwen_model_selection_and_setup.ipynb` | **READY** (requires running Ollama) |
| **Structured Extraction & Validation** | `backend/app/services/interview_assistant/validation/assessment_validator.py` | Deterministic schema & cross-field validation | `python experiments/validation/pre_run/validate_experiment.py --pipeline 2` | `notebooks/pipeline_2_interview_llm/04_structured_response_extraction_and_validation.ipynb` | **READY** |
| **Interview Evaluation** | `notebooks/pipeline_2_interview_llm/05_llm_interview_assistant_evaluation.ipynb` | Evaluation (provisional weights: 35% Info Consistency, 25% Completeness, 25% Cross-Field, 15% Clarification) | `python experiments/validation/pre_run/validate_experiment.py --pipeline 2` | Run notebook in `venv312` | **READY** |
