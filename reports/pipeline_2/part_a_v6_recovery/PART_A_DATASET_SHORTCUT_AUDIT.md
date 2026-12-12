# Pipeline 2 Part A — Dataset Quality & Shortcut Audit (1,266 Deduplicated Records)

**Date:** 2026-12-12  
**Mode:** CPU-Only Read-Only Audit (Zero training; V4–V6 checkpoints and original datasets preserved)

---

## 1. Confirmed Superficial Shortcuts Behind V6's 98.01%–99.60% Results

1. **Digit Presence Shortcut (`has_digits` single-feature AUC = `0.7602`):** `56.1%` of Relevant responses contain digits vs. only **`4.0%`** of Irrelevant responses.
2. **Response-Length Shortcut (`word_count` inverted AUC = `0.7249`; `char_len` = `0.7103`):** Relevant responses have median `11.0` words vs. `14.0` words for Irrelevant responses.
3. **Near-100%-Pure Template Keywords:**
   - **Positive-only (`pos / neg`):** `hanggang` (`105/0`), `check` (`103/0`), `around` (`84/0`), `exact` (`74/0`), `400` (`62/0`).
   - **Negative-only (`neg / pos`):** `kanina` (`125/0`), `today` (`77/0`), `medyo` (`74/0`), `time` (`66/1`), `sana` (`53/0`), `waiting` (`44/0`), `dito` (`43/0`).
4. **Repeated Template Families:** `265` unique `template_family_id`s across `1,266` rows (up to `27` repetitions per family; `113` families overlapped in V6's patient-disjoint split).

---

## 2. Corrected Dataset Preparation Plan (Before Any V7 Training)

1. **Eliminate Length & Digit Shortcuts:** Author/revise hard negatives that contain numbers (e.g., off-topic times, bus numbers, prices of unrelated items) and match word-length distributions (`8–18` words) across both Relevant and Irrelevant classes, plus add short Relevant answers (`3–6` words, e.g., `"Tricycle driver po, ₱8,000/month"`).
2. **Neutralize Pure Shortcut Keywords:** Paraphrase or replace repeated filler templates (`kanina`, `today`, `medyo`, `hanggang`, `check`, `exact`) so neither class is identifiable by single-word triggers.
3. **Disjoint Split Without V5 Imbalance:** Assign newly authored patient+template blocks cleanly into `dev` (~80%) and a **genuinely unseen, independently authored & human-validated test set** (~20%, ~200–250 balanced Q&A pairs) with `pid_overlap = 0` AND `template_family_overlap = 0` and ~50:50 class balance.
4. **Model Comparison Retained:** Evaluate **Standalone SBERT**, **Standalone Random Forest**, **Logistic Regression**, and **Combined SBERT + RF** (pure semantic features only, excluding `resp_word_count`/`has_digits` shortcuts) on the unseen test set.

---

## 3. Remaining Limitations

- Constructing a genuinely unseen, shortcut-free, human-validated test set (~200–250 Q&A pairs) requires manual authoring and MSW/researcher review before V7 training.
- Until that unseen test set is authored, **V4 (`84.19%` Accuracy, `84.17%` Macro F1, `0.9237` ROC-AUC, template-disjoint, 4 pure SBERT semantic features)** remains the most scientifically defensible Chapter 4 benchmark.
