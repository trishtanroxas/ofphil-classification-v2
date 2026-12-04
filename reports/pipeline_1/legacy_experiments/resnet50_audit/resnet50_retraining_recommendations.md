# ResNet-50 Retraining Recommendations

## Retraining Verdict: **YES — Controlled Retraining Is Justified After 4 Targeted Fixes**

1. **Apply approved exclusion of corrupted `lic_f_098.png`** (`569` train / `123` val / `132` held-out test).
2. **Add `CosineAnnealingLR(T_max=epochs, eta_min=1e-6)` + Early Stopping (`patience=3` on `val_loss` / `val_macro_f1`)** to eliminate post-Epoch-5 overfitting.
3. **Add `Dropout(0.3)` before `fc` + `CrossEntropyLoss(label_smoothing=0.05)`** and **stronger domain-invariant augmentation** (`RandomGrayscale(p=0.15)` + JPEG compression/blur) to reduce PNG/photocopy shortcut learning.
4. **Report authentic-only vs. synthetic-only validation metrics separately** alongside overall Macro-F1 (and flag `medical_certificate` `n=4` uncertainty explicitly).

*No training started and no files/checkpoints modified — awaiting explicit user approval.*

---

## Addendum — Why Validation Accuracy Reached 99.19% & Scientific Integrity Policy

1. **Legitimate Visual Separability:** The 5 document classes (ID cards, utility bills, barangay indigency certificates, medical certificates) have distinct global layouts; high accuracy (>95%) is expected for pretrained ResNet-50.
2. **Confirmed Inflation Factors:**
   - **219 perceptual near-duplicate / same-template pairs (`dHash <= 6`)** across `train` and `val` (e.g., `ind_f_034.jpg` ↔ `ind_f_089.jpg`, Hamming = `1`).
   - **File-format & domain shortcuts:** `.png` appears exclusively in `government_id` (`240`) and `electricity_bill` (`30`); `medical_certificate` has only `4` validation samples.
3. **Scientifically Justified Generalization Fixes (No Artificial Accuracy Reduction):**
   - Group perceptual near-duplicates (`dHash <= 6`) into connected components before splitting so same-template synthetic siblings never cross splits.
   - Report **Authentic-Only** vs. **Synthetic-Only** validation metrics separately.
   - Apply standard regularization (`CosineAnnealingLR`, `Dropout(0.3)`, `label_smoothing=0.05`, early stopping `patience=3`) and domain-invariant augmentation (`RandomGrayscale(p=0.15)`).
   - **Integrity Rule:** Never inject random errors, corrupt labels, or artificially cap performance to force accuracy into `85–98%`. If legitimate accuracy after template-grouped splitting remains `>98%`, report the true result honestly.
