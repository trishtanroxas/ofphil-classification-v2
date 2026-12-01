"""Pre-Interview SBERT + Rule-Based Processor for OFPHIL Pipeline 2."""
from __future__ import annotations

from typing import Any, Dict, List

from rule_based_field_extraction import extract_structured_field
from sbert_model import SBERTInterviewEncoder

FIELD_PROTOTYPES: Dict[str, Dict[str, List[str]]] = {
    "employment_status": {
        "UNEMPLOYED": ["unemployed", "wala po akong trabaho", "no job", "hindi nagtatrabaho"],
        "SELF_EMPLOYED": ["self-employed", "tindera sa palengke", "tricycle driver", "may maliit na negosyo"],
        "EMPLOYED": ["employed", "may regular na trabaho", "working full-time", "may buwanang sahod"],
        "RETIRED": ["retired", "senior citizen pensioner", "retirado na po"],
    },
    "housing_condition": {
        "OWNED": ["sariling bahay", "owned house", "pag-aari namin ang bahay"],
        "RENTED": ["nangungupahan", "renting apartment", "nagbabayad ng renta"],
        "INFORMAL_OR_SHARED": ["nakikitira sa kamag-anak", "living with relatives", "informal settler"],
    },
}


class PreInterviewProcessor:
    def __init__(self, encoder: SBERTInterviewEncoder, relevance_min: float = 0.35, category_min: float = 0.40):
        self.encoder = encoder
        self.relevance_min = relevance_min
        self.category_min = category_min

    def process_response(self, case_id: str, field_name: str, question: str, response: str) -> Dict[str, Any]:
        q_emb, r_emb = self.encoder.encode([question, response])
        rel_score = self.encoder.cosine_similarity(q_emb, r_emb)
        is_relevant = rel_score >= self.relevance_min

        rule_out = extract_structured_field(field_name, response)
        extracted_cat = rule_out["extracted_value"] if rule_out["data_type"] == "categorical" else None
        cat_score = None

        if extracted_cat is None and field_name in FIELD_PROTOTYPES and is_relevant:
            cand_cat, cand_score, _ = self.encoder.classify_by_prototypes(response, FIELD_PROTOTYPES[field_name])
            cat_score = round(cand_score, 4)
            if cand_score >= self.category_min:
                extracted_cat = cand_cat

        missing = [] if (rule_out["extracted_value"] is not None or extracted_cat is not None) else [field_name]
        return {
            "case_id": case_id,
            "interview_stage": "PRE_INTERVIEW",
            "questionnaire_field": field_name,
            "original_patient_response": response,
            "extracted_category": extracted_cat,
            "extracted_numerical_value": rule_out["extracted_value"] if rule_out["data_type"] == "numerical" else None,
            "unit": rule_out["unit"],
            "response_relevance_score": round(rel_score, 4),
            "answer_relevance": "RELEVANT" if is_relevant else "IRRELEVANT",
            "semantic_category_score": cat_score,
            "field_status": "KNOWN" if not missing else rule_out["field_status"],
            "missing_information": missing,
            "model_version": self.encoder.model_name,
            "validation_status": "PATIENT_REPORTED_UNVERIFIED",
        }
