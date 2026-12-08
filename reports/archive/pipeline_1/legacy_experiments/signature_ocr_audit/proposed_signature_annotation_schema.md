# Proposed Standardized Signature, Seal, Stamp & OCR Annotation Schema

## 1. Core Design Principle: Three Orthogonal Axes

Never encode **signatory role**, **visual object type**, and **document authenticity** into a single label:
1. **Object / Modality (`box_type`):** `SIGNATURE`, `STAMP_OR_SEAL`, `THUMBMARK`, `LOGO`, `TEXT_PRINTED`, `TEXT_HANDWRITTEN`
2. **Semantic Role (`label_name`):** Unified role-specific class name (identical across authentic and synthetic documents)
3. **Authenticity (`source_domain`):** Separate document-level attribute (`authentic` vs. `synthetic`, with provenance metadata)

---

## 2. Proposed Schema Table

| Recommended `label_name` | `box_type` (Object vs. Text) | Definition | What to Annotate | What NOT to Annotate | Authentic & Synthetic Usage | OCR Transcription Required? |
|---|---|---|---|---|---|---|
| `patient_signature` | `SIGNATURE` (Object) | Handwritten signature of the patient, applicant, or beneficiary | Actual handwritten ink/digital signature strokes of the patient/applicant | Printed name below the line, blank signature lines, official signatures | Identical label for both authentic & synthetic | **No** (leave empty `""`; never `[signature]`) |
| `barangay_signature` | `SIGNATURE` (Object) | Handwritten signature of a barangay official (Captain, Kagawad, Secretary, authorized signatory) | Handwritten signature strokes of the barangay official | Printed official name/title, barangay dry seal or ink stamp, patient signature | Identical label for both authentic & synthetic | **No** (leave empty `""`) |
| `med_cert_signature` | `SIGNATURE` (Object) | Handwritten signature of the attending physician / doctor on a medical certificate | Doctor's handwritten signature strokes | Printed doctor name, PRC/PTR license numbers, hospital stamp | Identical label for both authentic & synthetic | **No** (leave empty `""`) |
| `id_signature` | `SIGNATURE` (Object) | Handwritten signature of the ID holder printed/inscribed on a Government ID | ID holder's signature region on the ID card | Issuing agency official's signature on the ID (use `official_signature`), printed name | Identical label for both authentic & synthetic | **No** (leave empty `""`) |
| `official_signature` | `SIGNATURE` (Object) | Fallback for non-barangay, non-physician official signatures (e.g., evaluator, agency head on IDs) | Handwritten signature of an institutional/government official not covered above | Patient, barangay, physician, or ID holder signatures | Identical label for both authentic & synthetic | **No** (leave empty `""`) |
| `barangay_seal` | `STAMP_OR_SEAL` (Object) | Official barangay dry seal or ink stamp | Circular/rectangular barangay seal or stamp boundary | Barangay official's handwritten signature (do not merge) | Identical label for both authentic & synthetic | **No** (empty `""`; if readable text inside stamp is needed, add a separate `TEXT_PRINTED` box) |
| `hospital_stamp` | `STAMP_OR_SEAL` (Object) | Official hospital, clinic, or physician ink stamp | Stamp boundary | Physician's handwritten signature | Identical label for both authentic & synthetic | **No** (empty `""`; separate `TEXT_PRINTED` box only if readable text is required) |
| `thumbmark` | `THUMBMARK` (Object) | Inked fingerprint / thumbmark | Thumbmark impression box | Handwritten signatures | Identical label for both authentic & synthetic | **No** (empty `""`) |
| `signatory_name` | `TEXT_PRINTED` / `TEXT_HANDWRITTEN` (Text) | Printed or handwritten name of an official signatory (e.g., Barangay Captain) | Readable name text below/beside signature | Signature strokes | Identical label for both authentic & synthetic | **Yes** (exact readable text) |
| `doctor_name` | `TEXT_PRINTED` / `TEXT_HANDWRITTEN` (Text) | Printed or handwritten name of the attending physician | Readable doctor name/credentials | Doctor's signature strokes | Identical label for both authentic & synthetic | **Yes** (exact readable text) |
| `patient_name` | `TEXT_PRINTED` / `TEXT_HANDWRITTEN` (Text) | Printed or handwritten name of the patient/applicant | Readable patient name | Patient's signature strokes | Identical label for both authentic & synthetic | **Yes** (exact readable text) |

---

## 3. Rules for Multi-Signature Documents & OCR Placeholders

1. **One Bounding Box per Signature:** Never merge a patient signature and an official signature into one box. Each receives its own role-specific `label_name`.
2. **Zero Bracketed Placeholders in OCR Training Data:** Remove `[SIGNATURE]`, `[signature]`, `[stamp]`, `[SEAL]`, `[seal]`, `[thumbmark]`, and `[THUMBMARK]` from `ground_truth_transcription` (set to empty `""` and `is_ocr_target=False`).
3. **Unreadable Text:** Genuine text regions that are illegible should be flagged via a dedicated boolean/status column (`is_unreadable=True`), never via free-form bracketed text in `ground_truth_transcription`.
