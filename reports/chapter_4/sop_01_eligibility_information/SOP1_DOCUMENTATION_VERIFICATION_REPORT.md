# OFPHIL — Chapter 4 SOP 1, Section F: Eligibility Documentation and Certification Verification Report

**Audit Mode:** Read-only verification from locked manifests and authentic structured patient records.  
**Primary Source Files Verified:**
- `data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv` ($N = 1,254$ document images)
- `data/processed/tabular/ofphil_authentic_patients.csv` ($N = 119$ authentic patients)
- `reports/pipeline_2/stage_04_eligibility_classification/eligibility_classification/ablation_24_vs_23_results.json` (23-predictor schema verification)

---

## 1. Pipeline 1 Supporting Document Dataset Verification (ResNet-50 Final V3)

Actual class names confirmed from `manifest_final_v2_balanced_locked.csv`:
- `0`: `government_id` (`504` total: `221` Authentic, `283` Synthetic; `358` train, `71` val, `75` test)
- `1`: `certificate_of_indigency` (`197` total: `100` Authentic, `97` Synthetic; `133` train, `31` val, `33` test)
- `2`: `electricity_bill` (`180` total: `100` Authentic, `80` Synthetic; `139` train, `21` val, `20` test)
- `3`: `water_bill` (`174` total: `74` Authentic, `100` Synthetic; `107` train, `19` val, `48` test)
- `4`: `medical_certificate` (`199` total: `100` Authentic, `99` Synthetic; `141` train, `29` val, `29` test)

- **Totals:** `1,254` images (`595` Authentic [47.45%], `659` Synthetic [52.55%]); `878` train (`719` after class-balanced `s1_balanced_train_keep` subsampling of `government_id`), `171` val, `205` test.

---

## 2. Reconciliation of Pipeline 1 (5 Image Classes) vs. Pipeline 2 (7 Availability Indicators)

1. **Consolidation of Utility Bills:** Pipeline 1 separates `electricity_bill` and `water_bill` as distinct visual classes for layout/OCR/authenticity modeling, whereas Pipeline 2 consolidates both into a single structured intake indicator (`utility_bill_document`).
2. **Medical Certificates vs. Medical Records:** Pipeline 1 processes `medical_certificate` images, which correspond conceptually to a subset of Pipeline 2's `medical_record_diagnosis_treatment_plan` indicator.
3. **Structured-Only Indicators (Not Processed in Pipeline 1):** `proof_of_income_employment`, `referral_letter`, and `philhealth_document` exist **exclusively** as structured intake availability indicators in Pipeline 2 (`ofphil_authentic_patients.csv`); no corresponding document image classes were collected or processed in Pipeline 1.
4. **Target Leakage Assessment:** All seven document availability indicators record whether a document was submitted during initial social-worker intake **prior** to eligibility determination. None encode post-decision approval status; however, `certificate_of_indigency` submission may correlate strongly with socioeconomic need (domain signal, not post-hoc leakage).
5. **Unresolved Discrepancy / Note:** `ofphil_authentic_patients.csv` also contains an additional column `payslip_document` (`Present: 10, Absent: 75, Unknown: 34`) which is **excluded** from the 23-predictor schema (subsumed conceptually by `proof_of_income_employment`).

---

## 3. Recommendation for Presenting Section F of SOP 1
Present Section F in two clearly demarcated subsections with explicit denominators:
1. **Digitized Supporting Document Corpus (Pipeline 1, $N = 1,254$ images):** Use Table 4.x (Dataset Distribution) and `figure_4_x_supporting_document_distribution_300dpi.png` to document the 5 visual classes and their authentic/synthetic balance.
2. **Structured Document Availability Indicators (Pipeline 2, $N = 119$ authentic patients):** Use Table 4.x (Availability Indicators) and Table 4.x (Feature Mapping) to explain the 5-to-7 architectural mapping and explicitly distinguish *intake availability* from *visual authenticity verification*.
