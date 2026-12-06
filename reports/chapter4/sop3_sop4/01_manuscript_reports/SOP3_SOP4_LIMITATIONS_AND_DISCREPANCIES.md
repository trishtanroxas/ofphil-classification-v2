# SOP 3 & SOP 4 — Limitations and Unresolved Discrepancies
1. **27-Predictor vs. 23-Predictor Holdout Gap:** Saved holdout predictions (`n=183`) exist for the 27-predictor V2 optimized pipeline; 23-predictor holdout predictions were not separately generated and are explicitly marked **UNAVAILABLE**.
2. **Tabular-Only Classifier Inputs:** Eligibility classifiers trained directly on structured tabular features; Pipeline 1 visual outputs and Pipeline 2 SBERT outputs act as upstream evidence validation rather than jointly trained end-to-end multimodal features.
3. **Synthetic Augmentation Dominance:** Development CV (`n=733`) consists of `109` authentic and `624` synthetic records; authentic-only OOF (`n=109`) and authentic-only holdout subsets are reported separately to guard against synthetic-shortcut optimism.
4. **Historical Holdout Exposure:** The holdout set was previously evaluated during V1/V2 development and is not a newly collected prospective cohort.
