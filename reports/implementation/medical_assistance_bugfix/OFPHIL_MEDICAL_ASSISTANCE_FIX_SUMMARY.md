# OFPHIL Medical Assistance Assessment Fix Summary
**Date**: 2026-12-08  

## Exact Files Modified
1. `frontend/src/app/(caseworker)/patients/[patient_id]/page.tsx`:
   - Normalized identifier matching across `ref.assessment_id`, `ref.id`, `ref.referral_number`, `ref.charity_case_no` (`a.encounter_no`), and `ref.patient_id` (trimmed, case-insensitive).
   - Treated any existing non-terminal assessment (`!isCompleted`) as resumable, rendering **Resume Assessment** linked to `/assessment?patient_id=...&assessment_id=${asmt.id}&referral_id=${ref.id}`.
   - Reserved **Start Assessment** strictly for referrals with no existing assessment record.
2. `backend/app/services/assessment_service.py`:
   - Made `list_assessments()` case-insensitive and added `encounter_no` matching for `referral_id` queries.
   - Hardened `create_assessment()` deduplication to resume any existing non-terminal assessment (`DRAFT`, `ASSESSMENT_IN_PROGRESS`, `IN_PROGRESS`, `RETURNED_FOR_REVISION`, `PENDING_DOCUMENT_REVIEW`, `PENDING_MSW_REVIEW`) matching `referral_id`, `encounter_no`, or unlinked patient draft, preventing duplicate creation.
