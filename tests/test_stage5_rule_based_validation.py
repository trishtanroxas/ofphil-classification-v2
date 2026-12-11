"""
Functional Tests for Pipeline 1 Stage 5 — Rule-Based Document Validation (SOP 2).

Covers all 5 supported document categories:
  - Government ID (matching, expired, mismatched name)
  - Certificate of Indigency (matching, missing seal)
  - Medical Certificate (category mismatch, missing/not extracted fields)
  - Electricity Bill (landlord/household-member account holder -> Unable to Verify, NOT Mismatched)
  - Water Bill (matching address & account holder)
"""
from __future__ import annotations

import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.services.document_screening.validation.document_validator import (
    DocumentValidator,
    STATUS_MATCHED,
    STATUS_MISMATCHED,
    STATUS_MISSING,
    STATUS_NOT_EXTRACTED,
    STATUS_UNABLE_TO_VERIFY,
)

PATIENT = {
    "full_name": "Maria Clara Santos",
    "birthdate": "1975-05-14",
    "address": "123 Rizal St, Barangay 659, Manila",
}


def test_government_id_matching_and_valid():
    res = DocumentValidator.validate_structured(
        submitted_category="Government Issued ID",
        detected_category="Government Issued ID",
        extracted_fields={
            "Full Name": "SANTOS, MARIA CLARA",
            "Date of Birth": "1975/05/14",
            "Address": "123 Rizal St., Brgy 659, Manila",
            "ID Type": "Driver's License",
            "Masked ID Number": "N01-**-****89",
            "Expiration Date": "2028-05-14",
        },
        patient_profile=PATIENT,
        detected_elements=["SIGNATURE", "LOGO"],
        reference_date=datetime.date(2026, 12, 11),
    )
    assert res["cross_checks"]["document_type_check"] == STATUS_MATCHED
    assert res["cross_checks"]["localized_elements_check"] == STATUS_MATCHED
    assert res["discrepancy_count"] == 0
    statuses = {c["field"]: c["status"] for c in res["field_comparisons"]}
    assert statuses["Full Name"] == STATUS_MATCHED
    assert statuses["Date of Birth"] == STATUS_MATCHED
    assert statuses["Address"] == STATUS_MATCHED
    assert statuses["Document Validity / Expiration"] == STATUS_MATCHED


def test_certificate_of_indigency_conflict_and_missing_seal():
    res = DocumentValidator.validate_structured(
        submitted_category="Certificate of Indigency",
        detected_category="Certificate of Indigency",
        extracted_fields={
            "Beneficiary Name": "Juan Dela Cruz",
            "Date Issued": "December 1, 2026",
            "Issuing Institution": "Barangay 659",
        },
        patient_profile=PATIENT,
        detected_elements=["SIGNATURE"],  # missing SEAL_OR_STAMP
    )
    statuses = {c["field"]: c["status"] for c in res["field_comparisons"]}
    assert statuses["Beneficiary Name"] == STATUS_MISMATCHED
    assert statuses["Expected Visual Elements"] == STATUS_MISSING
    assert res["discrepancy_count"] == 1


def test_medical_certificate_category_mismatch_and_not_extracted():
    res = DocumentValidator.validate_structured(
        submitted_category="Signed Certificate of Indigency",
        detected_category="Medical Certificate",
        extracted_fields={
            "Patient Name": "Not Extracted",
            "Diagnosis": None,
            "Date Issued": "Not Extracted",
            "Attending Physician": "",
        },
        patient_profile=PATIENT,
        detected_elements=["SIGNATURE"],
    )
    assert res["cross_checks"]["document_type_check"] == STATUS_MISMATCHED
    assert res["cross_checks"]["extract_text_check"] == STATUS_NOT_EXTRACTED
    statuses = {c["field"]: c["status"] for c in res["field_comparisons"]}
    assert statuses["Patient Name"] == STATUS_NOT_EXTRACTED
    assert statuses["Diagnosis"] == STATUS_NOT_EXTRACTED


def test_electricity_bill_landlord_or_household_member_not_invalidated():
    res = DocumentValidator.validate_structured(
        submitted_category="Electricity Bill",
        detected_category="Electricity Utility Bill",
        extracted_fields={
            "Account Holder": "Roberto Reyes (Landlord)",
            "Service Address": "123 Rizal St, Barangay 659, Manila",
            "Billing Period": "Nov 2026",
        },
        patient_profile=PATIENT,
        detected_elements=["LOGO"],
    )
    statuses = {c["field"]: c["status"] for c in res["field_comparisons"]}
    assert statuses["Account Holder"] == STATUS_UNABLE_TO_VERIFY
    assert statuses["Service Address"] == STATUS_MATCHED
    assert res["discrepancy_count"] == 0


def test_water_bill_matching():
    res = DocumentValidator.validate_structured(
        submitted_category="Water Bill",
        detected_category="Water Bill",
        extracted_fields={
            "Account Holder": "Maria Clara Santos",
            "Service Address": "123 Rizal St, Manila",
            "Billing Period": "Nov 2026",
        },
        patient_profile=PATIENT,
        detected_elements=["LOGO"],
    )
    assert res["cross_checks"]["document_type_check"] == STATUS_MATCHED
    assert res["cross_checks"]["extract_text_check"] == "Extracted (3/3)"
    assert res["discrepancy_count"] == 0
