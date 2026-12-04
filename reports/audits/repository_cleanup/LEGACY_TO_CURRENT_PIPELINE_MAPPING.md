# Legacy-to-Current Two-Pipeline Architecture Mapping

| Legacy Name / Path | Canonical Two-Pipeline Role | Preservation Policy |
| :--- | :--- | :--- |
| `pipeline_3` / `models/pipeline_3_unified*` | **Pipeline 2 — Eligibility Classification** (CatBoost, EBM, Soft-Voting Ensemble) | Preserved in place to maintain backend & notebook compatibility; mapped in registry. |
| `models/phase_01/resnet50_*` | **Pipeline 1 — Stage 1 Document Classification** | Active: `resnet50_final_v2` (exact backend 5-class mapping). |
| `models/phase_04/stage4a_*` & `stage4b_*` | **Pipeline 1 — Stage 4A/4B Authenticity Assessment** | Retained as `ON_HOLD_EXPERIMENTAL_BASELINE`. |
