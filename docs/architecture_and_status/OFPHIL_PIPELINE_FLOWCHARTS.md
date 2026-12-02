# OFPHIL — Complete Pipeline Flowcharts (Actual vs. Proposed Architecture)

> **Legend:**
> - **Solid boxes (`[Component]`)**: Implemented and active in the current backend/system
> - **Stadium/Rounded boxes (`([Component])`)**: Trained & evaluated offline, **not yet integrated** into live FastAPI endpoints
> - **Dashed boxes (`classDef proposed` / `classDef blocked`)**: Proposed, simulated, or blocked components

---

## 1. Overall OFPHIL System Architecture

```mermaid
flowchart TD
    U["Patient / MSW User (Next.js Frontend)"] --> SEC["Cross-Cutting Security Layer (RBAC, AES-256-GCM, SHA-256, PII Masking, Audit Log)"]
    SEC --> P1["Pipeline 1: Document Examination (/api/v1/documents)"]
    SEC --> P2["Pipeline 2: AI-Assisted Interview (/api/v1/classification/evaluate-stage2 & /prototype/interview)"]
    SEC --> P3["Pipeline 3: Patient Eligibility Classification (/api/v1/classification & /api/v1/ml/predict)"]

    P1 -->|"Document Screening Results & OCR Fields"| CONS["Centralized Evidence Consolidation (MSW Dossier + Assessment Store)"]
    P2 -->|"Stage 2 Qualitative Answers & 4-Dim Consistency"| CONS
    P3 -->|"4-Tier Deterministic Rubric + Gated Binary ML & Explanations"| CONS

    CONS --> MSW["MSW Decision-Support Interface (MSWPatientsView, DocumentAuthenticityModal, InterviewAssessmentDashboard)"]
    MSW --> FINAL["Final Human-in-the-Loop Institutional Approval"]

    classDef implemented fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    classDef partial fill:#fff8e1,stroke:#f57f17,stroke-width:2px
    class U,SEC,P1,P3,MSW,FINAL implemented
    class P2,CONS partial
```

---

## 2. Pipeline 1 — Document Examination

```mermaid
flowchart TD
    UP["Document Upload (POST /api/v1/documents/upload)"] --> VAL["File Security Validation (Ext, Magic Bytes, <=20MB, SHA-256)"]
    VAL --> DEC["Step 0: Minimal Decode (cv2.imdecode / pypdfium2)"]
    DEC --> S1_ACT["Stage 1 (Active): ResNet-50 Phase 04 (5-Class, best_model.pt - Class Index Bug)"]
    S1_ACT -.->|"Planned Upgrade (Not Yet Trained)"| S1_C7(["ResNet-50 Candidate 7 (Leak-Free Audit PASS, Untrained)"])

    S1_ACT --> S2_ACT["Stage 2 (Active): PaddleOCR Pretrained + EasyOCR Fallback + Regex Field Extractor"]
    S2_ACT -.->|"Offline Benchmark (Not Integrated)"| S2_TROCR(["TrOCR Printed 83.02% / Handwritten 26.81% Zero-Shot"])

    S2_ACT --> S3_ACT["Stage 3/4 (Active): OpenCV Signature & Stamp Heuristics (Presence-Only)"]
    S3_ACT -.->|"Trained Offline (Not Integrated)"| S3_YOLO(["YOLO11n 3-Class (mAP50 0.3908, 132.8ms) & Mask R-CNN (F1 0.5377)"])

    S3_ACT --> S4_ACT["Stage 4 (Active): EdgeDocForgeryService (Returns MODEL_NOT_CONFIGURED)"]
    S4_ACT -.->|"Trained Offline (Not Integrated)"| S4_EFF(["EfficientNetV2-S Stage 4A ID (98.48%) & Stage 4B Doc (100.00%)"])
    S4_ACT -.->|"Blocked (No Forgery Pairs)"| S4_SIG["Stage 4C: SigNet / Siamese NN (BLOCKED)"]
    S3_ACT -.->|"Not Implemented"| REG["Trusted Reference Registry (NOT IMPLEMENTED)"]

    S4_ACT --> S5_ACT["Stage 5 (Active): DocumentForensicAnalyzer (ELA, Noise, Chromatic, ORB, Edge)"]
    S5_ACT --> S6_ACT["Stage 6 (Active): EvidenceAggregationEngine (Rule-Based 4-Tier Advisory Status)"]
    S6_ACT --> OUT1["Output: Document Screening JSON + Forensic Artifacts -> MSW Dossier"]

    classDef active fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    classDef offline fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    classDef blocked fill:#ffebee,stroke:#c62828,stroke-width:2px,stroke-dasharray: 5 5
    class UP,VAL,DEC,S1_ACT,S2_ACT,S3_ACT,S4_ACT,S5_ACT,S6_ACT,OUT1 active
    class S1_C7,S2_TROCR,S3_YOLO,S4_EFF offline
    class S4_SIG,REG blocked
```

