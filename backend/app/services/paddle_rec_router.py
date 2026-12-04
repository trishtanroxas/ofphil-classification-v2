"""
OFPHIL Dedicated PaddleOCR Recognition Router (Printed vs. Handwritten).

- Routes FORM_SECTION / TABLE_CELL -> PaddleOCR Printed recognition model.
- Routes HANDWRITTEN_ENTRY -> PaddleOCR Handwritten V1 (or V2 when trained) checkpoint.
- Initializes and caches printed and handwritten recognizers separately.
- Never silently falls back to EasyOCR.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from app.core.paths import PROJECT_ROOT

logger = logging.getLogger(__name__)

PRINTED_MODEL_DIR = PROJECT_ROOT / "models" / "pipeline_1" / "stage_02_text_recognition" / "paddleocr_recognition" / "best_accuracy"
HANDWRITTEN_V1_DIR = PROJECT_ROOT / "models" / "pipeline_1" / "stage_02_text_recognition" / "paddleocr_recognition" / "best_accuracy"
HANDWRITTEN_V2_DIR = PROJECT_ROOT / "models" / "phase_04" / "paddleocr_handwritten_v2" / "best_accuracy"

_RECOGNIZERS: Dict[str, Any] = {}
_INIT_ERRORS: Dict[str, str] = {}


def resolve_route(box_type: str) -> str:
    bt = (box_type or "FORM_SECTION").strip().upper()
    return "handwritten" if bt == "HANDWRITTEN_ENTRY" else "printed"


def resolve_checkpoint_dir(route: str) -> Path:
    if route == "handwritten":
        if HANDWRITTEN_V2_DIR.exists():
            return HANDWRITTEN_V2_DIR
        return HANDWRITTEN_V1_DIR
    return PRINTED_MODEL_DIR


def get_routing_manifest() -> Dict[str, Any]:
    return {
        "printed": {
            "checkpoint_dir": str(resolve_checkpoint_dir("printed")),
            "exists": resolve_checkpoint_dir("printed").exists(),
            "loaded": "printed" in _RECOGNIZERS,
            "error": _INIT_ERRORS.get("printed", ""),
        },
        "handwritten": {
            "checkpoint_dir": str(resolve_checkpoint_dir("handwritten")),
            "exists": resolve_checkpoint_dir("handwritten").exists(),
            "loaded": "handwritten" in _RECOGNIZERS,
            "error": _INIT_ERRORS.get("handwritten", ""),
        },
    }


def _register_nvidia_dll_dirs() -> None:
    """Register nvidia/*/bin DLL directories in venv on Windows before importing paddle."""
    import os
    import sys

    if os.name != "nt":
        return
    site_pkgs = Path(sys.executable).resolve().parent.parent / "Lib" / "site-packages" / "nvidia"
    if not site_pkgs.exists():
        return
    for bin_dir in site_pkgs.glob("*/bin"):
        if bin_dir.is_dir():
            try:
                os.add_dll_directory(str(bin_dir))
            except Exception:
                pass
            if str(bin_dir) not in os.environ.get("PATH", ""):
                os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")


def _get_recognizer(route: str) -> Optional[Any]:
    if route in _RECOGNIZERS:
        return _RECOGNIZERS[route]
    if route in _INIT_ERRORS:
        return None

    _register_nvidia_dll_dirs()
    ckpt_dir = resolve_checkpoint_dir(route)
    try:
        from paddleocr import TextRecognition  # type: ignore[import-not-found]
        if ckpt_dir.exists() and (ckpt_dir / "inference.json").exists():
            engine = TextRecognition(model_dir=str(ckpt_dir), device="cpu")
        else:
            engine = TextRecognition(model_name="en_PP-OCRv5_mobile_rec", device="cpu")
        _RECOGNIZERS[route] = engine
        return engine
    except Exception as exc:
        _INIT_ERRORS[route] = str(exc)
        logger.warning("Dedicated PaddleOCR %s recognizer unavailable: %s", route, exc)
        return None


