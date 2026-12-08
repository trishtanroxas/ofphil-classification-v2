"""Regression tests for OCR post-processing and document-specific structured field extraction."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.services.document_screening.ocr_postprocessing_service import (
    extract_structured_fields,
    normalize_ocr_text,
)


def test_normalize_ocr_text_repairs_mojibake():
    assert "Parañaque" in normalize_ocr_text("City of ParaÃ±aque")


def test_driver_license_extraction_rejects_label_noise():
    sample = (
        "REPUBLIC OF THE PHILIPPINES\n"
        "LAND TRANSPORTATION OFFICE\n"
        "DRIVER'S LICENSE\n"
        "Last Name, First Name, Middle Name\n"
        "DELA CRUZ, JUAN SANTOS\n"
        "Nationality: PHL  Sex: M  Date of Birth: 1985/05/12\n"
        "Address: 123 Mabini St, ParaÃ±aque City\n"
        "License No. N01-12-345678  Expiration Date: 2029/05/12\n"
    )
    res = extract_structured_fields("government_id", sample, source_engine="PaddleOCR")
    fmap = {f["label"]: f["value"] for f in res["fields"]}
    assert fmap["Full Name"] == "DELA CRUZ, JUAN SANTOS"
    assert fmap["Date of Birth"] == "1985/05/12"
    assert fmap["Expiration Date"] == "2029/05/12"
    assert fmap["ID Type"] == "Driver's License"
    assert fmap["Masked ID Number"].endswith("5678")
    assert "Parañaque" in fmap["Address"]


def test_certificate_of_indigency_excludes_barangay_official():
    sample = (
        "CERTIFICATE OF INDIGENCY\n"
        "This is to certify that Maria Clara Santos, of legal age, is a bona fide resident.\n"
        "Purpose: Financial assistance for cataract surgery\n"
        "Issued this 14th day of November, 2026.\n"
        "Hon. Roberto Reyes\nPunong Barangay\n"
    )
    res = extract_structured_fields("certificate_of_indigency", sample, source_engine="PaddleOCR")
    fmap = {f["label"]: f["value"] for f in res["fields"]}
    assert fmap["Beneficiary Name"] == "Maria Clara Santos"
    assert "cataract surgery" in fmap["Purpose"]
    assert "November, 2026" in fmap["Date Issued"]
