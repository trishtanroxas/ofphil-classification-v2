"""
Persistent venv_paddle stdin/stdout JSON-lines worker for PaddleOCR TextRecognition.
Loads printed and handwritten recognizers once and serves crop recognition requests
from the FastAPI backend without venv312 cuDNN DLL conflicts.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from paddleocr import TextRecognition  # type: ignore[import-not-found]

ENGINES = {}


def get_engine(route: str, ckpt_dir: str):
    if route in ENGINES:
        return ENGINES[route]
    p = Path(ckpt_dir)
    if ckpt_dir and p.exists() and (p / "inference.json").exists():
        eng = TextRecognition(model_dir=str(p))
    else:
        eng = TextRecognition(model_name="en_PP-OCRv5_mobile_rec")
    ENGINES[route] = eng
    return eng


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            route = req.get("route", "printed")
            ckpt = req.get("checkpoint", "")
            b64 = req.get("png_b64", "")
            raw = base64.b64decode(b64)
            arr = np.frombuffer(raw, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None:
                resp = {"status": "error", "text": "", "confidence": 0.0, "error": "Failed to decode crop PNG"}
            else:
                eng = get_engine(route, ckpt)
                res = eng.predict(img)
                txt, sc = "", 0.0
                for item in res or []:
                    if isinstance(item, dict) or hasattr(item, "get"):
                        txt = str(item.get("rec_text", "") or "").strip()
                        sc = float(item.get("rec_score", 0.0) or 0.0)
                        break
                resp = {"status": "ok", "text": txt, "confidence": sc}
        except Exception as exc:
            resp = {"status": "error", "text": "", "confidence": 0.0, "error": str(exc)}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
