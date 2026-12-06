# OFPHIL — SBERT & Interview Random Forest Overfitting and Generalization Audit

## 1. Final Conclusions
- **SBERT (`sbert_master_1500`):** **`SYNTHETIC TEMPLATE SHORTCUT RISK`** (with mild-to-no classical train-val overfitting, `train_mse = 0.00071` vs `val_mse = 0.00252`).
- **Interview Random Forest (`interview_rf_master_1500`):** **`SYNTHETIC TEMPLATE SHORTCUT RISK` + `REDUNDANT CLASSIFICATION BOUNDARY`** (`100.0%` row-level prediction agreement with SBERT; `0/192` disagreements; `95.69%` of Gini importance comes from SBERT scalar features vs `4.31%` from linguistic features).

## 2. Key Diagnostic Evidence
1. **Cross-Partition Template-Family Overlap:** **`100 / 102`** (`98.0%`) of test `template_family` values also appear in training! Even with `0` patient-group overlap, shared synthetic response templates make in-distribution separation unusually clean (`98.44%` test acc).
2. **Cross-Split Semantic Near-Duplicates:** **`97.4%`** of test responses have cosine similarity `>= 0.95` to at least one training response (`99.48%` have `>= 0.90`).
3. **Response-Length Shortcut:** Relevant mean length = `84.8` chars (median `84`) vs. Irrelevant mean length = `65.5` chars (median `66`).
4. **Random Forest Contribution:** On the locked test set (`n = 192`), SBERT and SBERT-Enhanced RF produced **identical** confusion matrices (`TN=71, FP=0, FN=3, TP=118`, `0` row-level disagreements). RF does **not** improve classification accuracy over SBERT, but it provides well-calibrated probabilities (`Brier = 0.01302`, `ECE = 0.01681`).
5. **Out-of-Distribution Robustness Stress Test (`24` independent provisional examples):**
   - **SBERT:** Overall Acc = **`62.50%`**, Macro F1 = **`0.6243`**
   - **SBERT-Enhanced RF:** Overall Acc = **`62.50%`**, Macro F1 = **`0.6190`**
   - *(Drops from `98.44%` in-distribution to `62.50%` / `62.50%` on natural OOD/hard-negative stress cases confirm that the `98.44%` score partially reflects synthetic template regularity rather than pure real-world generalization.)*

## 3. Corrective Action Before Manuscript Finalization
- **No retraining required** if transparently framed in Chapter 4: explicitly disclose `template_family` overlap (`100/102`), report the OOD robustness stress-test accuracy (`62.50%` / `62.50%`) alongside the `98.44%` in-distribution test accuracy, and state honestly that SBERT-Enhanced RF matches (rather than surpasses) SBERT accuracy while adding calibrated probability estimates.
