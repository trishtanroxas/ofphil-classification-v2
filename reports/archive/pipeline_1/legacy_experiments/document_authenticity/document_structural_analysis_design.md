# Module C — Document Structural Consistency Analysis Design

**Template Inventory CSV:** `experiments/reports/pipeline_1/document_authenticity/document_reference_template_inventory.csv`

## Scope
Uses deterministic computer vision and rule-based validation over Stage 2 OCR boxes and Stage 3 Mask R-CNN detections:
- **Layout & Geometry:** Margins, relative element bounding-box proportions, signature/stamp/photo placement zones.
- **Cross-Field Consistency:** Validating extracted dates, names, license/PRC formats, and issuing institution fields.
- **Multi-Template Requirement:** All 5 document categories (`certificate_of_indigency`: 60 auth, `medical_certificate`: 27 auth, `government_id`: 82 auth, `electricity_bill`: 38 auth, `water_bill`: 28 auth) exhibit legitimate institutional variations; never rely on a single rigid template or flag layout differences alone as counterfeit.
