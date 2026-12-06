# OFPHIL — Master Interview Dataset Validation Report (`interview-qna-dataset.csv`)

- **Structure Verified:** `1,500` records × `63` columns, `150` unique `patient_group_id`s (`750` PRE / `750` POST), `500` English / `500` Filipino / `500` Taglish, `train = 1,050` / `validation = 240` / `test = 210`.
- **Usable Non-Blank Pairs for SBERT:** **`1388`** (`112` blank `encoded_response` rows must be routed to missing-response validation prior to SBERT).
- **Provenance & Annotation Status:** `100%` synthetic research scenarios (`FICTIONAL_RESEARCH_SCENARIO`), rule-generated labels (`SCENARIO_RULE`, `UNREVIEWED_RULE_LABEL`, `0/1,500` expert-reviewed).
- **Leakage Status:** `0` patient-group overlap across splits; `0` contradictory labels on identical `(Q, R)` pairs; `0` cross-split exact `(Q, R)` template overlaps disclosed.