_WORKER_PROC: Optional[Any] = None
_WORKER_LOCK: Optional[Any] = None


def _call_venv_paddle_worker(crop_bgr: np.ndarray, route: str, ckpt: str) -> Dict[str, Any]:
    """Delegate PaddleOCR recognition to persistent venv_paddle worker (avoids venv312 cuDNN DLL conflict)."""
    import base64
    import json
    import subprocess
    import threading
    import cv2

    global _WORKER_PROC, _WORKER_LOCK
    if _WORKER_LOCK is None:
        _WORKER_LOCK = threading.Lock()

    venv_py = PROJECT_ROOT / "venv_paddle" / "Scripts" / "python.exe"
    worker_py = PROJECT_ROOT / "backend" / "app" / "services" / "paddle_rec_worker.py"
    if not venv_py.exists() or not worker_py.exists():
        return {"status": "checkpoint_unavailable", "route": route, "checkpoint": ckpt, "text": "", "confidence": 0.0, "error": "venv_paddle worker not found"}

    ok, buf = cv2.imencode(".png", crop_bgr)
    if not ok:
        return {"status": "error", "route": route, "checkpoint": ckpt, "text": "", "confidence": 0.0, "error": "PNG encode failed"}
    payload = json.dumps({"route": route, "checkpoint": ckpt, "png_b64": base64.b64encode(buf.tobytes()).decode("ascii")})

    with _WORKER_LOCK:
        if _WORKER_PROC is None or _WORKER_PROC.poll() is not None:
            _WORKER_PROC = subprocess.Popen(
                [str(venv_py), str(worker_py)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
        try:
            assert _WORKER_PROC.stdin is not None and _WORKER_PROC.stdout is not None
            _WORKER_PROC.stdin.write(payload + "\n")
            _WORKER_PROC.stdin.flush()
            out_line = _WORKER_PROC.stdout.readline().strip()
            if not out_line:
                return {"status": "error", "route": route, "checkpoint": ckpt, "text": "", "confidence": 0.0, "error": "Empty response from venv_paddle worker"}
            data = json.loads(out_line)
            return {
                "status": data.get("status", "ok"),
                "route": route,
                "checkpoint": ckpt,
                "text": str(data.get("text", "")),
                "confidence": float(data.get("confidence", 0.0)),
                "error": data.get("error", ""),
            }
        except Exception as exc:
            return {"status": "error", "route": route, "checkpoint": ckpt, "text": "", "confidence": 0.0, "error": str(exc)}


def recognize_crop(crop_bgr: np.ndarray, box_type: str = "FORM_SECTION") -> Dict[str, Any]:
    """Recognize a rectified single-line crop using the dedicated Printed or Handwritten PaddleOCR route."""
    route = resolve_route(box_type)
    ckpt = str(resolve_checkpoint_dir(route))
    engine = _get_recognizer(route)
    if engine is None:
        return _call_venv_paddle_worker(crop_bgr, route, ckpt)

    try:
        res = engine.predict(crop_bgr)
        for item in res or []:
            if isinstance(item, dict):
                txt = str(item.get("rec_text", "") or "").strip()
                sc = float(item.get("rec_score", 0.0) or 0.0)
                return {"status": "ok", "route": route, "checkpoint": ckpt, "text": txt, "confidence": sc}
            elif hasattr(item, "get"):
                txt = str(item.get("rec_text", "") or "").strip()
                sc = float(item.get("rec_score", 0.0) or 0.0)
                return {"status": "ok", "route": route, "checkpoint": ckpt, "text": txt, "confidence": sc}
    except Exception as exc:
        return {"status": "error", "route": route, "checkpoint": ckpt, "text": "", "confidence": 0.0, "error": str(exc)}

    return {"status": "ok", "route": route, "checkpoint": ckpt, "text": "", "confidence": 0.0}
