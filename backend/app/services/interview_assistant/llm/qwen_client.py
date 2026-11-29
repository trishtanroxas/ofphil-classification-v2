"""
Live Ollama Client for Qwen3-4B-Instruct-2507 (Pipeline 2 — LLM-Assisted Patient Interview).

CRITICAL SAFETY RESTRICTIONS:
  - Does NOT determine charity eligibility.
  - Does NOT approve or reject applicants.
  - Does NOT diagnose medical conditions or assign risk scores.
  - Never silently substitutes an unverified model.
  - Reports MODEL_NOT_AVAILABLE / OLLAMA_UNREACHABLE honestly if runtime is offline.
"""
import json
import os
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional

from app.shared.logging.logger import get_logger

logger = get_logger("QwenClient")

DEFAULT_OLLAMA_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
# Previous default before Option 1 approval: "qwen3:4b-instruct-2507"
DEFAULT_QWEN_MODEL = os.environ.get("QWEN_MODEL_TAG", "qwen3:4b-instruct-2507-q4_K_M")

SYSTEM_PROMPT = (
    "You are an intake interview assistant for the Ophthalmological Foundation of the Philippines (OFPHIL) "
    "Medical Social Work department. Help interview charity applicants politely in Filipino or English by "
    "clarifying household size, income sources, monthly expenses, and living arrangements. "
    "Never approve, reject, diagnose, or determine charity eligibility. Never invent patient information."
)


class QwenInterviewClient:
    """Real Ollama /api/chat client for Qwen3-4B-Instruct-2507 with availability verification."""

    def __init__(
        self,
        endpoint_url: Optional[str] = None,
        model_tag: Optional[str] = None,
        timeout_seconds: int = 30,
    ):
        self.endpoint_url = (endpoint_url or DEFAULT_OLLAMA_URL).rstrip("/")
        self.model_tag = model_tag or DEFAULT_QWEN_MODEL
        self.timeout_seconds = timeout_seconds

    def check_availability(self) -> Dict[str, Any]:
        """Verifies Ollama connectivity and whether the exact configured Qwen3 model is pulled."""
        try:
            req = urllib.request.Request(f"{self.endpoint_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name", "") for m in data.get("models", [])]
                exact_match = any(
                    m == self.model_tag or m.startswith(f"{self.model_tag}:")
                    for m in models
                )
                return {
                    "ollama_reachable": True,
                    "model_tag": self.model_tag,
                    "model_available": exact_match,
                    "installed_models": models,
                    "status": "READY" if exact_match else "MODEL_NOT_PULLED",
                }
        except Exception as exc:
            return {
                "ollama_reachable": False,
                "model_tag": self.model_tag,
                "model_available": False,
                "installed_models": [],
                "status": "OLLAMA_UNREACHABLE",
                "error": f"{type(exc).__name__}: {exc}",
            }

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        """Calls Ollama POST /api/chat with multi-turn messages."""
        avail = self.check_availability()
        if not avail["model_available"]:
            return {
                "status": avail["status"],
                "model_tag": self.model_tag,
                "content": None,
                "error": avail.get("error") or f"Model '{self.model_tag}' is not installed in Ollama.",
            }

        payload = {
            "model": self.model_tag,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            req = urllib.request.Request(
                f"{self.endpoint_url}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = (data.get("message") or {}).get("content", "").strip()
                return {
                    "status": "OK",
                    "model_tag": self.model_tag,
                    "content": content,
                    "eval_count": data.get("eval_count"),
                    "total_duration": data.get("total_duration"),
                }
        except Exception as exc:
            logger.warning(f"Ollama /api/chat failed: {exc}")
            return {
                "status": "INFERENCE_FAILED",
                "model_tag": self.model_tag,
                "content": None,
                "error": f"{type(exc).__name__}: {exc}",
            }

    def generate_followup_question(self, dialogue_history: str, current_response: str) -> str:
        """Generates a polite clinical intake follow-up via live Ollama /api/chat."""
        messages = [
            {"role": "user", "content": f"Dialogue history:\n{dialogue_history}\n\nLatest patient response:\n{current_response}\n\nFormulate one polite clarifying intake question in Filipino or English."}
        ]
        res = self.chat(messages)
        if res["status"] == "OK" and res["content"]:
            return res["content"]
        return f"[QWEN3 UNAVAILABLE — {res['status']}] {res.get('error', '')}".strip()
