"""
Pipeline 2 — Qwen3-4B-Instruct-2507 SFT Dataset V2 Preparation & Leakage-Free Split Builder.
Preserves all 1,000 original benchmark records from data/raw/tabular/samples/interview-qna-dataset.csv
without modifying the original file or fabricating missing ground-truth values.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
SRC_CSV = ROOT / "data/raw/tabular/samples/interview-qna-dataset.csv"
OUT_DIR = ROOT / "data/processed/pipeline_2_interview_llm"
REPORT_DIR = ROOT / "experiments/reports/pipeline_2"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = (
    "You are the OFPHIL Patient Intake & Interview Assistant (Pipeline 2). "
    "Understand Filipino, English, and Taglish patient responses across multi-turn interviews. "
    "Extract only explicitly stated structured fields into valid JSON, mark unstated/uncertain/refused fields "
    "appropriately (KNOWN, UNKNOWN, REFUSED, AMBIGUOUS), identify missing required information, and ask one "
    "polite, relevant follow-up question. Never fabricate values, never assume unstated facts, and NEVER make "
    "final charity eligibility decisions."
)


def normalize_template(text: str) -> str:
    """Create a de-lexicalized template signature to group structurally identical synthetic cases."""
    t = text.lower().strip()
    t = re.sub(r"\d[\d,\.]*", "<NUM>", t)
    t = re.sub(r"\s+", " ", t)
    return t


def infer_field_status(val, category: str, patient_input: str) -> str:
    low_cat = category.lower()
    low_in = patient_input.lower()
    if val is not None and str(val).strip() != "":
        return "KNOWN"
    if "refus" in low_cat or any(k in low_in for k in ("ayoko", "private", "hindi ko sasabihin", "refuse", "prefer not")):
        return "REFUSED"
    if "ambig" in low_cat or "contradict" in low_cat or any(k in low_in for k in ("siguro", "hindi sigurado", "mga ", "around", "not sure", "maybe")):
        return "AMBIGUOUS"
    return "UNKNOWN"


def main() -> None:
    with SRC_CSV.open("r", encoding="utf-8", newline="") as f:
        orig_rows = list(csv.DictReader(f))

    v2_rows = []
    template_groups = defaultdict(list)

    for r in orig_rows:
        tc_id = r["test_case_id"].strip()
        cat = r["category"].strip()
        lang = r["language"].strip()
        ctx = r["conversation_context"].strip()
        pin = r["patient_input"].strip()
        exp_beh = r.get("expected_behavior", "").strip()

        try:
            ext = json.loads(r.get("expected_extraction", "{}") or "{}")
            if not isinstance(ext, dict):
                ext = {}
        except Exception:
            ext = {}

        # Template family ID: category + language + normalized context stem
        tpl_sig = f"{cat.lower()}|{lang.lower()}|{normalize_template(ctx)[:120]}"
        tpl_id = "TPL_" + hashlib.sha1(tpl_sig.encode("utf-8")).hexdigest()[:10].upper()

        field_status = {k: infer_field_status(v, cat, pin) for k, v in ext.items()}
        missing_fields = [k for k, st in field_status.items() if st != "KNOWN"]

        turns = [
            {"turn": 1, "role": "context", "text": ctx},
            {"turn": 2, "role": "patient", "text": pin},
        ]

        v2_rec = {
            "test_case_id": tc_id,
            "schema_version": "2.0.0",
            "template_family_id": tpl_id,
            "scenario_profile": f"{cat} ({lang})",
            "category": cat,
            "language": lang,
            "conversation_turns": json.dumps(turns, ensure_ascii=False),
            "expected_extraction_per_turn": json.dumps([{"turn": 2, "extraction": ext}], ensure_ascii=False),
            "expected_final_extraction": json.dumps(ext, ensure_ascii=False),
            "expected_field_status": json.dumps(field_status, ensure_ascii=False),
            "expected_missing_fields": json.dumps(missing_fields, ensure_ascii=False),
            "expected_followup_action": exp_beh,
            "evidence_spans": json.dumps([], ensure_ascii=False),  # Not fabricated; pending human span annotation
            "expected_validation_outcome": "VALID_JSON_NO_ELIGIBILITY_DECISION",
            "human_review_status": "SYNTHETIC_UNREVIEWED",
            "source_text_sha256": hashlib.sha256((ctx + "\n" + pin).encode("utf-8")).hexdigest(),
        }
        v2_rows.append(v2_rec)
        template_groups[tpl_id].append(v2_rec)

    # Leakage-free 70 / 15 / 15 split grouped strictly by template_family_id (seed=42)
    tpl_ids = sorted(template_groups.keys())
    rng = random.Random(42)
    rng.shuffle(tpl_ids)
    n_tr = int(0.70 * len(tpl_ids))
    n_va = int(0.15 * len(tpl_ids))
    tr_t, va_t, te_t = set(tpl_ids[:n_tr]), set(tpl_ids[n_tr : n_tr + n_va]), set(tpl_ids[n_tr + n_va :])

    split_counts = Counter()
    sft_splits = {"train": [], "val": [], "held_out_eval": []}

    for rec in v2_rows:
        t = rec["template_family_id"]
        sp = "train" if t in tr_t else ("val" if t in va_t else "held_out_eval")
        rec["split"] = sp
        split_counts[sp] += 1

        # Build Qwen3 ChatML SFT example (never exposes ground truth in prompt)
        assistant_payload = {
            "extracted_fields": json.loads(rec["expected_final_extraction"]),
            "field_status": json.loads(rec["expected_field_status"]),
            "missing_fields": json.loads(rec["expected_missing_fields"]),
            "followup_guidance": rec["expected_followup_action"],
            "eligibility_decision": "DEFERRED_TO_PIPELINE_3",
        }
        turns = json.loads(rec["conversation_turns"])
        user_msg = f"Context: {turns[0]['text']}\nPatient: {turns[1]['text']}\nRespond with valid JSON only."
        sft_splits[sp].append({
            "test_case_id": rec["test_case_id"],
            "template_family_id": rec["template_family_id"],
            "split": sp,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": json.dumps(assistant_payload, ensure_ascii=False)},
            ],
        })

    # Verify zero cross-split template & exact-text leakage
    tpl_sp = defaultdict(set)
    sha_sp = defaultdict(set)
    for rec in v2_rows:
        tpl_sp[rec["template_family_id"]].add(rec["split"])
        sha_sp[rec["source_text_sha256"]].add(rec["split"])
    cross_tpl = sum(1 for v in tpl_sp.values() if len(v) > 1)
    cross_sha = sum(1 for v in sha_sp.values() if len(v) > 1)

    # Write V2 CSV & JSONL
    v2_csv = OUT_DIR / "interview_qna_benchmark_v2.csv"
    with v2_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(v2_rows[0].keys()))
        w.writeheader()
        w.writerows(v2_rows)

    v2_jsonl = OUT_DIR / "interview_qna_benchmark_v2.jsonl"
    with v2_jsonl.open("w", encoding="utf-8") as f:
        for rec in v2_rows:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    for sp_name, items in sft_splits.items():
        sp_path = OUT_DIR / f"sft_{sp_name}.jsonl"
        with sp_path.open("w", encoding="utf-8") as f:
            for it in items:
                f.write(json.dumps(it, ensure_ascii=False) + "\n")

    summary = {
        "total_records": len(v2_rows),
        "unique_template_families": len(tpl_ids),
        "split_counts": dict(split_counts),
        "cross_split_template_leakage": cross_tpl,
        "cross_split_exact_text_leakage": cross_sha,
        "languages": dict(Counter(r["language"] for r in v2_rows)),
        "categories": dict(Counter(r["category"] for r in v2_rows)),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
