# Chapter 4 SOP 2 — Manuscript-Ready Tables (Revised Interview Semantic Analysis)

## Table 4.x — Interview Dataset Split, Phase, Relevance, and Language Distribution (N = 1,500)

| Split | Total Records (%) | Unique Patient Groups | Pre-Interview | Post-Interview | Relevant (1) | Irrelevant/Missing (0) | Missing Response Gate | Nonblank Usable (SBERT/RF) | English | Filipino | Taglish |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Training | 1,050 (70.00%) | 105 | 525 | 525 | 512 | 538 | 79 | 971 | 362 | 348 | 340 |
| Validation | 240 (16.00%) | 24 | 120 | 120 | 117 | 123 | 15 | 225 | 78 | 85 | 77 |
| Testing | 210 (14.00%) | 21 | 105 | 105 | 121 | 89 | 18 | 192 | 60 | 67 | 83 |
| **Total** | **1,500 (100.00%)** | **150** | **750** | **750** | **750** | **750** | **112** | **1,388** | **500** | **500** | **500** |

*Note: Zero patient-group overlap and zero template-family overlap exist across splits. All 1,500 records derive from fictional research scenarios with provisional researcher-developed annotations.*

---

## Table 4.x — SBERT Semantic Relevance Evaluation Results Across Splits, Phases, Languages, and Generalization Benchmarks

| Evaluation Subset | $n$ | Threshold | Accuracy | Precision | Recall | F1-Score | Macro F1 | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Training (Nonblank) | 971 | 0.33 | 96.09% | 93.09% | 100.00% | 0.9642 | 0.9605 | 0.9946 | 0.9933 |
| Validation (Nonblank) | 225 | 0.33 | 83.11% | 76.51% | 97.44% | 0.8571 | 0.8253 | 0.8998 | 0.8929 |
| **Test — Unseen-Template (Nonblank)** | **192** | **0.33** | **83.33%** | **83.46%** | **91.74%** | **0.8740** | **0.8139** | **0.9078** | **0.9395** |
| Test — Pre-Interview | 96 | 0.33 | 81.25% | 82.09% | 90.16% | 0.8594 | 0.7891 | 0.9049 | 0.9407 |
| Test — Post-Interview | 96 | 0.33 | 85.42% | 84.85% | 93.33% | 0.8889 | 0.8384 | 0.9120 | 0.9389 |
| Test — English | 57 | 0.33 | 96.49% | 94.87% | 100.00% | 0.9737 | 0.9605 | 0.9973 | 0.9986 |
| Test — Taglish | 76 | 0.33 | 84.21% | 89.58% | 86.00% | 0.8776 | 0.8277 | 0.8823 | 0.9370 |
| Test — Filipino | 59 | 0.33 | 69.49% | 67.39% | 91.18% | 0.7750 | 0.6507 | 0.7976 | 0.8411 |
| Historical OOD Benchmark | 24 | 0.33 | 79.17% | 84.62% | 78.57% | 0.8148 | 0.7884 | 0.8429 | 0.8749 |
| Independent Stress Set | 60 | 0.33 | 86.67% | 78.95% | 100.00% | 0.8824 | 0.8643 | 1.0000 | 1.0000 |

*Note: SBERT unseen-template test confusion matrix: TN = 49, FP = 22, FN = 10, TP = 111; average inference latency = 1.02 ms/pair.*

---

## Table 4.x — Interview Random Forest Classification and Calibration Evaluation Results

| Evaluation Subset | $n$ | Threshold | Accuracy | Precision | Recall | F1-Score | Macro F1 | ROC-AUC | PR-AUC | Brier Score | ECE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Training (Nonblank) | 971 | 0.51 | 97.53% | 96.21% | 99.22% | 0.9769 | 0.9752 | 0.9978 | 0.9978 | 0.01717 | 0.01584 |
| Validation (Nonblank) | 225 | 0.51 | 80.89% | 84.91% | 76.92% | 0.8072 | 0.8089 | 0.9018 | 0.9125 | 0.16284 | 0.14041 |
| **Test — Unseen-Template (Nonblank)** | **192** | **0.51** | **81.77%** | **93.00%** | **76.86%** | **0.8416** | **0.8135** | **0.9041** | **0.9288** | **0.16032** | **0.15607** |
| Test — English | 57 | 0.51 | 98.25% | 97.37% | 100.00% | 0.9867 | 0.9805 | 0.9973 | 0.9986 | 0.01384 | 0.02611 |
| Test — Taglish | 76 | 0.51 | 80.26% | 94.87% | 74.00% | 0.8315 | 0.7967 | 0.8954 | 0.9323 | 0.19949 | 0.21799 |
| Test — Filipino | 59 | 0.51 | 67.80% | 82.61% | 55.88% | 0.6667 | 0.6776 | 0.8112 | 0.8296 | 0.25138 | 0.27906 |
| Historical OOD Benchmark | 24 | 0.51 | 70.83% | 81.82% | 64.29% | 0.7200 | 0.7078 | 0.8357 | 0.8792 | 0.24624 | 0.26932 |
| Independent Stress Set | 60 | 0.51 | 100.00% | 100.00% | 100.00% | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.00081 | 0.01985 |

*Note: Interview Random Forest unseen-template test confusion matrix: TN = 64, FP = 7, FN = 28, TP = 93. SBERT semantic features account for 94.24% of total Gini feature importance.*

---

## Table 4.x — Five Interview Assessment Indicators: Implementation Status, Scoring Criteria, and Dataset Distribution (N = 1,500)

| Assessment Indicator | Implementation & Validation Status | Scoring Criteria | Score 1.0 (%) | Score 0.5 (%) | Score 0.0 (%) | Not Applicable / Not Assessable (%) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Response Relevance** | Implemented & empirically evaluated (SBERT + RF on $n = 1,388$; missing gate on $n = 112$) | Binary: 1 = relevant; 0 = irrelevant or missing | 750 (50.00%) | — | 750 (50.00%) | 0 (0.00%) |
| **Information Completeness** | Rule-based / provisional annotation (not empirically validated as standalone ML model) | 3-level: 1.0 = complete; 0.5 = partial; 0.0 = incomplete/irrelevant | 601 (40.07%) | 149 (9.93%) | 750 (50.00%) | 0 (0.00%) |
| **Information Consistency** | Rule-based / provisional annotation (requires paired pre/post records) | Binary + NaN: 1.0 = consistent; 0.0 = inconsistent; NaN = N/A | 174 (11.60%) | — | 169 (11.27%) | 1,157 (77.13%) |
| **Cross-Field Consistency** | Rule-based / provisional annotation (requires cross-field numeric/document links) | Binary + NaN: 1.0 = consistent; 0.0 = inconsistent; NaN = N/A | 27 (1.80%) | — | 6 (0.40%) | 1,467 (97.80%) |
| **Clarification Resolution** | Rule-based / provisional annotation (applies to post-interview follow-ups) | Binary + NaN: 1.0 = resolved; 0.0 = unresolved; NaN = N/A | 70 (4.67%) | — | 545 (36.33%) | 885 (59.00%) |

*Note: No overall weighted interview score is computed. Explicit `Not Applicable / Not Assessable` (`NaN`) statuses are preserved.*
