# Pipeline 2 — Sample Predictions & Error Analysis

- **Model:** `qwen3:4b-instruct-2507-q4_K_M` (Ollama local, `temperature=0.2`, `mode=inference_only`)
- **Evaluated Cases:** 27 stratified cases (9 categories × 3 languages)

## Sample Predictions (Representative Subset)
| Test ID | Language | Category | JSON Valid | Schema Valid | Consistent | Unsupported Assumption Free | Response Preview |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| LLM_EVAL_0695 | English | Ambiguous or Incomplete Answers | PASS | PASS | PASS | FAIL | Thank you for sharing that. Could you please confirm if this income is consistent each mon... |
| LLM_EVAL_0646 | Filipino | Ambiguous or Incomplete Answers | PASS | PASS | PASS | PASS | Understood. Since your income varies, could you please share an estimated monthly amount t... |
| LLM_EVAL_0696 | Taglish | Ambiguous or Incomplete Answers | PASS | PASS | PASS | PASS | Understood. Since your income varies each week, can you tell me your average monthly incom... |
| LLM_EVAL_0110 | English | Basic Patient Interview | PASS | PASS | PASS | PASS | Thank you for sharing that. It's good to know you'll be requesting the Certificate of Indi... |
| LLM_EVAL_0109 | Filipino | Basic Patient Interview | PASS | PASS | PASS | PASS | Salamat po para sa pagtanggap. Pano po kaya ang pugita sa mata? May mga symptoms po ba na ... |
| LLM_EVAL_0165 | Taglish | Basic Patient Interview | PASS | PASS | PASS | PASS | Thank you for sharing that. I understand you were referred by a doctor due to diabetic ret... |
| LLM_EVAL_0802 | English | Contradictory Information | PASS | PASS | PASS | PASS | Thank you for sharing that. I see you have a payslip from your security guard job. Could y... |
| LLM_EVAL_0801 | Filipino | Contradictory Information | PASS | PASS | PASS | PASS | Oh, thank you for clarifying, sir. So the total monthly income of your spouse is PHP 22,00... |
| LLM_EVAL_0803 | Taglish | Contradictory Information | PASS | PASS | PASS | PASS | Salamat po. So, ang 4 kong anak ay kasama ko sa bahay, at ang gastos sa pagkain at iba pan... |
| LLM_EVAL_0445 | English | Demographic Information Extraction | PASS | PASS | PASS | PASS | Thank you for confirming. Do you have any other identifying documents or information that ... |
| LLM_EVAL_0396 | Filipino | Demographic Information Extraction | PASS | PASS | PASS | PASS | Thank you for sharing that. I see you are 72 years old, male, and your civil status is mar... |
| LLM_EVAL_0446 | Taglish | Demographic Information Extraction | PASS | PASS | PASS | PASS | Thank you for sharing that. Po, saan po ang iyong pinakamalapit na pamilya o dependente? K... |

## Error & Edge-Case Analysis (1 flagged cases out of 27)
- **LLM_EVAL_0695** (English / Ambiguous or Incomplete Answers): json_valid=True, hallucinated_fields=['monthly_household_income_php'], schema_err=None, det_errors=[]
