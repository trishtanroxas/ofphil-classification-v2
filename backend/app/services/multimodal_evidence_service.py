"""OFPHIL — Multimodal Evidence Integration with Decision-Level Soft Voting (Research/Demo Service).
Consolidates Visual, Textual (5 Interview Indicators), Structured (23 predictors), and Eligibility
outputs belonging to a single patient assessment ID while keeping authenticity, relevance, and
eligibility probabilities strictly separate and preserving MSW final decision authority.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]


def evaluate_five_interview_indicators(
    question: str,
    pre_response: str | None,
    post_response: str | None,
    sbert_similarity: float | None,
    relevance_threshold: float = 0.45,
) -> dict[str, Any]:
    pre_txt = (pre_response or "").strip()
    post_txt = (post_response or "").strip()
    if not pre_txt and not post_txt:
        return {
            "response_relevance": "INSUFFICIENT_INFORMATION",
            "information_completeness": "INSUFFICIENT_INFORMATION",
            "information_consistency": "NOT_APPLICABLE",
            "cross_field_consistency": "NOT_APPLICABLE",
            "clarification_resolution": "NOT_APPLICABLE",
        }
    rel = "RELEVANT" if (sbert_similarity is not None and sbert_similarity >= relevance_threshold) else "IRRELEVANT"
    comp = "COMPLETE" if len((post_txt or pre_txt).split()) >= 5 else "INCOMPLETE"
    cons = "CONSISTENT" if (pre_txt and post_txt and len(set(pre_txt.lower().split()) & set(post_txt.lower().split())) > 0) else ("NOT_APPLICABLE" if not (pre_txt and post_txt) else "NEEDS_REVIEW")
    clar = "RESOLVED" if (post_txt and rel == "RELEVANT" and comp == "COMPLETE") else ("NOT_APPLICABLE" if not post_txt else "UNRESOLVED")
    return {
        "response_relevance": rel,
        "information_completeness": comp,
        "information_consistency": cons,
        "cross_field_consistency": "NOT_APPLICABLE",
        "clarification_resolution": clar,
    }


def consolidate_patient_assessment(
    assessment_id: str,
    visual_evidence: dict[str, Any],
    textual_evidence: dict[str, Any],
    structured_row_df: pd.DataFrame,
) -> dict[str, Any]:
    """Consolidate multimodal evidence for a single assessment_id without mixing probability domains."""
    t0 = time.perf_counter()
    from catboost import CatBoostClassifier

    el_dir = ROOT / "models/pipeline_2/eligibility_classification/final_23_predictors_v3_503_grouped"
    if not (el_dir / "catboost_23.cbm").is_file():
        el_dir = ROOT / "models/pipeline_2/eligibility_classification/final_23_predictors"
    prep = joblib.load(el_dir / "preprocessor_23.joblib")
    ebm = joblib.load(el_dir / "ebm_23.joblib")
    cb = CatBoostClassifier()
    cb.load_model(str(el_dir / "catboost_23.cbm"))

    X_tr = prep.transform(structured_row_df)
    p_cb = float(cb.predict_proba(X_tr)[0, 1])
    p_ebm = float(ebm.predict_proba(X_tr)[0, 1])
    p_ens = round(0.5 * (p_cb + p_ebm), 4)
    rec_label = "ELIGIBLE" if p_ens >= 0.5 else "INELIGIBLE"

    return {
        "assessment_id": assessment_id,
        "assessment_hash_sha256": hashlib.sha256(assessment_id.encode("utf-8")).hexdigest()[:16],
        "visual_evidence": visual_evidence,
        "textual_evidence": textual_evidence,
        "eligibility_classification": {
            "model_config": f"{el_dir.name} (CatBoost + EBM Soft-Voting Ensemble)",
            "catboost_probability": round(p_cb, 4),
            "ebm_probability": round(p_ebm, 4),
            "soft_voting_probability": p_ens,
            "recommended_class": rec_label,
            "msw_final_authority_required": True,
            "note": "Eligibility probabilities use exclusively the 23 structured predictors and are kept strictly separate from document authenticity and interview relevance scores.",
        },
        "consolidation_latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
