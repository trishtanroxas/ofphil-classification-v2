"""
Pipeline 2 — Qwen3-4B-Instruct-2507 (Ollama) Interview Inference CLI.
Reuses backend/app/services/interview_assistant/llm/qwen_client.py.

Usage:
  python experiments/scripts/pipeline_2_interview_llm/interview_inference/run_qwen_interview.py --check-only
  python experiments/scripts/pipeline_2_interview_llm/interview_inference/run_qwen_interview.py --prompt "Magandang araw po..."
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
sys.path.insert(0, str(ROOT / "backend"))

from app.services.interview_assistant.llm.qwen_client import QwenInterviewClient  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline 2 Qwen3-4B Interview Inference CLI")
    parser.add_argument("--check-only", action="store_true", help="Check Ollama connectivity and model tag availability")
    parser.add_argument("--prompt", type=str, default="", help="Patient message to send to Qwen3-4B")
    parser.add_argument("--temperature", type=float, default=0.2)
    args = parser.parse_args()

    client = QwenInterviewClient()
    if args.check_only or not args.prompt:
        print(json.dumps(client.check_availability(), indent=2))
        return

    res = client.chat([{"role": "user", "content": args.prompt}], temperature=args.temperature)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
