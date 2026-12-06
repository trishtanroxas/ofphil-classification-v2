# Stage 4B — Minority-Class (`AUTHENTIC`) Improvement Implementation Report

**Date:** 2026-11-30  
**Status:** **IMPLEMENTED & DRY-RUN VERIFIED (No Training Launched)**  
**Preservation Guarantee:** `group_split_manifest_stage4b_corrected.csv` (`469/101/100`), `train_efficientnetv2s_documents.py`, and baseline checkpoints in `stage4b_efficientnetv2s_documents/` remain completely untouched.

---

## 1. Class-Weight Calculation (Training Split Only)
- **Train Split (`469` images across `254` atomic groups):**
  - Class `0 = AUTHENTIC`: `n_0 = 209` (`44.6%`) → inverse-frequency weight `469 / (2 × 209) = 1.1220`
  - Class `1 = SYNTHETIC_MANIPULATED`: `n_1 = 260` (`55.4%`) → inverse-frequency weight `469 / (2 × 260) = 0.9019`

---

## 2. Two Isolated Experiments

| Experiment | Config YAML | Sampling | Loss | Isolated Checkpoint Dir |
|---|---|---|---|---|
| **Experiment A** | `stage4b_expA_aug_class_weight.yaml` | Natural (`shuffle=True`) | Weighted `CrossEntropyLoss([1.1220, 0.9019], label_smoothing=0.03)` | `experiments/checkpoints/pipeline_1/stage4b_expA_aug_class_weight/` |
| **Experiment B** | `stage4b_expB_aug_oversample.yaml` | `WeightedRandomSampler([1.1220, 0.9019])` | Unweighted `CrossEntropyLoss(label_smoothing=0.03)` | `experiments/checkpoints/pipeline_1/stage4b_expB_aug_oversample/` |

- **Shared Conservative Training-Only Augmentation:** `RandomRotation(±4°)`, `RandomPerspective(0.06, p=0.25)`, `ColorJitter(0.15/0.15/0.10/0.01)`, `GaussianBlur(p=0.20)`, `RandomResolutionJitter(0.85..1.0, p=0.20)`, `RandomJpegCompression(q=70..95, p=0.25)` — no flips, never applied to validation/test.
- **Provenance Tracking:** Every epoch logs both `train_augmented_views` (`469`) and `train_unique_document_groups_seen` (distinct `group_id`s), never counting augmented views as independent documents.
- **Guardrails & Persistence:** Aborts if any split lacks either class; flushes `training_history.json` after every epoch; keeps `test` (`100` images) strictly locked.
