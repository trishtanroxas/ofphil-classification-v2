# Pipeline 1 — YOLO11n Annotation Recovery Report (V1 → V2)

- **Root Cause of V1 Discrepancy**: V1 only read `document_elements_manifest.csv` (`68` boxes) instead of `text_detection_annotations.csv` (`14,128` rows).
- **V1 Matched Boxes**: `68` (`SEAL: 57, SIGNATURE: 6, THUMBMARK: 5, LOGO: 0`)
- **V2 Recovered 3-Class Boxes**: **`1369`** across **`540`** unique images (`446` source groups)
  - `SIGNATURE`: **`685`** boxes (394 images)
  - `SEAL_OR_STAMP` (`SEAL` + `STAMP` + `STAMP_OR_SEAL`): **`413`** boxes (269 images)
  - `LOGO`: **`271`** boxes (217 images)
- **Excluded `THUMBMARK` boxes**: `23` (excluded from 3-class YOLO11n dataset, preserved in raw CSV)
- **Unmatched legacy/non-physical boxes**: `310`
