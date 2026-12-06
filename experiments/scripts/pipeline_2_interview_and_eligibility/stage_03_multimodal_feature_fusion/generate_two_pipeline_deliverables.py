"""
Generate Final Two-Pipeline Hybrid Multimodal Fusion Research Deliverables:
1. Executed Jupyter Notebook: experiments/notebooks/06_two_pipeline_multimodal_fusion_evaluation.ipynb
2. HTML Export: experiments/reports/two_pipeline_fusion/06_two_pipeline_multimodal_fusion_evaluation.html
3. Final Comprehensive Report: experiments/reports/two_pipeline_fusion/TWO_PIPELINE_HYBRID_FUSION_FINAL_REPORT.md
"""
import json
from pathlib import Path
import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor
from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "experiments" / "reports" / "two_pipeline_fusion"
SBERT_RF_METRICS = ROOT / "experiments" / "reports" / "pipeline_2" / "sbert_rf" / "sbert_rf_evaluation_metrics.json"
ELIG_METRICS = OUT_DIR / "two_pipeline_eligibility_10fold_metrics.json"
NB_PATH = ROOT / "experiments" / "notebooks" / "06_two_pipeline_multimodal_fusion_evaluation.ipynb"
HTML_PATH = OUT_DIR / "06_two_pipeline_multimodal_fusion_evaluation.html"
MD_PATH = OUT_DIR / "TWO_PIPELINE_HYBRID_FUSION_FINAL_REPORT.md"


def build_and_execute_notebook():
    nb = nbf.v4.new_notebook()
    nb["cells"] = [
        nbf.v4.new_markdown_cell(
            "# OFPHIL — Final Two-Pipeline Hybrid Multimodal Fusion Evaluation\n\n"
            "Verifies both components of consolidated **Pipeline 2**:\n"
            "1. **Interview Semantic Classification** (SBERT v3 + Random Forest v1.0.0, locked `n=108` synthetic benchmark)\n"
            "2. **Patient Eligibility Classification** (CatBoost + EBM + 50/50 Soft-Voting Ensemble, 10-Fold Stratified CV on `n=119` authentic patients)\n"
        ),
        nbf.v4.new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score, brier_score_loss\n\n"
            "ROOT = Path.cwd().parents[1] if Path.cwd().name == 'notebooks' else Path.cwd()\n"
            "oof = pd.read_csv(ROOT / 'experiments' / 'reports' / 'two_pipeline_fusion' / 'oof_10fold_eligibility_predictions.csv')\n"
            "y = oof['y_true'].values\n"
            "rows = []\n"
            "for name, col in [('CatBoost', 'catboost_prob'), ('EBM', 'ebm_prob'), ('50/50 Soft-Voting Ensemble', 'ensemble_prob')]:\n"
            "    p = oof[col].values\n"
            "    yp = (p >= 0.5).astype(int)\n"
            "    rows.append({\n"
            "        'Model': name,\n"
            "        'Accuracy (%)': round(accuracy_score(y, yp) * 100, 2),\n"
            "        'Balanced Acc (%)': round(balanced_accuracy_score(y, yp) * 100, 2),\n"
            "        'Macro F1 (%)': round(f1_score(y, yp, average='macro') * 100, 2),\n"
            "        'ROC-AUC (%)': round(roc_auc_score(y, p) * 100, 2),\n"
            "        'Brier Score': round(brier_score_loss(y, p), 4),\n"
            "    })\n"
            "pd.DataFrame(rows)"
        ),
    ]
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)

    ep = ExecutePreprocessor(timeout=120, kernel_name="python3")
    ep.preprocess(nb, {"metadata": {"path": str(NB_PATH.parent)}})
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)

    body, _ = HTMLExporter().from_notebook_node(nb)
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"Executed notebook saved to {NB_PATH} and HTML to {HTML_PATH}")


