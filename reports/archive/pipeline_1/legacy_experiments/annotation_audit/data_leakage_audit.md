# Pipeline 1 — Data Leakage & Duplicate Grouping Audit

**Audit Date:** 2026-11-30  
**Methods:** Exact byte-level `SHA-256` hashing + perceptual `dHash` (8x8, EXIF-transposed) across all **896** raw images and existing split manifests.

---

## 1. Duplicate & Near-Duplicate Inventory (`896` Raw Images)

| Detection Method | Unique Groups | Duplicate Groups | Files in Duplicate Groups | Cross-Class (`authentic` vs `fake`) Overlap |
|---|---:|---:|---:|---:|
| Exact `SHA-256` | 864 | **32** | 64 | **0** |
| Perceptual `dHash` | 851 | **43** | 88 | **0** |

- Within `government_id` specifically (EdgeNeXt-XXS scope): **8** exact `SHA-256` duplicate groups and **8** perceptual `dHash` duplicate groups exist.
- **Zero** exact or near-duplicate images cross between `authentic/` and `fake/`.

---

## 2. Existing Split Manifests Audited (Read-Only)

| Split Manifest | Split Counts | Grouping Method | Cross-Split Leakage (`SHA-256` / `dHash`) | Status for Stage 4A/4B |
|---|---|---|---|---|
| `group_split_manifest_resnet50.csv` | `570 train / 123 val / 132 test` | SHA-256 group split | **0** SHA-256 / **0** dHash cross-split groups | Safe for ResNet-50, but excludes `71` fake med certs and is not ID-stratified for EdgeNeXt |
| `data/processed/tampering/splits/train.csv` & `test.csv` | `1,361 train / 341 test` | Legacy clinical archive | N/A (`0` tampered samples) | Unusable for forgery training (`100%` authentic_original) |
| Dedicated EdgeNeXt-XXS grouped split | **None** | N/A | N/A | Must be created using combined `SHA-256` + `dHash` grouping before any Experiment A run |
| Dedicated TruFor grouped split | **None** | N/A | N/A | Blocked until pixel masks exist |

---

## 3. Recommendations (Not Implemented During Audit)

1. Group images by connected components of **both** `SHA-256` and `dHash` (Hamming distance `<= 4`) before generating any EdgeNeXt-XXS split.
2. Keep held-out test splits strictly untouched until final evaluation.
