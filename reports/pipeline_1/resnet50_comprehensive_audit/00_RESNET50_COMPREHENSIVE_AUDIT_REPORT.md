# OFPHIL — Comprehensive ResNet-50 Dataset, Leakage, and Performance Audit
**Date**: 2026-12-08 | **Execution Mode**: CPU-only (2 threads; YOLO11s GPU training undisturbed)

## Executive Verdict
- **95.12% Accuracy**: **VERIFIED** on independent locked test set (`n = 205`, `macro_f1 = 94.02%`, `macro_roc_auc = 0.9973`, `best_epoch = 18/20`).
- **Overfitting**: **VERIFIED — Not Overfitted** (`val_loss = 0.3313 < train_loss = 0.5612`, `f1_gen_gap = 0.0606`).
- **Exact/Hash Leakage**: **VERIFIED — 0 overlaps** (`SHA256: 0/0/0`, `source_document_id: 0`).
- **Suspected/Unknown Risks**: (1) PNG-vs-JPEG format imbalance across categories (**SUSPECTED** shortcut risk); (2) `221` Government ID records tagged `UNVERIFIED_REPEATED_ID_PROVENANCE` (**UNKNOWN** multi-angle identity).
- **Recommendation**: **RETAIN `final_v3`** for active Pipeline 1 runtime without retraining; document format imbalance and unverified repeated-ID provenance in thesis limitations.