---

## 3. Pipeline 2 — AI-Assisted Interview (Actual vs. Proposed Pre/Post Split)

```mermaid
flowchart TD
    IN["Input: Predefined Stage 2 Questionnaire (Background, Medical, Psychosocial, 4 Domains)"] --> ROUTE{"Execution Path"}

    ROUTE -->|"Active Backend API (/classification/evaluate-stage2)"| COMP["Compile Predefined Questionnaire Answers (classification_service.py)"]
    COMP --> SCORE["Rule-Based 4-Dimension Consistency Scoring (interview_scoring_service.py: 35/25/25/15%)"]
    SCORE --> OUT_ACT["Output: Stage2EvaluationResponse (PROTOTYPE_SIMULATED, 4-Dim Percentages)"]

    ROUTE -->|"Prototype API (/prototype/interview/turn)"| PROTO["Regex Extraction + Hardcoded Filipino Follow-Up (PROTOTYPE_SIMULATED)"]
    PROTO --> OUT_PROTO["Output: Simulated Turn + 4-Dim Consistency"]

    ROUTE -.->|"Standalone Module (NOT Wired to FastAPI)"| OLLAMA(["Qwen3-4B-Instruct-2507 via Ollama (qwen_client.py, n=27 Eval: 100% JSON, 96.3% Rel)"])
    OLLAMA -.-> EXT(["StructuredInterviewExtractor + AssessmentValidator"])

    ROUTE -.->|"Proposed / Not Implemented"| PREPOST["Separate Pre-Interview vs Post-Interview Cross-Comparison (NOT IMPLEMENTED)"]
    ROUTE -.->|"Archived / Replaced"| SBERT["Sentence-BERT Semantic Similarity (REPLACED & ARCHIVED)"]

    classDef active fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    classDef offline fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    classDef blocked fill:#ffebee,stroke:#c62828,stroke-width:2px,stroke-dasharray: 5 5
    class IN,ROUTE,COMP,SCORE,OUT_ACT,PROTO,OUT_PROTO active
    class OLLAMA,EXT offline
    class PREPOST,SBERT blocked
```

---

## 4. Pipeline 3 — Patient Eligibility Classification

