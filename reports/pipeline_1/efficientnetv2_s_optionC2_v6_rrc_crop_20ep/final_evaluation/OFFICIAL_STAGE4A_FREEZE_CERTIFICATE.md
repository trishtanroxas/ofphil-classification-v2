# OFPHIL — Official Pipeline 1 Stage 4A Freeze Certificate

**Model Status:** **COMPLETE & FROZEN**  
**Official Checkpoint:** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt` (EfficientNetV2-S V6, Epoch 2)  
**Validation-Calibrated Parameters:** `temperature = 1.35`, `threshold = 0.28` (calibrated on 158 conservative val samples only)

---

## 1. Independent Metric Re-Verification (From Raw Prediction CSVs)
- **Discrepancies vs. `final_evaluation_metrics.json`:** `0` (`max_prob_diff = 8.97e-7`, `pred_mismatch = 0`).
- **Conservative Locked Test (`n = 262`):** `Acc=96.95%`, `Macro F1=96.87%`, `ROC-AUC=0.9963`, `PR-AUC=0.9974`, `Specificity=97.25%`, `Sensitivity=96.73%`, `ECE=0.0281` (`TN=106, FP=3, FN=5, TP=148`).
- **Full Locked Test (`n = 380`):** `Acc=97.11%`, `Macro F1=96.95%`, `ROC-AUC=0.9963`, `PR-AUC=0.9977`, `Specificity=95.95%`, `Sensitivity=97.84%`, `ECE=0.0162` (`TN=142, FP=6, FN=5, TP=227`).

## 2. Backend Integration & Runtime Parity Verification
- Integrated into `backend/app/services/document_screening/checkpoints.py` (`STAGE4A_CANDIDATES[0]`) and `stage4_forgery_service.py` (added `state_dict` unwrapping + sibling `evaluation_metrics.json` loading `T=1.35, thr=0.28`).
- **Backend vs. Standalone Parity (6 validation images):** `max_abs_prob_diff = 5.1e-5` (exact match within 4-decimal rounding).

## 3. Documented Limitations & Screening Policy
- **Acquisition-Domain Bias:** Authentic samples are physical camera/photocopied documents whereas manipulated samples are digitally edited documents; the model is not validated for unrestricted real-world forgery detection.
- **Government ID False Positive Rate:** `13.64%` (`6/44` authentic IDs flagged; `Specificity = 86.36%`) on the locked test set.
- **Clinical/Operational Policy:** Stage 4A predictions MUST be used strictly as **supplementary screening evidence** for human caseworker review — **never** for automatic patient disqualification.
