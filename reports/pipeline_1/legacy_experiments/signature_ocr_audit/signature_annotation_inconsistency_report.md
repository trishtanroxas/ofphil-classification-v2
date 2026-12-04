# Signature Annotation & OCR Transcription Inconsistency Report

**Primary Audited Source:** `data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv` (`9,975` rows, `59` distinct `label_name` classes, `7` `box_type` values).  
**Mode:** Read-only audit. Zero files, labels, or transcriptions were modified.

---

## 1. Key Structural Inconsistencies Discovered

### 1.1 Fragmented & Overlapping Signature Classes
Five distinct `label_name` classes are currently used for handwritten signatures, with major semantic overlap and missing role coverage:

| Existing `label_name` | Count | Docs | Authentic | Synthetic | Primary Issue |
|---|---:|---:|---:|---:|---|
| `signatory_sign` | 536 | 186 | 335 | 201 | Generic catch-all mixing patient, official, and ID signatures; also contains `2` `[thumbmark]` rows |
| `barangay_signature` | 161 | 111 | 80 | 81 | Overlaps with `signatory_sign` on Certificates of Indigency |
| `signature` | 84 | 84 | **0** | **84** | **100% synthetic-only class** — leaks domain authenticity via label convention; `21` empty, `31` `[signature]`, `32` noisy OCR strings (e.g., `{`, `1 S`) |
| `doctor_signature` | 60 | 50 | 34 | 26 | Role-specific, but lacks a parallel `patient_signature` or `id_signature` class |
| `evaluator_signature` | 1 | 1 | 1 | 0 | Singleton class (`n=1`) |

- **Missing Roles:** Neither `patient_signature` nor `id_signature` exists as a distinct `label_name` in the current CSV — those regions are folded into `signatory_sign`, `signature`, or mislabeled as `patient_name` (`5` rows of `patient_name` have `[signature]` as their transcription).
- **Name vs. Signature Confusion:** `signatory_name` (`94`), `doctor_name` (`66`), `patient_name` (`186`), and `full_name` (`58`) are text fields, not signature objects, yet `5` `patient_name` annotations actually point to signatures (`[signature]`).

### 1.2 Authentic vs. Synthetic Annotation Bias (Leakage Risk)
- `signature` (`84/84`) and `logo` (`110/110`) appear **exclusively on synthetic documents**.
- Placeholder casing is also domain-skewed: uppercase `[SIGNATURE]` (`387`) and `[SEAL]` (`43`) appear predominantly on authentic documents, whereas lowercase `[signature]` (`370`) and `[stamp]`/`[seal]` appear predominantly on synthetic documents.
- **Risk:** Downstream models trained on these labels or transcriptions could learn authenticity shortcuts from annotation conventions rather than visual evidence.

### 1.3 OCR Placeholder Pollution (`932` Rows)
`932` rows in `ground_truth_transcription` contain bracketed non-text object placeholders instead of readable text:
- `[SIGNATURE]` (`387`) + `[signature]` (`370`) = **`757` rows**
- `[stamp]` (`82`) + `[SEAL]` (`43`) + `[seal]` (`27`) = **`152` rows** (`hospital_stamp` mixes `[stamp]` and `[SEAL]`; `barangay_seal` mixes `[seal]`, `[SEAL]`, and `[stamp]`)
- `[thumbmark]` (`10`) + `[THUMBMARK]` (`7`) = **`17` rows** (`2` mislabeled under `signatory_sign`)
- Other bracketed tokens (e.g., `[CHECKMARK]` in `remarks`): **`6` rows**

Treating `[signature]` or `[stamp]` as OCR ground-truth text corrupts TrOCR training and inflates CER/WER metrics.

### 1.4 Multi-Signature Documents (`210` Documents)
- Out of `419` documents containing at least one signature annotation, **`210` (`50.1%`) contain `>= 2` signature annotations** (detailed in `multi_signature_document_audit.csv`).
- Many multi-signature documents assign the identical generic label `signatory_sign` to both the patient/applicant and the issuing official, making role-level verification impossible without semantic separation.
