"""
Pipeline 1 — Phase 3 Controlled Prototype: Module C (Document Structural Consistency Analysis).

Deterministic multi-template structural analyzer consuming Stage 2 OCR and Stage 3 localization outputs.
Supports multiple legitimate template variations across all 5 document categories.
Never treats a structural mismatch as proof of forgery.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class FieldExpectation:
    name: str
    required: bool
    y_range: Tuple[float, float]  # Expected normalized vertical band [y_min, y_max] in [0, 1]


# Multi-template reference registry (multiple legitimate variations per category)
TEMPLATE_REGISTRY: Dict[str, List[Dict[str, Any]]] = {
    "government_id": [
        {
            "template_id": "gov_id_philid_v1",
            "variation": "PhilID / National ID (Horizontal Card)",
            "expected_aspect_range": (1.40, 1.75),
            "fields": [
                FieldExpectation("surname", True, (0.15, 0.70)),
                FieldExpectation("first_name", True, (0.20, 0.80)),
                FieldExpectation("id_photo", False, (0.15, 0.85)),
            ],
        },
        {
            "template_id": "gov_id_license_umid_v1",
            "variation": "Driver's License / UMID / Passport Bio Page",
            "expected_aspect_range": (1.25, 1.75),
            "fields": [
                FieldExpectation("surname", True, (0.10, 0.75)),
                FieldExpectation("license_no", False, (0.15, 0.85)),
                FieldExpectation("signature", False, (0.55, 1.00)),
            ],
        },
    ],
    "medical_certificate": [
        {
            "template_id": "med_cert_hospital_letterhead_v1",
            "variation": "Hospital Letterhead Portrait Form",
            "expected_aspect_range": (0.60, 0.88),
            "fields": [
                FieldExpectation("patient_name", True, (0.15, 0.60)),
                FieldExpectation("diagnosis", True, (0.25, 0.80)),
                FieldExpectation("doctor_signature", True, (0.55, 1.00)),
                FieldExpectation("license_no", False, (0.60, 1.00)),
            ],
        },
        {
            "template_id": "med_cert_clinic_halfsheet_v1",
            "variation": "Clinic Half-Sheet / Landscape Slip",
            "expected_aspect_range": (0.85, 1.60),
            "fields": [
                FieldExpectation("patient_name", True, (0.10, 0.65)),
                FieldExpectation("diagnosis", True, (0.20, 0.85)),
                FieldExpectation("doctor_signature", True, (0.50, 1.00)),
            ],
        },
    ],
    "certificate_of_indigency": [
        {
            "template_id": "indigency_barangay_standard_v1",
            "variation": "Standard Barangay Letterhead Certificate",
            "expected_aspect_range": (0.60, 0.90),
            "fields": [
                FieldExpectation("patient_name", True, (0.20, 0.65)),
                FieldExpectation("address", False, (0.20, 0.75)),
                FieldExpectation("barangay_signature", True, (0.55, 1.00)),
                FieldExpectation("barangay_seal", False, (0.50, 1.00)),
            ],
        },
        {
            "template_id": "indigency_municipal_msw_v1",
            "variation": "Municipal / City Social Welfare Certificate",
            "expected_aspect_range": (0.60, 1.45),
            "fields": [
                FieldExpectation("patient_name", True, (0.15, 0.70)),
                FieldExpectation("signatory_sign", True, (0.50, 1.00)),
            ],
        },
    ],
    "electricity_bill": [
        {
            "template_id": "elec_bill_meralco_v1",
            "variation": "Meralco / Major Utility Statement",
            "expected_aspect_range": (0.55, 0.90),
            "fields": [
                FieldExpectation("total_amount_billed", True, (0.10, 0.90)),
                FieldExpectation("address", False, (0.05, 0.55)),
            ],
        },
        {
            "template_id": "elec_bill_coop_thermal_v1",
            "variation": "Electric Cooperative / Thermal Receipt",
            "expected_aspect_range": (0.30, 1.50),
            "fields": [
                FieldExpectation("total_amount_billed", True, (0.15, 0.95)),
            ],
        },
    ],
    "water_bill": [
        {
            "template_id": "water_bill_standard_v1",
            "variation": "Maynilad / Manila Water / Water District Statement",
            "expected_aspect_range": (0.35, 1.50),
            "fields": [
                FieldExpectation("total_amount_billed", True, (0.10, 0.95)),
                FieldExpectation("address", False, (0.05, 0.65)),
            ],
        },
    ],
}


def analyze_structural_consistency(
    document_category: str,
    image_width: int,
    image_height: int,
    ocr_fields: List[Dict[str, Any]],
    localized_elements: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Compare normalized OCR fields & Stage 3 localized elements against all legitimate
    template variations for the document category. Returns explainable structural findings.
    """
    cat = document_category.lower().strip()
    templates = TEMPLATE_REGISTRY.get(cat)
    if not templates or image_width <= 0 or image_height <= 0:
        return {
            "document_category": cat,
            "structural_status": "INCONCLUSIVE",
            "matched_template_id": None,
            "findings": ["No reference template or invalid image dimensions."],
            "note": "Structural mismatch or missing reference is NOT proof of forgery.",
        }

    aspect = round(image_width / float(image_height), 3)
    # Build normalized map of present fields from Stage 2 OCR + Stage 3 localization
    observed: Dict[str, Dict[str, float]] = {}
    for f in ocr_fields:
        name = str(f.get("label", "")).lower().strip()
        if not name:
            continue
        x = float(f.get("x", 0)) / image_width
        y = float(f.get("y", 0)) / image_height
        w = float(f.get("w", 0)) / image_width
        h = float(f.get("h", 0)) / image_height
        observed[name] = {"x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "h": round(h, 3), "cy": round(y + h / 2.0, 3)}

    for el in (localized_elements or []):
        ename = str(el.get("class", "")).lower().strip()
        if ename == "signature" and "barangay_signature" not in observed and "doctor_signature" not in observed:
            bbox = el.get("bbox_xyxy", [0, 0, 0, 0])
            cy = ((float(bbox[1]) + float(bbox[3])) / 2.0) / image_height
            observed["signature"] = {"cy": round(cy, 3)}
        elif ename == "stamp_or_seal" and "barangay_seal" not in observed:
            bbox = el.get("bbox_xyxy", [0, 0, 0, 0])
            cy = ((float(bbox[1]) + float(bbox[3])) / 2.0) / image_height
            observed["barangay_seal"] = {"cy": round(cy, 3)}

    if not observed:
        return {
            "document_category": cat,
            "aspect_ratio": aspect,
            "structural_status": "INCONCLUSIVE",
            "matched_template_id": None,
            "findings": ["No OCR or localized element fields available for structural comparison."],
            "note": "Missing OCR evidence must not be treated as negative/forgery evidence.",
        }

    best_eval: Optional[Dict[str, Any]] = None
    for tpl in templates:
        amin, amax = tpl["expected_aspect_range"]
        aspect_ok = amin <= aspect <= amax
        missing_req: List[str] = []
        misaligned: List[str] = []
        matched_count = 0

        for exp in tpl["fields"]:
            obs = observed.get(exp.name)
            if obs is None:
                if exp.required:
                    missing_req.append(exp.name)
                continue
            matched_count += 1
            cy = obs["cy"]
            if not (exp.y_range[0] <= cy <= exp.y_range[1]):
                misaligned.append(f"{exp.name} (y_center={cy} outside {exp.y_range})")

        score = matched_count * 2 - len(missing_req) * 2 - len(misaligned) + (1 if aspect_ok else 0)
        cand = {
            "template_id": tpl["template_id"],
            "variation": tpl["variation"],
            "aspect_ok": aspect_ok,
            "missing_required_fields": missing_req,
            "misaligned_fields": misaligned,
            "matched_fields_count": matched_count,
            "score": score,
        }
        if best_eval is None or cand["score"] > best_eval["score"]:
            best_eval = cand

    assert best_eval is not None
    findings: List[str] = []
    if not best_eval["aspect_ok"]:
        findings.append(f"Aspect ratio {aspect} outside typical range for {best_eval['variation']}.")
    if best_eval["missing_required_fields"]:
        findings.append(f"Missing expected fields: {', '.join(best_eval['missing_required_fields'])}.")
    if best_eval["misaligned_fields"]:
        findings.append(f"Field position variance: {'; '.join(best_eval['misaligned_fields'])}.")

    status = "STRUCTURALLY_CONSISTENT" if not findings else "NEEDS_STRUCTURAL_REVIEW"
    return {
        "document_category": cat,
        "image_dimensions": {"width": image_width, "height": image_height, "aspect_ratio": aspect},
        "structural_status": status,
        "matched_template_id": best_eval["template_id"],
        "matched_variation": best_eval["variation"],
        "missing_required_fields": best_eval["missing_required_fields"],
        "misaligned_fields": best_eval["misaligned_fields"],
        "findings": findings or ["All observed fields align with reference template layout."],
        "note": "Structural findings are advisory only and never constitute standalone proof of forgery.",
    }
