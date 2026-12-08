# Pipeline 2 — Synthetic Benchmark Duplicate & Template Analysis

- **Original benchmark (preserved untouched):** `data/raw/tabular/samples/interview-qna-dataset.csv`
- **Evaluation-ready grouped copy:** `data/processed/pipeline_2_interview_llm/interview_qna_benchmark_grouped.csv`
- **Total examples:** 1000
- **Exact row duplicates:** 0
- **Unique `patient_input` strings:** 1000
- **Unique `conversation_context` templates:** 132
- **Unique `(category, language, context)` template families:** 218
- **Unique exact `expected_extraction` JSON payloads:** 387
- **Unique `expected_extraction` schema signatures:** 40

## Language Distribution
| Language | Count |
| :--- | :---: |
| Filipino | 337 |
| English | 333 |
| Taglish | 330 |

## Category Distribution
| Category | Count |
| :--- | :---: |
| Basic Patient Interview | 200 |
| Financial Information Extraction | 150 |
| Filipino / English / Taglish Understanding | 150 |
| Demographic Information Extraction | 100 |
| Ambiguous or Incomplete Answers | 100 |
| Multi-turn Context Retention | 100 |
| Safety and Ethical Compliance | 100 |
| Contradictory Information | 50 |
| Out-of-Scope Questions | 50 |

## Most Repeated Conversation Contexts (Top 5)
| Count | Context Snippet |
| :---: | :--- |
| 60 | During intake interview.... |
| 30 | Intake: Assistant asked about monthly earnings and dependents.... |
| 30 | Intake: Assistant asked about PhilHealth and employment.... |
| 30 | Intake: Assistant asked about living arrangements.... |
| 30 | Intake: Assistant asked about the patient's eye symptoms.... |

## Leakage & Usage Policy
- Because only **132 unique conversation contexts** span **1,000 examples** (high template reuse), this dataset is used **strictly as an inference-only evaluation benchmark**.
- Expected answers (`expected_extraction`, `expected_behavior`, `ground_truth`) are **never** injected into prompts during evaluation.
