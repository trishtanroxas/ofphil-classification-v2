# OFPHIL Revised Emergency Thesis Defense Plan (December 3, 2026)

**Date:** 2026-12-01  
**Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4 GB` VRAM)  
**Policy:** Zero fabricated results, zero held-out test leakage, preserve all existing valid checkpoints/datasets, and restrict fine-tuning strictly to **Stage 3 Mask R-CNN**.

---

## 1. Consolidated Architecture & Training Scope

| Pipeline / Stage | Scope | Action | Status / Verified Metrics |
|---|---|---|---|
| **P1 — Stage 1: ResNet-50** | Conditional | Fix Candidate 6 stale paths (`supporting_docu/` → `physical/`) + YAML pointer; retrain **only** if required after compatibility check | Cand 5 preserved (`98.43%` val acc; `33` EXIF `dHash<=2` leaks documented) |
| **P1 — Stage 2: TrOCR OCR** *(Consolidated)* | **No Fine-Tuning** | Consolidate Printed (`microsoft/trocr-base-printed`) + Handwritten (`microsoft/trocr-base-handwritten`) under one OCR stage with separate metrics + confidence-aware manual review | Printed Val (`n=200`): **`83.02%` CharAcc / `85.00%` Norm Exact**; Handwritten Val (`n=85`): **`26.81%` CharAcc** (zero-shot) |
| **P1 — Stage 3: Mask R-CNN** | **ONLY Fine-Tuning Task** | Loader bug (`CLASS_MAP.keys()`) already fixed & verified (`586` imgs, `1,500` boxes, `0/0/0` leakage); run rapid frozen-backbone training into `stage3_maskrcnn_3class/` & evaluate **BBox localization only** (`P / R / F1@0.50`) | Ready to run (`~5–8 min` GPU, `2.5 GB` VRAM); weak rectangular masks disclosed |
| **P1 — Stage 4A: ID Forgery** | **No Fine-Tuning** | Preserve existing validated checkpoint & document `87.8%` photocopy-vs-digital modality confound | Untouched Test (`n=66`): **`98.48%` Acc / `0.9831` Macro F1 / `95.65%` Auth Recall** |
| **P1 — Stage 4B: Doc Manipulation** | **No Fine-Tuning** | Run quick untouched test evaluation (`n=100`) on existing `best_model.pth` | Val: `100%` Acc (`val_loss=0.0055`) on `670` imgs (`0/0/0` leakage) |
| **P1 — Stage 4C: Siamese Signature** | **No Fine-Tuning (Blocked)** | Document as blocked (no verified genuine-vs-forged pairs); verify manual-review fallback via pytest | `test_stage4c_siamese_signature.py` |
| **P2 — Qwen3-4B Interview LLM** | **No Fine-Tuning** | Retain `inference_only` Ollama (`qwen3:4b-instruct-2507-q4_K_M`) + structured prompting; document synthetic-only benchmark & no human MSW validation | Stratified 27-case eval: **`100%` JSON/Pydantic valid, `100%` no-eligibility-decision, `96.3%` followup relevance, `11.97s` latency** |
| **P3 — ML Eligibility (LR/CB/EBM/Ens)** | **No Fine-Tuning** | Preserve existing 10-Fold StratifiedGroupKFold + Equal Soft-Voting checkpoints & 7-diagram presentation notebook | Untouched Authentic Test (`n=24`): **EBM & Soft-Voting `95.83%` Acc / `0.9545` Macro F1**; CatBoost CV Champion (`0.9424` OOF F1) |
| **Security & E2E Integration** | **Verification Only** | Execute security & integration `pytest` suites (`backend/security/` + `backend/tests/`) | Evidence for access control, PII masking, file integrity, audit logs, human decision boundary |

---

## 2. Execution Order (Total ~10–12 min)

1. **Security & E2E Pytest Verification** (`~1–2 min` CPU)
2. **Stage 4B Untouched Test Evaluation** (`~30s` GPU)
3. **Stage 3 Mask R-CNN Rapid Frozen-Backbone 3-Class Training & BBox Eval** (`~5–8 min` GPU)
4. **ResNet-50 Candidate 6 Path/Config Check** (`~1 min` CPU; conditional retraining only if needed)
5. **Final Consolidated Defense Documentation** (`supported claims` vs. `unsupported claims to remove`)
