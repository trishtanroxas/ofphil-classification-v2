"""Subprocess bridge connecting venv312 backend to dedicated venv_paddle OCR worker."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VENV_PADDLE_PY = ROOT / "venv_paddle/Scripts/python.exe"
WORKER_CODE = r"""
import json, random, sys, time
from pathlib import Path
import numpy as np, paddle

req = json.loads(sys.stdin.read())
ROOT = Path(req["root"])
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/stage_02_text_recognition/paddleocr_printed"))
import train_eval_paddleocr_printed_v2 as v2
import train_eval_paddleocr_printed_final as fin

paddle.set_device("gpu:0" if paddle.is_compiled_with_cuda() else "cpu")
chars, _ = v2.load_char_dict(v2.DICT_PATH)
model = v2.build_ppocrv5_en_model(len(chars))
ckpt = ROOT / (
    "experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_final/best_model.pdparams"
    if req["mode"] == "printed"
    else "experiments/checkpoints/pipeline_1/paddleocr_handwritten_v1/best_model.pdparams"
)
t0 = time.perf_counter()
model.set_state_dict(paddle.load(str(ckpt)))
model.eval()
img = v2.preprocess_crop(Path(req["image_path"]), 640, False, random.Random(42))
x = paddle.to_tensor(img[None, ...], dtype="float32")
with paddle.no_grad():
    logits = fin.forward_raw_ctc_logits(model, x)
pred = v2.ctc_greedy_decode(logits.numpy(), chars)[0]
print(json.dumps({
    "status": "ok",
    "mode": req["mode"],
    "checkpoint": ckpt.relative_to(ROOT).as_posix(),
    "prediction": pred,
    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
}))
"""


def run_paddleocr_crop(image_path: Path, mode: str = "printed", timeout_sec: int = 45) -> dict:
    if mode not in ("printed", "handwritten"):
        return {"status": "error", "error": f"Unsupported OCR mode: {mode}"}
    if not VENV_PADDLE_PY.is_file():
        return {"status": "error", "error": f"venv_paddle python not found at {VENV_PADDLE_PY}"}
    payload = json.dumps({"root": str(ROOT), "image_path": str(image_path), "mode": mode})
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [str(VENV_PADDLE_PY), "-c", WORKER_CODE],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        if proc.returncode != 0:
            return {"status": "error", "error": proc.stderr.strip()[-300:]}
        for line in reversed(proc.stdout.splitlines()):
            if line.strip().startswith("{"):
                out = json.loads(line.strip())
                out["total_bridge_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
                return out
        return {"status": "error", "error": "No JSON output from paddle worker"}
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": f"PaddleOCR worker timed out after {timeout_sec}s"}
