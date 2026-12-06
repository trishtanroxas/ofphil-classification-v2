"""End-to-end Pre-Interview + Post-Interview SBERT Inference Demo (Fictional Synthetic Cases)."""
from __future__ import annotations

import json
from pathlib import Path

from post_interview_processor import PostInterviewProcessor
from pre_interview_processor import PreInterviewProcessor
from sbert_model import SBERTInterviewEncoder


def run_demo(model_ref: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
    enc = SBERTInterviewEncoder(model_ref, device="auto")
    pre = PreInterviewProcessor(enc)
    post = PostInterviewProcessor(enc)

    # Fictional synthetic demo cases (explicitly labeled as synthetic)
    cases = [
        ("SYNTH_DEMO_01", "employment_status", "What is your current employment status?", "Wala po akong trabaho ngayon.", "Currently unemployed po ako."),
        ("SYNTH_DEMO_02", "monthly_household_income", "What is your monthly household income?", "₱5,000 po ang monthly income namin.", "₱15,000 po ang monthly household income namin."),
    ]
    outputs = []
    for cid, field, q, pre_a, post_a in cases:
        pre_out = pre.process_response(cid, field, q, pre_a)
        post_out = post.process_and_compare(pre_out, q, post_a)
        outputs.append({"pre_interview": pre_out, "post_interview": post_out})
    return outputs


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2, ensure_ascii=False))
