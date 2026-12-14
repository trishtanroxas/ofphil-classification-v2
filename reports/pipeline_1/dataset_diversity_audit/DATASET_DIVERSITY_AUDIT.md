# Synthetic Dataset Diversity and Redundancy Audit (EfficientNetV2-S)

**Mode:** Strictly Read-Only Audit (zero files deleted, zero datasets modified, locked test set untouched, zero model training initiated).

## 1. Overall Inventory & Duplication Summary
- **Total Audited Images:** `1357` (`667` authentic, `690` synthetic) across 5 categories (`data/raw/supporting document/physical/`).
- **Exact Duplicates (SHA-256):** `35` exact duplicate file(s) detected.
- **Perceptual Near-Duplicates (64-bit dHash, Hamming ≤ 10):** `474` near-duplicate image(s) grouped into recurring template families.
- **Excessively Represented Synthetic Template Families (>15% category share & n ≥ 5):** `4` cluster(s) flagged in `template_cluster_manifest.csv`.

## 2. Per-Category Template Family Diversity & Replacement Requirements
| Category | Authentic (n) | Auth. Families | Synthetic (n) | Synth. Families | Rec. Synth. Exclusions | Remaining Usable Synth. | Priority |
|---|---:|---:|---:|---:|---:|---:|---|
| certificate_of_indigency | 100 | 94 | 100 | 10 | 52 | 48 | High |
| electricity_bill | 100 | 83 | 100 | 17 | 76 | 24 | High |
| government_id | 267 | 237 | 290 | 203 | 50 | 240 | High |
| medical_certificate | 100 | 65 | 100 | 95 | 1 | 99 | Moderate |
| water_bill | 100 | 76 | 100 | 3 | 93 | 7 | High |

## 3. Image Acquisition & Domain Characteristics
- Authentic vs. synthetic resolution, aspect ratio, file size (KB), mean brightness, and Laplacian blur variance are recorded per image in `synthetic_dataset_audit.csv`.
- **Key Finding:** Physical camera-captured authentic documents exhibit broader brightness/blur variance and natural lighting gradients compared to digitally rendered synthetic templates; preserving visible synthetic markings while expanding independent template families is required before any future retraining.

## 4. Objective Exclusion Criteria (`recommended_training_exclusions.csv`)
1. Exclude all exact SHA-256 duplicates beyond the first occurrence.
2. Cap any single synthetic template cluster (`dHash Hamming <= 10`) at `5` representative training samples to prevent template memorization.
3. Never modify or prune the locked test set, and never select samples to hit a target accuracy.

## 5. Proposed Separate Controlled Manipulation Dataset
Before any future EfficientNetV2-S retraining, construct a separate **Controlled Manipulation Dataset** with documented ground-truth provenance:
- Derived from verified unaltered templates with explicit manipulation logs (text substitution, date/amount alteration, copy-move, splicing, and localized digital edits).
- Apply matched acquisition degradations (camera blur, uneven lighting, JPEG re-compression) to both unaltered and manipulated counterparts so the classifier learns manipulation artifacts rather than acquisition shortcuts.
- **Status:** Audit complete. **Stopped — awaiting researcher approval before dataset revision or training.**
