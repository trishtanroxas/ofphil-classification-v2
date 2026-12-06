"""
Pipeline 1 — Phase 3 Controlled Prototype: Module D (External Source Verification).

Human-in-the-loop verification workflow for:
  - Medical Certificates (PRC professional registration check)
  - Certificates of Indigency (Barangay / Municipal issuance confirmation)

Strict Rules:
  - No automated scraping of restricted websites or CAPTCHA bypassing.
  - Enforces RBAC (backend/security/) and logs every verification event with PII masking.
  - Keeps AI findings, external verification results, and human investigator decisions strictly separate.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "backend"))

from security import authorize, log_security_event  # noqa: E402

VALID_MEDICAL_OUTCOMES = {
    "MATCHING_PROFESSIONAL_RECORD",
    "RECORD_MISMATCH",
    "RECORD_NOT_FOUND",
    "INCOMPLETE_INFORMATION",
    "VERIFICATION_UNAVAILABLE",
    "MANUAL_REVIEW_REQUIRED",
}

VALID_INDIGENCY_OUTCOMES = {
    "ISSUER_IDENTIFIED",
    "ISSUANCE_CONFIRMED",
    "ISSUANCE_NOT_CONFIRMED",
    "SOURCE_UNAVAILABLE",
    "MANUAL_REVIEW_REQUIRED",
}

_PRC_RE = re.compile(r"^\d{5,8}$")


def record_medical_certificate_verification(
    actor_role: str,
    investigator_id: str,
    doctor_name: str,
    prc_license_number: str,
    verification_source_url: str,
    outcome: str,
    notes: str = "",
    evidence_reference: str = "",
    audit_log_path: Optional[Path] = None,
) -> Dict[str, Any]:
    authorize(actor_role, "human_review:write")
    if outcome not in VALID_MEDICAL_OUTCOMES:
        raise ValueError(f"Invalid medical verification outcome '{outcome}'.")

    clean_prc = re.sub(r"[\s-]", "", (prc_license_number or "").strip())
    prc_format_valid = bool(_PRC_RE.match(clean_prc))
    effective_outcome = outcome
    if (not doctor_name.strip() or not clean_prc or not prc_format_valid) and outcome == "MATCHING_PROFESSIONAL_RECORD":
        effective_outcome = "INCOMPLETE_INFORMATION"

    record = {
        "document_type": "medical_certificate",
        "doctor_name_present": bool(doctor_name.strip()),
        "prc_license_format_valid": prc_format_valid,
        "verification_source_url": verification_source_url.strip(),
        "verification_timestamp": datetime.now().isoformat(timespec="seconds"),
        "investigator_id": investigator_id.strip(),
        "verification_outcome": effective_outcome,
        "notes": notes.strip(),
        "evidence_reference": evidence_reference.strip(),
        "boundary_disclaimer": (
            "PRC professional registration confirms license existence only; it does NOT prove "
            "that a specific medical certificate or signature was issued by that doctor."
        ),
    }

    log_path = audit_log_path or (ROOT / "security/audit_logs/security_audit.log")
    log_security_event(
        log_path, "EXTERNAL_VERIFICATION_MEDICAL", actor_role, effective_outcome,
        resource=evidence_reference or "medical_certificate",
        details={"investigator_id": investigator_id, "prc_format_valid": prc_format_valid},
    )
    return record


def record_indigency_verification(
    actor_role: str,
    investigator_id: str,
    barangay_or_municipality: str,
    issuing_official: str,
    document_details: str,
    verification_source: str,
    issuance_status: str,
    notes: str = "",
    evidence_reference: str = "",
    audit_log_path: Optional[Path] = None,
) -> Dict[str, Any]:
    authorize(actor_role, "human_review:write")
    if issuance_status not in VALID_INDIGENCY_OUTCOMES:
        raise ValueError(f"Invalid indigency issuance_status '{issuance_status}'.")

    record = {
        "document_type": "certificate_of_indigency",
        "barangay_or_municipality": barangay_or_municipality.strip(),
        "issuing_official_present": bool(issuing_official.strip()),
        "document_details": document_details.strip(),
        "verification_source": verification_source.strip(),
        "verification_timestamp": datetime.now().isoformat(timespec="seconds"),
        "investigator_id": investigator_id.strip(),
        "issuance_confirmation_status": issuance_status,
        "notes": notes.strip(),
        "evidence_reference": evidence_reference.strip(),
    }

    log_path = audit_log_path or (ROOT / "security/audit_logs/security_audit.log")
    log_security_event(
        log_path, "EXTERNAL_VERIFICATION_INDIGENCY", actor_role, issuance_status,
        resource=evidence_reference or "certificate_of_indigency",
        details={"investigator_id": investigator_id, "barangay": barangay_or_municipality},
    )
    return record


def build_phase3_evidence_bundle(
    ai_generated_findings: Dict[str, Any],
    structural_consistency_result: Optional[Dict[str, Any]],
    external_verification_result: Optional[Dict[str, Any]],
    human_investigator_decision: str = "PENDING_HUMAN_REVIEW",
) -> Dict[str, Any]:
    """
    Stage 7 Evidence Integration interface keeping AI findings, external verification,
    and human investigator decisions strictly separate. Missing evidence -> INCONCLUSIVE (never negative).
    """
    ext_status = None
    if external_verification_result:
        ext_status = (
            external_verification_result.get("verification_outcome")
            or external_verification_result.get("issuance_confirmation_status")
        )

    conflicts = []
    ai_res = ai_generated_findings.get("automated_result", "INCONCLUSIVE")
    if ai_res == "AUTHENTIC" and ext_status in ("RECORD_MISMATCH", "RECORD_NOT_FOUND", "ISSUANCE_NOT_CONFIRMED"):
        conflicts.append(f"Conflict: AI screening '{ai_res}' vs External verification '{ext_status}'.")

    if not external_verification_result or ext_status in ("VERIFICATION_UNAVAILABLE", "SOURCE_UNAVAILABLE", "INCOMPLETE_INFORMATION"):
        combined_advisory = "INCONCLUSIVE" if ai_res == "INCONCLUSIVE" else "NEEDS_VERIFICATION"
    elif conflicts:
        combined_advisory = "NEEDS_VERIFICATION"
    else:
        combined_advisory = ai_res

    return {
        "ai_generated_findings": ai_generated_findings,
        "module_c_structural_consistency": structural_consistency_result or {"structural_status": "INCONCLUSIVE"},
        "module_d_external_verification": external_verification_result or {"status": "UNAVAILABLE_NOT_NEGATIVE"},
        "detected_conflicts": conflicts,
        "combined_advisory_status": combined_advisory,
        "human_investigator_decision": human_investigator_decision,
    }
