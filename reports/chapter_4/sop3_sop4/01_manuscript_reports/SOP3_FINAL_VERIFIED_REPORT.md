# SOP 3 — Final Verified Technical Report (Classification Models)

## 1. Architecture & Modality Disclosure
- **Models Evaluated:** CatBoost (`Gradient Boosted Oblivious Trees`), Explainable Boosting Machine (`GA2M`), and Soft-Voting Ensemble (probability averaging of CatBoost + EBM, `threshold = 0.50`).
- **Modality Boundary (Mandatory Disclosure):** The evaluated eligibility classifiers directly consumed **structured patient tabular predictors** (`27` predictors in V2 optimized; `23` predictors in the revised fairness-audited schema excluding `age`, `sex`, `marital_status`, and `educational_attainment`). Visual outputs from Pipeline 1 (document classification/authenticity) and textual outputs from Pipeline 2 (SBERT interview relevance) serve as **supplementary pre-classification verification evidence** rather than jointly trained end-to-end multimodal inputs. Interview relevance probabilities are **not** used as eligibility probabilities.
- **Decision Authority:** Model outputs provide explainable decision support (SHAP + EBM additive contributions) while preserving final eligibility authority with authorized OFPHIL medical social workers.
