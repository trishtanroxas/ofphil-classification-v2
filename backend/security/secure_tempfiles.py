"""
Controlled Secure Temporary File Manager (Zone B — Processing Storage).
Uses unpredictable filenames, prevents path traversal, and cleans up automatically.
"""
from __future__ import annotations

import secrets
import shutil
from pathlib import Path
from typing import Optional


class SecureTempWorkspace:
    """Context manager creating an isolated temporary workspace under Zone B."""

    def __init__(self, base_dir: Path, retain_for_audit: bool = False):
        self.base_dir = base_dir
        self.retain_for_audit = retain_for_audit
        self.workspace_dir: Optional[Path] = None

    def __enter__(self) -> Path:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        token = secrets.token_hex(12)
        self.workspace_dir = self.base_dir / f"proc_{token}"
        self.workspace_dir.mkdir(parents=True, exist_ok=False)
        return self.workspace_dir

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.workspace_dir and self.workspace_dir.exists() and not self.retain_for_audit:
            shutil.rmtree(self.workspace_dir, ignore_errors=True)
