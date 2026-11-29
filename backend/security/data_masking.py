"""
Patient Data Privacy & Sensitive Information Masking for Logs & Diagnostics.
Prevents raw OCR text, phone numbers, emails, IDs, and currency amounts from leaking into logs.
"""
from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?63|0)\d{9,10}")
_ID_NUM_RE = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}(?:[-\s]?\d{4})?\b")
_PHP_RE = re.compile(r"(?:PHP|Php|₱)\s?[\d,]+(?:\.\d{2})?")


def mask_sensitive_text(text: str) -> str:
    if not text:
        return ""
    masked = _EMAIL_RE.sub("[MASKED_EMAIL]", text)
    masked = _PHONE_RE.sub("[MASKED_PHONE]", masked)
    masked = _ID_NUM_RE.sub("[MASKED_ID]", masked)
    masked = _PHP_RE.sub("[MASKED_AMOUNT]", masked)
    return masked


def redact_ocr_for_log(raw_ocr_text: str) -> str:
    """Never emit raw OCR text to ordinary application logs; log length summary only."""
    return f"[OCR_REDACTED chars={len(raw_ocr_text or '')}]"
