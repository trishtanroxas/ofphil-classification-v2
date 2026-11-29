"""Tests for Pipeline 1 Stage 6 Weighted Evidence Aggregation and Centralized Data Integration."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel_path))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


agg_mod = _load_module(
    "experiments/scripts/pipeline_1_document_processing/evidence_aggregation/weighted_aggregator.py",
    "weighted_aggregator",
)
int_mod = _load_module(
    "experiments/scripts/data_integration/consolidate_patient_record.py",
    "consolidate_patient_record",
)


def test_dynamic_weight_renormalization_and_authentic_decision():
    items = [
        agg_mod.EvidenceItem("edgenext_xxs", "NOT_APPLICABLE"),
        agg_mod.EvidenceItem("trufor", "APPLICABLE_OK", 10.0, critical=True),
        agg_mod.EvidenceItem("orb_copy_move", "APPLICABLE_OK", 10.0),
        agg_mod.EvidenceItem("ela", "APPLICABLE_OK", 10.0),
        agg_mod.EvidenceItem("metadata_analysis", "APPLICABLE_OK", 10.0),
    ]
    res = agg_mod.aggregate_stage6(
        document_type="certificate_of_indigency",
        evidence_items=items,
        has_signature=True,
        has_stamp=True,
        ocr_consistent=True,
    )
    assert res["normalized_risk_score_R"] == 10.0
    assert abs(sum(res["active_normalized_weights"].values()) - 1.0) < 1e-3
    assert res["automated_result"] == "AUTHENTIC"
    assert res["human_verification"]["decision"] == "PENDING_HUMAN_REVIEW"


def test_document_validation_gates_trigger_needs_verification():
    items = [
        agg_mod.EvidenceItem("trufor", "APPLICABLE_OK", 5.0, critical=True),
        agg_mod.EvidenceItem("metadata_analysis", "APPLICABLE_OK", 5.0),
    ]
    # Indigency cert missing stamp -> NEEDS_VERIFICATION (not COUNTERFEIT)
    res_ind = agg_mod.aggregate_stage6(
        document_type="certificate_of_indigency",
        evidence_items=items,
        has_signature=True,
        has_stamp=False,
    )
    assert res_ind["automated_result"] == "NEEDS_VERIFICATION"
    assert "MISSING_REQUIRED_STAMP" in res_ind["document_validation_gates"]["flags"]

    # Utility bill does NOT require signature or stamp -> AUTHENTIC
    res_bill = agg_mod.aggregate_stage6(
        document_type="electricity_bill",
        evidence_items=items,
        has_signature=False,
        has_stamp=False,
    )
    assert res_bill["automated_result"] == "AUTHENTIC"


def test_counterfeit_candidate_and_inconclusive_rules():
    high_risk = [
        agg_mod.EvidenceItem("trufor", "APPLICABLE_OK", 85.0, critical=True),
        agg_mod.EvidenceItem("orb_copy_move", "APPLICABLE_OK", 80.0),
    ]
    res_cf = agg_mod.aggregate_stage6("water_bill", high_risk)
    assert res_cf["automated_result"] == "COUNTERFEIT CANDIDATE"

    # Zero active evidence -> INCONCLUSIVE
    res_zero = agg_mod.aggregate_stage6(
        "water_bill",
        [agg_mod.EvidenceItem("trufor", "UNAVAILABLE", critical=True)],
    )
    assert res_zero["automated_result"] == "INCONCLUSIVE"
    assert res_zero["normalized_risk_score_R"] is None

    # Low image quality -> INCONCLUSIVE
    res_lowq = agg_mod.aggregate_stage6("water_bill", high_risk, image_quality_ok=False)
    assert res_lowq["automated_result"] == "INCONCLUSIVE"


def test_data_integration_27_predictors_and_conflict_validation():
    rec, prov = int_mod.consolidate_record(
        {"certificate_of_indigency": "Present"},
        {"age": 45, "household_size": 2, "number_of_dependents": 3, "monthly_family_income": -100},
    )
    assert len(rec) == 27
    assert "authenticity_label" not in rec
    val = int_mod.validate_consolidated_record(rec)
    assert val["is_valid"] is False
    assert len(val["conflicts"]) == 2