```mermaid
flowchart TD
    FEAT["Input: 27 Approved Intake Features (7 Numeric, 20 Categorical; 44 Leakage/PII Cols Excluded)"] --> GATE{"Authority Gate (production_4tier_enabled = False)"}

    GATE -->|"Authoritative Production Path"| RUBRIC["Deterministic OFPHIL 4-Tier Financial & Risk Rubric (classification_service.py)"]
    RUBRIC --> OUT4["Output: INDIGENT / B1 / B2 / FINANCIALLY_CAPACITATED"]

    GATE -->|"Advisory ML Path (allow_experimental_binary = True)"| PREP["Bundled Pipeline Preprocessing (.joblib)"]
    PREP --> LR["Logistic Regression (Track A Test F1: 0.9111)"]
    PREP --> CB["CatBoost Classifier (CV Champion F1: 0.9424; Test AUC: 0.9926)"]
    PREP --> EBM["Explainable Boosting Machine (Test Acc: 95.83%, F1: 0.9545, AUC: 1.0000)"]

    LR --> ENS["Soft-Voting Ensemble (Equal 1/3 Weights; Test Acc: 95.83%, F1: 0.9545)"]
    CB --> ENS
    EBM --> ENS

    CB --> XAI["Local Explainability (CatBoost Native SHAP / EBM Glass-Box / LR Coefs - Top 6 Features)"]
    EBM --> XAI
    ENS --> THR["Decision Threshold (argmax / 0.50) + Disagreement Flag vs 4-Tier Rubric"]
    THR --> OUT2["Output: Binary Advisory Eligibility + requires_msw_review = True"]
    XAI --> OUT2

    classDef active fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    classDef gated fill:#fff8e1,stroke:#f57f17,stroke-width:2px
    class FEAT,GATE,RUBRIC,OUT4 active
    class PREP,LR,CB,EBM,ENS,XAI,THR,OUT2 gated
```

---

## 5. Centralized Evidence Consolidation

```mermaid
flowchart TD
    P1_OUT["Pipeline 1: Document Screening, OCR Fields, Forensics, Sig/Stamp"] --> DOSSIER["MSW Patient Dossier (GET /api/v1/msw/patients/{id}/dossier - Read-Only)"]
    P2_OUT["Pipeline 2: Stage 2 Interview Answers & 4-Dim Consistency"] --> ASSESS["Assessment Store (backend/storage/assessments_store.json)"]
    P3_RUB["Pipeline 3: Deterministic 4-Tier Financial Classification"] --> ASSESS
    P3_ML["Pipeline 3: Binary ML Prediction & SHAP/EBM Explanations (/ml/predict)"] -.->|"Independent Endpoint (ml_prediction=None by default)"| ASSESS

    ASSESS --> DOSSIER
    DOSSIER --> UI["MSW Caseworker Dashboard (MSWPatientsView + Modals)"]

    PROTO_CON["Prototype Consolidation (prototype_system_service.py: Cross-Pipeline Discrepancy Flags)"] -.->|"Isolated to backend/storage/prototype/ (PROTOTYPE_SIMULATED)"| UI

    classDef active fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    classDef partial fill:#fff8e1,stroke:#f57f17,stroke-width:2px,stroke-dasharray: 5 5
    class P1_OUT,P2_OUT,P3_RUB,ASSESS,DOSSIER,UI active
    class P3_ML,PROTO_CON partial
```

---

## 6. Cross-Cutting Security Layer

```mermaid
flowchart LR
    REQ["Incoming Request / File Upload"] --> AUTH["Authentication (Argon2id + Signed Token for Patients; Header-Based x-user-role for Staff - PARTIAL)"]
    AUTH --> RBAC["RBAC (require_roles & authorize: admin/msw/researcher/patient/nurse)"]
    RBAC --> UPLOAD["File Upload Security (Ext, Magic Bytes, <=20MB, Path Traversal Check)"]
    UPLOAD --> HASH["Data Integrity (SHA-256 Hashing & Tamper Verification)"]
    HASH --> SCHEMA["Model Input/Output Validation (Pydantic 27-Feature Enforcement, 0 Leakage)"]
    SCHEMA --> ENC["Data Encryption (AES-256-GCM Local Key; Cloud KMS Pending)"]
    ENC --> PII["PII Masking & Redaction (mask_sensitive_text, redact_ocr_for_log)"]
    PII --> AUDIT["Structured JSON Audit Logging (security/audit_logs/security_audit.log)"]
    AUDIT --> STORE["Evidence Storage (SecureTempWorkspace + Data Zone Retention; Plaintext JSON App Stores - PARTIAL)"]

    classDef tested fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    classDef partial fill:#fff8e1,stroke:#f57f17,stroke-width:2px
    class REQ,RBAC,UPLOAD,HASH,SCHEMA,PII,AUDIT tested
    class AUTH,ENC,STORE partial
```
