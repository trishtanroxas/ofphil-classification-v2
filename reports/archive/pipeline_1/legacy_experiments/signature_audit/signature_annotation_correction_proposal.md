# Signature Annotation Correction Proposal (Non-Destructive)

**Status:** Proposal Only — Original `text_detection_annotations.csv` has **NOT** been modified.

## 17 Identified Non-Signature Boxes (`NOT_A_SIGNATURE`)

| Current `label_name` | Count | Issue | Proposed `box_type` Correction |
|---|---:|---|---|
| `signatory_name` | 10 | Printed/handwritten name of signatory matched `sign` substring / `SIGNATURE` | `FORM_SECTION` or `HANDWRITTEN_ENTRY` |
| `surname` | 4 | Patient surname tagged as `SIGNATURE` | `HANDWRITTEN_ENTRY` |
| `barangay_seal` | 1 | Official seal tagged as `SIGNATURE` | `STAMP_OR_SEAL` |
| `designation` | 1 | Official title/designation tagged as `SIGNATURE` | `FORM_SECTION` |
| `patient_name` | 1 | Patient name tagged as `SIGNATURE` | `HANDWRITTEN_ENTRY` |

**Action:** Apply these 17 `box_type` reclassifications in a future approved annotation cleanup pass (with backup) so Mask R-CNN and any future signature pipeline do not train on printed text or seals.
