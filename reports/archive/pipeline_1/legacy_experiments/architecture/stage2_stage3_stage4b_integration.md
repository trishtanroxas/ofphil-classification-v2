# Stage 2 & Stage 3 -> Stage 4B Integration Design

Implemented in `experiments/models/pipeline_1_document_processing/forgery_detection/inference.py` (`extract_stage4b_regions`):
- Accepts original supporting document + optional Stage 2 OCR boxes + optional Stage 3 Mask R-CNN signature/stamp detections.
- Produces EXIF-aligned full-document input plus safe, coordinate-mapped region crops with provenance metadata and zero raw OCR text in debug outputs.
- **Training Restriction:** Full-document classification is the primary training objective. Document-level synthetic labels are NEVER blindly propagated to individual crops.
