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


FULL_DOC_WORKER_CODE = r"""
import json, os, sys, time
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"
req = json.loads(sys.stdin.read())
t0 = time.perf_counter()
from paddleocr import PaddleOCR
import paddle
dev = "gpu:0" if paddle.is_compiled_with_cuda() else "cpu"
try:
    ocr = PaddleOCR(
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        device=dev,
        enable_mkldnn=False,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )
except TypeError:
    ocr = PaddleOCR(use_angle_cls=True, lang="en")
res = ocr.predict(req["image_path"]) if hasattr(ocr, "predict") else ocr.ocr(req["image_path"])
detections = []
if res:
    for page in res:
        if isinstance(page, dict) or hasattr(page, "get"):
            texts = page.get("rec_texts") or []
            scores = page.get("rec_scores") or []
            polys = page.get("dt_polys") or page.get("rec_polys") or []
            for i, txt in enumerate(texts):
                if txt and str(txt).strip():
                    conf = float(scores[i]) if i < len(scores) else 0.0
                    poly = polys[i].tolist() if i < len(polys) and hasattr(polys[i], "tolist") else (polys[i] if i < len(polys) else [[0, i * 20], [100, i * 20], [100, i * 20 + 15], [0, i * 20 + 15]])
                    detections.append({"poly": poly, "text": str(txt), "conf": round(conf, 4)})
        elif isinstance(page, list):
            for line in page:
                if isinstance(line, (list, tuple)) and len(line) >= 2:
                    poly, pair = line[0], line[1]
                    if isinstance(pair, (list, tuple)) and len(pair) >= 2 and str(pair[0]).strip():
                        detections.append({"poly": poly, "text": str(pair[0]), "conf": round(float(pair[1]), 4)})
print(json.dumps({
    "status": "ok",
    "engine": "PaddleOCR",
    "detections": detections,
    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
}))
"""


def _preprocess_for_ocr_non_destructive(img_bgr):
    """Non-destructive OpenCV preprocessing for small/low-contrast documents (never mutates original)."""
    import cv2
    import numpy as np

    out = img_bgr.copy()
    h, w = out.shape[:2]
    min_side = min(h, w)
    if min_side < 800:
        scale = min(2.0, 1000.0 / float(max(1, min_side)))
        out = cv2.resize(out, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
    # Gentle CLAHE on LAB L-channel only if contrast is low
    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    if float(np.std(l_ch)) < 42.0:
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        l_ch = clahe.apply(l_ch)
        out = cv2.cvtColor(cv2.merge((l_ch, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
    return out


def run_paddleocr_full_document(img_bgr, timeout_sec: int = 90) -> dict:
    """Run full-document PaddleOCR inside isolated venv_paddle with secure temp cleanup."""
    import tempfile
    import cv2

    if not VENV_PADDLE_PY.is_file():
        return {"status": "error", "error": "venv_paddle python executable not found."}

    tmp_path = None
    t0 = time.perf_counter()
    try:
        ocr_img = _preprocess_for_ocr_non_destructive(img_bgr)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tmp_path = Path(tf.name)
        if not cv2.imwrite(str(tmp_path), ocr_img):
            return {"status": "error", "error": "Failed to encode temporary image for PaddleOCR."}
        payload = json.dumps({"image_path": str(tmp_path)})
        proc = subprocess.run(
            [str(VENV_PADDLE_PY), "-c", FULL_DOC_WORKER_CODE],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        if proc.returncode != 0:
            return {"status": "error", "error": (proc.stderr or "").strip()[-300:]}
        for line in reversed(proc.stdout.splitlines()):
            if line.strip().startswith("{"):
                out = json.loads(line.strip())
                out["total_bridge_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
                return out
        return {"status": "error", "error": "No JSON output from venv_paddle full-document worker."}
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": f"PaddleOCR full-document worker timed out after {timeout_sec}s."}
    except Exception as exc:
        return {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass
