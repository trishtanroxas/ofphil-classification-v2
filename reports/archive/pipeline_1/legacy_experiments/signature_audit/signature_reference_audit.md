# Genuine Signature Reference Data Audit

**Date:** 2026-11-30  
**Mode:** Non-destructive audit (original certificates, annotations, and datasets untouched; no model training started)  
**Diagnostic Crops Directory (Restricted Zone B):** `storage/secure_processing_tmp/signature_reference_audit_crops/`  
**Full Inventory:** `experiments/reports/pipeline_1/signature_audit/signature_reference_inventory.csv`

---

## 1. Extracted Certificate Signature Inventory

- **Total candidate signature crops extracted:** **267**
- **Unique certificate files:** **167**
  - `certificate_of_indigency`: **190** crops
  - `medical_certificate`: **77** crops
- **Document-Level Authenticity Status:**
  - `AUTHENTIC` (`VERIFIED`): **141** crops
  - `SYNTHETIC_MANIPULATED` (`VERIFIED`): **126** crops *(synthetic documents, not real-world skilled/unskilled signature forgeries)*

## 2. Signatory Role Breakdown

| Signatory Role | Crop Count | Source `label_name` Breakdown |
|---|---:|---|
| `ISSUER_OR_OFFICIAL` | 199 | `barangay_signature` (182), `signatory_name` (10), `signatory_sign` (6), `designation` (1) |
| `DOCTOR_OR_CLINICIAN` | 62 | `doctor_signature` (62) |
| `UNSPECIFIED` | 5 | `surname` (4), `barangay_seal` (1) *(misclassified `box_type=SIGNATURE`)* |
| `APPLICANT_OR_PATIENT` | 1 | `patient_name` (1) *(misclassified `box_type=SIGNATURE`)* |

## 3. Signatory Identity & Forged Specimen Findings

- **Reliably identified signatories (`signatory_id`):** **0** — Existing annotation records do not store a verified person-level signatory identifier. Grouping signatures without verified signatory identity would risk pairing different individuals as genuine matches, which is strictly prohibited.
- **Multiple genuine specimens per identified signatory:** **0** verified groups.
- **Independently verified questioned/forged signature samples:** **0** real-world forged signature specimens.
- **Annotation hygiene note:** 17 crops matched `box_type=SIGNATURE` or `sign` in `label_name` but represent printed text/seals (`signatory_name`, `surname`, `patient_name`, `barangay_seal`, `designation`) and must be filtered out before any future signature dataset curation.
