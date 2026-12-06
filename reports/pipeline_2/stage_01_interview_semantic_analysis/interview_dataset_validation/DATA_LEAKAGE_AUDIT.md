# Interview Dataset Data & Feature Leakage Audit
- **Patient-Group Leakage:** **`0`** overlapping `patient_group_id`s across `train` (`105` groups, `1,050` rows), `validation` (`24` groups, `240` rows), and `test` (`21` groups, `210` rows) → **PASS**.
- **Exact Non-Blank (Q, R) Cross-Split Overlap:** `train vs val = 0`, `train vs test = 0` (due to standardized question prompts + short/template answers; monitor template generalization).
- **Contradictory Labels on Identical (Q, R):** `0` → **PASS**.
- **Prohibited Leakage Features (Strictly Excluded from Training):** `scoring_justification`, `expected_extraction`, `verification_status`, `split`, `patient_group_id`, `scenario_type`, `template_family`, `relevance_status`, `completeness_status`, `consistency_status`, `cross_field_status`, `clarification_status`, `validation_status`, `label_source`, `reviewer_label`.
- **Locked Test Partition SHA-256:** `a682ff590d7ded69e901cb0e693577ee936147f4a84788c70157a56b4e54a911`
