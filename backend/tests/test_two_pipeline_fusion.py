"""
End-to-End Functional Verification Suite for the Final Two-Pipeline Hybrid Multimodal Fusion Architecture:
- Feature-Level Multimodal Fusion (PII exclusion, missing-modality handling, schema v2.0.0)
- Consolidated Pipeline 2 Orchestrator (SBERT v3 + RF v1.0.0 -> 4D Rubric -> Feature Fusion -> CatBoost + EBM 50/50 Soft Voting)
- Strict separation of Random Forest interview probabilities from eligibility soft voting
- MSW final authority and non-rejection safeguards
"""
import math
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.multimodal_fusion_service import multimodal_fusion_service
from app.services.pipeline2_orchestrator_service import pipeline2_orchestrator_service


def test_pii_stripping_and_missing_modality_handling():
    vec = multimodal_fusion_service.build_feature_vector(
        anonymous_case_id="ANON-CASE-001",
        structured_inputs={
            "patient_name": "Juan Dela Cruz",
            "contact_number": "09171234567",
            "monthly_family_income": 7500.0,
            "household_size": 5,
        },
        visual_evidence=None,
        interview_result=None,
    )
    assert vec.schema_version == "2.0.0"
    assert "patient_name" not in vec.structured_modality.predictors
    assert "contact_number" not in vec.structured_modality.predictors
    assert "structured" in vec.available_modalities
    assert "visual" in vec.missing_modalities
    assert "textual" in vec.missing_modalities


def test_end_to_end_pipeline2_orchestrator_and_soft_voting():
    assert pipeline2_orchestrator_service.eligibility_models_available, "CatBoost + EBM checkpoints must load"

    result = pipeline2_orchestrator_service.run_pipeline2(
        anonymous_case_id="ANON-CASE-002",
        interview_answers=[
            {
                "question_key": "employment_situation",
                "question_text": "Ano ang kasalukuyang trabaho mo?",
                "patient_answer": "Walang regular na trabaho dahil sa malabong paningin dulot ng katarata.",
            },
            {
                "question_key": "income_sources",
                "question_text": "Magkano ang buwanang kita ng pamilya?",
                "patient_answer": "Nasa 6,500 pesos po buwan-buwan mula sa paglalabada ng asawa ko.",
            },
        ],
        structured_inputs={
            "age": 62,
            "household_size": 5,
            "number_of_dependents": 3,
            "monthly_family_income": 6500.0,
            "monthly_household_obligations_expenses": 4500.0,
            "monthly_utility_expenses": 1200.0,
            "cost_of_treatment": 25000.0,
            "sex": "Male",
            "marital_status": "Married",
            "employment_status": "Unemployed",
            "residence_status": "Renting",
            "educational_attainment": "High School",
            "housing_condition": "Light Materials",
            "sectoral_membership": "Senior Citizen",
            "disability_status": "Visual Impairment",
            "diagnosis_severity": "Severe",
            "type_of_treatment_surgery": "Cataract Surgery",
            "laterality": "Bilateral",
            "patient_clinical_type": "Outpatient",
            "assistance_type": "Surgical Assistance",
        },
        visual_evidence={
            "certificate_of_indigency": "Yes",
            "proof_of_income_employment": "Yes",
            "government_id": "Yes",
            "utility_bill_document": "Yes",
            "referral_letter": "Yes",
            "philhealth_document": "Yes",
            "medical_record_diagnosis_treatment_plan": "Yes",
            "authenticity_screening_status": "NO_SUSPICIOUS_INDICATORS",
        },
    )

    assert result["pipeline_architecture"].startswith("OFPHIL Two-Pipeline")
    vec = result["multimodal_feature_vector"]
    assert set(vec["available_modalities"]) == {"visual", "textual", "structured"}
    assert vec["missing_modalities"] == []

    elig = result["eligibility_recommendation"]
    assert elig["status"] == "EVALUATED"
    assert elig["predicted_eligibility"] in {"Eligible", "Ineligible"}
    assert elig["random_forest_in_eligibility_vote"] is False
    assert elig["msw_final_authority"] is True
    assert elig["auto_rejection_disabled"] is True
    # Verify exact 50/50 Soft Voting formula
    expected_ens = round(0.50 * elig["catboost_probability_eligible"] + 0.50 * elig["ebm_probability_eligible"], 4)
    assert math.isclose(elig["ensemble_probability_eligible"], expected_ens, abs_tol=1e-3)
