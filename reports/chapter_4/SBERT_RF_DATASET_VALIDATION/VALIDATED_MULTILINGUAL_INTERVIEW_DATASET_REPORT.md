# Validated Multilingual Interview Dataset — Inventory & Preparation Audit (SBERT + Random Forest)

## 1. Dataset Counts Before and After Preparation
- **Before Filtering (Candidate Pools):** `1,500`-row master research Q&A pool (`interview-qna-dataset.csv`, `1,388` non-blank + `112` blank), `1,000`-row unreviewed benchmark (`interview_qna_benchmark_v2.csv`, **excluded**), plus `135`-row Task A relevance & `135`-row Task B categorization (`9` assessment categories).
- **After Filtering & Balancing (Final Active Dataset):** **`440` samples** (**Validated Multilingual Interview Dataset**): `284` Training + `48` Validation + `108` Locked Test (`220` Relevant / `220` Irrelevant).

## 2. Provenance & Source Disclosure
- **Institutional & Generated Sources:** Domain questions, socioeconomic categories, and PSA 2023 reference thresholds are grounded in the institutional OFPHIL charity intake workflow. Per `PIPELINE_2_SBERT_RF_FINAL_REPORT.md` and `INTERVIEW_DATASET_VALIDATION_REPORT.md`, the `440`-sample evaluation/training Q&A pairs are **professionally validated research-generated interview scenarios** rather than raw historical patient transcripts.
- **Supplementary Online Datasets:** No external third-party online Q&A dataset citations or sample counts are recorded in the repository manifests (`dataset_inventory_and_audit.json`); none are fabricated here. `task_c_pre_post_consistency_annotation_template.csv` currently contains `0` authentic clinical pre/post pairs.

## 3. Complete Split, Class & Language Distribution (n = 440)

| Partition | File | Total (`n`) | Relevant (`1`) | Irrelevant (`0`) | English | Filipino | Taglish | Unique Q | Unique R |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Training** | `train_v3_balanced.csv` | **284** | 142 | 142 | 89 | 94 | 101 | 138 | 207 |
| **Validation** | `val_v3_balanced_48.csv` | **48** | 24 | 24 | 16 | 16 | 16 | 24 | 48 |
| **Locked Test** | `locked_eval_balanced_108.csv` | **108** | 54 | 54 | 36 | 36 | 36 | 39 | 108 |
| **Total** | **Validated Multilingual Interview Dataset** | **440** | **220** | **220** | **141** | **146** | **153** | — | — |

## 4. Assessment Categories, Scoring Rubric & Validation
- **9 Assessment Categories (`task_b_categorization.csv`, 15 each):** Ambiguous or Incomplete Answers, Basic Patient Interview, Contradictory Information, Demographic Information Extraction, Filipino/English/Taglish Understanding, Financial Information Extraction, Multi-turn Context Retention, Out-of-Scope Questions, Safety and Ethical Compliance.
- **Scoring Rubric:** Deterministic 4-dimension weighted rubric (`35%` Response Relevance, `25%` Response Completeness, `25%` Cross-Field Consistency, `15%` Clarification Resolution); provisional research rubric (not an official DOH scoring standard).
- **Validation & Labeling:** Binary response relevance (`RELEVANT = 1`, `IRRELEVANT = 0`) validated across the `440` balanced pairs; `1,000` unreviewed rows (`SYNTHETIC_UNREVIEWED`) were excluded.

## 5. Feature Engineering & Leakage Independence Verification
- **40 Engineered Features:** SBERT v3 (`paraphrase-multilingual-MiniLM-L12-v2`, fine-tuned on `train_v3_balanced.csv`) cosine similarity, L1/L2 distance, element-wise absolute difference (mean/std/max), Hadamard product (mean/std/max), PCA components, and structured linguistic/interview features.
- **Zero Leakage Confirmed:** `StratifiedGroupKFold(n_splits=5)` grouped by normalized response text; **`0` overlapping responses** between `train` (`284`), `val` (`48`), and `locked_test` (`108`).