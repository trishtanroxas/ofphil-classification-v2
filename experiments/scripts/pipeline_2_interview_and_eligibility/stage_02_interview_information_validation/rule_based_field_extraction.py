"""Rule-based numerical, unit, negation, temporal, and categorical extraction for OFPHIL Pipeline 2."""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

EMPLOYMENT_RULES = {
    "UNEMPLOYED": [r"\bwalang trabaho\b", r"\bwala po akong trabaho\b", r"\bunemployed\b", r"\bno job\b", r"\bjobless\b", r"\bhindi nagtatrabaho\b"],
    "SELF_EMPLOYED": [r"\bself[- ]?employed\b", r"\btindera\b", r"\bvendor\b", r"\bsari[- ]?sari\b", r"\bdriver\b", r"\btricycle\b", r"\bfreelance\b", r"\bnegosyo\b"],
    "EMPLOYED": [r"\bemployed\b", r"\bmay trabaho\b", r"\bregular\b", r"\bsahod\b", r"\btrabahador\b", r"\boffice\b"],
    "RETIRED": [r"\bretired\b", r"\bpension\b", r"\bsenior\b"],
}

REFUSAL_PATTERNS = [r"\bayoko\b", r"\bprivate\b", r"\bprefer not\b", r"\brefuse\b", r"\bhindi ko sasabihin\b"]
AMBIGUOUS_PATTERNS = [r"\bsiguro\b", r"\bhindi sigurado\b", r"\bnot sure\b", r"\bmaybe\b", r"\baround\b", r"\bmga\s+\d"]
TEMPORAL_UPDATE_PATTERNS = [r"\bngayon\b", r"\bna-promote\b", r"\bbagong\b", r"\brecently\b", r"\blast week\b", r"\bupdated\b", r"\bnatanggal\b"]
NEGATION_PATTERNS = [r"\bwala\b", r"\bhindi\b", r"\bno\b", r"\bnot\b", r"\bnone\b", r"\bnever\b"]


def extract_php_amount(text: str) -> Optional[float]:
    t = str(text).replace(",", "")
    # Match PHP / ₱ / peso amounts or k-shorthand (e.g. 5k, 15,000)
    m = re.search(r"(?:₱|php|p\s*)\s*(\d+(?:\.\d+)?)\s*(k)?\b", t, flags=re.IGNORECASE)
    if not m:
        m = re.search(r"\b(\d{3,7}(?:\.\d+)?)\s*(?:pesos?|php|k)?\b", t, flags=re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1))
    if m.lastindex and m.lastindex >= 2 and m.group(2):
        val *= 1000.0
    return val


def extract_integer_count(text: str) -> Optional[int]:
    m = re.search(r"\b(\d{1,2})\b", str(text))
    return int(m.group(1)) if m else None


def extract_employment_category(text: str) -> Optional[str]:
    low = str(text).lower()
    for cat, pats in EMPLOYMENT_RULES.items():
        if any(re.search(p, low) for p in pats):
            return cat
    return None


def detect_flags(text: str) -> Dict[str, bool]:
    low = str(text).lower()
    return {
        "has_refusal": any(re.search(p, low) for p in REFUSAL_PATTERNS),
        "has_ambiguity": any(re.search(p, low) for p in AMBIGUOUS_PATTERNS),
        "has_temporal_update": any(re.search(p, low) for p in TEMPORAL_UPDATE_PATTERNS),
        "has_negation": any(re.search(p, low) for p in NEGATION_PATTERNS),
    }


def extract_structured_field(field_name: str, text: str) -> Dict[str, Any]:
    flags = detect_flags(text)
    f = field_name.lower().strip()
    extracted_val: Any = None
    unit: Optional[str] = None
    dtype = "categorical"

    if "income" in f or "expense" in f or "cost" in f:
        extracted_val = extract_php_amount(text)
        unit = "PHP/month" if "month" in f or "income" in f else "PHP"
        dtype = "numerical"
    elif "household" in f or "dependent" in f or "age" in f:
        extracted_val = extract_integer_count(text)
        unit = "persons" if "age" not in f else "years"
        dtype = "numerical"
    elif "employment" in f:
        extracted_val = extract_employment_category(text)
        dtype = "categorical"

    status = "KNOWN" if extracted_val is not None else (
        "REFUSED" if flags["has_refusal"] else ("AMBIGUOUS" if flags["has_ambiguity"] else "UNKNOWN")
    )
    return {
        "field": field_name,
        "extracted_value": extracted_val,
        "data_type": dtype,
        "unit": unit,
        "field_status": status,
        "flags": flags,
    }
