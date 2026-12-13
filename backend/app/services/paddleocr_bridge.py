"""
Subprocess bridge connecting venv312 backend to dedicated venv_paddle OCR worker.

Stage 2 Frozen Dual-Branch Architecture:
  - Text Detection: Official pretrained PP-OCRv5_mobile_det (DBNet: PPLCNetV3 + RSEFPN + DBHead).
  - Script Routing: Per-crop non-training visual router (printed | handwritten | uncertain).
  - Stage 2A Printed Recognition: models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams
  - Stage 2B Handwritten Recognition: models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams
  - External Fallback: Google Cloud Vision strictly DISABLED (100% local execution).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_PADDLE_PY = (
    ROOT / "venv_paddle/Scripts/python.exe"
    if os.name == "nt"
    else ROOT / "venv_paddle/bin/python"
)
_CONFIGURED_PADDLE_PY = Path(os.environ.get("PADDLE_PYTHON_BIN", str(_DEFAULT_PADDLE_PY)))
VENV_PADDLE_PY = _CONFIGURED_PADDLE_PY if _CONFIGURED_PADDLE_PY.exists() else Path(sys.executable)

FROZEN_PRINTED_CKPT = "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams"
FROZEN_HANDWRITTEN_CKPT = "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams"
REC_ARCH_CONFIG = "configs/paddleocr_handwritten_v4_optimized.yaml"

WORKER_CODE = r"""
import json, sys, time
from pathlib import Path
import cv2, numpy as np, paddle, yaml

req = json.loads(sys.stdin.read())
ROOT = Path(req["root"])
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

from ppocr.modeling.architectures import build_model
from ppocr.postprocess import build_post_process

paddle.set_device("gpu:0" if paddle.is_compiled_with_cuda() else "cpu")
cfg = yaml.safe_load((ROOT / req["rec_cfg"]).read_text(encoding="utf-8"))
post_process = build_post_process(cfg["PostProcess"], cfg["Global"])
char_num = len(getattr(post_process, "character"))
cfg["Architecture"]["Head"]["out_channels_list"] = {
    "CTCLabelDecode": char_num,
    "SARLabelDecode": char_num + 2,
    "NRTRLabelDecode": char_num + 3,
}
model = build_model(cfg["Architecture"])
ckpt = ROOT / (req["printed_ckpt"] if req["mode"] == "printed" else req["handwritten_ckpt"])
t0 = time.perf_counter()
model.set_state_dict(paddle.load(str(ckpt)))
model.eval()

img = cv2.imread(req["image_path"])
if img is None:
    raise FileNotFoundError(req["image_path"])
h, w = img.shape[:2]
target_h, max_w = 48, 320
new_w = min(max_w, max(16, int(round(w * (target_h / float(max(1, h)))))))
resized = cv2.resize(img, (new_w, target_h), interpolation=cv2.INTER_LINEAR)
canvas = np.zeros((target_h, max_w, 3), dtype=np.float32)
canvas[:, :new_w, :] = (resized.astype(np.float32) / 255.0 - 0.5) / 0.5
x = paddle.to_tensor(canvas.transpose(2, 0, 1)[None, ...], dtype="float32")
with paddle.no_grad():
    out = model(x)
