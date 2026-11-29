"""
Role-Based Access Control (RBAC) & Path Traversal Protection for OFPHIL Pipeline 1.
Uses existing application roles: Admin, MSW, Patient.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Set

ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "Admin": {
        "raw_document:read", "raw_document:write",
        "forensic_output:read", "checkpoint:read", "checkpoint:write",
        "human_review:write", "audit_log:read", "pipeline:execute",
    },
    "MSW": {
        "raw_document:read", "forensic_output:read",
        "human_review:write", "pipeline:execute",
    },
    "Patient": {
        "raw_document:upload_own",
    },
}


class AccessDeniedError(PermissionError):
    """Raised when a role lacks permission or a path traversal is detected."""


def authorize(role: str, permission: str) -> bool:
    allowed = ROLE_PERMISSIONS.get(role, set())
    if permission not in allowed:
        raise AccessDeniedError(f"Role '{role}' is not authorized for '{permission}'.")
    return True


def safe_resolve_under(base_dir: Path, target: Path | str) -> Path:
    base_resolved = base_dir.resolve()
    candidate = Path(target)
    if not candidate.is_absolute():
        candidate = base_resolved / candidate
    resolved = candidate.resolve()
    if resolved != base_resolved and base_resolved not in resolved.parents:
        raise AccessDeniedError(f"Path traversal blocked: '{target}' escapes '{base_resolved}'.")
    return resolved
