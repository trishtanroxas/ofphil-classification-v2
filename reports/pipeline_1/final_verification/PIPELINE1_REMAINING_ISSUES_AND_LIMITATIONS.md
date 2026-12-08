# Pipeline 1 — Remaining Issues & Limitations

1. **Stage 4B False Positive on `ind_a_001.jpeg` (`0.3084 >= 0.15`):** Legitimate model false positive under the high-recall `0.15` threshold.
2. **Stage 4C Experimental Scope:** `signature`, `logo`, and `stamp` RF models remain experimental; `seal` (single-class) and `dry_seal` (0 masks) remain unsupported.
3. **OCR Fallback:** EasyOCR remains configured as a CPU fallback in `document_authenticity_service.py` when `venv_paddle` is unavailable; TrOCR checkpoint is registered but not actively invoked in the primary printed flow.
4. **Browser E2E:** Full Playwright browser E2E testing requires starting the frontend server (`npm run dev`) alongside the backend.
