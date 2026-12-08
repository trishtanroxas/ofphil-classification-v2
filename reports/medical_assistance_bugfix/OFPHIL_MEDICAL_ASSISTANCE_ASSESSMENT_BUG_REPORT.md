# OFPHIL Medical Assistance Assessment Resume/Persistence Bug Report
**Date**: 2026-12-08  
**Component**: MSW Unified Patient Dossier (`frontend/src/app/(caseworker)/patients/[patient_id]/page.tsx`) & Assessment Service (`backend/app/services/assessment_service.py`)

## Summary
Medical Assistance referrals showing **Assessment in Progress** in the MSW Unified Patient Dossier displayed **Start Assessment** instead of **Resume Assessment**, preventing users from resuming the existing persisted assessment cleanly.

## Impact
- Users could not directly resume existing in-progress or pending-review assessments from the Medical Assistance referral card.
- Case/identifier mismatches (`referral_id`, `referral_number`, `charity_case_no`/`encounter_no`, `assessment_id`) or non-draft active statuses (`PENDING_MSW_REVIEW`, `RETURNED_FOR_REVISION`, `IN_PROGRESS`) caused fallback to **Start Assessment**.
