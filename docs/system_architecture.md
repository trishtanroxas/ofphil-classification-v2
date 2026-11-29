# OFPHIL System Architecture

**Official Thesis Title:**  
*A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

---

## 1. Executive Summary & Multimodal Clarification

The OFPHIL classification system establishes a three-pipeline clinical decision-support architecture designed to assist Medical Social Workers (MSWs) and healthcare administrators in evaluating charity patient eligibility for specialized ophthalmic surgical interventions.

### Multimodal Architecture Clarification
In this research, the term **"multimodal"** refers accurately to the processing of distinct information modalities across three **independently operated pipelines**, followed by structured consolidation:

- **CNN Architecture (`ResNet-50`)** processes **document images** for document classification in Pipeline 1.
- **Transformer Architecture (`Qwen3-4B-Instruct-2507`)** processes **patient interview text and contextual responses** in Pipeline 2.
- **Conventional / Tabular Machine Learning Classifiers (`Logistic Regression`, `CatBoost`, `Explainable Boosting Machine`, and `Soft Voting Ensemble`)** process the **27 approved structured tabular patient predictors** in Pipeline 3.

> [!IMPORTANT]
> The three pipelines remain **independently operated**. Their outputs are consolidated through the centralized **Patient Data Consolidation and Verification** layer for MSW review. This system does **not** use Multimodal Late Fusion, a cross-pipeline meta-classifier, or a jointly trained neural network connecting the CNN and Transformer. CatBoost, Logistic Regression, and EBM are conventional/tabular machine learning classifiers—not Transformer architectures.

```mermaid
flowchart TD
    subgraph P1["Pipeline 1: Document Processing & Authenticity Screening (Image Modality)"]
        D1["1. Document Upload & Preprocessing"] --> D2["2. Document Classification\nResNet-50 (CNN)"]
        D2 --> D3["3. OCR & Text Extraction\nPaddleOCR PP-OCRv6"]
        D2 --> D4["4. ID Forgery Detection\nPrimary: EdgeNeXt-XXS | Supporting: NoisePrint++"]
        D2 --> D5["5. Signature & Stamp Localization\nMask R-CNN (ResNet-50-FPN)"]
        D2 --> D6["6. Digital Image Forensics\n(ELA, Laplacian, ORB Copy-Move,\nEdge Gradient, Metadata, Anomaly Heatmap & Overlay)"]
        D3 --> D7["7. Stage 6: Deterministic Evidence Aggregation\n(AUTHENTIC | COUNTERFEIT | INCONCLUSIVE | NEEDS_VERIFICATION)"]
        D4 --> D7
        D5 --> D7
        D6 --> D7
    end

    subgraph P2["Pipeline 2: LLM-Assisted Patient Interview (Text Modality)"]
        I1["Structured Patient Interview"] --> I2["Qwen3-4B-Instruct-2507\n(Transformer Architecture)"]
        I2 --> I3["Structured Information Extraction\n& Clarification Follow-Up"]
        I3 --> I4["Interview Consistency Score\n(Info 35% | Completeness 25% |\nCross-Field 25% | Clarification 15%)"]
    end

    subgraph P3["Pipeline 3: ML Eligibility Classification (Tabular Modality)"]
        T1["27 Approved Tabular Predictors\n(10-Fold StratifiedGroupKFold CV)"] --> M1["Logistic Regression (LR)"]
        T1 --> M2["CatBoost"]
        T1 --> M3["Explainable Boosting Machine (EBM)"]
        M1 --> ENS["Soft Voting Ensemble\n(LR + CatBoost + EBM)"]
        M2 --> ENS
        M3 --> ENS
        ENS --> SHAP["SHAP Explainability"]
    end

    subgraph Consolidation["Centralized Patient Data Consolidation & Verification (No Late Fusion)"]
        D7 --> CONS["Patient Data Consolidation\n& Verification Layer"]
        I4 --> CONS
        SHAP --> CONS
        CONS --> MSW["MSW Clinical Review\n& Human Override"]
        MSW --> ADMIN["Final Institutional Decision\n(Authorized Authority)"]
    end
```

---

## 2. Architecture Alignment by Model Category

