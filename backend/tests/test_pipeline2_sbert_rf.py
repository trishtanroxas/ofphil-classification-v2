"""
Functional Verification Suite for Pipeline 2:
SBERT v3 + Random Forest v1.0.0 Classification, Weighted Rubric Scoring,
Socioeconomic Indicators, Cross-Field Checks, and Graceful Error Handling.
"""
import math
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.sbert_rf_classifier_service import SbertRfClassifierService, sbert_rf_classifier_service
from app.services.interview_scoring_service import (
    compute_socioeconomic_indicators,
    evaluate_interview_assessment,
    interpret_score,
)


def test_sbert_rf_live_inference_multilingual():
    assert sbert_rf_classifier_service.is_available, "Active SBERT-RF checkpoint must be loaded"
    # Relevant Taglish response
    r1 = sbert_rf_classifier_service.classify_qa_pair(
        "Magkano ang kabuuang buwanang kita ng inyong pamilya?",
        "Nasa 8,500 pesos po kada buwan mula sa pagtitinda ng gulay ng asawa ko.",
    )
    assert r1["status"] == "EVALUATED"
    assert r1["predicted_class"] == "RELEVANT"
    assert 0.0 <= r1["relevance_probability"] <= 1.0
    assert -1.0 <= r1["sbert_cosine_similarity"] <= 1.0

    # Irrelevant response
    r2 = sbert_rf_classifier_service.classify_qa_pair(
        "What is your current monthly household income?",
        "Mahilig akong manood ng basketball tuwing hapon sa barangay court.",
    )
    assert r2["status"] == "EVALUATED"
    assert r2["predicted_class"] == "IRRELEVANT"


def test_continuous_non_overlapping_thresholds():
    assert interpret_score(100.0) == "Generally Consistent"
    assert interpret_score(85.0) == "Generally Consistent"
    assert interpret_score(84.99) == "Minor Inconsistencies"
    assert interpret_score(70.0) == "Minor Inconsistencies"
    assert interpret_score(69.99) == "Requires Clarification"
    assert interpret_score(50.0) == "Requires Clarification"
    assert interpret_score(49.99) == "Significant Unresolved Issues"
    assert interpret_score(0.0) == "Significant Unresolved Issues"
    assert interpret_score(None) == "INSUFFICIENT_DATA"


def test_zero_income_and_missing_financials():
    # Zero income must never produce inf or NaN
    s_zero = compute_socioeconomic_indicators(
        total_household_income=0.0,
        household_size=5,
        monthly_expenses=4500.0,
        estimated_treatment_cost=15000.0,
    )
    assert s_zero.total_monthly_income_php == 0.0
    assert s_zero.monthly_per_capita_income_php == 0.0
    assert s_zero.treatment_cost_to_income_ratio is None
    assert s_zero.psa_poverty_threshold_monthly_php == 13873.0
    assert s_zero.income_to_psa_threshold_ratio == 0.0
    assert "Zero reported" in s_zero.income_status_note

    # Missing income
    s_miss = compute_socioeconomic_indicators(total_household_income=None, household_size=4)
    assert s_miss.monthly_per_capita_income_php is None
    assert s_miss.income_to_psa_threshold_ratio is None


def test_full_interview_scoring_and_no_qwen_references():
    answers = [
        {
            "question_key": "employment_situation",
            "question_text": "Ano ang kasalukuyang trabaho o hanapbuhay mo?",
            "patient_answer": "Hindi na po ako makapagtrabaho dahil malabo na ang mata ko sa katarata.",
            "msw_observation": "Patient visibly struggles with visual acuity.",
        },
        {
            "question_key": "income_sources",
            "question_text": "Saan nagmumula ang kita ng pamilya?",
            "patient_answer": "Umaasa lamang kami sa irregular na kita ng asawa ko sa paglalabada, mga 6,000 pesos buwan-buwan.",
            "msw_observation": "Consistent with barangay indigency certificate.",
        },
        {
            "question_key": "household_composition",
            "question_text": "Ilan kayong nakatira sa bahay?",
            "patient_answer": "Lima po kami sa bahay kasama ang asawa ko at tatlong anak.",
            "msw_observation": "",
        },
    ]
    res = evaluate_interview_assessment(
        interview_answers=answers,
        patient_id="PAT-TEST-001",
        total_household_income=6000.0,
        household_size=5,
        monthly_expenses=5500.0,
        estimated_treatment_cost=18000.0,
    )
    assert res.status == "ASSESSED"
    assert res.execution_mode == "SBERT_RF_ACTIVE"
    assert "Qwen" not in res.model_representation
    assert "PROTOTYPE_SIMULATED" not in res.execution_mode
    # No clarification needed -> 100.0% (no penalty)
    assert res.clarification_resolution == 100.0
    # Verify exact weighted formula
    expected = round(
        res.information_consistency * 0.35
        + res.response_completeness * 0.25
        + res.cross_field_consistency * 0.25
        + res.clarification_resolution * 0.15,
        1,
    )
    assert math.isclose(res.overall_consistency_score, expected, abs_tol=0.1)
    assert res.ml_classification_summary is not None
    assert res.ml_classification_summary.total_evaluated == 3
    assert res.socioeconomic_indicators is not None
    assert res.socioeconomic_indicators.monthly_per_capita_income_php == 1200.0


def test_cross_field_contradiction_and_graceful_model_failure():
    # Contradiction: living alone vs 5 household members
    res = evaluate_interview_assessment(
        interview_answers=[
            {
                "question_key": "living_situation",
                "question_text": "Describe your living situation.",
                "patient_answer": "I am living alone in a small rented room.",
            },
            {
                "question_key": "household_composition",
                "question_text": "Who lives in your household?",
                "patient_answer": "There are 5 members in our household including 4 dependents.",
            },
        ],
        patient_id="PAT-TEST-002",
        household_size=5,
    )
    assert any(d.discrepancy_type == "CONTRADICTION" for d in res.cross_field_discrepancies)
    assert res.cross_field_consistency < 100.0

    # Graceful model load failure
    broken = SbertRfClassifierService(
        rf_checkpoint=Path("nonexistent/rf.joblib"),
        sbert_checkpoint=Path("nonexistent/sbert"),
    )
    out = broken.classify_qa_pair("What is your income?", "5000 pesos")
    assert out["status"] == "MODEL_UNAVAILABLE"
    assert out["predicted_class"] is None
    assert out["uncertainty_flag"] is True
