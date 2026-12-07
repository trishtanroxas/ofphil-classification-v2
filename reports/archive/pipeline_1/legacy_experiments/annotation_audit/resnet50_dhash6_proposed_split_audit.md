# ResNet-50 — Read-Only Proposed `dHash <= 6` Connected-Component Split Audit

**Date:** 2026-11-30  
**Mode:** Read-only design & audit (canonical manifest, images, labels, and checkpoints preserved untouched; no training launched).  
**Proposed Manifest:** `data/interim/document_processing/ground_truth_annotations/proposed_group_split_manifest_resnet50_dhash6.csv` (`seed = 42`)

---

## 1. Leakage Comparison: Current vs. Proposed Split

| Metric | Current Manifest (`SHA-256` only) | Proposed Manifest (`SHA-256` + `dHash <= 6`) |
|---|---:|---:|
| Total Rows | 825 | 824 valid + 1 unsafe excluded (`lic_f_098.png`) |
| Independent Connected Components | 793 (SHA-256 only) | **553** (`70` multi-image groups, `1` mixed-category) |
| Cross-Split `dHash <= 6` Pairs | **292** | **0** |
| Split Sizes (`train / val / test`) | `570 / 123 / 132` (`69.1% / 14.9% / 16.0%`) | **`536 / 158 / 130`** (`65.0% / 19.2% / 15.8%`) |

---

## 2. Per-Class Group Diversity & Proposed Split Counts

| Document Category | Independent Groups (`dHash <= 6`) | Proposed Train (`536`) | Proposed Val (`158`) | Proposed Test (`130`) | Diversity Assessment |
|---|---:|---:|---:|---:|---|
| `government_id` | 331 | 258 | 58 | 55 | Sufficient |
| `certificate_of_indigency` | 74 | 112 | 27 | 21 | Moderate |
| `electricity_bill` | 69 | 63 | 60 | 15 | **Template-clustered** (large synthetic cluster in `val`) |
| `water_bill` | 52 | 84 | 9 | 35 | **Template-clustered** (large synthetic cluster in `test`) |
| `medical_certificate` | **27** | 19 | **4** | **4** | **Insufficient group diversity** (only 4 val / 4 test) |

## 3. Unsafe / Excluded Sample

- `lic_f_098.png` (`government_id`, previously in `train`): excluded due to corrupted image data stream (`unrecognized data stream contents`).

## 4. Impact & Approval Request

- Enforcing `dHash <= 6` eliminates **`292`** template/near-duplicate cross-split pairs, preventing inflated validation accuracy on synthetic bill/certificate templates.
- Because large synthetic template clusters move as indivisible units, sample proportions shift slightly (`65.0% / 19.2% / 15.8%`) and `medical_certificate` has only `4` validation and `4` test samples.
- **Status:** Awaiting your explicit approval before activating `proposed_group_split_manifest_resnet50_dhash6.csv` in `resnet50.yaml`.
