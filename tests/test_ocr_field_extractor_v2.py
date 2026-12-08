"""Focused regression tests for document-specific OCR field extraction & Stage 4B flat/nested serialization."""

import cv2
import numpy as np

from app.services.document_screening.ocr.field_extractor import extract_essential_fields
from app.services.element_forensic_analysis_service import analyze_element_crop


def test_drivers_license_extraction_rejects_labels_and_masks_id():
    sample_ocr = """
    REPUBLIC OF THE PHILIPPINES
    LAND TRANSPORTATION OFFICE
    DRIVER'S LICENSE
    Last Name, First Name, Middle Name
    DELA CRUZ, JUAN SANTOS
    Nationality  Sex  Date of Birth  Weight  Height
    PHL  M  1990/05/14  68  1.72
    Address
    123 RIZAL ST., BARANGAY 10, MANILA
    License No.  Expiration Date  Agency Code
    N01-12-345678  2030/05/14  N01
    """
    f = extract_essential_fields(sample_ocr, document_type="government_id")
    assert f["id_type"] == "Driver's License"
    assert f["full_name"] == "DELA CRUZ, JUAN SANTOS"
    assert f["date_of_birth"] == "1990/05/14"
    assert f["expiration_date"] == "2030/05/14"
    assert f["masked_id_number"].endswith("5678")
    assert "*" in f["masked_id_number"]
    assert "RIZAL" in f["address"]
    assert "N01-12-345678" not in f["address"]


def test_certificate_of_indigency_extraction():
    sample_ocr = """
    REPUBLIC OF THE PHILIPPINES
    BARANGAY 10, MANILA
    CERTIFICATE OF INDIGENCY
    This is to certify that MARIA CLARA REYES, of legal age, is a bona fide resident of this Barangay.
    This certification is being issued upon the request of the above-mentioned name for educational scholarship application.
    Issued this 15th day of January 2026 at Barangay 10, Manila.
    HON. PEDRO SANTOS
    Punong Barangay
    """
    f = extract_essential_fields(sample_ocr, document_type="certificate_of_indigency")
    assert f["full_name_of_beneficiary"] == "MARIA CLARA REYES"
    assert "educational scholarship" in f["purpose"].lower()
    assert "15th day of January 2026" in f["date_issued"]


def test_stage4b_element_forensics_flat_and_nested_keys():
    # Signature crop
    sig = np.full((120, 260, 3), 245, dtype=np.uint8)
    cv2.line(sig, (30, 70), (220, 50), (140, 60, 40), 3)
    res_sig = analyze_element_crop(sig, element_type="SIGNATURE", element_id="signature_1", bbox_xyxy=[0, 0, 260, 120])
    assert res_sig["status"] == "EVALUATED"
    assert res_sig["stroke_length_px"] > 50
    assert res_sig["stroke_thickness_mean_px"] > 0
    assert res_sig["ink_coverage_pct"] > 0

    # Dry/embossed seal crop (low saturation, low contrast)
    dry = np.full((140, 140, 3), 235, dtype=np.uint8)
    cv2.circle(dry, (70, 70), 45, (210, 210, 210), 3)
    res_dry = analyze_element_crop(dry, element_type="SEAL_OR_STAMP", element_id="seal_1", bbox_xyxy=[0, 0, 140, 140])
    assert res_dry["status"] == "EVALUATED"
    assert res_dry["seal_subtype"] == "dry_or_embossed_seal"
