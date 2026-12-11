# Stage 4C Category Routing Verification
- Supported (`signature`, `logo`, `stamp`): `EXPERIMENTAL_PREDICTION_OK`
- Unsupported (`ink_seal`, `dry_seal`, `SEAL_OR_STAMP`): `UNSUPPORTED_CATEGORY`
- Mean Auto-vs-Annotated Mask IoU (10 logos): `0.6834`


---

## Government-Issued ID Stage 4C Repair Addendum (2026-12-08)

- **Root Cause**: `document_authenticity_service.py` previously only checked for the presence of a Stage 4C `.joblib` file and reported `"status": "LOADED"` with `elements_inspected` equal to total localized elements, without executing Random Forest inference on localized element crops.
- **Fix**:
  - Added RF bundle caching and `evaluate_document_elements(...)` in `backend/app/services/stage4c_auto_inference_service.py` to execute actual 12-feature morphological extraction and category-specific RF `predict_proba` on localized `signature`, `logo`, and `stamp` crops.
  - Explicitly distinguished `elements_localized`, `elements_evaluated`, and `elements_unsupported` (e.g., ambiguous `SEAL_OR_STAMP`) in the persisted `stage4c_result`.
  - Updated `_run_information_validation` in `document_authenticity_service.py` so Government ID subtypes (`Driver's License`, `PhilID/ePhilID`, `Passport`, `UMID`) are recognized as consistent with `government_id` and are not flagged for missing non-applicable elements (such as wet stamps/seals).
- **Verification**: Confirmed by `test_stage4c_distinguishes_localized_vs_evaluated` in `tests/test_pipeline1_gov_id_regression.py` (PASSED).
