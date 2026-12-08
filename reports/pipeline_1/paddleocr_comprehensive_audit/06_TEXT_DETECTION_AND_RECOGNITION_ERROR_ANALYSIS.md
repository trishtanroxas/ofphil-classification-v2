# Text Detection vs. Recognition Error Analysis
**Status**: **VERIFIED**
- **Why previous end-to-end runtime OCR appeared weak**:
  1. `venv312` cuDNN DLL conflict (`WinError 127`) and `PP-OCRv5_server_det` PIR error (`pd_op3.cc:24692`) previously forced silent fallback to EasyOCR.
  2. Now fixed via isolated `venv_paddle` bridge explicitly using `PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec` (verified on `ind_a_002.jpeg`: `61` lines, `1,184` chars, `0.9737` mean recognition confidence).
  3. Layout-aware reading order (`reconstruct_layout_aware_reading_order`) now separates `[Sidebar]` from main body.
- **Top Handwritten Character Errors (`paddleocr_handwritten_v1_metrics.json`)**:
```json
[
  {
    "char": "a",
    "count": 33
  },
  {
    "char": " ",
    "count": 31
  },
  {
    "char": "o",
    "count": 27
  },
  {
    "char": "e",
    "count": 26
  },
  {
    "char": "2",
    "count": 24
  },
  {
    "char": "t",
    "count": 22
  },
  {
    "char": "i",
    "count": 19
  },
  {
    "char": "r",
    "count": 18
  },
  {
    "char": "n",
    "count": 17
  },
  {
    "char": ",",
    "count": 15
  }
]
```
