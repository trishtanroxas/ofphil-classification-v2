"""
Pipeline 1 — Module D: Authorized External Source Verification Workflow.

Supports manual-assisted PRC (Medical Certificate) and Barangay/LGU (Certificate of Indigency)
verification with RBAC authorization and audit logging.
STRICT RULE: No web scraping, no CAPTCHA bypassing, no unauthorized automated lookups.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

AUTHORIZED_VERIFIER_ROLES = {"admin", "social_worker", "investigator", "verifier"}
PRC_VALID_OUTCOMES = {
    "MATCHING_PROFESSIONAL_RECORD",
    "RECORD_MISMATCH",
    "RECORD_NOT_FOUND",
    "INCOMPLETE_INFORMATION",
    "VERIFICATION_UNAVAILABLE",
    "MANUAL_REVIEW_REQUIRED",
}
INDIGENCY_VALID_OUTCOMES = {
    "ISSUER_IDENTIFIED",
    "ISSUANCE_CONFIRMED",
    "ISSUANCE_NOT_CONFIRMED",
    "SOURCE_UNAVAILABLE",
    "MANUAL_REVIEW_REQUIRED",
}


class UnauthorizedVerificationError(PermissionError):
    """Raised when an unauthorized role attempts external verification logging."""


def record_external_verification(
    document_type: str,
    user_role: str,
    outcome: Optional[str],
    source_url: str = "",
    extracted_identifier: str = "",
    investigator_id: str = "",
) -> Dict[str, object]:
    """Record an authorized manual-assisted external verification result."""
    role = (user_role or "").strip().lower()
    if role not in AUTHORIZED_VERIFIER_ROLES:
        raise UnauthorizedVerificationError(f"Role '{user_role}' is not authorized to perform external verification.")

    doc_type = (document_type or "").lower().strip()
    ts = datetime.now(timezone.utc).isoformat()

    if doc_type == "medical_certificate":
        valid_set = PRC_VALID_OUTCOMES
        default_unavail = "VERIFICATION_UNAVAILABLE"
        limitation = "PRC registration confirms professional license status only, not certificate or signature authenticity."
    elif doc_type == "certificate_of_indigency":
        valid_set = INDIGENCY_VALID_OUTCOMES
        default_unavail = "SOURCE_UNAVAILABLE"
        limitation = "Issuer website presence alone does not prove certificate issuance; direct office confirmation is stronger."
    else:
        return {
            "source_component": "MODULE_D_EXTERNAL_VERIFICATION",
            "availability": "NOT_APPLICABLE",
            "status": "NOT_APPLICABLE",
            "score": None,
            "timestamp": ts,
            "source_url": "",
            "investigator_id": investigator_id,
            "explanation": f"External issuer verification is not applicable for '{doc_type}'.",
            "limitations": "No external registry defined for this document type.",
        }

    status = (outcome or default_unavail).strip().upper()
    if status not in valid_set:
        status = "MANUAL_REVIEW_REQUIRED"

    # Check malformed PRC license identifier
    if doc_type == "medical_certificate" and extracted_identifier and not re.match(r"^\d{6,7}$", extracted_identifier.strip()):
        status = "INCOMPLETE_INFORMATION"

    if status in ("VERIFICATION_UNAVAILABLE", "SOURCE_UNAVAILABLE"):
        return {
            "source_component": "MODULE_D_EXTERNAL_VERIFICATION",
            "availability": "UNAVAILABLE",
            "status": status,
            "score": None,
            "timestamp": ts,
            "source_url": source_url,
            "investigator_id": investigator_id,
            "explanation": "External verification source was unavailable; not treated as zero risk or fraud.",
            "limitations": limitation,
        }

    score_map = {
        "MATCHING_PROFESSIONAL_RECORD": 0.15,
        "ISSUANCE_CONFIRMED": 0.05,
        "ISSUER_IDENTIFIED": 0.25,
        "INCOMPLETE_INFORMATION": 0.55,
        "MANUAL_REVIEW_REQUIRED": 0.50,
        "RECORD_NOT_FOUND": 0.75,
        "ISSUANCE_NOT_CONFIRMED": 0.75,
        "RECORD_MISMATCH": 0.85,
    }
    return {
        "source_component": "MODULE_D_EXTERNAL_VERIFICATION",
        "availability": "OK",
        "status": status,
        "score": score_map.get(status, 0.50),
        "timestamp": ts,
        "source_url": source_url,
        "investigator_id": investigator_id,
        "explanation": f"Authorized manual-assisted external check recorded status='{status}'.",
        "limitations": limitation,
    }
