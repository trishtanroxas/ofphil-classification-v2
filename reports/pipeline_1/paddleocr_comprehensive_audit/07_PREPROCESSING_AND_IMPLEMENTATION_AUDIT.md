# PaddleOCR Preprocessing & Implementation Audit
**Status**: **VERIFIED**
- **Runtime Bridge**: `backend/app/services/paddleocr_bridge.py` executes `PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec` in isolated `venv_paddle` (`paddlepaddle==3.0.0`, `paddleocr==3.7.0`, `paddlex==3.7.2`, GPU `gpu:0`, `enable_mkldnn=False`).
- **Non-Destructive Preprocessing**: Controlled upscaling for small images (`< 800 px`) + gentle LAB CLAHE only on low-contrast images (`std(L) < 42`), preserving original uploaded bytes for Stage 4A/4B/4C.
- **Fallback**: EasyOCR retained strictly as internal fallback; actual executed engine recorded in internal logs and hidden from standard UI.
