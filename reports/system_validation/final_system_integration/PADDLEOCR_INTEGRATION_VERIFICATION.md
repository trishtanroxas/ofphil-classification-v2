# PaddleOCR Backend Integration Verification
- Printed: `{'status': 'ok', 'mode': 'printed', 'checkpoint': 'experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_final/best_model.pdparams', 'prediction': 'BAYVIEW EYE CARE', 'latency_ms': 641.81, 'total_bridge_ms': 5697.37}`
- Handwritten: `{'status': 'ok', 'mode': 'handwritten', 'checkpoint': 'experiments/checkpoints/pipeline_1/paddleocr_handwritten_v1/best_model.pdparams', 'prediction': '1u/vs', 'latency_ms': 634.09, 'total_bridge_ms': 5432.7}`


---

## OCR Engine Configuration & Frontend Simplification Addendum (2026-12-08)

### Backend OCR Engine Audit
- **Primary Engine**: PaddleOCR remains the primary OCR engine for Pipeline 1 (supporting printed and handwritten text recognition).
- **EasyOCR**: Verified as an active runtime fallback inside `DocumentAuthenticityService._run_paddle_ocr()` when in-process `paddleocr` is unavailable or raises an exception. Preserved intact.
- **TrOCR**: Verified as a registered legacy checkpoint check (`resolve_trocr_checkpoint()`) rather than an active runtime fallback in `DocumentAuthenticityService`; preserved as `REGISTERED_LEGACY` / `MODEL_NOT_CONFIGURED` in internal metadata without removing checkpoints or dependencies.
- **Diagnostic Logging & Honesty**: Updated `DocumentAuthenticityService` to log actual executed OCR engine, `fallback_used` flag, status, confidence, and latency in internal logs, and to never label a fallback-generated or failed OCR result as `PaddleOCR`.

### Frontend OCR Presentation Simplification
- Removed `EasyOCR`, `TrOCR`, `PP-OCRv6`, `engine_used`, and `trocr_status` technical details from user-facing views (`DocumentAuthenticityModal.tsx`, `documents/page.tsx`, `prototype-demo/page.tsx`).
- Standardized user-facing headings to **Document Information Extraction** while displaying extracted text, structured fields, extraction status, confidence, and failure messages synchronized directly with backend `ocr_result`.