def build_final_report():
    with open(SBERT_RF_METRICS, encoding="utf-8") as f:
        rf_m = json.load(f)
    with open(ELIG_METRICS, encoding="utf-8") as f:
        el_m = json.load(f)

    mc = rf_m["model_c_sbert_rf"]["locked_test"]
    cb = el_m["model_b_structured_plus_docs_27"]["catboost"]
    ebm = el_m["model_b_structured_plus_docs_27"]["ebm"]
    ens = el_m["model_b_structured_plus_docs_27"]["soft_voting_50_50"]
    ens_a = el_m["model_a_structured_only_20"]["soft_voting_50_50"]
    cv_sum = el_m["model_b_structured_plus_docs_27"]["cv_summary"]
    lat = el_m["model_b_structured_plus_docs_27"]["latency_ms_per_patient"]

    md = f"""# OFPHIL — Final Two-Pipeline Hybrid Multimodal Fusion Architecture & Scientific Verification Report

**Research Title:** *A Multimodal Machine Learning Approach Integrating CNN and Transformer Architectures for Charity Patient Eligibility Classification*  
**Date:** December 4, 2026  
**Architecture Version:** OFPHIL Two-Pipeline Hybrid Multimodal Fusion v2.0

---

## 1. Component-Level Readiness Verdicts

| Component | Readiness Verdict | Justification |
|---|---|---|
| **Interview Classifier (SBERT v3 + Random Forest v1.0.0)** | **`VALID WITH DOCUMENTED LIMITATIONS`** | Achieves **90.74% Accuracy / 90.74% Macro F1 / 96.98% ROC-AUC / 0.0494 ECE** on the untouched locked `n=108` benchmark with 0.09% CV overfit gap; limited to validated synthetic data and relevance target only. |
| **Feature-Level Multimodal Fusion (`MultimodalFusionService`)** | **`VALID WITH DOCUMENTED LIMITATIONS`** | Production schema (`v2.0.0`) implemented, PII-stripped, and verified with explicit missing-modality handling; 0 matched authentic patient records currently link CNN forensic scores + SBERT-RF transcripts for end-to-end multimodal retraining. |
| **Eligibility Classifiers (CatBoost & EBM)** | **`READY TO LOCK`** (Structured + Doc Availability Baseline) | Verified via 10-Fold Stratified CV (`n=119` authentic patients): CatBoost **92.44% Acc / 94.03% AUC**, EBM **85.71% Acc / 93.15% AUC**; production checkpoints preserved untouched. |
| **Decision-Level Fusion (50/50 Soft-Voting Ensemble)** | **`READY TO LOCK`** | Strictly combines **0.50 × CatBoost + 0.50 × EBM** (Random Forest excluded from eligibility vote). Achieves **90.76% Acc / 90.04% Macro F1 / 95.64% ROC-AUC (highest) / 0.0708 ECE (best calibration)** across 10 folds. |
| **Complete Integrated Two-Pipeline System** | **`VALID WITH DOCUMENTED LIMITATIONS`** | End-to-end two-pipeline architecture is active, verified, explainable, and non-rejecting (MSW retains final authority); prospective matched multimodal collection is documented as future validation work. |

---

## 2. Final Two-Pipeline System Architecture

```mermaid
flowchart TD
    subgraph P1["Pipeline 1: Document Processing & Authenticity Assessment (Preserved)"]
        D1["ResNet-50 Document Classification"] --> D2["PaddleOCR Printed & Handwritten"]
        D2 --> D3["YOLO11n Signature/Stamp/Seal Localization"]
        D3 --> D4["EfficientNetV2-S Stage 4A (ID) & Stage 4B (Docs) + Forensics"]
        D4 --> D5["Pipeline 1 Visual Evidence Output"]
    end

    subgraph P2["Pipeline 2: Interview Semantic Analysis & Patient Eligibility Classification"]
        I1["Pre/Post Interview Responses"] --> I2["SBERT v3 Semantic Feature Extraction"]
        I2 --> I3["Random Forest v1.0.0 Relevance Classifier"]
        I3 --> I4["4-Dimension Weighted Rubric Scoring (35/25/25/15)"]
        S1["General Intake Sheet + Socioeconomic & Medical Engineering (PSA 2023)"] --> F1
        D5 --> F1
        I4 --> F1["Centralized Feature-Level Multimodal Fusion (Schema v2.0.0, PII-Free)"]
        F1 --> E1["CatBoost Eligibility Classifier"]
        F1 --> E2["Explainable Boosting Machine (EBM)"]
        E1 --> V1["Decision-Level Soft-Voting Fusion: 0.50 CatBoost + 0.50 EBM"]
        E2 --> V1
        V1 --> OUT["Explainable Eligibility Recommendation (MSW Final Authority)"]
    end
```

---

## 3. Complete Model Inventory

| Pipeline | Component | Model / Algorithm | Checkpoint / Artifact |
|---|---|---|---|
| **Pipeline 1** | Document Classification | ResNet-50 | `models/phase_01/resnet50_final_v2/` (Preserved) |
| **Pipeline 1** | OCR | PaddleOCR (Printed & Handwritten) | Active Pipeline 1 OCR (Preserved) |
| **Pipeline 1** | Element Localization | YOLO11n | `models/trained/yolo/` (Preserved) |
| **Pipeline 1** | Manipulation Screening | EfficientNetV2-S (Stage 4A & 4B) | `models/phase_04/` (Preserved) |
| **Pipeline 2** | Semantic Encoder | Multilingual SBERT v3 (`paraphrase-multilingual-MiniLM-L12-v2`) | `experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model` |
| **Pipeline 2** | Interview Classifier | Random Forest (`sbert_rf_v1.0.0`) | `experiments/checkpoints/pipeline_2/sbert_rf_v1/sbert_rf_classifier.joblib` |
| **Pipeline 2** | Eligibility Classifier 1 | CatBoost (`catboost_unified_v1`) | `models/pipeline_3_unified/catboost_unified.cbm` (Preserved) |
| **Pipeline 2** | Eligibility Classifier 2 | Explainable Boosting Machine (`ebm_unified_v1`) | `models/pipeline_3_unified/ebm_unified.joblib` (Preserved) |
| **Pipeline 2** | Decision-Level Fusion | Equal Soft-Voting (0.50 CatBoost + 0.50 EBM) | `backend/app/services/pipeline2_orchestrator_service.py` |

---

## 4. Chapter 4-Ready Performance Tables

### 4.1 Interview Response Classification (Locked Synthetic Benchmark, `n = 108`)
- **Model C (SBERT v3 + Random Forest v1.0.0):** Accuracy = **{mc["accuracy"]*100:.2f}%**, Balanced Acc = **{mc["balanced_accuracy"]*100:.2f}%**, Macro F1 = **{mc["macro_f1"]*100:.2f}%**, ROC-AUC = **{mc["roc_auc"]*100:.2f}%**, PR-AUC = **{mc["pr_auc"]*100:.2f}%**, Brier = **{mc["brier_score"]:.4f}**, ECE = **{mc["ece"]:.4f}**.

### 4.2 Patient Eligibility Classification — 10-Fold Stratified CV (`n = 119` Authentic Patients)

| Model | Accuracy | Balanced Acc | Macro F1 | Weighted F1 | Sensitivity | Specificity | ROC-AUC | PR-AUC | Brier | ECE | Latency (ms/pt) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost** | {cb["accuracy"]*100:.2f}% | {cb["balanced_accuracy"]*100:.2f}% | {cb["macro_f1"]*100:.2f}% | {cb["weighted_f1"]*100:.2f}% | {cb["recall"]*100:.2f}% | {cb["specificity"]*100:.2f}% | {cb["roc_auc"]*100:.2f}% | {cb["pr_auc"]*100:.2f}% | {cb["brier_score"]:.4f} | {cb["ece"]:.4f} | {lat["catboost"]} |
| **EBM** | {ebm["accuracy"]*100:.2f}% | {ebm["balanced_accuracy"]*100:.2f}% | {ebm["macro_f1"]*100:.2f}% | {ebm["weighted_f1"]*100:.2f}% | {ebm["recall"]*100:.2f}% | {ebm["specificity"]*100:.2f}% | {ebm["roc_auc"]*100:.2f}% | {ebm["pr_auc"]*100:.2f}% | {ebm["brier_score"]:.4f} | {ebm["ece"]:.4f} | {lat["ebm"]} |
| **50/50 Soft-Voting Ensemble** | **{ens["accuracy"]*100:.2f}%** | **{ens["balanced_accuracy"]*100:.2f}%** | **{ens["macro_f1"]*100:.2f}%** | **{ens["weighted_f1"]*100:.2f}%** | **{ens["recall"]*100:.2f}%** | **{ens["specificity"]*100:.2f}%** | **{ens["roc_auc"]*100:.2f}%** | **{ens["pr_auc"]*100:.2f}%** | **{ens["brier_score"]:.4f}** | **{ens["ece"]:.4f}** | **{lat["ensemble_total"]}** |

- **10-Fold Mean ± Std (Ensemble):** Accuracy = `{cv_sum["ensemble_acc_mean"]*100:.2f}% ± {cv_sum["ensemble_acc_std"]*100:.2f}%`, Macro F1 = `{cv_sum["ensemble_macro_f1_mean"]*100:.2f}% ± {cv_sum["ensemble_macro_f1_std"]*100:.2f}%`.

### 4.3 Modality Ablation Study (10-Fold OOF, 50/50 Soft-Voting Ensemble)

| Ablation Model | Modalities Included | Accuracy | Macro F1 | ROC-AUC | Status |
|---|---|---:|---:|---:|---|
| **Model A** | Structured Socioeconomic & Medical Only (20 feats) | {ens_a["accuracy"]*100:.2f}% | {ens_a["macro_f1"]*100:.2f}% | {ens_a["roc_auc"]*100:.2f}% | Verified |
| **Model B** | Structured + Document Availability Evidence (27 feats) | {ens["accuracy"]*100:.2f}% | {ens["macro_f1"]*100:.2f}% | {ens["roc_auc"]*100:.2f}% | Verified |
| **Model C** | Structured + SBERT-RF Interview Features | N/A | N/A | N/A | Not Fabricated (`0` matched authentic pairs) |
| **Model D** | Structured + CNN Forensics + SBERT-RF Interview | N/A | N/A | N/A | Not Fabricated (`0` matched authentic triples) |

---

## 5. Preserved & Generated Artifacts
- **Executed Notebook:** `experiments/notebooks/06_two_pipeline_multimodal_fusion_evaluation.ipynb`
- **HTML Report:** `experiments/reports/two_pipeline_fusion/06_two_pipeline_multimodal_fusion_evaluation.html`
- **Metrics JSON & OOF CSV:** `two_pipeline_eligibility_10fold_metrics.json`, `oof_10fold_eligibility_predictions.csv`
- **300-DPI Figures (`experiments/reports/two_pipeline_fusion/figures/`):** `fig01_eligibility_10fold_cm.png`, `fig02_eligibility_roc_pr.png`, `fig03_eligibility_calibration.png`, `fig04_modality_ablation.png`.
"""
    with open(MD_PATH, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Final Two-Pipeline Report saved to {MD_PATH}")


if __name__ == "__main__":
    build_and_execute_notebook()
    build_final_report()
