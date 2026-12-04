# Final ResNet-50 Group-Aware Split Readiness Audit (Read-Only)

**Date:** 2026-11-30  
**Mode:** Read-Only Audit (no training started; all original manifests, images, labels, and checkpoints preserved).

---

## 1. Component-Level Grouping & Transitive Chaining Investigation

Threshold sensitivity across all 825 images (SHA-256 + `dHash <= T` connected components):

| `dHash` Threshold `T` | Total Components | Mixed-Category Components | Max Component Size | Independent Medical Components |
|---:|---:|---:|---:|---:|
| `0` (exact) | 781 | **0** | 5 | 27 |
| `2` | 698 | **0** | 9 | 27 |
| `4` | 595 | 4 | 17 | 27 |
| `6` | 486 | 5 | **74** (`COMP_000`) | 24 |

- **Confirmed Finding:** `dHash <= 6` **does** over-chain unrelated white-paper documents via transitive bridging (`max_component_size` jumps from `9` at `T=2` to `74` at `T=6`, producing `5` mixed-category clusters including `COMP_000` and `COMP_001`).
- **Grouping Improvement Option:** Using `SHA-256 + dHash <= 2` (or within-category `dHash <= 4`) eliminates cross-category white-paper chaining while still grouping exact/near-exact synthetic template duplicates.

---

## 2. Candidate Split Comparison (All 4 Candidates, `dHash <= 6`)

| Candidate | Seed | Totals (`Tr/Va/Te`) | Proportions | All 5 Classes Covered in Val & Test? | Cross-Split `dHash<=6` |
|---|---:|---|---|---|---|
| `seed101_70_15_15` | 101 | `466 / 197 / 162` | `56.5 / 23.9 / 19.6%` | **No** (`elec=0, water=0` in test) | `0` |
| `seed202_70_15_15` | 202 | `466 / 197 / 162` | `56.5 / 23.9 / 19.6%` | **No** (`elec=0, water=0` in test) | `0` |
| `seed303_65_20_15` | 303 | `408 / 220 / 197` | `49.5 / 26.7 / 23.9%` | **No** (`elec=0, water=0` in val) | `0` |
| **`seed404_balanced_70_15_15`** | **404** | **`639 / 87 / 99`** | **`77.5 / 10.5 / 12.0%`** | **Yes** | **`0`** |

---

## 3. Per-Class Support Adequacy Assessment (Candidate 4, `seed=404`)

| Class | Val Images (Comps) | Test Images (Comps) | Adequacy Assessment |
|---|---:|---:|---|
| `government_id` | `53` (`47`) | `58` (`47`) | **ADEQUATE** |
| `certificate_of_indigency` | `15` (`9`) | `21` (`9`) | **ADEQUATE** |
| `electricity_bill` | `9` (`8`) | `9` (`8`) | **LIMITED** (42.8% of class sits in one synthetic Meralco cluster pinned to train) |
| `water_bill` | `7` (`6`) | `8` (`6`) | **LIMITED** (55.5% of class sits in `COMP_000` pinned to train) |
| `medical_certificate` | `3` (`3`) | `3` (`3`) | **STATISTICALLY SMALL** (only 27 total authentic images in entire dataset) |

---

## 4. Final Fine-Tuning Readiness Verdict

- **Verdict:** **READY FOR CONTROLLED RETRAINING (WITH DOCUMENTED SUPPORT LIMITATIONS)** using **Candidate 4 (`candidate_split_seed404_balanced_70_15_15.csv`, excluding corrupted `lic_f_098.png` from `train`)** — OR, if you prefer tighter `dHash <= 2` grouping to eliminate white-paper transitive chaining and recover larger val/test support for `electricity_bill` and `water_bill`, approve regenerating a `dHash <= 2` split first.
- **No training started — awaiting your explicit approval.**
