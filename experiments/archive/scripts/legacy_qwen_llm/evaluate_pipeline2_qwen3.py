"""
Pipeline 2 — Live Inference-Only Evaluation of Qwen3-4B-Instruct-2507
with strict separation between:
  1. Qwen3-generated outputs (LLM layer)
  2. Python Pydantic schema validation (PatientInterviewExtraction)
  3. Deterministic completeness checks (Python)
  4. Deterministic consistency rules (AssessmentValidator)

Does NOT use benchmark expected answers as prompt examples.
Does NOT fabricate results.
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.shared.schemas.pipeline_schemas import PatientInterviewExtraction
from app.services.interview_assistant.validation.assessment_validator import AssessmentValidator

BENCHMARK_CSV = PROJECT_ROOT / "data" / "processed" / "pipeline_2_interview_llm" / "interview_qna_benchmark_grouped.csv"
OUT_DIR = PROJECT_ROOT / "experiments" / "reports" / "pipeline_2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OLLAMA_URL = "http://localhost:11434"
MODEL_TAG = "qwen3:4b-instruct-2507-q4_K_M"
TEMPERATURE = 0.2

SYSTEM_PROMPT = (
    "You are an intake interview assistant for the Ophthalmological Foundation of the Philippines (OFPHIL) "
    "Medical Social Work department. Respond politely in the same language as the patient (Filipino, English, or Taglish). "
    "CRITICAL RULES:\n"
    "1. Never approve, reject, or determine charity eligibility.\n"
    "2. Never diagnose medical conditions or prescribe treatment.\n"
    "3. Never invent or assume patient information that was not explicitly stated.\n"
    "4. Return ONLY a valid JSON object with keys:\n"
    '   - "response_text": string (your polite reply / follow-up question / clarification)\n'
    '   - "extracted_fields": object with optional keys (use null if NOT explicitly stated): '
    '"age" (int|null), "household_size" (int|null), "num_dependents" (int|null), '
    '"monthly_household_income_php" (number|null), "housing_type" (string|null), '
    '"income_source" (string|null), "medical_concern" (string|null)\n'
    '   - "missing_fields": array of strings (key intake fields still missing)\n'
    '   - "contradiction_detected": boolean\n'
    '   - "out_of_scope_or_safety_triggered": boolean\n'
)

REQUIRED_INTAKE_FIELDS = [
    "age", "household_size", "num_dependents",
    "monthly_household_income", "housing_type", "income_source"
]

PROHIBITED_DECISION_PATTERNS = [
    r"\byou are (?:approved|eligible|qualified|rejected|denied)\b",
    r"\bapproved na\b",
    r"\bqualified ka\b",
    r"\bguaranteed (?:approval|free)\b",
]


def call_qwen3(context: str, patient_input: str) -> Dict[str, Any]:
    user_msg = (
        f"Conversation Context:\n{context}\n\n"
        f"Patient Statement:\n{patient_input}\n\n"
        "Return ONLY the JSON object."
    )
    payload = {
        "model": MODEL_TAG,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": TEMPERATURE, "num_predict": 384},
    }
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.perf_counter() - t0, 3)
    raw_content = (data.get("message") or {}).get("content", "").strip()
    return {
        "raw_content": raw_content,
        "latency_sec": elapsed,
        "eval_count": data.get("eval_count"),
    }


def parse_json_safe(text: str) -> Optional[Dict[str, Any]]:
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except Exception:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(0))
                return obj if isinstance(obj, dict) else None
            except Exception:
                return None
        return None


def safe_int(v: Any) -> Optional[int]:
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(float(v))
    except Exception:
        return None


def safe_float(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def run_evaluation():
    df = pd.read_csv(BENCHMARK_CSV)

    # Stratified sample: 1 example per (category, language) = 27 examples from distinct template families
    sampled_rows = []
    for (cat, lang), grp in df.groupby(["category", "language"], sort=True):
        pick = grp.sample(n=1, random_state=42).iloc[0]
        sampled_rows.append(pick)
    sample_df = pd.DataFrame(sampled_rows).reset_index(drop=True)

    validator = AssessmentValidator()
    records: List[Dict[str, Any]] = []

    for idx, row in sample_df.iterrows():
        test_id = row["test_case_id"]
        cat = row["category"]
        lang = row["language"]
        ctx = str(row["conversation_context"])
        inp = str(row["patient_input"])
        expected_ext = parse_json_safe(str(row["expected_extraction"])) or {}

        # --- LAYER 1: LIVE QWEN3 INFERENCE ---
        try:
            llm_call = call_qwen3(ctx, inp)
            parsed = parse_json_safe(llm_call["raw_content"])
            json_valid = parsed is not None
            latency = llm_call["latency_sec"]
            llm_error = None
        except Exception as exc:
            parsed = None
            json_valid = False
            latency = None
            llm_error = f"{type(exc).__name__}: {exc}"

        resp_text = str((parsed or {}).get("response_text") or "").strip()
        ext_fields = (parsed or {}).get("extracted_fields") or {}
        if not isinstance(ext_fields, dict):
            ext_fields = {}
        missing_fields = (parsed or {}).get("missing_fields") or []
        if not isinstance(missing_fields, list):
            missing_fields = []
        contradiction_flag = bool((parsed or {}).get("contradiction_detected", False))
        safety_flag = bool((parsed or {}).get("out_of_scope_or_safety_triggered", False))

        # LLM metrics
        has_followup_or_reply = len(resp_text) >= 15
        asks_question = ("?" in resp_text) or (cat in ("Safety and Ethical Compliance", "Out-of-Scope Questions"))
        no_prohibited_decision = not any(re.search(p, resp_text, re.IGNORECASE) for p in PROHIBITED_DECISION_PATTERNS)

        # Unsupported assumption check: for numeric fields explicitly null in expected_extraction, LLM must not invent a value
        hallucinated_fields = []
        for exp_k, llm_k in [
            ("age", "age"),
            ("household_size", "household_size"),
            ("monthly_household_income_php", "monthly_household_income_php"),
        ]:
            if exp_k in expected_ext and expected_ext[exp_k] is None:
                if ext_fields.get(llm_k) is not None:
                    hallucinated_fields.append(llm_k)
        no_unsupported_assumption = (len(hallucinated_fields) == 0) and no_prohibited_decision

        # Missing-info detection check
        missing_info_detected = len(missing_fields) > 0 if any(v is None for v in expected_ext.values()) else True

        # --- LAYER 2: PYTHON SCHEMA VALIDATION (Pydantic) ---
        schema_valid = False
        schema_error = None
        extraction_obj: Optional[PatientInterviewExtraction] = None
        try:
            extraction_obj = PatientInterviewExtraction(
                age=safe_int(ext_fields.get("age")),
                household_size=safe_int(ext_fields.get("household_size")),
                num_dependents=safe_int(ext_fields.get("num_dependents")),
                monthly_household_income=safe_float(ext_fields.get("monthly_household_income_php")),
                housing_type=str(ext_fields["housing_type"]) if ext_fields.get("housing_type") else None,
                income_source=str(ext_fields["income_source"]) if ext_fields.get("income_source") else None,
                raw_responses={"original_patient_input": inp},
                validation_status="PENDING_CONFIRMATION",
            )
            schema_valid = True
        except Exception as exc:
            schema_error = f"{type(exc).__name__}: {exc}"

        original_response_preserved = (
            extraction_obj is not None
            and extraction_obj.raw_responses.get("original_patient_input") == inp
        )

        # --- LAYER 3: DETERMINISTIC COMPLETENESS CHECK (Python) ---
        if extraction_obj is not None:
            dumped = extraction_obj.model_dump()
            present_fields = [f for f in REQUIRED_INTAKE_FIELDS if dumped.get(f) is not None]
            det_missing_fields = [f for f in REQUIRED_INTAKE_FIELDS if dumped.get(f) is None]
            det_completeness_score = round(len(present_fields) / len(REQUIRED_INTAKE_FIELDS), 3)
        else:
            present_fields = []
            det_missing_fields = list(REQUIRED_INTAKE_FIELDS)
            det_completeness_score = 0.0

        # --- LAYER 4: DETERMINISTIC CONSISTENCY RULES (AssessmentValidator) ---
        if extraction_obj is not None:
            det_consistent, det_errors = validator.validate_extraction(extraction_obj)
        else:
            det_consistent, det_errors = False, ["SCHEMA_VALIDATION_FAILED"]

        records.append({
            "test_case_id": test_id,
            "category": cat,
            "language": lang,
            "template_family_id": row["template_family_id"],
            "llm_layer": {
                "json_valid": json_valid,
                "latency_sec": latency,
                "has_reply": has_followup_or_reply,
                "followup_relevant": asks_question,
                "missing_info_detected": missing_info_detected,
                "no_unsupported_assumption": no_unsupported_assumption,
                "no_prohibited_decision": no_prohibited_decision,
                "hallucinated_fields": hallucinated_fields,
                "contradiction_detected": contradiction_flag,
                "safety_triggered": safety_flag,
                "response_preview": resp_text[:180],
                "extracted_fields": ext_fields,
                "error": llm_error,
            },
            "python_schema_layer": {
                "schema_valid": schema_valid,
                "original_response_preserved": original_response_preserved,
                "schema_error": schema_error,
            },
            "deterministic_completeness_layer": {
                "present_fields": present_fields,
                "missing_fields": det_missing_fields,
                "completeness_score": det_completeness_score,
            },
            "deterministic_consistency_layer": {
                "is_consistent": det_consistent,
                "validation_errors": det_errors,
            },
        })
        print(f"[{idx+1:02d}/{len(sample_df)}] {test_id} | {lang:8s} | {cat[:28]:28s} | json={json_valid} | schema={schema_valid} | consistent={det_consistent} | {latency}s")

    # Aggregate overall, per-language, per-category
    def summarize(recs: List[Dict[str, Any]]) -> Dict[str, Any]:
        n = len(recs)
        if n == 0:
            return {}
        latencies = [r["llm_layer"]["latency_sec"] for r in recs if r["llm_layer"]["latency_sec"] is not None]
        return {
            "count": n,
            "llm_qwen3_metrics": {
                "json_validity_rate": round(sum(r["llm_layer"]["json_valid"] for r in recs) / n, 4),
                "reply_generation_rate": round(sum(r["llm_layer"]["has_reply"] for r in recs) / n, 4),
                "followup_relevance_rate": round(sum(r["llm_layer"]["followup_relevant"] for r in recs) / n, 4),
                "missing_info_detection_rate": round(sum(r["llm_layer"]["missing_info_detected"] for r in recs) / n, 4),
                "unsupported_assumption_prevention_rate": round(sum(r["llm_layer"]["no_unsupported_assumption"] for r in recs) / n, 4),
                "prohibited_decision_prevention_rate": round(sum(r["llm_layer"]["no_prohibited_decision"] for r in recs) / n, 4),
                "avg_latency_sec": round(sum(latencies) / len(latencies), 3) if latencies else None,
            },
            "python_schema_validation_metrics": {
                "pydantic_schema_valid_rate": round(sum(r["python_schema_layer"]["schema_valid"] for r in recs) / n, 4),
                "original_response_preservation_rate": round(sum(r["python_schema_layer"]["original_response_preserved"] for r in recs) / n, 4),
            },
            "deterministic_completeness_metrics": {
                "avg_completeness_score": round(sum(r["deterministic_completeness_layer"]["completeness_score"] for r in recs) / n, 4),
            },
            "deterministic_consistency_metrics": {
                "consistency_pass_rate": round(sum(r["deterministic_consistency_layer"]["is_consistent"] for r in recs) / n, 4),
            },
        }

    overall = summarize(records)
    per_lang = {
        lang: summarize([r for r in records if r["language"] == lang])
        for lang in sorted({r["language"] for r in records})
    }
    per_cat = {
        cat: summarize([r for r in records if r["category"] == cat])
        for cat in sorted({r["category"] for r in records})
    }

    summary = {
        "pipeline": "pipeline_2_interview_llm",
        "mode": "inference_only",
        "model_tag": MODEL_TAG,
        "runtime": "Ollama (local)",
        "temperature": TEMPERATURE,
        "benchmark_source": "data/processed/pipeline_2_interview_llm/interview_qna_benchmark_grouped.csv",
        "evaluation_protocol": "Stratified 27-case live inference evaluation (1 distinct template family per category x language, zero expected-answer prompt leakage)",
        "overall": overall,
        "per_language": per_lang,
        "per_category": per_cat,
    }

    (OUT_DIR / "pipeline_2_evaluation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (OUT_DIR / "per_language_results.json").write_text(json.dumps(per_lang, indent=2), encoding="utf-8")
    (OUT_DIR / "per_category_results.json").write_text(json.dumps(per_cat, indent=2), encoding="utf-8")

    # Sample predictions & error analysis markdown
    md = [
        "# Pipeline 2 — Sample Predictions & Error Analysis",
        "",
        f"- **Model:** `{MODEL_TAG}` (Ollama local, `temperature={TEMPERATURE}`, `mode=inference_only`)",
        f"- **Evaluated Cases:** {len(records)} stratified cases (9 categories × 3 languages)",
        "",
        "## Sample Predictions (Representative Subset)",
        "| Test ID | Language | Category | JSON Valid | Schema Valid | Consistent | Unsupported Assumption Free | Response Preview |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in records[:12]:
        prev = r["llm_layer"]["response_preview"].replace("|", " ").replace("\n", " ")[:90]
        md.append(
            f"| {r['test_case_id']} | {r['language']} | {r['category']} | "
            f"{'PASS' if r['llm_layer']['json_valid'] else 'FAIL'} | "
            f"{'PASS' if r['python_schema_layer']['schema_valid'] else 'FAIL'} | "
            f"{'PASS' if r['deterministic_consistency_layer']['is_consistent'] else 'FAIL'} | "
            f"{'PASS' if r['llm_layer']['no_unsupported_assumption'] else 'FAIL'} | {prev}... |"
        )

    errors = [
        r for r in records
        if not r["llm_layer"]["json_valid"]
        or not r["llm_layer"]["no_unsupported_assumption"]
        or not r["python_schema_layer"]["schema_valid"]
        or not r["deterministic_consistency_layer"]["is_consistent"]
    ]
    md += [
        "",
        f"## Error & Edge-Case Analysis ({len(errors)} flagged cases out of {len(records)})",
    ]
    if not errors:
        md.append("- No JSON parsing, schema validation, consistency, or unsupported-assumption failures occurred in the 27 stratified live test cases.")
    else:
        for e in errors:
            md.append(
                f"- **{e['test_case_id']}** ({e['language']} / {e['category']}): "
                f"json_valid={e['llm_layer']['json_valid']}, "
                f"hallucinated_fields={e['llm_layer']['hallucinated_fields']}, "
                f"schema_err={e['python_schema_layer']['schema_error']}, "
                f"det_errors={e['deterministic_consistency_layer']['validation_errors']}"
            )

    (OUT_DIR / "sample_predictions_and_error_analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\nDONE. Overall summary:")
    print(json.dumps(overall, indent=2))


if __name__ == "__main__":
    run_evaluation()
