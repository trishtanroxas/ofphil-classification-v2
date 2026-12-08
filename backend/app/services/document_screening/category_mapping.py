"""Canonical Document Category Mapping & Normalization for OFPHIL Pipeline 1."""
from __future__ import annotations

from typing import Dict, Optional, Tuple

CANONICAL_DISPLAY_NAMES: Dict[str, str] = {
    "government_id": "Government-Issued ID",
    "certificate_of_indigency": "Certificate of Indigency",
    "electricity_bill": "Electricity Bill",
    "water_bill": "Water Bill",
    "medical_certificate": "Medical Certificate",
}

GOV_ID_SUBTYPES: Dict[str, str] = {
    "driver": "Driver's License",
    "license": "Driver's License",
    "ephilid": "ePhilID",
    "philid": "Philippine National ID",
    "national id": "Philippine National ID",
    "philsys": "Philippine National ID",
    "passport": "Passport",
    "umid": "UMID",
}


def normalize_document_category(raw: Optional[str]) -> Tuple[Optional[str], str, Optional[str]]:
    """
    Normalize any raw submitted or AI-detected document category string into:
      (canonical_key, display_name, subtype_or_none)
    """
    if not raw or not str(raw).strip():
        return None, "Not Specified", None

    s = str(raw).strip().lower().replace("_", " ").replace("-", " ")

    if "indigency" in s:
        return "certificate_of_indigency", CANONICAL_DISPLAY_NAMES["certificate_of_indigency"], None
    if "electric" in s or "meralco" in s:
        return "electricity_bill", CANONICAL_DISPLAY_NAMES["electricity_bill"], None
    if "water" in s or "maynilad" in s or "manila water" in s:
        return "water_bill", CANONICAL_DISPLAY_NAMES["water_bill"], None
    if "medical" in s and ("cert" in s or "abstract" in s or "record" in s):
        return "medical_certificate", CANONICAL_DISPLAY_NAMES["medical_certificate"], None

    for kw, subtype in GOV_ID_SUBTYPES.items():
        if kw in s:
            return "government_id", CANONICAL_DISPLAY_NAMES["government_id"], subtype

    if "government" in s or "gov id" in s or "valid id" in s or s == "id":
        return "government_id", CANONICAL_DISPLAY_NAMES["government_id"], None

    return None, str(raw).strip(), None


def categories_match(submitted_raw: Optional[str], detected_raw: Optional[str]) -> Optional[bool]:
    """Return True if normalized canonical categories match, False if mismatch, None if either is unknown."""
    sub_key, _, _ = normalize_document_category(submitted_raw)
    det_key, _, _ = normalize_document_category(detected_raw)
    if not sub_key or not det_key:
        return None
    return sub_key == det_key
