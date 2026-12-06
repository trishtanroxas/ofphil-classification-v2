# OFPHIL — Stage 4C Element-Level Dataset Preparation Report

**Scope:** Non-destructive reconciliation, deduplication, original color crop recovery, connected-component grouping, and manual verification queue generation for **Pipeline 1, Stage 4C — Element-Level Manipulation Assessment (Random Forest)**.  
**Guardrails Observed:** No original files deleted or overwritten; no authenticity labels fabricated or inherited from source documents; no Random Forest training initiated; no YOLO11n training modified.

---

## 1. Updated Deduplicated Inventory

| Element | Total Masks on Disk | Exact Dups Removed | Unique Element Instances | Verified Authentic | Verified Manipulated | Unverified | Verified Masks | Available Color Crops | Independent Source Groups | Manual Verification Queue |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Signature** | 1,530 | 488 | **1,042** | 1 | 0 | 1,041 | 1 | **875** *(84.0%)* | **414** | 1,041 |
| **Logo** | 565 | 147 | **418** | 50 | 29 | 339 | 79 | **418** *(100.0%)* | **174** | 339 |
| **Ink Seal** | 320 | 139 | **181** | 2 | 0 | 179 | 3 | **170** *(93.9%)* | **91** | 179 |
| **Dry/Embossed Seal** | 187 | 87 | **100** | 2 | 0 | 98 | 3 | **100** *(100.0%)* | **80** | 98 |
| **Stamp** | 192 | 49 | **143** | 2 | 1 | 140 | 3 | **136** *(95.1%)* | **70** | 140 |
| **Total** | **2,794** | **910** | **1,884** | **57** | **30** | **1,797** | **89** | **1,699** *(90.2%)* | **829** | **1,797** |

### Color Crop Recovery Impact
- **1,547** original color crops were recovered from source document images using `text_detection_annotations.csv` bounding boxes and saved separately under `data/processed/stage4c_element_level/recovered_crops/`:
  - `Signature`: `0` → **`875 / 1,042`** unique elements with color crops (`993` total crops recovered across all masks).
  - `Logo`: `423` existing + `140` recovered → **`418 / 418` (`100.0%`)** unique elements covered.
  - `Ink Seal`: `0` → **`170 / 181` (`93.9%`)** unique elements covered (`252` total crops recovered).
  - `Dry/Embossed Seal`: **`100 / 100` (`100.0%`)** unique elements covered.
  - `Stamp`: `0` → **`136 / 143` (`95.1%`)** unique elements covered (`162` total crops recovered).
- The remaining `185` unique elements without color crops (`167` Signature, `11` Ink Seal, `7` Stamp) lacked a matching `(document_stem, box_index)` record or accessible raw source image and are flagged (`needs_crop_recovery = True`) in `stage4c_manual_verification_queue.csv`.

---

## 2. YOLO11n Box Discrepancy Reconciliation (`1,812` vs. `1,369`)

- **`1,369` boxes** (`data/processed/pipeline1_final_v2/stage3_yolo11n/manifest_yolo_v2_recovered.csv`): Represents the **initial recovered annotation subset** (`685` SIGNATURE, `413` SEAL_OR_STAMP, `271` LOGO) created during Stage 3 recovery.
- **`1,812` boxes** (`data/processed/pipeline1_final_v2/stage3_yolo11n/yolo11n_final_v2_manifest.csv` and `stage3_yolo11n/labels/*.txt` across `689` images): Represents the **final assembled YOLO11n V2 training/eval label set**, which incorporates **`+443` additional bounding boxes** reconciled during final V2 dataset assembly.
- **`2,069` raw element boxes** (`text_detection_annotations.csv`): `939` SIGNATURE, `657` LOGO, `275` STAMP_OR_SEAL, `105` SEAL, `93` STAMP (prior to registry/split filtering).

---

## 3. Connected-Component Grouping & Leakage Prevention

All `1,884` unique elements were partitioned into **`829` independent connected-component groups** (`connected_component_group_id`) within each element category by linking:
1. Shared `source_document_id` (from `source_document_registry.csv`),
2. Shared `normalized_base_stem` (grouping `_a_`, `_p_`, `_s_`, `_f_` derivatives of the same underlying document together), and
3. Perceptual `dHash-64` near-duplicate clusters (Hamming distance `≤ 4`) to keep repeated institutional logos, seals, and recurring signatures within the same partition.

---

## 4. Updated Training Readiness Assessment

| Element | Updated Crop & Mask Readiness | Verified Label Status | Updated Training Readiness |
|---|---|---|---|
| **Logo** | `418/418` crops (`100%`), `174` groups; `79` verified masks | `50` Auth / `29` Manip (`339` Unverified) | **READY WITH LIMITATIONS** *(pilot RF feasible on `79` verified rows using `connected_component_group_id` splits)* |
| **Signature** | `875/1,042` crops (`84.0%`), `414` groups | `1` Auth / `0` Manip (`1,041` Unverified) | **NEEDS AUTHENTICITY VERIFICATION** *(crop blocker resolved; label verification remains)* |
| **Ink Seal** | `170/181` crops (`93.9%`), `91` groups | `2` Auth / `0` Manip (`179` Unverified) | **NEEDS AUTHENTICITY VERIFICATION** *(crop blocker resolved; label verification remains)* |
| **Stamp** | `136/143` crops (`95.1%`), `70` groups | `2` Auth / `1` Manip (`140` Unverified) | **NEEDS AUTHENTICITY VERIFICATION** *(crop blocker resolved; label verification remains)* |
| **Dry/Embossed Seal** | `100/100` crops (`100%`), `80` groups | `2` Auth / `0` Manip (`98` Unverified; only `3` synth docs) | **NOT READY** *(insufficient manipulated examples + photocopy degradation)* |

---

## 5. Saved Prepared Artifacts (Separate from Original Dataset)
- `data/processed/stage4c_element_level/stage4c_full_reconciled_manifest.csv` (`2,794` rows)
- `data/processed/stage4c_element_level/stage4c_deduplicated_unique_manifest.csv` (`1,884` unique instances with `connected_component_group_id`)
- `data/processed/stage4c_element_level/stage4c_manual_verification_queue.csv` (`1,797` unique elements requiring verification)
- `data/processed/stage4c_element_level/stage4c_preparation_summary.json`
- `data/processed/stage4c_element_level/recovered_crops/` (`1,547` newly recovered original color crops)
