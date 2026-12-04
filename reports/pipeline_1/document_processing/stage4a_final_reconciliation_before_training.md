# Stage 4A — Final Reconciliation Report Before Training (Read-Only)

**Date:** 2026-11-30  
**Mode:** Strict read-only verification. Zero datasets, annotations, labels, splits, scripts, or checkpoints were modified.

---

## 1. Verification Checklist (PASS / FAIL)

| # | Verification Check | Result | Verified Evidence |
|---|---|---:|---|
| 1 | `stage4a_unmatched_records_review.csv` (`76` rows) excluded from manifest | **PASS** | **`0 / 76`** unmatched records appear in the `443`-image manifest |
| 2 | Unresolved / unreadable records excluded | **PASS** | `0` unreadable images; `2` missing synthetic draft files, `1` `NEEDS_VERIFICATION`, and `73` duplicate/stale `scan/government_id/id_s_*.jpg` paths excluded |
| 3 | Zero automatic relabeling or substitution | **PASS** | **`0`** `authenticity_label` or `verification_status` differences between pre-repair backup and repaired CSV |
| 4 | Reconciliation: `896` repaired paths vs. `443` Stage 4A manifest | **PASS** | Explained below (`896` spans all 5 document categories; `372` repaired `government_id` + `71` already-valid `scan` = `443` Stage 4A images) |
| 5 | All `443` manifest entries resolve to readable images | **PASS** | **`443 / 443`** decoded via `ImageOps.exif_transpose(Image.open(p)).convert("RGB")` |
| 6 | Exact split counts match expected table | **PASS** | Train `310` (`107`/`203`), Val `67` (`23`/`44`), Test `66` (`23`/`43`), Total `443` (`153`/`290`) |
| 7 | Both classes exist in Train, Validation, and Test | **PASS** | Both `AUTHENTIC` and `SYNTHETIC_MANIPULATED` present in all 3 splits |
| 8 | Zero cross-split document families or duplicates | **PASS** | `0` cross-split groups, `0` cross-split SHA-256, `0` cross-split `_p_`/`_s_` parent stems, `0` cross-split EXIF `dHash <= 2` |
| 9 | Zero mixed-class groups | **PASS** | `0` mixed-class groups across `355` atomic groups |
| 10 | Held-out test split untouched during training preparation | **PASS** | `test` (`66` images) excluded from `df_tr` and `df_va` in `train_efficientnetv2s_id.py` |
| 11 | Training script uses corrected split manifest & guardrails | **PASS** | `train_efficientnetv2s_id.py` loads `group_split_manifest_stage4a_id_forgery.csv` (`using_group_split_manifest: true` in dry-run) |

---

## 2. Exact Reconciliation: `896` Repaired Paths vs. `443` Stage 4A Manifest Images

- `image_quality_authenticity_annotations.csv` contains **`1,195`** total rows across **all 5 document categories**:
  - **`896` repaired paths** (`supporting_docu/` → `physical/`):
    - **`372` `government_id` rows** (eligible for Stage 4A): `290` `SYNTHETIC_MANIPULATED` (`190` `government_id` + `100` `fake/government_id/license`) + `82` `AUTHENTIC` (`72` photocopy, `4` philid, `3` passport, `2` license, `1` umid).
    - **`524` non-ID rows** (unrelated to Stage 4A; belong to Stage 4B / other categories): `160` `certificate_of_indigency`, `138` `electricity_bill`, `128` `water_bill`, `98` `medical_certificate`.
  - **`71` already-valid `scan/government_id/photocopy/id_s_*.jpg` rows** (`AUTHENTIC`, did not need path repair).
  - **`76` unmatched/unverified `government_id` rows** (excluded from Stage 4A, logged in `stage4a_unmatched_records_review.csv`): `73` duplicate/stale `scan/government_id/id_s_*.jpg` paths (missing `/photocopy/`), `2` missing `SYNTHETIC_MANIPULATED` draft files, and `1` `NEEDS_VERIFICATION` (`umi_p_002.jpg`).
  - **Stage 4A Eligible Total:** `372` (repaired physical IDs) + `71` (already-valid scan IDs) = **`443` verified readable ID images** (`519` total ID rows in CSV − `76` unmatched/unverified = `443`).

---

## 3. Verified Split Counts

| Split | Total | `AUTHENTIC` | `SYNTHETIC_MANIPULATED` |
|---|---:|---:|---:|
| **Train** | `310` | `107` | `203` |
| **Validation** | `67` | `23` | `44` |
| **Test** | `66` | `23` | `43` |
| **Total** | **`443`** | **`153`** | **`290`** |

---

## 4. Unresolved Issues (Non-Blocking, Documented)
- `2` missing `SYNTHETIC_MANIPULATED` draft files (`Fictional Citizen ID Cards on Table-1.png`, `Fictional Citizen ID Cards on Wood-6.png`) and `1` `NEEDS_VERIFICATION` file (`umi_p_002.jpg`) remain excluded and flagged for manual review.
- Modality confound (`87.8%` of authentic physical IDs are photocopies vs. `100%` digital color renders for synthetic IDs) remains explicitly documented for thesis reporting.

---

## 5. Final Recommendation

> **READY FOR TRAINING**
