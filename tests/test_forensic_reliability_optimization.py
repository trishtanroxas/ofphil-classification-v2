"""Regression tests for acquisition-aware forensic reliability optimization."""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.services.document_screening.document_acquisition_service import assess_document_acquisition
from app.services.document_screening.forensic_evidence_reliability_service import (
    build_forensic_reliability_report,
)


def test_acquisition_assessment_photocopy_and_pdf():
    # Grayscale bright document -> photocopied / scanned
    img = np.full((300, 400, 3), 248, dtype=np.uint8)
    cv2.putText(img, "CERTIFICATE", (40, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 2)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    res = assess_document_acquisition(buf.tobytes(), filename="cert_scan.jpg", img_bgr=img, is_pdf=False)
    assert res["acquisition_type"] in ("photocopied", "scanned")

    # Digitally generated PDF
    pdf_bytes = b"%PDF-1.4\n1 0 obj << /Type /Font >> endobj\nBT\n(Bill) Tj\nET\n"
    res_pdf = assess_document_acquisition(pdf_bytes, filename="bill.pdf", is_pdf=True)
    assert res_pdf["acquisition_type"] == "digitally_generated_pdf"


def test_utility_bill_copy_move_marked_insufficient_evidence_and_stage4a_preserved():
    acq = {"acquisition_type": "scanned", "display_label": "Scanned Document"}
    forensics = {
        "metadata_analysis": {"status": "NO_EXIF", "details": "No EXIF"},
        "copy_move_analysis": {"status": "SUSPICIOUS", "details": "Repeated table keypoints"},
        "ela_analysis": {"status": "CLEAN", "details": "Normal"},
    }
    stage4a_clean = {"status": "AUTHENTIC", "manipulation_probability": 0.05, "threshold": 0.28}
    rep = build_forensic_reliability_report(acq, forensics, stage4a_clean, {"status": "COMPLETED"}, "Electricity Bill")
    cmfd = next(f for f in rep["findings"] if f["module"] == "Copy-Move Analysis")
    assert cmfd["evidence_state"] == "Insufficient Evidence"
    assert rep["overall_assessment_label"] == "Needs Verification"

    # Genuine Stage 4A flag must NEVER be cancelled by passed digital forensics
    stage4a_flag = {"status": "SYNTHETIC_MANIPULATED", "manipulation_probability": 0.4854, "threshold": 0.28}
    rep2 = build_forensic_reliability_report(
        {"acquisition_type": "camera_captured"},
        {"metadata_analysis": {"status": "CLEAN"}, "copy_move_analysis": {"status": "CLEAN"}, "ela_analysis": {"status": "CLEAN"}},
        stage4a_flag,
        {"status": "COMPLETED"},
        "Government-Issued ID",
    )
    s4a = next(f for f in rep2["findings"] if f["module"] == "Document Manipulation Screening")
    assert s4a["evidence_state"] == "Potential Indicator Detected"
    assert rep2["overall_assessment_label"] == "Potential Manipulation Indicators"
