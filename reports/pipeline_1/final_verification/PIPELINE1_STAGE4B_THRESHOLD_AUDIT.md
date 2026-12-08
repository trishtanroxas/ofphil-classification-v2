# Pipeline 1 — Stage 4B Critical Authenticity Threshold Audit

## `ind_a_001.jpeg` Investigation
- **Authoritative Ground Truth (`authenticity_ground_truth.csv`):** `AUTHENTIC`
- **Stage 4B V4 Checkpoint:** `models/pipeline_1/stage_04_authenticity_assessment/supporting_documents/stage4b_efficientnetv2s_v4/best_model.pt` (`strict=True`, 1-logit sigmoid, positive class = `MANIPULATED`).
- **Actual Score:** `p_manipulated = 0.3084` (not inverted; synthetic `ind_f_001.jpg` scores `0.9999`, `med_f_001.jpg` scores `0.9800`).
- **Applied Threshold:** `0.15` (high-recall screening threshold). Because `0.3084 >= 0.15`, `ind_a_001.jpeg` triggers a **legitimate model false positive** under the `0.15` threshold — NOT a class-inversion or implementation bug.
- **Recommendation:** Preserve the `0.15` threshold without tuning on regression/test samples; treat Stage 4B flags as screening indicators requiring consolidated evidence review rather than automatic rejection.
