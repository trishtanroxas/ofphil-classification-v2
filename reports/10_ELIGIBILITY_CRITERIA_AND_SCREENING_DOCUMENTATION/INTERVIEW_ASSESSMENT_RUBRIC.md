# Interview Assessment Rubric (Pipeline 2 Part A)

Source: `data/raw/tabular/samples/interview-qna-dataset.csv` (`1,500` rows, `10` categories, `210` multilingual templates).

- **Scoring Dimensions Recorded in Dataset:**
  - `response_relevance_score` (`0` / `1`)
  - `information_completeness_score` (`0.0` / `0.5` / `1.0`)
  - `information_consistency_score` (`0` / `1` / `N/A`)
  - `cross_field_consistency_score` (`0` / `1` / `N/A`)
  - `clarification_resolution_score` (`0.0` / `1.0`)
- **Validation Status:** `verification_status = UNREVIEWED_RULE_LABEL` in raw dataset (`Researcher-developed methodology`); V7 `250`-pair unseen test set is **Pending human validation**.
