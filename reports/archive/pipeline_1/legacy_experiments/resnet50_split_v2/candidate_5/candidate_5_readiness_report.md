# ResNet-50 Candidate 5 — Strict Grouping (`SHA-256 + dHash <= 2`) & Leakage Validation Report

**Date:** 2026-11-30  
**Mode:** Read-Only Proposal (original manifest, images, labels, and checkpoints untouched; zero model training or accuracy-based selection).  
**Proposed Cleaned Manifest:** `experiments/reports/pipeline_1/resnet50_split_v2/candidate_5/candidate_split_5_dhash2_seed505.csv` (`824` readable images; `lic_f_098.png` excluded in proposed manifest only).  
**Residual Similarity Log:** `experiments/reports/pipeline_1/resnet50_split_v2/candidate_5/residual_dhash_3_to_6_pairs.csv` (`281` cross-split `dHash 3–6` pairs categorized).

---

## 1. Candidate 5 vs. Candidate 4 Comparison

| Metric | Candidate 4 (`seed=404`, `dHash <= 6`) | **Candidate 5 (`seed=505`, `dHash <= 2`)** |
|---|---|---|
| Readable Images | 825 (includes `lic_f_098.png`) | **824** (`lic_f_098.png` excluded) |
| Independent Components | 486 | **697** |
| Mixed-Category Components | 5 | **0** |
| Largest Component Size | 74 (`COMP_000`) | **9** |
| Split Totals (`Tr / Va / Te`) | `639 / 87 / 99` (`77.5 / 10.5 / 12.0%`) | **`577 / 128 / 119` (`70.0 / 15.5 / 14.4%`)** |
| Exact `SHA-256` Cross-Split | `0` | **`0`** |
| `dHash <= 2` Cross-Split | `0` | **`0`** |
| Residual `dHash 3–6` Cross-Split | `0` (via over-chaining) | `281` (`227` synthetic template, `41` cross-cat white paper, `13` authentic/mixed) |

---

## 2. Candidate 5 Per-Class Support (`Train / Val / Test`)

| Class | Images (`Tr / Va / Te`) | Independent Components (`Tr / Va / Te`) |
|---|---|---|
| `certificate_of_indigency` | `105 / 31 / 24` | `73 / 15 / 15` |
| `electricity_bill` | `95 / 21 / 22` | `77 / 16 / 16` |
| `government_id` | `264 / 54 / 53` | `247 / 53 / 53` |
| `medical_certificate` | `19 / 4 / 4` | `19 / 4 / 4` |
| `water_bill` | `94 / 18 / 16` | `73 / 16 / 16` |

---

## 3. Final Recommendation & Verdict

**Verdict:** **B. READY WITH DOCUMENTED LIMITATIONS**

- **Recommendation:** Adopt **Candidate 5 (`candidate_split_5_dhash2_seed505.csv`)** over Candidate 4. It eliminates all 5 mixed-category white-paper mega-clusters, restores exact `70 / 15 / 15` proportions, and more than doubles `electricity_bill` (`21/22`) and `water_bill` (`18/16`) validation/test support while maintaining **`0` exact SHA-256** and **`0` `dHash <= 2`** cross-split leakage.
- **Documented Limitations:**
  1. `227` synthetic same-template pairs (`dHash 3–6`) and `13` authentic/mixed residual pairs cross splits — report **Authentic-Only** vs. **Synthetic-Only** validation metrics separately during evaluation.
  2. `medical_certificate` remains statistically small (`4` val / `4` test) due to only `27` total authentic samples in the dataset.

**Stopped before modifying any training configuration — waiting for your explicit approval.**
