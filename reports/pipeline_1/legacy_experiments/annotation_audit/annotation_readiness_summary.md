# Pipeline 1 — Annotation Readiness Summary (EdgeNeXt-XXS & TruFor)

**Audit Date:** 2026-11-30  
**Audit Type:** Read-Only Dataset, Label, Mask, Quality, and Leakage Audit (No training executed; no files modified).

---

## Final Readiness Table

| Component / Experiment | Status | Main Reason |
|---|---|---|
| **EdgeNeXt: Authentic vs. Synthetic Manipulated** | **`CONDITIONALLY_READY`** | `82` verified authentic IDs and `290` verified synthetic manipulated IDs exist on disk, but **87.8% (`72/82`) of authentic IDs are photocopies vs. 100% color digital renders for synthetic IDs** (severe modality confound); `8` ID duplicate groups need a dedicated grouped split; `4` stale CSV paths need cleanup; and `train_edgenext.py` requires a reviewed synthetic-experiment config/loop. |
| **EdgeNeXt: Authentic vs. Real-World Counterfeit** | **`BLOCKED`** | **`0`** verified real-world counterfeit IDs exist in the repository (`INSUFFICIENT_DATA`). Synthetic manipulated samples must not be substituted. |
| **TruFor + NoisePrint++** | **`BLOCKED`** | **`0`** pixel-level manipulation masks exist on disk (`590/590` rows in `forgery_localization_manifest.csv` are `NOT_AVAILABLE_ANNOTATOR_BBOX_ONLY`), and the full GRIP-UNINA TruFor SegFormer/CMX decoder is not integrated (only NoisePrint++ DnCNN residual extraction is implemented). |

---

## Accompanying Audit Reports

1. [annotation_inventory.md](annotation_inventory.md)
2. [edgenext_annotation_audit.md](edgenext_annotation_audit.md)
3. [trufor_mask_audit.md](trufor_mask_audit.md)
4. [annotation_quality_report.md](annotation_quality_report.md)
5. [data_leakage_audit.md](data_leakage_audit.md)
6. [annotation_readiness_summary.md](annotation_readiness_summary.md)

## PII-Redacted Visual Previews

- `previews/edgenext_verified_authentic_preview.png`
- `previews/edgenext_synthetic_manipulated_preview.png`
- `previews/trufor_missing_mask_preview.png`
