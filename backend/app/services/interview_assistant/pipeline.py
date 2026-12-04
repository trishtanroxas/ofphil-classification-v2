"""
Pipeline 2: Interview Semantic Assessment Pipeline (SBERT v3 + Random Forest v1.0.0).
Replaces obsolete Qwen generative LLM dependency with deterministic extraction,
SBERT semantic analysis, Random Forest relevance classification, and structured validation.
"""
from app.shared.schemas.pipeline_schemas import PatientInterviewExtraction
from app.shared.logging.logger import get_logger
from app.services.sbert_rf_classifier_service import sbert_rf_classifier_service

from .extraction.structured_extraction import StructuredInterviewExtractor
from .validation.assessment_validator import AssessmentValidator

logger = get_logger("InterviewAssistantPipeline")


class InterviewAssistantPipeline:
    """
    Pipeline 2: Integrated Patient Interview Semantic Assessment Pipeline.
    Coordinates: SBERT+RF Relevance Classification -> Deterministic Extraction -> Structured Validation.
    """

    def __init__(self):
        self.classifier = sbert_rf_classifier_service
        self.extractor = StructuredInterviewExtractor()
        self.validator = AssessmentValidator()

    def process_interview_turn(
        self,
        history: str,
        patient_statement: str,
        question_text: str = "Please describe your household, employment, and medical needs.",
    ) -> dict:
        logger.info("Processing patient interview statement via SBERT-RF pipeline.")

        # 1. SBERT + Random Forest relevance classification
        ml_result = self.classifier.classify_qa_pair(question_text, patient_statement)

        # 2. Extract structured candidate fields deterministically
        extracted = self.extractor.extract_from_dialogue(patient_statement)

        # 3. Validate logical consistency
        is_valid, validation_errors = self.validator.validate_extraction(extracted)

        # 4. Determine deterministic clarification prompt if needed (no generative LLM)
        follow_up = None
        if ml_result.get("uncertainty_flag") or ml_result.get("predicted_class") == "IRRELEVANT":
            follow_up = "Could you please provide more specific details directly answering the intake question?"
        elif validation_errors:
            follow_up = f"Please clarify the following details: {'; '.join(validation_errors)}."

        return {
            "follow_up_question": follow_up,
            "semantic_classification": ml_result,
            "extracted_data": extracted.model_dump(),
            "is_valid": is_valid,
            "validation_errors": validation_errors,
            "msw_confirmation_required": True,
        }
