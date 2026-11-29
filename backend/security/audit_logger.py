"""
Security Audit Logger & Data Zone Retention Policy for OFPHIL Pipeline 1.
Writes structured JSONL events to security/audit_logs/security_audit.log without logging PII or secrets.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from .data_masking import mask_sensitive_text

DATA_ZONES: Dict[str, Dict[str, Any]] = {
    "Zone_A_Raw_Documents": {
        "path": "data/raw/supporting document/supporting_docu",
        "retention_days": 1825,
        "allow_auto_delete": False,
        "description": "Original patient documents (restricted access, immutable evidence).",
    },
    "Zone_B_Processing_Storage": {
        "path": "storage/secure_processing_tmp",
        "retention_days": 1,
        "allow_auto_delete": True,
        "description": "Temporary OCR crops, intermediate tensors, and forensic heatmaps.",
    },
    "Zone_C_Research_Datasets": {
        "path": "data/interim/document_processing/ground_truth_annotations",
        "retention_days": 1825,
        "allow_auto_delete": False,
        "description": "Approved research annotations and de-identified splits.",
    },
}

_FORBIDDEN_LOG_KEYS = {"password", "token", "secret", "encryption_key", "raw_ocr_text"}


def can_delete_zone_artifact(zone_name: str, age_days: float) -> bool:
    policy = DATA_ZONES.get(zone_name)
    if not policy or not policy["allow_auto_delete"]:
        return False
    return age_days >= float(policy["retention_days"])


def log_security_event(
    log_path: Path,
    event_type: str,
    actor_role: str,
    outcome: str,
    resource: str = "",
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    safe_details: Dict[str, Any] = {}
    for k, v in (details or {}).items():
        if k.lower() in _FORBIDDEN_LOG_KEYS:
            safe_details[k] = "[REDACTED_SECRET]"
        elif isinstance(v, str):
            safe_details[k] = mask_sensitive_text(v)
        else:
            safe_details[k] = v

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "event_type": event_type,
        "actor_role": actor_role,
        "outcome": outcome,
        "resource": resource,
        "details": safe_details,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record
