# Module A — Signature Reference Data Audit

**Date:** 2026-11-30  
**Inventory CSV:** `experiments/reports/pipeline_1/document_authenticity/signature_reference_inventory.csv`  
**Mode:** Read-only audit (no model training; no unredacted PII crops exposed).

## 1. Audited Signature Crop Counts (`668` Total on Disk)

| Source | Document Category | Signature Crops |
|---|---|---:|
| `AUTHENTIC` | `government_id` | 335 |
| `AUTHENTIC` | `certificate_of_indigency` | 90 |
| `AUTHENTIC` | `medical_certificate` | 39 |
| `AUTHENTIC` | `water_bill` | 1 |
| `SYNTHETIC_MANIPULATED` | `certificate_of_indigency` | 93 |
| `SYNTHETIC_MANIPULATED` | `government_id` | 84 |
| `SYNTHETIC_MANIPULATED` | `medical_certificate` | 26 |
| **Total** | | **668** |

## 2. Quality & Signatory Metadata Findings
- **Median Crop Dimensions:** `246 × 123` px | **Median Laplacian Sharpness:** `805.47`
- **Authentic crops with signatory name field on same doc:** `464 / 465`
- **Authentic crops with license/PRC field on same doc:** `32` (medical certificates)
- **Reference Group Statuses:** `LIMITED_REFERENCE_SAMPLES` (`464`), `IDENTITY_UNVERIFIED` (`204`), **`READY_FOR_VERIFICATION_EXPERIMENT` (`0`)**.
- **Readiness Verdict:** **NOT READY FOR TRAINING** — verified multi-specimen genuine clusters per uniquely identified signatory AND independently verified questioned-signature examples are not yet curated.
