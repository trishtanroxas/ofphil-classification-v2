"""
SHA-256 File Integrity & Checkpoint Verification for OFPHIL Pipeline 1.
Note: SHA-256 provides integrity & provenance verification, NOT encryption.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sha256(path: Path, expected_hash: str) -> Dict[str, object]:
    actual = compute_sha256(path)
    matched = actual.lower() == expected_hash.strip().lower()
    return {
        "path": str(path),
        "expected_sha256": expected_hash.strip().lower(),
        "actual_sha256": actual,
        "integrity_verified": matched,
    }
