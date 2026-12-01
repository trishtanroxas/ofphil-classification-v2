"""Prepare SBERT Task A/B/C/D datasets from interview_qna_benchmark_v2.csv using template_family_id splits."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
SRC_V2 = ROOT / "data/processed/pipeline_2_interview_llm/interview_qna_benchmark_v2.csv"
OUT_DIR = ROOT / "data/processed/pipeline_2_sbert"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    rows = list(csv.DictReader(SRC_V2.open(encoding="utf-8")))
    task_a, task_b, task_d = [], [], []
    lang_counts, cat_counts, split_counts = Counter(), Counter(), Counter()

    for r in rows:
        tc_id = r["test_case_id"]
        tpl = r["template_family_id"]
        sp = r["split"] if r["split"] != "held_out_eval" else "test"
        lang = r["language"]
        cat = r["category"]
        turns = json.loads(r["conversation_turns"])
        q_txt = turns[0]["text"]
        a_txt = turns[1]["text"]
        ext = json.loads(r["expected_final_extraction"])

        lang_counts[lang] += 1; cat_counts[cat] += 1; split_counts[sp] += 1

        # Task A: Answer Relevance (Out-of-Scope = IRRELEVANT, others = RELEVANT)
        rel_lbl = "IRRELEVANT" if "out-of-scope" in cat.lower() else "RELEVANT"
        task_a.append({"test_case_id": tc_id, "template_family_id": tpl, "split": sp, "language": lang, "question": q_txt, "response": a_txt, "relevance_label": rel_lbl})

        # Task B: Semantic Response Categorization (scenario category)
        task_b.append({"test_case_id": tc_id, "template_family_id": tpl, "split": sp, "language": lang, "response": a_txt, "category_label": cat})

        # Task D: Structured Field Extraction
        for k, v in ext.items():
            if v is not None and str(v).strip() != "":
                task_d.append({"test_case_id": tc_id, "template_family_id": tpl, "split": sp, "language": lang, "response": a_txt, "field": k, "expected_value": str(v)})

    for name, data in [("task_a_relevance.csv", task_a), ("task_b_categorization.csv", task_b), ("task_d_extraction.csv", task_d)]:
        with (OUT_DIR / name).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader(); w.writerows(data)

    # Task C annotation template (pre/post pairs do not exist in original 1,000-row benchmark — never fabricate!)
    tpl_c = OUT_DIR / "task_c_pre_post_consistency_annotation_template.csv"
    with tpl_c.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair_id", "case_id", "questionnaire_field", "language", "pre_interview_response", "post_interview_response", "consistency_label", "annotator_notes"])

    manifest = {
        "source": str(SRC_V2.relative_to(ROOT)),
        "total_synthetic_records": len(rows),
        "task_a_relevance_rows": len(task_a),
        "task_b_categorization_rows": len(task_b),
        "task_d_extraction_rows": len(task_d),
        "task_c_pre_post_pairs_available": 0,
        "task_c_note": "No authentic paired pre/post transcripts exist in benchmark_v2; annotation template created without fabricating ground truth.",
        "split_counts": dict(split_counts),
        "languages": dict(lang_counts),
        "categories": dict(cat_counts),
    }
    (OUT_DIR / "sbert_dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
