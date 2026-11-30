# Document Template Comparison Results (Module C)

Controlled validation tests (`backend/tests/test_phase3_modules_c_and_d.py`) verified multi-template matching without touching the held-out test set:

| Test Scenario | Matched Template | Status | Result |
|---|---|---|---|
| Hospital Portrait Medical Certificate | `med_cert_hospital_letterhead_v1` | `STRUCTURALLY_CONSISTENT` | **PASS** |
| Clinic Half-Sheet Landscape Medical Certificate | `med_cert_clinic_halfsheet_v1` | `STRUCTURALLY_CONSISTENT` | **PASS** |
| Electric Cooperative Thermal Receipt | `elec_bill_coop_thermal_v1` | `STRUCTURALLY_CONSISTENT` | **PASS** |
| Certificate of Indigency (0 OCR fields) | `None` | `INCONCLUSIVE` | **PASS** |
| Certificate of Indigency (missing signature) | `indigency_barangay_standard_v1` | `NEEDS_STRUCTURAL_REVIEW` | **PASS** |
