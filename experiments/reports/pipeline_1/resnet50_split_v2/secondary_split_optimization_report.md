# ResNet-50 Secondary Group-Aware Split Optimization Report (Read-Only)

**Date:** 2026-11-30  
**Mode:** Read-Only Proposal (canonical `group_split_manifest_resnet50.csv`, original images, labels, and checkpoints untouched; zero model evaluation used to choose splits).

---

## 1. Mixed-Category & Large Template Cluster Investigation (`486` Connected Components)

- **Why mixed-category components exist (`5` components under `dHash <= 6`):**
  - `COMP_000` (`74` images: `71` `water_bill` + `1` indigency + `1` electricity + `1` medical) and `COMP_001` (`68` images: `29` `government_id` + `19` indigency + `12` electricity + `4` medical + `4` water) formed via **transitive `dHash <= 6` chaining** across bright white-paper / low-contrast backgrounds that share near-identical 8×8 horizontal gradient bitstrings.
- **Why `water_bill` and `electricity_bill` cannot achieve exact 70/15/15 image counts:**
  - `71/128` (`55.5%`) of all `water_bill` images lie inside one synthetic template cluster (`COMP_000`).
  - `59/138` (`42.8%`) of all `electricity_bill` images lie inside one synthetic Meralco template cluster.
  - Because a connected component must never be split across train/val/test, both giant clusters must stay in `train`, while the remaining independent components are stratified across `train / val / test`.
- **Medical Certificate limitation:** Only `21` independent pure-medical components (`27` total images, `4` inside `COMP_001`), so `val` and `test` each hold `3` independent components (`3` images each).

---

## 2. Candidate Split Comparison (All Verified `0` Cross-Split `dHash <= 6` Pairs)

| Candidate File | Seed | Strategy | Totals (`Tr / Va / Te`) | Any Class = 0 in Val/Test? | Cross-Split `dHash<=6` |
|---|---:|---|---|---|---|
| `candidate_split_seed101_70_15_15.csv` | 101 | Greedy squared-error (70/15/15) | `466 / 197 / 162` | **Yes** (`elec=0, water=0` in test) | `0` |
| `candidate_split_seed202_70_15_15.csv` | 202 | Greedy squared-error (70/15/15) | `466 / 197 / 162` | **Yes** (`elec=0, water=0` in test) | `0` |
| `candidate_split_seed303_65_20_15.csv` | 303 | Greedy squared-error (65/20/15) | `408 / 220 / 197` | **Yes** (`elec=0, water=0` in val) | `0` |
| **`candidate_split_seed404_balanced_70_15_15.csv`** | **404** | **Pin giant clusters (`>=30`) to train + stratify remaining components** | **`639 / 87 / 99`** | **No (all 5 classes covered)** | **`0`** |

---

## 3. Recommended Candidate (`candidate_split_seed404_balanced_70_15_15.csv`)

| Class | Images (`Train / Val / Test`) | Independent Components (`Train / Val / Test`) |
|---|---|---|
| `certificate_of_indigency` | `124 / 15 / 21` | `43 / 9 / 9` |
| `electricity_bill` | `120 / 9 / 9` | `35 / 8 / 8` |
| `government_id` | `261 / 53 / 58` | `220 / 47 / 47` |
| `medical_certificate` | `21 / 3 / 3` | `15 / 3 / 3` |
| `water_bill` | `113 / 7 / 8` | `27 / 6 / 6` |

**Recommendation:** Adopt `candidate_split_seed404_balanced_70_15_15.csv` (with `lic_f_098.png` excluded from `train` upon approval) because it guarantees **zero cross-split `dHash <= 6` leakage** and **full 5-class independent component coverage** in both validation and held-out test.

*Stopped before updating any training configuration — awaiting your explicit approval.*
