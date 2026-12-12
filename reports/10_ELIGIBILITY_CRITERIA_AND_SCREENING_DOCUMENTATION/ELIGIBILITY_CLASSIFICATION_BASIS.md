# Basis of Eligible and Ineligible Classification (244 Corroborated Records)

## 1. Original 503 → 313 → 244 Selection & Label Provenance
1. **Original Authentic Extract:** `503` patient records (`charity-patient.csv`).
2. **Exclusion of Administrative `status`:** Operational `status` (`FIRST-TIME`, `PROMISSORY`, `PENDING`, `MAX`, `APPROVED`, `DISAPPROVED`) and its deterministic `eligibility` mapping were **completely excluded** from predictors and target derivation. Legacy `310`-record and `415`-record cohorts were replaced because they relied on `status`.
3. **Independent Institutional Corroboration (`313` rows):** `227` records with actual `approved_financial_assistance > 0` PHP disbursed (and no conflicting disapproval text) + `86` records with explicit MSW disapproval remarks (`NOT QUALIFIED FOR CHARITY`, `DISAPPROVED DUE TO`, `APPLICATION DISAPPROVED`, `PATIENT INELIGIBLE FOR CHARITY`). `190` uncorroborated/ambiguous records were excluded.
4. **Final 244-Record Cohort (`243` Unique Patients):** Top `244` corroborated records by 16-feature completeness (`159` `ELIGIBLE` [65.16%] + `85` `INELIGIBLE` [34.84%]). Researcher confirmed beneficiary records underwent MSW validation; formal written MSW sign-off certificate remains pending.
