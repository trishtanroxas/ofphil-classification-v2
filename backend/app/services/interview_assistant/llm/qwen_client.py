"""
Qwen3-4B-Instruct-2507 Ollama HTTP Client (Pipeline 2 — Transformer Architecture).

Connects to the local Ollama HTTP API (/api/tags and /api/chat).
Zero mocked or static scaffold responses: if Ollama is unreachable or the exact
model is not pulled, reports MODEL_NOT_AVAILABLE / INFERENCE_FAILED honestly.

CRITICAL SAFETY RESTRICTIONS:
- Does NOT determine charity eligibility.
- Does NOT approve or reject applicants.
- Does NOT diagnose medical conditions or interpret inconsistency as dishonesty.
- Never logs sensitive patient PII.
"""
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from app.shared.logging.logger import get_logger

logger = get_logger("QwenInterviewClient")

DEFAULT_OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
DEFAULT_QWEN_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:4b-instruct-2507")

SYSTEM_PROMPT = (
    "You are a polite, empathetic Medical Social Work intake interview assistant for OFPHIL in the Philippines. "
    "You assist with structured patient interviews in English or Filipino/Tagalog: extracting household, income, "
    "and living arrangement information, identifying missing fields, noting cross-field discrepancies neutrally "
    "(never assuming dishonesty), and formulating respectful clarification questions. "
    "You MUST NEVER compute charity eligibility, approve or reject an applicant, or diagnose medical conditions."
)


class QwenInterviewClient:
    """Real Ollama HTTP API client for Qwen3-4B-Instruct-2507."""

    def __init__(
        self,
        endpoint_url: Optional[str] = None,
        model_tag: Optional[str] = None,
        timeout_seconds: int = 120,
    ) -> None:
        self.endpoint_url = (endpoint_url or DEFAULT_OLLAMA_HOST).rstrip("/")
        self.model_tag = model_tag or DEFAULT_QWEN_MODEL
        self.timeout_seconds = timeout_seconds

    def check_availability(self) -> Dict[str, Any]:
        """Checks Ollama daemon connectivity and whether the exact configured Qwen3 model is available."""
        t0 = time.perf_counter()
        url = f"{self.endpoint_url}/api/tags"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name", "") for m in body.get("models", []) if isinstance(m, dict)]
            exact_match = any(
                m == self.model_tag or m.startswith(f"{self.model_tag}:")
                for m in models
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            if exact_match:
                return {
                    "status": "LOADED",
                    "connected": True,
                    "endpoint": self.endpoint_url,
                    "model_tag": self.model_tag,
                    "installed_models": models,
                    "latency_ms": elapsed_ms,
                    "error": None,
                }
            return {
                "status": "MODEL_NOT_AVAILABLE",
                "connected": True,
                "endpoint": self.endpoint_url,
                "model_tag": self.model_tag,
                "installed_models": models,
                "latency_ms": elapsed_ms,
                "error": f"Ollama is running, but required model '{self.model_tag}' is not installed.",
            }
        except Exception as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "status": "MODEL_NOT_AVAILABLE",
                "connected": False,
                "endpoint": self.endpoint_url,
                "model_tag": self.model_tag,
                "installed_models": [],
                "latency_ms": elapsed_ms,
                "error": f"Cannot reach Ollama at {self.endpoint_url} ({type(e).__name__}): {e}",
            }

    def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str = SYSTEM_PROMPT,
        json_format: bool = False,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        """Invokes Ollama /api/chat with multi-turn message history and structured error handling."""
        t0 = time.perf_counter()
        url = f"{self.endpoint_url}/api/chat"
        full_messages = [{"role": "system", "content": system_prompt}] + list(messages)
        payload: Dict[str, Any] = {
            "model": self.model_tag,
            "messages": full_messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if json_format:
            payload["format"] = "json"

        logger.info(f"Invoking Ollama /api/chat with model={self.model_tag}, turns={len(messages)}, json={json_format}")
        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw_resp = json.loads(resp.read().decode("utf-8"))
            content = (raw_resp.get("message") or {}).get("content", "")
            parsed_json = None
            if json_format and content:
                try:
                    parsed_json = json.loads(content)
                except json.JSONDecodeError:
                    parsed_json = None
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "status": "INFERENCE_SUCCESS",
                "model_tag": self.model_tag,
                "content": content,
                "parsed_json": parsed_json,
                "latency_ms": elapsed_ms,
                "error": None,
            }
        except urllib.error.URLError as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "status": "MODEL_NOT_AVAILABLE",
                "model_tag": self.model_tag,
                "content": None,
                "parsed_json": None,
                "latency_ms": elapsed_ms,
                "error": f"Ollama connection error: {e}",
            }
        except Exception as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "status": "INFERENCE_FAILED",
                "model_tag": self.model_tag,
                "content": None,
                "parsed_json": None,
                "latency_ms": elapsed_ms,
                "error": f"Qwen3 inference error ({type(e).__name__}): {e}",
            }

    def conduct_interview_turn(
        self,
        conversation_history: List[Dict[str, str]],
        patient_statement: str,
    ) -> Dict[str, Any]:
        """Runs a structured interview turn requesting JSON extraction, missing fields, and follow-up."""
        instruction = (
            "Respond ONLY with valid JSON containing keys: "
            "'extracted_fields' (object), 'missing_fields' (array of strings), "
            "'consistency_notes' (array of strings), and 'followup_question' (string in polite Filipino or English)."
        )
        messages = list(conversation_history) + [
            {"role": "user", "content": f"{patient_statement}\n\n{instruction}"}
        ]
        return self.chat(messages=messages, json_format=True, temperature=0.1)

    def generate_followup_question(self, dialogue_history: str, current_response: str) -> Dict[str, Any]:
        """Formulates a polite follow-up question via real Ollama inference (no static fallback)."""
        messages = [
            {
                "role": "user",
                "content": (
                    f"Prior dialogue:\n{dialogue_history}\n\n"
                    f"Latest patient response:\n{current_response}\n\n"
                    "Formulate one polite, concise clarification question in Filipino or English."
                ),
            }
        ]
        return self.chat(messages=messages, json_format=False, temperature=0.2)


qwen_interview_client = QwenInterviewClient()
