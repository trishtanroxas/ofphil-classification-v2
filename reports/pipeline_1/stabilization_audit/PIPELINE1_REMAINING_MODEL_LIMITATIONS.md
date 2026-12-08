# Pipeline 1 — Remaining Model Limitations

1. Stage 4C RF (`signature`, `logo`, `stamp`) remains experimental; `seal` (single-class) and `dry_seal` (0 masks) remain unsupported.
2. PaddleOCR runs via `venv_paddle` subprocess bridge (`paddleocr_bridge.py`); `document_authenticity_service.py` still retains EasyOCR as a CPU fallback when `venv_paddle` is unavailable.
3. Digital forensic heatmaps (ELA/Laplacian/Edge) are exploratory visual indicators and must not be treated as calibrated forgery probabilities.