pred_txt, pred_conf = post_process(out)[0]
print(json.dumps({
    "status": "ok",
    "mode": req["mode"],
    "checkpoint": ckpt.relative_to(ROOT).as_posix(),
    "prediction": str(pred_txt),
    "confidence": round(float(pred_conf), 4),
    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
}))
"""


def run_paddleocr_crop(image_path: Path, mode: str = "printed", timeout_sec: int = 45) -> dict:
    if mode not in ("printed", "handwritten"):
        return {"status": "error", "error": f"Unsupported OCR mode: {mode}"}
    if not VENV_PADDLE_PY.is_file():
        return {"status": "error", "error": f"venv_paddle python not found at {VENV_PADDLE_PY}"}
    payload = json.dumps({
        "root": str(ROOT),
        "image_path": str(image_path),
        "mode": mode,
        "rec_cfg": REC_ARCH_CONFIG,
        "printed_ckpt": FROZEN_PRINTED_CKPT,
        "handwritten_ckpt": FROZEN_HANDWRITTEN_CKPT,
    })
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
from pathlib import Path
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"

req = json.loads(sys.stdin.read())
ROOT = Path(req["root"])
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))
sys.path.insert(0, str(ROOT / "backend"))

import cv2, numpy as np, paddle, yaml
from paddleocr import PaddleOCR
from ppocr.modeling.architectures import build_model
from ppocr.postprocess import build_post_process
from app.services.ocr_script_router import classify_text_crop_script

t0 = time.perf_counter()
dev = "gpu:0" if paddle.is_compiled_with_cuda() else "cpu"
paddle.set_device(dev)

# 1. Official Pretrained DBNet text detector (PP-OCRv5_mobile_det)
ocr_det = PaddleOCR(
    text_detection_model_name="PP-OCRv5_mobile_det",
    text_recognition_model_name="en_PP-OCRv5_mobile_rec",
    device=dev,
    enable_mkldnn=False,
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
)
det_t0 = time.perf_counter()
res = ocr_det.predict(req["image_path"]) if hasattr(ocr_det, "predict") else ocr_det.ocr(req["image_path"])
det_ms = round((time.perf_counter() - det_t0) * 1000.0, 2)

# 2. Load frozen Stage 2A (Printed V4) & Stage 2B (Handwritten Official) recognizers
cfg = yaml.safe_load((ROOT / req["rec_cfg"]).read_text(encoding="utf-8"))
post_process = build_post_process(cfg["PostProcess"], cfg["Global"])
char_num = len(getattr(post_process, "character"))
cfg["Architecture"]["Head"]["out_channels_list"] = {
    "CTCLabelDecode": char_num,
    "SARLabelDecode": char_num + 2,
    "NRTRLabelDecode": char_num + 3,
}

def load_rec(ckpt_rel: str):
    m = build_model(cfg["Architecture"])
    m.set_state_dict(paddle.load(str(ROOT / ckpt_rel)))
    m.eval()
    return m

rec_printed = load_rec(req["printed_ckpt"])
rec_handwritten = load_rec(req["handwritten_ckpt"])

def recognize_crop(model, crop_bgr):
    h, w = crop_bgr.shape[:2]
    target_h, max_w = 48, 320
    new_w = min(max_w, max(16, int(round(w * (target_h / float(max(1, h)))))))
    resized = cv2.resize(crop_bgr, (new_w, target_h), interpolation=cv2.INTER_LINEAR)
    canvas = np.zeros((target_h, max_w, 3), dtype=np.float32)
    canvas[:, :new_w, :] = (resized.astype(np.float32) / 255.0 - 0.5) / 0.5
    x = paddle.to_tensor(canvas.transpose(2, 0, 1)[None, ...], dtype="float32")
    with paddle.no_grad():
        out = model(x)
    txt, conf = post_process(out)[0]
    return str(txt), round(float(conf), 4)

img_bgr = cv2.imread(req["image_path"])
img_h, img_w = img_bgr.shape[:2]
detections = []
if res:
    for page in res:
        polys = []
        if isinstance(page, dict) or hasattr(page, "get"):
            polys = page.get("dt_polys") or page.get("rec_polys") or []
        elif isinstance(page, list):
            polys = [line[0] for line in page if isinstance(line, (list, tuple)) and len(line) >= 1]
        for poly_raw in polys:
            poly = poly_raw.tolist() if hasattr(poly_raw, "tolist") else poly_raw
            pts = np.asarray(poly, dtype=np.float32).reshape(-1, 2)
            x1 = max(0, int(np.floor(pts[:, 0].min())))
            y1 = max(0, int(np.floor(pts[:, 1].min())))
            x2 = min(img_w, int(np.ceil(pts[:, 0].max())))
            y2 = min(img_h, int(np.ceil(pts[:, 1].max())))
            if x2 - x1 < 4 or y2 - y1 < 4:
                continue
            crop = img_bgr[y1:y2, x1:x2]
            route = classify_text_crop_script(crop)
            branch = route["route_branch"]
            txt, conf = recognize_crop(rec_printed if branch == "printed" else rec_handwritten, crop)
            if txt.strip():
                detections.append({
                    "poly": poly,
                    "text": txt,
                    "conf": conf,
                    "script_type": route["script_type"],
                    "route_branch": branch,
                    "uncertain": route["uncertain"],
                })

print(json.dumps({
    "status": "ok",
    "engine": "PaddleOCR_DBNet_DualBranch_Frozen",
    "detector": "PP-OCRv5_mobile_det",
    "printed_checkpoint": req["printed_ckpt"],
    "handwritten_checkpoint": req["handwritten_ckpt"],
    "google_cloud_vision_enabled": False,
    "det_latency_ms": det_ms,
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
    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    if float(np.std(l_ch)) < 42.0:
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        l_ch = clahe.apply(l_ch)
        out = cv2.cvtColor(cv2.merge((l_ch, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
    return out


def run_paddleocr_full_document(img_bgr, timeout_sec: int = 120) -> dict:
    """Run full-document DBNet + Frozen Dual-Branch PaddleOCR inside isolated venv_paddle."""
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
        payload = json.dumps({
            "root": str(ROOT),
            "image_path": str(tmp_path),
            "rec_cfg": REC_ARCH_CONFIG,
            "printed_ckpt": FROZEN_PRINTED_CKPT,
            "handwritten_ckpt": FROZEN_HANDWRITTEN_CKPT,
        })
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
