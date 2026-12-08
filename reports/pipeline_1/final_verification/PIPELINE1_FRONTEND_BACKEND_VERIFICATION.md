# Pipeline 1 — Frontend & Backend Verification (Playwright Executed)

- **Playwright Headless Browser (`msedge`) Executed:** YES — 4 routes tested (`/` , `/login-msw`, `/documents`, `/prototype-demo`), 0 page errors, 4 screenshots saved in `PIPELINE1_BROWSER_TEST_EVIDENCE/`.
- **OCR Engine Name Sanitization:** `EasyOCR`, `TrOCR`, and `PP-OCRv6` hidden from standard user-facing UI (`ocr_engine_name_leaked = False` across all tested routes); `FullDocumentReviewWorkspace.tsx` updated to `Document Information Extraction`.
- **Authenticated Upload & Persistence E2E:** `PARTIALLY VERIFIED` (requires authorized MSW test credentials to complete authenticated upload → save → refresh → reopen flow; authentication was NOT bypassed).
- **`storage/documents_registry.json` Inspection:** `14` entries (kept out of commits to avoid committing test/patient records).
