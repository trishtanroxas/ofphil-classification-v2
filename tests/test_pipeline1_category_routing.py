"""Regression tests for Pipeline 1 canonical category normalization, authorized correction, and Stage 5 / Stage 4A separation."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.services.document_screening.category_mapping import (
    categories_match,
    normalize_document_category,
)


def test_canonical_category_normalization():
    assert normalize_document_category("SIGNED CERTIFICATE OF INDIGENCY") == (
        "certificate_of_indigency",
        "Certificate of Indigency",
        None,
    )
    assert normalize_document_category("Driver's License") == (
        "government_id",
        "Government-Issued ID",
        "Driver's License",
    )
    assert normalize_document_category("ePhilID") == (
        "government_id",
        "Government-Issued ID",
        "ePhilID",
    )
    assert normalize_document_category("Passport") == (
        "government_id",
        "Government-Issued ID",
        "Passport",
    )
    assert normalize_document_category("UMID") == (
        "government_id",
        "Government-Issued ID",
        "UMID",
    )
    assert normalize_document_category("Meralco Electricity Bill")[0] == "electricity_bill"
    assert normalize_document_category("Maynilad Water Bill")[0] == "water_bill"
    assert normalize_document_category("Medical Certificate")[0] == "medical_certificate"


def test_category_matching_and_separation():
    assert categories_match("Driver's License", "Government-Issued ID") is True
    assert categories_match("SIGNED CERTIFICATE OF INDIGENCY", "Certificate of Indigency") is True
    assert categories_match("SIGNED CERTIFICATE OF INDIGENCY", "Government-Issued ID") is False
    assert categories_match("", "Government-Issued ID") is None
