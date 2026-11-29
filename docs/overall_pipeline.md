# OFPHIL Overall Integrated Data Pipeline

**Official Thesis Title:**  
*A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*

---

## 1. End-to-End Multimodal Workflow (Independent Pipelines + Centralized Consolidation)

The OFPHIL framework processes three distinct modalities—**document images** (CNN: ResNet-50), **patient interview text** (Transformer: Qwen3-4B-Instruct-2507), and **structured tabular predictors** (Conventional ML: LR, CatBoost, EBM, Soft Voting Ensemble)—through three **independently operated pipelines**. Their outputs are consolidated through the centralized **Patient Data Consolidation and Verification** layer without Multimodal Late Fusion or cross-pipeline meta-classification.

```mermaid
sequenceDiagram
    autonumber
    actor Patient as Patient / Applicant
    actor MSW as Medical Social Worker
    participant P1 as Pipeline 1: Document Processing & Screening
    participant P2 as Pipeline 2: LLM-Assisted Interview (Qwen3-4B)
    participant P3 as Pipeline 3: ML Eligibility Classification
    participant Cons as Patient Data Consolidation & Verification
    actor Admin as Hospital Approving Authority

    %% Pipeline 1 Flow
    Patient->>P1: Upload Supporting Documents (Indigency, Quotation, ID)
    P1->>P1: 1. Upload & Preprocessing
    P1->>P1: 2. Document Classification (ResNet-50 CNN)
    P1->>P1: 3. OCR & Text Extraction (PaddleOCR PP-OCRv6)
    P1->>P1: 4. ID Forgery Detection (Primary: EdgeNeXt-XXS | Supporting: NoisePrint++)
    P1->>P1: 5. Signature & Stamp Localization (Mask R-CNN ResNet-50-FPN)
    P1->>P1: 6. Digital Image Forensics (ELA, Laplacian, ORB Copy-Move, Edge Gradient, Metadata, Anomaly Heatmap & Overlay)
    P1->>P1: 7. Stage 6 Deterministic Evidence Aggregation (AUTHENTIC / COUNTERFEIT / INCONCLUSIVE / NEEDS_VERIFICATION)
    P1->>Cons: Deliver Document Integrity Screening Summary

    %% Pipeline 2 Flow
    Patient->>MSW: Structured Patient Intake Interview
    MSW->>P2: Submit Interview Responses
    P2->>P2: Qwen3-4B-Instruct-2507 (Transformer): Extraction, Completeness, Consistency & Follow-up
    P2->>P2: Compute Interview Consistency Score (35% Info / 25% Comp / 25% Cross-Field / 15% Clarification)
    P2->>Cons: Deliver Structured Interview Findings & Consistency Score

    %% Pipeline 3 Flow
    MSW->>P3: Submit 27 Approved Tabular Predictors
    P3->>P3: Run LR, CatBoost, EBM & Soft Voting Ensemble (10-Fold StratifiedGroupKFold CV)
    P3->>P3: Generate SHAP Explanations
    P3->>Cons: Deliver Eligibility Prediction & SHAP Attribution

    %% Centralized Consolidation & Verification (No Late Fusion)
    Cons->>MSW: Present Consolidated Evidence (No Late Fusion / No Meta-Classifier)
    MSW->>Admin: Submit Verified MSW Recommendation
    Admin->>Patient: Issue Authorized Charity Grant Decision
```

---

## 2. Information Exchange Boundaries

1. **Pipeline 1 (Document Processing) $\rightarrow$ Consolidation Layer:**
   - Screening flags (e.g., ELA anomaly, ORB copy-move indicator, EdgeNeXt-XXS / NoisePrint++ ID forgery indicators, missing stamp/signature) are logged for MSW visual inspection and never automatically disqualify a patient.
   - Deterministic rule-based evidence aggregation summarizes document integrity findings transparently.

2. **Pipeline 2 (LLM-Assisted Interview) $\rightarrow$ Consolidation Layer:**
   - Qwen3-4B-Instruct-2507 extracts structured fields, assesses completeness and consistency, and generates clarification prompts.
   - The Interview Consistency Score uses the approved provisional weights (Information Consistency 35%, Response Completeness 25%, Cross-Field Consistency 25%, Clarification Resolution 15%).
   - Unverified LLM outputs never directly determine eligibility.

3. **Pipeline 3 (ML Eligibility Classification) $\rightarrow$ Consolidation Layer:**
   - Operates strictly on the **27 approved tabular predictors** using Logistic Regression, CatBoost, EBM, and the Soft Voting Ensemble, accompanied by **SHAP** explanations.
   - Outputs are non-binding decision support; final authority remains with the licensed MSW and hospital approving authority.
