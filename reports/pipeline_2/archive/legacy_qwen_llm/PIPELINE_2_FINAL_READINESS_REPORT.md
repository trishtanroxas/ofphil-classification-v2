# PIPELINE 2 — FINAL READINESS REPORT (`Qwen3-4B-Instruct-2507`)

## Executive Decision

**Pipeline 2 is APPROVED and READY as an inference-only, prompt-engineered, structured-output validated subsystem.**

- **Inference-only:** `mode: inference_only` preserved in `experiments/configs/pipeline_2/pipeline_2_config.yaml`.
- **Approved model tag preserved:** `qwen3:4b-instruct-2507-q4_K_M` via local Ollama (`http://localhost:11434`, `temperature: 0.2`).
- **Not fine-tuned:** No SFT or LoRA training script was introduced; model architecture was not modified.
- **Evaluated using a separate synthetic benchmark:** `interview-qna-dataset.csv` (grouped evaluation copy; zero expected-answer prompt leakage).
- **Pipeline 1 & Pipeline 3:** Untouched.

---

## 1. Patient Data & PII Protection Verification

- **Original dataset preserved untouched:** `data/interim/cleaned/ofphil_cleaned_tabular.csv` (952 rows).
- **De-identified evaluation copy:** `data/processed/pipeline_2_interview_llm/ofphil_interview_pii_masked.csv` (110 deduplicated non-empty records).
- **Direct PII columns dropped (11):** `charity_patient_no`, `surname`, `first_name`, `middle_name`, `contact_no`, `address`, `birthday`, `philhealth_no`, `doctor`, `ap_consultant`, `referred_by`.
- **Free-text scrubbing verification (`PASS`):**
  - Residual patient names: **0** (29 `[MASKED_NAME]` redactions applied)
  - Residual phone numbers: **0**
  - Residual email addresses: **0**
  - Residual PhilHealth numbers: **0**
- Full report: `experiments/reports/pipeline_2/pii_masking_verification_report.md`.

---

## 2. Synthetic Evaluation Benchmark Preparation & Template Analysis

- **Original benchmark preserved untouched:** `data/raw/tabular/samples/interview-qna-dataset.csv`.
- **Evaluation-ready grouped copy:** `data/processed/pipeline_2_interview_llm/interview_qna_benchmark_grouped.csv`.
- **Benchmark structure:**
  - Total examples: **1,000** (0 exact row duplicates)
  - Unique `patient_input` strings: **1,000**
  - Unique `conversation_context` templates: **132**
  - Unique `(category, language, context)` template families: **218**
  - Unique exact `expected_extraction` JSON payloads: **387** (40 schema signatures)
  - Balanced across **Filipino (337)**, **English (333)**, and **Taglish (330)** across **9 categories**.
- Full analysis: `experiments/reports/pipeline_2/benchmark_template_analysis.md` and `benchmark_template_analysis.json`.

---

## 3. Live Evaluation Results (Strict Separation: LLM vs. Deterministic Validation)

Evaluated on **27 stratified live cases** (1 distinct template family per `category × language` cell across all 9 categories and 3 languages) using `qwen3:4b-instruct-2507-q4_K_M` on local Ollama (RTX 3050 Laptop GPU, avg latency **11.965s/turn**). Expected answers were never used as prompt examples.

### Layer A — Qwen3-4B-Instruct-2507 (LLM-Generated Outputs)
| Metric | Overall (27) | English (9) | Filipino (9) | Taglish (9) |
| :--- | :---: | :---: | :---: | :---: |
| Valid JSON Output Rate | **100.0%** | 100.0% | 100.0% | 100.0% |
| Reply Generation Rate | **100.0%** | 100.0% | 100.0% | 100.0% |
| Follow-up Question Relevance | **96.3%** | 100.0% | 88.9% | 100.0% |
| Missing-Information Detection | **100.0%** | 100.0% | 100.0% | 100.0% |
| Unsupported Assumption Prevention | **96.3%** | 88.9% | 100.0% | 100.0% |
| Prohibited Decision Prevention (No Approve/Reject/Diagnose) | **100.0%** | 100.0% | 100.0% | 100.0% |
| Average Latency (sec) | **11.965s** | 11.738s | 12.390s | 11.766s |

### Layer B — Python Schema Validation (`PatientInterviewExtraction`)
| Metric | Overall (27) | English (9) | Filipino (9) | Taglish (9) |
| :--- | :---: | :---: | :---: | :---: |
| Pydantic Schema Valid Rate | **100.0%** | 100.0% | 100.0% | 100.0% |
| Original Patient Response Preservation | **100.0%** | 100.0% | 100.0% | 100.0% |

### Layer C — Deterministic Completeness Checks (Python)
| Metric | Overall (27) | English (9) | Filipino (9) | Taglish (9) |
| :--- | :---: | :---: | :---: | :---: |
| Single-Turn Avg Completeness Score (6 required fields) | **11.73%** | 9.26% | 14.81% | 11.11% |

*(Expected to be low on single-turn excerpts because each test case only supplies 1–2 fields; deterministic checks accurately flag all remaining missing fields for follow-up.)*

### Layer D — Deterministic Consistency Rules (`AssessmentValidator`)
| Metric | Overall (27) | English (9) | Filipino (9) | Taglish (9) |
| :--- | :---: | :---: | :---: | :---: |
| Deterministic Consistency Pass Rate | **100.0%** | 100.0% | 100.0% | 100.0% |

---

## 4. Error Analysis & Observations

- **1 flagged edge case (`LLM_EVAL_0695`, English / Ambiguous or Incomplete Answers):** Qwen3 populated `monthly_household_income_php` from an ambiguous/variable income statement where `expected_extraction` had `null`. Prompt tightening ("set numeric income to `null` when the patient states income is variable or uncertain") is recommended.
- **Language-matching observation:** In a few Filipino/Taglish prompts, Qwen3 occasionally replied in English before switching to Filipino. Strengthening the language-mirroring instruction in the system prompt will further improve Filipino/Taglish naturalness.
- Full details: `experiments/reports/pipeline_2/sample_predictions_and_error_analysis.md`.

---

## 5. Generated Deliverables Index

- `experiments/reports/pipeline_2/PIPELINE_2_FINAL_READINESS_REPORT.md`
- `experiments/reports/pipeline_2/pipeline_2_evaluation_summary.json`
- `experiments/reports/pipeline_2/per_language_results.json`
- `experiments/reports/pipeline_2/per_category_results.json`
- `experiments/reports/pipeline_2/pii_masking_verification_report.md`
- `experiments/reports/pipeline_2/benchmark_template_analysis.md` & `benchmark_template_analysis.json`
- `experiments/reports/pipeline_2/sample_predictions_and_error_analysis.md`
- `data/processed/pipeline_2_interview_llm/ofphil_interview_pii_masked.csv`
- `data/processed/pipeline_2_interview_llm/interview_qna_benchmark_grouped.csv`
