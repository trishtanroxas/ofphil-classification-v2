# OFPHIL — Certificate of Indigency Automatic Polygon Reconstruction Report

- **Dataset Scope**: `authentic/certificate_of_indigency` (60 documents, 1,400 bounding boxes)
- **Completed**: 2026-12-04 12:02:35
- **Backup**: `text_detection_annotations_pre_poly_reconstruct_20261204_120215.csv`
- **Project PaddleOCR Recognition Directory**: `models/phase_04/paddleocr_recognition` (locked checkpoints untouched)
- **Unified Crop Extraction**: `polygon_crop_utils.warp_polygon_crop` (`cv2.getPerspectiveTransform` + `cv2.warpPerspective`)

## Reconstruction Statistics

| Metric | Count |
|---|---:|
| Total annotations processed | **1400** |
| Automatically refined 4-point polygons (`geometry_type="polygon"`) | **697** |
| Preserved clean rectangular text annotations (`geometry_type="rect"`) | **427** |
| Preserved non-text visual elements (`SEAL`, `SIGNATURE`, `LOGO`, `STAMP`, `THUMBMARK`) | **276** |
| Perspective-warped recognition crops re-exported | **679** |
| Failed reconstructions | **0** |
| Persisted polygons verified via `svc.get_boxes()` across all 60 docs | **697** |
| Final Printed recognition samples | **1042** |
| Final Handwritten recognition samples | **52** |

## Visual Comparison Preview
- `comparison_previews/polygon_reconstruction_before_after.png` (left: original rectangular crop, right: perspective-warped 4-point polygon crop)
