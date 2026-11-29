# OFPHIL — Final Consolidated System Audit

**Audit Date:** 2026-11-29  
**Architecture Baseline:** Finalized & Locked (`pin#arch`) — 3 Independent Pipelines, 27 Predictors, Zero Multimodal Late Fusion  
**Overall Deployment Verdict:** **NOT YET PRODUCTION-READY** *(Core Pipeline 1 ResNet-50/Forensics/Stage 6 and Pipeline 3 ML Ensemble/SHAP are verified operational; Qwen3 Ollama runtime, EdgeDoc weights, Mask R-CNN stamp recall, and live browser QA remain open blockers).*

---

## 1. Report Discrepancy Reconciliation (Mask R-CNN Split: 156 vs. 112)

Verified programmatically against `data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv` (`seed=42`):

- **Total matched institutional documents:** `224`
- **Document-level 70 / 15 / 15 split:**
  - **Train (all documents):** `156`
    - **Annotated with ≥1 `SIGNATURE` or `STAMP_OR_SEAL` box:** **`112`** (used in Mask R-CNN training loop)
    - **Negative / empty documents (0 signature/stamp boxes, e.g., utility bills):** **`44`** (excluded by `if boxes:` filter during PyTorch Mask R-CNN training)
  - **Validation:** `33`
  - **Held-Out Test:** `35`
- **Data Leakage Verification:** `train ∩ val = 0`, `train ∩ test = 0`, `val ∩ test = 0`. Zero held-out test documents entered training or validation.

## 2. Consolidated Pipeline Status

| Pipeline / Area | Status | Key Verified Evidence | Open Blockers |
| :--- | :---: | :--- | :--- |
| **Pipeline 1: ResNet-50 (5-Class)** | `COMPLETED` | Trained on CUDA (`models/phase_04/resnet50/best_model.pt`), Held-Out Test Acc = `88.89%`, Macro-F1 = `0.8213`. | None. |
| **Pipeline 1: PaddleOCR & Forensics & Stage 6** | `COMPLETED` | 6 spatial PNGs verified; EXIF excluded from heatmap; 10/10 Stage 6 rules (A–J) passed. | None. |
| **Pipeline 1: Mask R-CNN (Sig/Stamp)** | `PARTIALLY_IMPLEMENTED` | Trained (`models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt`), SIG F1 `0.4730` (+7.3x vs heuristic), STAMP P=`1.0000` / R=`0.1111`. | Only 59 total stamp annotations; weak rectangular masks; below `F1 >= 0.75` target. |
| **Pipeline 1: EdgeDoc ID Forgery** | `UNCONFIGURED` | Wrapper & 4-ID scope (PhilHealth excluded) implemented; returns `MODEL_NOT_CONFIGURED`. | Official EdgeDoc package & `edgedoc_weights.pth` unavailable locally. |
| **Pipeline 2: Qwen3-4B-Instruct-2507** | `UNCONFIGURED` | Live Ollama `/api/chat` + `/api/tags` client implemented in `qwen_client.py`; 4-dimension scoring (`35/25/25/15%`) intact. | Ollama CLI is not installed on this Windows host (`OLLAMA_UNREACHABLE`). |
| **Pipeline 3: ML Eligibility & SHAP** | `COMPLETED` | All 4 models (LR `0.9607`, CatBoost `0.8992` + SHAP, EBM `0.9513`, Ensemble `0.9371`) verified on exact 27 predictors. | Default `AWAITING_4TIER_VALIDATION` gate preserved pending institutional sign-off. |
| **Frontend 6-Tab Authenticity Modal** | `PARTIALLY_IMPLEMENTED` | Implemented in `DocumentAuthenticityModal.tsx`, wired into `documents/page.tsx` & `assessment/page.tsx`; `tsc --noEmit` = 0 errors. | Interactive browser QA & screenshots not yet executed. |
