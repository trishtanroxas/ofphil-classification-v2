# OFPHIL Medical Assistance Assessment Root Cause Analysis
**Date**: 2026-12-08  

## Confirmed Root Causes
1. **Frontend Incomplete Status & Identifier Matching (`patients/[patient_id]/page.tsx`, lines 1688–1725)**:
   - Matched assessments only via case-sensitive `a.referral_id === ref.id || a.patient_id === ref.patient_id`, ignoring `ref.assessment_id`, `ref.referral_number`, and `ref.charity_case_no` (`a.encounter_no`).
   - Only treated `DRAFT` and `ASSESSMENT_IN_PROGRESS` as resumable (`isDraft`), causing any existing assessment in `PENDING_MSW_REVIEW`, `PENDING_DOCUMENT_REVIEW`, `RETURNED_FOR_REVISION`, or lowercase `assessment_in_progress`/`in_progress` to fall through to **Start Assessment**.
2. **Backend Case-Sensitive Lookup & Narrow Dedup Check (`assessment_service.py`, lines 91–139)**:
   - `list_assessments()` performed case-sensitive exact matching and did not match `encounter_no` (`MSW_FA_*`).
   - `create_assessment()` only deduplicated `DRAFT`, `ASSESSMENT_IN_PROGRESS`, and `RETURNED_FOR_REVISION` (case-sensitive), leaving `PENDING_MSW_REVIEW` / `PENDING_DOCUMENT_REVIEW` / `IN_PROGRESS` unguarded against duplicate creation.

## Existing Storage Audit (`storage/assessments_store.json`)
- Found **38** persisted assessment records, including active in-progress/pending records (`asmt-d4b4a5efdd` [`ASSESSMENT_IN_PROGRESS`], `asmt-4167899534` [`PENDING_MSW_REVIEW`], `asmt-3ba3094520` [`PENDING_MSW_REVIEW`], `asmt-5c26def868` [`DRAFT`]).
- No data repair or destructive modification of existing records was required.
