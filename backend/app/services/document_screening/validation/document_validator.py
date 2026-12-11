"""
OFPHIL Pipeline 1 Stage 5 — Rule-Based Document Validation Engine (SOP 2).

Compares actual OCR-extracted fields, ResNet-50 detected category, and YOLO11s
localized elements against registered patient information using deterministic,
auditable rules across all 5 supported document categories:
  - government_id
  - certificate_of_indigency
  - medical_certificate
  - electricity_bill
  - water_bill

Validation Statuses:
  - Matched
  - Mismatched
  - Not Extracted
  - Missing
  - Not Applicable
  - Unable to Verify

Strict Guarantees:
  - Never marks missing or unextracted information as Matched.
  - Never automatically invalidates utility bills belonging to household members or landlords.
  - Keeps validation discrepancies strictly separate from EfficientNetV2-S Authentic/Tampered.
  - Does not claim issuing-authority authentication.
"""
from __future__ import annotations

import datetime
import re
import unicodedata
from typing import Any, Dict, List, Optional

from app.shared.schemas.pipeline_schemas import DocumentDetectionBox

STATUS_MATCHED = "Matched"
STATUS_MISMATCHED = "Mismatched"
STATUS_NOT_EXTRACTED = "Not Extracted"
STATUS_MISSING = "Missing"
STATUS_NOT_APPLICABLE = "Not Applicable"
STATUS_UNABLE_TO_VERIFY = "Unable to Verify"

CATEGORY_ALIASES = {
    "government issued id": "government_id",
    "government valid id": "government_id",
    "government_id": "government_id",
    "gov_id": "government_id",
    "certificate of indigency": "certificate_of_indigency",
    "signed certificate of indigency": "certificate_of_indigency",
    "barangay certificate of indigency": "certificate_of_indigency",
    "certificate_of_indigency": "certificate_of_indigency",
    "medical certificate": "medical_certificate",
    "medical_certificate": "medical_certificate",
    "electricity bill": "electricity_bill",
    "electricity utility bill": "electricity_bill",
    "electricity_bill": "electricity_bill",
    "water bill": "water_bill",
    "water utility bill": "water_bill",
    "water_bill": "water_bill",
}

EXPECTED_ELEMENTS = {
    "government_id": ["SIGNATURE", "LOGO"],
    "certificate_of_indigency": ["SIGNATURE", "SEAL_OR_STAMP"],
    "medical_certificate": ["SIGNATURE"],
    "electricity_bill": ["LOGO"],
    "water_bill": ["LOGO"],
}

REQUIRED_FIELDS = {
    "government_id": ["Full Name", "Date of Birth", "Address", "ID Type", "Masked ID Number"],
    "certificate_of_indigency": ["Beneficiary Name", "Date Issued", "Issuing Institution"],
    "medical_certificate": ["Patient Name", "Diagnosis", "Date Issued", "Attending Physician"],
    "electricity_bill": ["Account Holder", "Service Address", "Billing Period"],
    "water_bill": ["Account Holder", "Service Address", "Billing Period"],
}


def normalize_category(raw: Optional[str]) -> str:
    s = re.sub(r"\s+", " ", (raw or "").strip().lower())
    if s in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[s]
    if "indigency" in s:
        return "certificate_of_indigency"
    if "medical" in s:
        return "medical_certificate"
    if "electric" in s:
        return "electricity_bill"
    if "water" in s:
        return "water_bill"
    if "id" in s or "license" in s or "passport" in s or "umid" in s:
        return "government_id"
    return s or "unknown"


def normalize_text(val: Optional[str]) -> str:
    if not val:
        return ""
    s = unicodedata.normalize("NFKC", str(val)).lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize_date(val: Optional[str]) -> Optional[datetime.date]:
    if not val:
        return None
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%b %d %Y"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _tokens(val: str) -> set[str]:
    return {t for t in normalize_text(val).split() if len(t) >= 2}


def _compare_names(ref_name: Optional[str], ext_name: Optional[str], is_utility_bill: bool = False) -> tuple[str, str]:
    if not ext_name or ext_name.strip().lower() == "not extracted":
        return STATUS_NOT_EXTRACTED, "Name was not extracted from OCR output."
    if not ref_name or not ref_name.strip():
        return STATUS_UNABLE_TO_VERIFY, "Registered patient reference name is unavailable."
    ref_toks = _tokens(ref_name)
    ext_toks = _tokens(ext_name)
    if not ref_toks or not ext_toks:
        return STATUS_UNABLE_TO_VERIFY, "Insufficient tokens for name comparison."
    overlap = ref_toks & ext_toks
    ratio = len(overlap) / max(1, min(len(ref_toks), len(ext_toks)))
    if ratio >= 0.5:
        return STATUS_MATCHED, f"OCR name tokens align with registered patient ({', '.join(sorted(overlap))})."
    if is_utility_bill:
        return (
            STATUS_UNABLE_TO_VERIFY,
            "Utility bill account holder differs from patient name; bill may legitimately belong to a household member or landlord (verify via address/MSW review).",
        )
    return STATUS_MISMATCHED, "Extracted name does not match registered patient name."


