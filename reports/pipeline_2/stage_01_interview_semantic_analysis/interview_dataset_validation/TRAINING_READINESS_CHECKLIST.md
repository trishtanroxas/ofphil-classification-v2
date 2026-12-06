# Interview Dataset Training Readiness Checklist
- [x] `1,500` records & `150` patient scenario groups verified (`1,050 / 240 / 210` splits)
- [x] `0` cross-split `patient_group_id` overlap (`PASS`)
- [x] `0` contradictory labels on identical non-blank `(Q, R)` pairs (`PASS`)
- [x] All 5 assessment indicators follow allowed score ranges with `NaN` preserved for unassessable/N/A
- [x] Balanced multilingual coverage (`500` English / `500` Filipino / `500` Taglish)
- [x] PSA 2023 NCR reference (`37,711 / 12 = 3,142.583333`) verified
- [!] `112` blank responses scored `0` → must be excluded from SBERT semantic training and handled via missing-response rule
- [!] `verification_status = UNREVIEWED_RULE_LABEL` (`0` expert reviews) → disclose as provisional synthetic rule labels
