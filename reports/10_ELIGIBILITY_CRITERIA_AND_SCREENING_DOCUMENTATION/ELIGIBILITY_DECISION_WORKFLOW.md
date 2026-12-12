# Eligibility Decision Workflow & Human Oversight

- **Decoupled Presentation (Verified Implementation):** Pipeline 1 (Document Screening) and Pipeline 2 Part A (Interview Consistency) are **NOT** automatically fed as raw features into Pipeline 2 Part B's 16-feature eligibility model. Instead, all three outputs (Document Risk Flags, Interview Consistency Score, and 16-Feature Eligibility Probability + SHAP/EBM Explanations) are presented side-by-side in the **MSW Unified Patient Dossier**.
- **Final Decision Authority:** Exclusively the licensed **Medical Social Worker (MSW)** and authorized OFPHIL institutional approver. The AI system cannot auto-approve or auto-reject any patient.
