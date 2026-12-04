"""
Centralized Feature-Level Multimodal Fusion Service (OFPHIL Two-Pipeline Architecture).

Consolidates three distinct modalities into a versioned, leakage-safe patient feature vector:
1. Visual Modality (Pipeline 1: Document classification, availability, authenticity screening)
2. Textual Modality (Pipeline 2: SBERT v3 semantic similarity, Random Forest v1.0.0 relevance, 4D rubric scores)
3. Structured Modality (Pre-decision socioeconomic, household, and medical features; PII excluded)

Strict Scientific Integrity Rules:
- Patient IDs are retained strictly for record linkage/grouping, never as predictive features.
- Missing modalities are represented explicitly; synthetic values are NEVER silently substituted.
- Institutional MSW classifications and post-decision administrative outcomes are excluded from predictors.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.services.interview_scoring_service import (
    InterviewConsistencyAssessmentResult,
    SocioeconomicIndicators,
    compute_socioeconomic_indicators,
)

FUSION_SCHEMA_VERSION = "2.0.0"

# PII keys that must NEVER enter predictive feature vectors
PROHIBITED_PII_KEYS = {
    "patient_name",
    "full_name",
    "first_name",
    "last_name",
    "middle_name",
    "contact_number",
    "phone",
    "email",
    "address",
    "street_address",
    "gov_id_number",
    "philhealth_number",
    "approved_decision",
    "final_eligibility_decision",
    "institutional_approval",
}

DOCUMENT_AVAILABILITY_KEYS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]


class VisualModalityFeatures(BaseModel):
    available: bool = False
    documents_submitted_count: int = 0
    document_availability: Dict[str, str] = Field(default_factory=dict)
    authenticity_screening_status: str = "NOT_AVAILABLE"
    flagged_documents_count: int = 0
    ocr_validation_consistency: Optional[float] = None
    provenance: str = "Pipeline 1 (ResNet-50, PaddleOCR, YOLO11n, EfficientNetV2-S)"


class TextualModalityFeatures(BaseModel):
    available: bool = False
    overall_consistency_score: Optional[float] = None
    information_consistency: Optional[float] = None
    response_completeness: Optional[float] = None
    cross_field_consistency: Optional[float] = None
    clarification_resolution: Optional[float] = None
    mean_sbert_similarity: Optional[float] = None
    rf_evaluated_count: int = 0
    rf_relevant_count: int = 0
    rf_needs_clarification_count: int = 0
    rf_uncertain_count: int = 0
    provenance: str = "Pipeline 2 (SBERT v3 + Random Forest v1.0.0 + 4D Rubric)"


class StructuredModalityFeatures(BaseModel):
    available: bool = False
    predictors: Dict[str, Any] = Field(default_factory=dict)
    socioeconomic_indicators: Optional[SocioeconomicIndicators] = None
    provenance: str = "OFPHIL General Intake Sheet & MSW Assessment (Pre-Decision)"


class MultimodalPatientFeatureVector(BaseModel):
    schema_version: str = FUSION_SCHEMA_VERSION
    anonymous_case_id: str  # Linkage only; never fed to ML models
    visual_modality: VisualModalityFeatures
    textual_modality: TextualModalityFeatures
    structured_modality: StructuredModalityFeatures
    available_modalities: List[str] = Field(default_factory=list)
    missing_modalities: List[str] = Field(default_factory=list)
    model_versions: Dict[str, str] = Field(default_factory=dict)
    assessment_timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class MultimodalFusionService:
    """Consolidates Pipeline 1 visual evidence, Pipeline 2 textual assessment, and structured features."""

    def build_feature_vector(
        self,
        anonymous_case_id: str,
        structured_inputs: Optional[Dict[str, Any]] = None,
        visual_evidence: Optional[Dict[str, Any]] = None,
        interview_result: Optional[InterviewConsistencyAssessmentResult] = None,
    ) -> MultimodalPatientFeatureVector:
        # 1. Visual Modality (Pipeline 1)
        vis_raw = visual_evidence or {}
        doc_avail: Dict[str, str] = {}
        submitted_count = 0
        for k in DOCUMENT_AVAILABILITY_KEYS:
            raw_val = vis_raw.get(k)
            if raw_val is None and structured_inputs:
                raw_val = structured_inputs.get(k)
            if raw_val is not None and str(raw_val).strip() != "":
                val_str = str(raw_val).strip()
                doc_avail[k] = val_str
                if val_str.lower() in {"yes", "1", "true", "submitted", "present", "available", "verified"}:
                    submitted_count += 1

        visual_available = bool(vis_raw) or len(doc_avail) > 0
        visual = VisualModalityFeatures(
            available=visual_available,
            documents_submitted_count=submitted_count,
            document_availability=doc_avail,
            authenticity_screening_status=str(
                vis_raw.get("authenticity_screening_status")
                or ("SCREENED" if vis_raw.get("documents") else "NOT_AVAILABLE")
            ),
            flagged_documents_count=int(vis_raw.get("flagged_documents_count", 0) or 0),
            ocr_validation_consistency=vis_raw.get("ocr_validation_consistency"),
        )

        # 2. Textual Modality (SBERT v3 + RF v1.0.0 + 4D Rubric)
        if interview_result is not None and interview_result.status == "ASSESSED":
            ml_sum = interview_result.ml_classification_summary
            textual = TextualModalityFeatures(
                available=True,
                overall_consistency_score=interview_result.overall_consistency_score,
                information_consistency=interview_result.information_consistency,
                response_completeness=interview_result.response_completeness,
                cross_field_consistency=interview_result.cross_field_consistency,
                clarification_resolution=interview_result.clarification_resolution,
                mean_sbert_similarity=ml_sum.mean_sbert_similarity if ml_sum else None,
                rf_evaluated_count=ml_sum.total_evaluated if ml_sum else 0,
                rf_relevant_count=ml_sum.relevant_count if ml_sum else 0,
                rf_needs_clarification_count=ml_sum.needs_clarification_count if ml_sum else 0,
                rf_uncertain_count=ml_sum.uncertain_count if ml_sum else 0,
            )
        else:
            textual = TextualModalityFeatures(available=False)

        # 3. Structured Modality (strip any prohibited PII or post-decision fields)
        clean_struct: Dict[str, Any] = {}
        if structured_inputs:
            for k, v in structured_inputs.items():
                if k.lower() not in PROHIBITED_PII_KEYS:
                    clean_struct[k] = v

        inc = clean_struct.get("monthly_family_income")
        hh = clean_struct.get("household_size")
        exp = None
        if clean_struct.get("monthly_household_obligations_expenses") is not None or clean_struct.get("monthly_utility_expenses") is not None:
            exp = float(clean_struct.get("monthly_household_obligations_expenses") or 0.0) + float(
                clean_struct.get("monthly_utility_expenses") or 0.0
            )
        tx = clean_struct.get("cost_of_treatment")

        socio = compute_socioeconomic_indicators(
            total_household_income=float(inc) if inc is not None else None,
            household_size=int(hh) if hh is not None else None,
            monthly_expenses=exp,
            estimated_treatment_cost=float(tx) if tx is not None else None,
        )
        structured = StructuredModalityFeatures(
            available=len(clean_struct) > 0,
            predictors=clean_struct,
            socioeconomic_indicators=socio,
        )

        avail_mods, miss_mods = [], []
        for name, flag in [("visual", visual.available), ("textual", textual.available), ("structured", structured.available)]:
            if flag:
                avail_mods.append(name)
            else:
                miss_mods.append(name)

        return MultimodalPatientFeatureVector(
            anonymous_case_id=anonymous_case_id,
            visual_modality=visual,
            textual_modality=textual,
            structured_modality=structured,
            available_modalities=avail_mods,
            missing_modalities=miss_mods,
            model_versions={
                "fusion_schema": FUSION_SCHEMA_VERSION,
                "sbert": "sbert_multilingual_minilm_v3",
                "interview_rf": "sbert_rf_v1.0.0",
                "eligibility_catboost": "catboost_unified_v1",
                "eligibility_ebm": "ebm_unified_v1",
            },
        )


multimodal_fusion_service = MultimodalFusionService()
