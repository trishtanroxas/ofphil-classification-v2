"""Forensic Evidence Reliability Service for OFPHIL Pipeline 1.

Evaluates acquisition-aware applicability and reliability of each forensic module
without suppressing genuine EfficientNetV2-S manipulation flags or fabricating results.

Standardized evidence states:
  - No Indicator Detected
  - Potential Indicator Detected
  - Image Quality Warning
  - Insufficient Evidence
  - Not Applicable
  - Not Evaluated
  - Processing Error
"""
from __future__ import annotations

from typing import Any, Dict, List


def build_forensic_reliability_report(
    acquisition: Dict[str, Any],
    forensics_result: Dict[str, Any],
    stage4a_result: Dict[str, Any],
    stage4c_structural: Dict[str, Any],
    document_category: str = "",
) -> Dict[str, Any]:
    """Produce structured, acquisition-aware reliability records for all forensic modules."""
    acq_type = str(acquisition.get("acquisition_type") or "unknown")
    cat_lower = (document_category or "").lower()
    is_utility_bill = "electric" in cat_lower or "water" in cat_lower or "bill" in cat_lower
    is_scan_or_digital = acq_type in ("scanned", "photocopied", "digitally_generated_pdf", "rasterized_pdf")

    findings: List[Dict[str, Any]] = []

    # 1. Stage 4A Manipulation Classifier (always preserved independently; never cancelled by digital forensics)
    s4a_status = str(stage4a_result.get("status") or "NOT_EVALUATED").upper()
    s4a_prob = stage4a_result.get("manipulation_probability")
    s4a_thr = stage4a_result.get("threshold")
    if s4a_status in ("NOT_EVALUATED", "MODEL_NOT_CONFIGURED", "SKIPPED"):
        s4a_state = "Not Evaluated"
        s4a_exp = "Manipulation classifier was not evaluated for this document."
    elif isinstance(s4a_prob, (int, float)) and isinstance(s4a_thr, (int, float)) and s4a_prob >= s4a_thr:
        s4a_state = "Potential Indicator Detected"
        s4a_exp = (
            f"Manipulation screening flagged a potential indicator ({s4a_prob * 100:.1f}%). "
            "Supplementary screening evidence only; does not establish forgery."
        )
    else:
        s4a_state = "No Indicator Detected"
        s4a_exp = "No manipulation indicator flagged by the screening classifier."

    findings.append({
        "module": "Document Manipulation Screening",
        "original_result": s4a_status,
        "acquisition_type": acq_type,
        "applicability": "Applicable (with acquisition-domain limitations)",
        "evidence_state": s4a_state,
        "reliability_limitations": (
            "Trained primarily on physical authentic vs. digitally edited documents; "
            "authentic government IDs have a documented 13.64% false-positive rate."
        ),
        "explanation": s4a_exp,
    })

    # 2. Metadata Analysis (absent EXIF is NOT evidence of forgery on scans/PDFs/web uploads)
    meta = forensics_result.get("metadata_analysis") or {}
    meta_st = str(meta.get("status") or "NOT_EVALUATED").upper()
    if is_scan_or_digital or acq_type == "unknown":
        meta_state = "Not Applicable" if is_scan_or_digital else "Insufficient Evidence"
        meta_exp = "Absent camera EXIF metadata is normal for scanned, photocopied, digital, or web-uploaded documents."
    elif "SUSPICIOUS" in meta_st or "FLAG" in meta_st:
        meta_state = "Potential Indicator Detected"
        meta_exp = meta.get("details") or "Metadata software tags warrant manual verification."
    elif meta_st == "NOT_EVALUATED":
        meta_state = "Not Evaluated"
        meta_exp = "Metadata analysis was not evaluated."
    else:
        meta_state = "No Indicator Detected"
        meta_exp = meta.get("details") or "No metadata anomalies detected."

    findings.append({
        "module": "Metadata Analysis",
        "original_result": meta_st,
        "acquisition_type": acq_type,
        "applicability": "Limited to original camera photos" if is_scan_or_digital else "Applicable",
        "evidence_state": meta_state,
        "reliability_limitations": "EXIF tags are routinely stripped by scanners, PDF exporters, and messaging platforms.",
        "explanation": meta_exp,
    })

    # 3. Copy-Move Forgery Detection (guard against naturally repeated utility-bill/table/barcode patterns)
    cmfd = forensics_result.get("copy_move_analysis") or forensics_result.get("orb_copy_move") or {}
    cmfd_st = str(cmfd.get("status") or "NOT_EVALUATED").upper()
    if cmfd_st == "NOT_EVALUATED":
        cmfd_state = "Not Evaluated"
        cmfd_exp = "Copy-move analysis was not evaluated."
    elif "SUSPICIOUS" in cmfd_st or "DETECTED" in cmfd_st or "FLAG" in cmfd_st:
        if is_utility_bill or is_scan_or_digital:
            cmfd_state = "Insufficient Evidence"
            cmfd_exp = (
                "Repeated keypoint matches detected, but structured documents (utility bills, tables, "
                "barcodes, and repeated branding) naturally contain identical visual patterns. "
                "Requires manual visual inspection."
            )
        else:
            cmfd_state = "Potential Indicator Detected"
            cmfd_exp = cmfd.get("details") or "Spatially separated similar regions detected; verify visually."
    else:
        cmfd_state = "No Indicator Detected"
        cmfd_exp = "No reliable copy-move duplication clusters detected."

    findings.append({
        "module": "Copy-Move Analysis",
        "original_result": cmfd_st,
        "acquisition_type": acq_type,
        "applicability": "Low specificity on structured/tabular documents" if is_utility_bill else "Applicable",
        "evidence_state": cmfd_state,
        "reliability_limitations": "Naturally repeated text, tables, barcodes, and logos can trigger keypoint matches.",
        "explanation": cmfd_exp,
    })

    # 4. ELA & Noise Analysis (acquisition-aware)
    ela = forensics_result.get("ela_analysis") or {}
    ela_st = str(ela.get("status") or "NOT_EVALUATED").upper()
    if acq_type in ("digitally_generated_pdf", "photocopied"):
        ela_state = "Not Applicable"
        ela_exp = "JPEG Error Level Analysis is not reliable on digitally generated PDFs or grayscale photocopies."
    elif ela_st == "NOT_EVALUATED":
        ela_state = "Not Evaluated"
        ela_exp = "Error Level Analysis was not evaluated."
    elif "SUSPICIOUS" in ela_st or "HIGH" in ela_st:
        ela_state = "Potential Indicator Detected"
        ela_exp = ela.get("details") or "Localized compression residual differences observed."
    else:
        ela_state = "No Indicator Detected"
        ela_exp = "No localized compression anomaly detected."

    findings.append({
        "module": "Error Level Analysis (ELA)",
        "original_result": ela_st,
        "acquisition_type": acq_type,
        "applicability": "Not applicable to digital PDFs/photocopies" if acq_type in ("digitally_generated_pdf", "photocopied") else "Applicable",
        "evidence_state": ela_state,
        "reliability_limitations": "Multiple re-saves or scanner compression can elevate global ELA residuals.",
        "explanation": ela_exp,
    })

    # 5. Structural Consistency Analysis
    struct_st = str(stage4c_structural.get("status") or "NOT_EVALUATED").upper()
    findings.append({
        "module": "Structural Consistency Analysis",
        "original_result": struct_st,
        "acquisition_type": acq_type,
        "applicability": "Applicable",
        "evidence_state": "No Indicator Detected" if struct_st in ("COMPLETED", "PASS", "CONSISTENT") else "Not Evaluated",
        "reliability_limitations": "Layout metrics are advisory and vary across issuing institutions.",
        "explanation": stage4c_structural.get("summary") or "Structural layout checks completed.",
    })

    reliable_indicators = [f for f in findings if f["evidence_state"] == "Potential Indicator Detected"]
    uncertain_findings = [f for f in findings if f["evidence_state"] in ("Insufficient Evidence", "Image Quality Warning")]

    if reliable_indicators:
        overall_label = "Potential Manipulation Indicators"
    elif uncertain_findings:
        overall_label = "Needs Verification"
    else:
        overall_label = "No Indicators Flagged"

    return {
        "overall_assessment_label": overall_label,
        "acquisition": acquisition,
        "findings": findings,
        "reliable_indicators_count": len(reliable_indicators),
        "uncertain_findings_count": len(uncertain_findings),
        "disclaimer": (
            "Automated screening provides supplementary evidence only and never establishes "
            "definitive authenticity or forgery."
        ),
    }
