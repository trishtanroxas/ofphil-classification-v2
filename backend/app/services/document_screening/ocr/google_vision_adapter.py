"""
Optional Google Cloud Vision API (DOCUMENT_TEXT_DETECTION) Adapter for OFPHIL Pipeline 1.

Security & Privacy Policy:
- Disabled by default (`GOOGLE_CLOUD_VISION_ENABLED=false`).
- Must NEVER be called on confidential beneficiary records without explicit institutional
  authorization and backend-configured credentials (`GOOGLE_APPLICATION_CREDENTIALS` or
  `GOOGLE_CLOUD_VISION_API_KEY`).
- Never exposes API keys or credentials to frontend code, Git, logs, or public files.
- Enforces strict timeout, retry cap, and per-process quota guard.
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

import cv2
import numpy as np


class GoogleCloudVisionAdapter:
    """Optional cloud OCR adapter for difficult handwritten/printed regions."""

    def __init__(
        self,
        timeout_sec: float = 12.0,
        max_retries: int = 2,
        max_calls_per_session: int = 100,
    ) -> None:
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self.max_calls_per_session = max_calls_per_session
        self._calls_used = 0

    def is_enabled(self) -> bool:
        return os.environ.get("GOOGLE_CLOUD_VISION_ENABLED", "false").strip().lower() in {"1", "true", "yes"}

    def is_configured(self) -> bool:
        if not self.is_enabled():
            return False
        has_api_key = bool(os.environ.get("GOOGLE_CLOUD_VISION_API_KEY", "").strip())
        creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        has_sa = bool(creds_path and os.path.isfile(creds_path))
        return has_api_key or has_sa

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self.is_enabled(),
            "configured": self.is_configured(),
            "calls_used": self._calls_used,
            "max_calls_per_session": self.max_calls_per_session,
        }

    def recognize_region(self, img_bgr: np.ndarray) -> Dict[str, Any]:
        """Run DOCUMENT_TEXT_DETECTION on a BGR crop. Returns normalized OCR payload."""
        if not self.is_enabled():
            return {"status": "disabled", "engine": "GoogleCloudVision", "text": "", "blocks": []}
        if not self.is_configured():
            return {"status": "unconfigured", "engine": "GoogleCloudVision", "text": "", "blocks": []}
        if self._calls_used >= self.max_calls_per_session:
            return {"status": "quota_exceeded", "engine": "GoogleCloudVision", "text": "", "blocks": []}

        api_key = os.environ.get("GOOGLE_CLOUD_VISION_API_KEY", "").strip()
        if not api_key:
            return {
                "status": "service_account_sdk_required",
                "engine": "GoogleCloudVision",
                "text": "",
                "blocks": [],
                "detail": "Install google-cloud-vision for service-account JSON auth or set GOOGLE_CLOUD_VISION_API_KEY.",
            }

        ok, buf = cv2.imencode(".jpg", img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
        if not ok:
            return {"status": "encode_error", "engine": "GoogleCloudVision", "text": "", "blocks": []}

        b64_img = base64.b64encode(buf.tobytes()).decode("ascii")
        payload = json.dumps({
            "requests": [
                {
                    "image": {"content": b64_img},
                    "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
                }
            ]
        }).encode("utf-8")

        url = f"https://vision.googleapis.com/v1/images:annotate?key={api_key}"
        t0 = time.perf_counter()
        last_err: Optional[str] = None

        for attempt in range(self.max_retries + 1):
            try:
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                self._calls_used += 1
                first = (body.get("responses") or [{}])[0]
                full_text = (first.get("fullTextAnnotation") or {}).get("text", "")
                blocks: List[Dict[str, Any]] = []
                for page in (first.get("fullTextAnnotation") or {}).get("pages", []):
                    for block in page.get("blocks", []):
                        verts = (block.get("boundingBox") or {}).get("vertices", [])
                        blocks.append({
                            "confidence": block.get("confidence"),
                            "vertices": verts,
                        })
                return {
                    "status": "ok",
                    "engine": "GoogleCloudVision",
                    "text": full_text.strip(),
                    "blocks": blocks,
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = type(exc).__name__
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))

        return {
            "status": "error",
            "engine": "GoogleCloudVision",
            "text": "",
            "blocks": [],
            "error": last_err or "request_failed",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }


google_vision_adapter = GoogleCloudVisionAdapter()
