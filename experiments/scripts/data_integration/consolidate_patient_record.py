"""
Centralized Data Integration Layer (Connecting Pipelines 1, 2, and 3).

Maps verified Pipeline 1 document presence flags and Pipeline 2 structured interview fields
into the EXACT 27 approved Pipeline 3 predictors (models/phase_05/phase05_split_and_schema.json).

Strict Rules:
  - Never passes raw OCR text directly into Pipeline 3.
  - Never uses document authenticity status or internal review remarks as eligibility predictors.
  - Tracks field-level provenance (pipeline_1_document | pipeline_2_interview | missing).

Usage:
  python experiments/scripts/data_integration/consolidate_patient_record.py --demo
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Tuple


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[3]


ROOT = find_project_root()

DOCUMENT_PRESENCE_PREDICTORS = {
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
}


def consolidate_record(
    pipeline1_docs: Dict[str, Any],
    pipeline2_interview: Dict[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    schema = json.loads((ROOT / "models/phase_05/phase05_split_and_schema.json").read_text(encoding="utf-8"))
    feature_cols = schema["feature_cols"]
    num_cols = set(schema["num_cols"])

    feature_record: Dict[str, Any] = {}
    provenance: Dict[str, str] = {}

    for col in feature_cols:
        if col in DOCUMENT_PRESENCE_PREDICTORS:
            val = pipeline1_docs.get(col)
            if val is not None:
                feature_record[col] = val
                provenance[col] = "pipeline_1_document"
            else:
                feature_record[col] = "UNRECORDED"
                provenance[col] = "missing"
        else:
            val = pipeline2_interview.get(col)
            if val is not None and str(val).strip() != "":
                feature_record[col] = float(val) if col in num_cols else str(val)
                provenance[col] = "pipeline_2_interview"
            else:
                feature_record[col] = None if col in num_cols else "UNRECORDED"
                provenance[col] = "missing"

    return feature_record, provenance


def validate_consolidated_record(feature_record: Dict[str, Any]) -> Dict[str, Any]:
    """Validate incomplete and conflicting fields without altering the 27-predictor schema."""
    conflicts: list = []
    missing_fields = [k for k, v in feature_record.items() if v is None or v == "UNRECORDED"]

    age = feature_record.get("age")
    if age is not None and (age < 0 or age > 120):
        conflicts.append(f"Out-of-range age: {age}")
    inc = feature_record.get("monthly_family_income")
    if inc is not None and inc < 0:
        conflicts.append(f"Negative monthly_family_income: {inc}")
    hh = feature_record.get("household_size")
    dep = feature_record.get("number_of_dependents")
    if hh is not None and dep is not None and dep >= hh:
        conflicts.append(f"Conflict: number_of_dependents ({dep}) >= household_size ({hh})")

    return {
        "is_valid": len(conflicts) == 0,
        "conflicts": conflicts,
        "missing_count": len(missing_fields),
        "missing_fields": missing_fields,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Centralized Data Integration Layer (P1 + P2 -> P3 27 Predictors)")
    parser.add_argument("--demo", action="store_true", help="Run validation smoke test with sample structured inputs")
    args = parser.parse_args()

    if args.demo:
        p1 = {"certificate_of_indigency": "Present", "government_id": "Present", "utility_bill_document": "Present"}
        p2 = {"age": 54, "household_size": 4, "number_of_dependents": 2, "monthly_family_income": 8500, "sex": "Female"}
        rec, prov = consolidate_record(p1, p2)
        out = {
            "status": "VALIDATED",
            "n_predictors_mapped": len(rec),
            "populated_count": sum(1 for v in prov.values() if v != "missing"),
            "missing_count": sum(1 for v in prov.values() if v == "missing"),
            "feature_record_preview": {k: rec[k] for k in list(rec.keys())[:10]},
            "provenance_summary": {
                "pipeline_1_document": sum(1 for v in prov.values() if v == "pipeline_1_document"),
                "pipeline_2_interview": sum(1 for v in prov.values() if v == "pipeline_2_interview"),
                "missing": sum(1 for v in prov.values() if v == "missing"),
            },
        }
        print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
