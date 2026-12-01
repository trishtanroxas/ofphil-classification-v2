"""Pre-Interview vs. Post-Interview Consistency Checker (SBERT + Explicit Rules)."""
from __future__ import annotations

from typing import Any, Dict

from rule_based_field_extraction import detect_flags
from sbert_model import SBERTInterviewEncoder


class InterviewConsistencyChecker:
    def __init__(self, encoder: SBERTInterviewEncoder, sim_min: float = 0.65, num_tol: float = 0.15):
        self.encoder = encoder
        self.sim_min = sim_min
        self.num_tol = num_tol

    def compare(self, pre_rec: Dict[str, Any], post_rec: Dict[str, Any]) -> Dict[str, Any]:
        pre_txt = str(pre_rec.get("original_patient_response", "")).strip()
        post_txt = str(post_rec.get("original_patient_response", "")).strip()
        if not pre_txt or not post_txt:
            return {"consistency_status": "INCOMPLETE", "semantic_similarity": 0.0, "reason": "Missing pre or post response."}

        emb_pre, emb_post = self.encoder.encode([pre_txt, post_txt])
        sim = round(self.encoder.cosine_similarity(emb_pre, emb_post), 4)
        post_flags = detect_flags(post_txt)
        pre_flags = detect_flags(pre_txt)

        if pre_rec.get("questionnaire_field") != post_rec.get("questionnaire_field"):
            return {"consistency_status": "NOT_COMPARABLE", "semantic_similarity": sim, "reason": "Different questionnaire fields."}

        if post_flags["has_ambiguity"] or pre_flags["has_ambiguity"]:
            return {"consistency_status": "AMBIGUOUS", "semantic_similarity": sim, "reason": "Ambiguity cue detected."}

        # 1. Explicit numerical comparison (NEVER rely on cosine similarity alone)
        pre_num = pre_rec.get("extracted_numerical_value")
        post_num = post_rec.get("extracted_numerical_value")
        if pre_num is not None and post_num is not None:
            denom = max(abs(float(pre_num)), 1.0)
            rel_diff = abs(float(post_num) - float(pre_num)) / denom
            if rel_diff > self.num_tol:
                if post_flags["has_temporal_update"]:
                    return {"consistency_status": "UPDATED_INFORMATION", "semantic_similarity": sim, "reason": f"Numerical change ({pre_num} -> {post_num}) with temporal update cue."}
                return {"consistency_status": "NUMERICAL_DISCREPANCY", "semantic_similarity": sim, "reason": f"Numerical difference exceeds tolerance ({pre_num} vs {post_num}, rel_diff={rel_diff:.2%})."}
            return {"consistency_status": "CONSISTENT", "semantic_similarity": sim, "reason": f"Numerical values agree within tolerance ({pre_num} vs {post_num})."}

        # 2. Explicit categorical comparison
        pre_cat = pre_rec.get("extracted_category")
        post_cat = post_rec.get("extracted_category")
        if pre_cat is not None and post_cat is not None:
            if pre_cat == post_cat:
                return {"consistency_status": "CONSISTENT", "semantic_similarity": sim, "reason": f"Matched category: {pre_cat}."}
            if post_flags["has_temporal_update"]:
                return {"consistency_status": "UPDATED_INFORMATION", "semantic_similarity": sim, "reason": f"Category updated ({pre_cat} -> {post_cat}) with temporal cue."}
            return {"consistency_status": "CONTRADICTORY", "semantic_similarity": sim, "reason": f"Categorical mismatch ({pre_cat} vs {post_cat})."}

        # 3. Negation polarity check + semantic similarity fallback
        if pre_flags["has_negation"] != post_flags["has_negation"] and sim >= 0.50:
            return {"consistency_status": "CONTRADICTORY", "semantic_similarity": sim, "reason": "Opposite negation polarity on similar topic."}

        if sim >= self.sim_min:
            return {"consistency_status": "CONSISTENT", "semantic_similarity": sim, "reason": f"High semantic agreement (cosine={sim})."}
        return {"consistency_status": "AMBIGUOUS", "semantic_similarity": sim, "reason": f"Low semantic similarity (cosine={sim}); requires MSW review."}