def _compare_addresses(ref_addr: Optional[str], ext_addr: Optional[str]) -> tuple[str, str]:
    if not ext_addr or ext_addr.strip().lower() == "not extracted":
        return STATUS_NOT_EXTRACTED, "Address was not extracted from OCR output."
    if not ref_addr or not ref_addr.strip():
        return STATUS_UNABLE_TO_VERIFY, "Registered patient reference address is unavailable."
    ref_toks = _tokens(ref_addr)
    ext_toks = _tokens(ext_addr)
    overlap = ref_toks & ext_toks
    if len(overlap) >= 2 or (ref_toks and len(overlap) / len(ref_toks) >= 0.4):
        return STATUS_MATCHED, f"Address tokens match registered address ({', '.join(sorted(overlap))})."
    return STATUS_MISMATCHED, "Extracted address does not match registered patient address."


def _compare_dates(ref_date: Optional[str], ext_date: Optional[str]) -> tuple[str, str]:
    if not ext_date or ext_date.strip().lower() == "not extracted":
        return STATUS_NOT_EXTRACTED, "Date was not extracted from OCR output."
    if not ref_date or not ref_date.strip():
        return STATUS_UNABLE_TO_VERIFY, "Reference date is unavailable."
    d_ref = normalize_date(ref_date)
    d_ext = normalize_date(ext_date)
    if d_ref and d_ext:
        if d_ref == d_ext:
            return STATUS_MATCHED, f"Normalized dates match ({d_ref.isoformat()})."
        return STATUS_MISMATCHED, f"Extracted date ({d_ext.isoformat()}) differs from reference ({d_ref.isoformat()})."
    if normalize_text(ref_date) == normalize_text(ext_date):
        return STATUS_MATCHED, "Normalized date strings match."
    return STATUS_UNABLE_TO_VERIFY, "Date format could not be normalized reliably for exact comparison."


