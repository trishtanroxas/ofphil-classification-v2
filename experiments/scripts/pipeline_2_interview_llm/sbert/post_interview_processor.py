"""Post-Interview SBERT Processor & Consolidated Evidence Builder for OFPHIL Pipeline 2."""
from __future__ import annotations

from typing import Any, Dict

from interview_consistency_checker import InterviewConsistencyChecker
from pre_interview_processor import PreInterviewProcessor
from sbert_model import SBERTInterviewEncoder


class PostInterviewProcessor:
    def __init__(self, encoder: SBERTInterviewEncoder, sim_min: float = 0.65, num_tol: float = 0.15):
        self.encoder = encoder
        self.pre_helper = PreInterviewProcessor(encoder)
        self.checker = InterviewConsistencyChecker(encoder, sim_min=sim_min, num_tol=num_tol)

    def process_and_compare(self, pre_record: Dict[str, Any], question: str, post_response: str) -> Dict[str, Any]:
        post_rec = self.pre_helper.process_response(
            case_id=pre_record["case_id"],
            field_name=pre_record["questionnaire_field"],
            question=question,
            response=post_response,
        )
        post_rec["interview_stage"] = "POST_INTERVIEW"
        cmp_out = self.checker.compare(pre_record, post_rec)
        post_rec["semantic_similarity_score"] = cmp_out["semantic_similarity"]
        post_rec["consistency_status"] = cmp_out["consistency_status"]
        post_rec["consistency_reason"] = cmp_out["reason"]
        return post_rec
