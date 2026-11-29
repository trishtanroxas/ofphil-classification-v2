# OFPHIL Final Approved AI/ML Model Inventory (10 Model Components)

**Official Thesis Title:**  
*A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

> [!NOTE]
> **NoisePrint++** is integrated into **TruFor** and is not counted as an independent model. The six traditional digital image forensics techniques (ELA, Laplacian Noise, ORB Copy-Move, Edge Gradient, Metadata, Anomaly Heatmap/Overlay) are supporting deterministic methods, not trained models. Historical **Logistic Regression** artifacts are preserved for research traceability only and are excluded from the active Pipeline 3 architecture.

| No. | Pipeline | Model Component | Role & Scope | Status |
|---:|---|---|---|---|
| 1 | P1 | **ResNet-50** | 5-class document classification (`government_id`, `certificate_of_indigency`, `electricity_bill`, `water_bill`, `medical_certificate`) | `TRAINED` |
| 2 | P1 | **PP-OCRv6 Medium Detection** | DBNet text region detection (PaddleOCR, inference-only) | `IMPLEMENTED` |
| 3 | P1 | **PP-OCRv6 Medium Recognition** | SVTR text recognition (PaddleOCR) | `CONFIGURED` |
| 4 | P1 | **Mask R-CNN ResNet-50-FPN** | Signature and stamp localization (weak rectangular box-derived masks) | `TRAINED` |
| 5 | P1 | **EdgeNeXt-XXS** | ID Forgery Detection (government-issued identification documents) | `BLOCKED` |
| 6 | P1 | **TruFor** | Document Forgery Detection with integrated **NoisePrint++** (Certificates of Indigency, Electricity Bills, Water Bills, Medical Certificates) | `CONFIGURED` |
| 7 | P2 | **Qwen3-4B-Instruct-2507** | Multi-turn interview, structured extraction, completeness/consistency checks (`qwen3:4b-instruct-2507-q4_K_M` via Ollama) | `IMPLEMENTED` |
| 8 | P3 | **CatBoost** | Primary gradient boosting eligibility classifier (27 predictors, 10-fold StratifiedGroupKFold) | `TRAINED` |
| 9 | P3 | **Explainable Boosting Machine (EBM)** | Interpretable eligibility classifier (27 predictors, 10-fold StratifiedGroupKFold) | `TRAINED` |
| 10 | P3 | **Equal Soft Voting Ensemble** | Equal-weight probability ensemble combining **CatBoost + EBM** with SHAP explainability | `IMPLEMENTED` |
