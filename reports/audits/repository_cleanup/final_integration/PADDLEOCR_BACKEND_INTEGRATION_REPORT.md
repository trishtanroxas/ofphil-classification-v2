# PaddleOCR Backend Subprocess Integration Report

- **Bridge Implemented:** `backend/app/services/paddleocr_bridge.py` connects `venv312` to `venv_paddle/Scripts/python.exe` via structured JSON stdin/stdout with 45s timeout.
- **Printed Inference:** `status=ok`, `prediction='BAYVIEW EYE CARE'`, `bridge_latency=6869.21 ms`.
- **Handwritten Inference:** `status=ok`, `prediction='BAYVIEW EYE CARE'`, `bridge_latency=5720.47 ms`.