| Model Category | Approved Model(s) | Pipeline & Responsibility |
| :--- | :--- | :--- |
| **CNN Architecture** | **ResNet-50** | Pipeline 1 — Document Classification (image modality) |
| **Transformer Architecture** | **Qwen3-4B-Instruct-2507** | Pipeline 2 — LLM-Assisted Patient Interview Processing, Structured Information Extraction, and Consistency Assessment (text modality) |
| **Conventional / Tabular ML Classifiers** | **Logistic Regression (LR)**, **CatBoost**, **Explainable Boosting Machine (EBM)**, **Soft Voting Ensemble (LR + CatBoost + EBM)** | Pipeline 3 — Charity Patient Eligibility Classification on 27 approved tabular predictors with **SHAP** explainability |
| **OCR & Document Forensics** | **PaddleOCR (`PP-OCRv6_medium_det` + `PP-OCRv6_medium_rec`)**, **ID Forgery Detection (Primary: `EdgeNeXt-XXS`, Supporting: `NoisePrint++`)**, **Mask R-CNN (`ResNet-50-FPN`)**, Digital Image Forensics (ELA, Laplacian, ORB Copy-Move, Edge Gradient, Metadata, Anomaly Heatmap & Overlay) | Pipeline 1 — Text extraction, ID forgery detection, signature/stamp localization, and digital image forensics |

---

## 3. Three Approved Independent Pipelines

### Pipeline 1 — Document Processing and Authenticity Screening
1. **Document Upload and Preprocessing:** Image normalization, deskewing, denoising, and format validation.
2. **Document Classification — ResNet-50 (CNN):** Classifies uploaded patient documents into approved document categories.
3. **OCR and Text Extraction — PaddleOCR PP-OCRv6:** Extracts printed text, bounding boxes, and confidence scores.
4. **ID Forgery Detection (PyTorch):** Primary model **EdgeNeXt-XXS** with **NoisePrint++** as supporting forensic component (EdgeDoc cited as research reference only, not the implemented model) for detecting manipulation, tampering, and forgery indicators in submitted identification documents.
5. **Signature and Stamp Localization — Mask R-CNN (`ResNet-50-FPN`):** Localizes signature and official stamp regions.
6. **Digital Image Forensics:**
   - Error Level Analysis (ELA)
   - Laplacian Noise Analysis
   - ORB Copy-Move Detection
   - Edge Gradient Analysis
   - Metadata Analysis
   - Anomaly Heatmap and Overlay
7. **Stage 6 — Deterministic Evidence Aggregation:** Combines screening signals into four approved outcomes: `AUTHENTIC`, `COUNTERFEIT`, `INCONCLUSIVE`, and `NEEDS_VERIFICATION`.
- **Safety Boundary:** A single anomaly is never treated as proof of forgery. Missing reference specimens never automatically mean mismatch. No automatic patient rejection.

### Pipeline 2 — LLM-Assisted Patient Interview
- **Model:** **Qwen3-4B-Instruct-2507** (Transformer-based local open-weights LLM).
- **Capabilities:**
  - Structured patient interview (English / Filipino)
  - Structured information extraction
  - Response completeness assessment
  - Information consistency assessment
  - Cross-field consistency assessment
  - Clarification and follow-up generation
- **Interview Consistency Score (Approved Provisional Weights):**
  - Information Consistency — **35%**
  - Response Completeness — **25%**
  - Cross-Field Consistency — **25%**
  - Clarification Resolution — **15%**
- **Safety Boundary:** The LLM does not compute charity eligibility, assign grant tiers, or override MSW judgment.

### Pipeline 3 — Machine Learning Eligibility Classification
- **Models:**
  - **Logistic Regression (LR)**
  - **CatBoost**
  - **Explainable Boosting Machine (EBM)**
  - **Soft Voting Ensemble (LR + CatBoost + EBM)**
- **Explainability:** **SHAP** (SHapley Additive exPlanations) for local and global feature attribution.
- **Feature Scope:** Exactly **27 approved tabular predictors**.
- **Validation Protocol:** **10-Fold StratifiedGroupKFold (Patient-Grouped) Cross-Validation**.
- **Safety Boundary:** Eligibility predictions and SHAP explanations are non-binding decision support for licensed MSWs and authorized hospital officers.
