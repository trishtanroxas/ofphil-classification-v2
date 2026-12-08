# Chapter 4 — SOP 2 (A.5): Element-Level Manipulation Assessment (Stage 4C Random Forest)

## 1. Dataset Distribution & Provenance Disclosure
Three independent binary Random Forest classifiers were evaluated using 5-fold `StratifiedGroupKFold` over connected source groups (merging `source_group` and `mask_dhash64` near-duplicate collisions) on verified element-level masks (`n = 888` deduplicated elements after excluding 214 weakly labeled elements). Ink seals (`61` authentic, `0` manipulated) and dry seals (`0` masks) were excluded from binary training due to insufficient class representation.

> **Mandatory Provenance & Shortcut Disclosure:** Across the verified element manifest, `doc_code` (`a` vs `f`) exhibits near-perfect correlation with `VERIFIED_AUTHENTIC` vs `VERIFIED_MANIPULATED` (`{'VERIFIED_AUTHENTIC': {'a': 803, 'f': 0}, 'VERIFIED_MANIPULATED': {'a': 0, 'f': 170}}`). Although `doc_code`, filenames, and paths were strictly excluded from the 12-feature allowlist, acquisition and resolution differences between authentic captures and synthetic documents may still act as indirect shortcuts. Accordingly, a scale-normalized 8-feature ablation (removing `width`, `height`, `fg_pixels`, `perimeter`) is reported alongside the full 12-feature model.

## 2. Table 4.x — Stage 4C Random Forest 5-Fold OOF Evaluation Results (Positive Class = MANIPULATED)
| Element | n (Auth/Manip) | Acc | Bal Acc | Prec | Recall | F1 (Pos) | ROC-AUC | PR-AUC | Brier | ECE | Gen Gap | Scale-Norm8 AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Signature | 314 (273/41) | 0.9363 | 0.8701 | 0.7442 | 0.7805 | 0.7619 | 0.9416 | 0.8559 | 0.0640 | 0.1195 | 0.0446 | 0.9360 |
| Logo | 396 (321/75) | 0.8712 | 0.8439 | 0.6250 | 0.8000 | 0.7018 | 0.9144 | 0.7862 | 0.0949 | 0.0989 | 0.0677 | 0.9295 |
| Stamp | 178 (134/44) | 0.9494 | 0.9435 | 0.8723 | 0.9318 | 0.9011 | 0.9886 | 0.9736 | 0.0437 | 0.0728 | 0.0310 | 0.9803 |


## 3. Scientific Limitations
1. Ink seals (`seal`) and dry seals (`dry_seal`) are unsupported for binary classification due to single-class or zero-sample availability.
2. Static binary signature stroke masks capture geometric morphology only and do **not** measure actual writing pressure, velocity, stroke order, or signer identity.
3. All Stage 4C checkpoints remain **experimental** and are not activated in production serving.