class DocumentValidator:
    """
    Deterministic Rule-Based Validation Engine for OFPHIL Pipeline 1 Stage 5.
    """

    @staticmethod
    def validate_structured(
        submitted_category: Optional[str],
        detected_category: Optional[str],
        extracted_fields: Dict[str, Optional[str]],
        patient_profile: Dict[str, Optional[str]],
        detected_elements: Optional[List[str]] = None,
        reference_date: Optional[datetime.date] = None,
    ) -> Dict[str, Any]:
        """Execute full SOP 2 rule-based comparison and return structured validation report."""
        sub_norm = normalize_category(submitted_category)
        det_norm = normalize_category(detected_category) if detected_category else sub_norm
        active_cat = det_norm if det_norm in REQUIRED_FIELDS else sub_norm

        comparisons: List[Dict[str, Any]] = []

        # 1. Document Category Comparison
        if not detected_category:
            cat_status = STATUS_UNABLE_TO_VERIFY
            cat_exp = "AI document category was not evaluated."
        elif sub_norm == det_norm:
            cat_status = STATUS_MATCHED
            cat_exp = f"Submitted category matches ResNet-50 detected category ({active_cat})."
        else:
            cat_status = STATUS_MISMATCHED
            cat_exp = f"Submitted category ('{submitted_category}') differs from ResNet-50 detected category ('{detected_category}')."

        comparisons.append({
            "field": "Document Category",
            "reference_value": submitted_category or "Not Specified",
            "extracted_value": detected_category or "Not Evaluated",
            "status": cat_status,
            "explanation": cat_exp,
        })

        # 2. Required Field Completeness & Patient Information Comparisons
        req_fields = REQUIRED_FIELDS.get(active_cat, [])
        extracted_count = 0
        is_utility = active_cat in ("electricity_bill", "water_bill")

        for field_name in req_fields:
            raw_val = extracted_fields.get(field_name)
            is_extracted = bool(raw_val and str(raw_val).strip() and str(raw_val).strip().lower() != "not extracted")
            if is_extracted:
                extracted_count += 1

            if field_name in ("Full Name", "Beneficiary Name", "Patient Name", "Account Holder"):
                ref_val = patient_profile.get("full_name")
                st, exp = _compare_names(ref_val, raw_val, is_utility_bill=is_utility)
                comparisons.append({
                    "field": field_name,
                    "reference_value": ref_val or "Not Provided",
                    "extracted_value": raw_val if is_extracted else STATUS_NOT_EXTRACTED,
                    "status": st,
                    "explanation": exp,
                })
            elif field_name in ("Address", "Service Address"):
                ref_val = patient_profile.get("address")
                st, exp = _compare_addresses(ref_val, raw_val)
                comparisons.append({
                    "field": field_name,
                    "reference_value": ref_val or "Not Provided",
                    "extracted_value": raw_val if is_extracted else STATUS_NOT_EXTRACTED,
                    "status": st,
                    "explanation": exp,
                })
            elif field_name == "Date of Birth":
                ref_val = patient_profile.get("birthdate")
                st, exp = _compare_dates(ref_val, raw_val)
                comparisons.append({
                    "field": field_name,
                    "reference_value": ref_val or "Not Provided",
                    "extracted_value": raw_val if is_extracted else STATUS_NOT_EXTRACTED,
                    "status": st,
                    "explanation": exp,
                })
            else:
                st = STATUS_MATCHED if is_extracted else STATUS_NOT_EXTRACTED
                exp = f"Required field '{field_name}' extracted from document." if is_extracted else f"Required field '{field_name}' was not extracted from OCR."
                comparisons.append({
                    "field": field_name,
                    "reference_value": STATUS_NOT_APPLICABLE,
                    "extracted_value": raw_val if is_extracted else STATUS_NOT_EXTRACTED,
                    "status": st,
                    "explanation": exp,
                })

        # 3. Document Validity / Expiration Date Check (where applicable)
        today = reference_date or datetime.date.today()
        if active_cat == "government_id":
            exp_raw = extracted_fields.get("Expiration Date")
            exp_dt = normalize_date(exp_raw)
            if not exp_raw or str(exp_raw).strip().lower() == "not extracted":
                val_st, val_exp = STATUS_NOT_APPLICABLE, "No expiration date extracted (some Philippine IDs do not expire)."
            elif exp_dt and exp_dt < today:
                val_st, val_exp = STATUS_MISMATCHED, f"Government ID expired on {exp_dt.isoformat()}."
            elif exp_dt:
                val_st, val_exp = STATUS_MATCHED, f"Government ID valid until {exp_dt.isoformat()}."
            else:
                val_st, val_exp = STATUS_UNABLE_TO_VERIFY, "Expiration date format could not be parsed."
            comparisons.append({
                "field": "Document Validity / Expiration",
                "reference_value": f">= {today.isoformat()}",
                "extracted_value": exp_raw or STATUS_NOT_EXTRACTED,
                "status": val_st,
                "explanation": val_exp,
            })

        # 4. Expected Visual Elements Check (YOLO11s)
        det_el_set = {str(e).strip().upper() for e in (detected_elements or [])}
        expected_els = EXPECTED_ELEMENTS.get(active_cat, [])
        missing_els = [el for el in expected_els if el not in det_el_set]
        el_status = STATUS_MATCHED if not missing_els else STATUS_MISSING
        comparisons.append({
            "field": "Expected Visual Elements",
            "reference_value": ", ".join(expected_els) if expected_els else STATUS_NOT_APPLICABLE,
            "extracted_value": ", ".join(sorted(det_el_set)) if det_el_set else "None Detected",
            "status": el_status,
            "explanation": "All expected document elements localized." if not missing_els else f"Expected element(s) not detected: {', '.join(missing_els)}.",
        })

        # Summary counts (never conflated with EfficientNetV2-S Authentic/Tampered)
        mismatches = [c for c in comparisons if c["status"] == STATUS_MISMATCHED]
        not_extracted = [c for c in comparisons if c["status"] in (STATUS_NOT_EXTRACTED, STATUS_MISSING)]
        extract_text_check = (
            STATUS_NOT_EXTRACTED
            if extracted_count == 0
            else (f"Incomplete ({extracted_count}/{len(req_fields)})" if extracted_count < len(req_fields) else f"Extracted ({extracted_count}/{len(req_fields)})")
        )

        return {
            "active_category": active_cat,
            "cross_checks": {
                "document_type_check": cat_status,
                "extract_text_check": extract_text_check,
                "localized_elements_check": el_status,
            },
            "field_comparisons": comparisons,
            "discrepancy_count": len(mismatches),
            "incomplete_count": len(not_extracted),
            "disclaimer": "Rule-based information validation compares OCR outputs against patient intake records for MSW review; it does not constitute issuing-authority authentication or override EfficientNetV2-S manipulation assessment.",
        }

    @staticmethod
    def validate(
        doc_type: str,
        detected_boxes: List[DocumentDetectionBox],
        extracted_text: str,
        expected_patient_name: str = ""
    ) -> List[str]:
        """Backward-compatible flag validator."""
        flags: List[str] = []
        class_names = [b.class_name for b in detected_boxes]

        if "signature_region" not in class_names and "SIGNATURE" not in class_names:
            flags.append("MISSING_SIGNATURE_REGION: No signature block detected.")

        if doc_type.lower() in ["indigency", "barangay_indigency", "certificate_of_indigency"] and (
            "official_stamp_seal" not in class_names and "SEAL_OR_STAMP" not in class_names
        ):
            flags.append("MISSING_SEAL: Expected official dry seal or stamp not detected.")

        if expected_patient_name:
            clean_expected = expected_patient_name.strip().lower()
            clean_text = extracted_text.lower()
            parts = [p for p in clean_expected.split() if len(p) > 2]
            found_parts = [p for p in parts if p in clean_text]
            if parts and len(found_parts) == 0:
                flags.append("NAME_MISMATCH: Registered patient name not detected in document text.")

        date_pattern = r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4})\b"
        if not re.search(date_pattern, extracted_text, re.IGNORECASE):
            flags.append("UNCERTAIN_DATE: No standard calendar date pattern identified in OCR output.")

        return flags
