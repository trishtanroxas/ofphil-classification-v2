# Module C — Document Structural Consistency Prototype

- **Implementation:** `experiments/scripts/pipeline_1_document_processing/structural_consistency/structural_analyzer.py`
- **Approach:** Deterministic multi-template reference registry supporting multiple legitimate layout variations across all 5 document categories (`government_id`, `medical_certificate`, `certificate_of_indigency`, `electricity_bill`, `water_bill`).
- **Inputs:** `document_category`, `image_width`, `image_height`, Stage 2 `ocr_fields`, and Stage 3 `localized_elements`.
- **Outputs:** `structural_status` (`STRUCTURALLY_CONSISTENT`, `NEEDS_STRUCTURAL_REVIEW`, `INCONCLUSIVE`), `matched_template_id`, `matched_variation`, `missing_required_fields`, `misaligned_fields`, and explainable `findings`.
- **Safety Boundary:** Structural mismatches and missing OCR fields are advisory only and never constitute standalone proof of forgery.
