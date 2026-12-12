# OFPHIL Pipeline 1 Stage 2 — PaddleOCR Handwritten V4 Run3 Diagnostic Report

**Date:** 2026-12-12  
**Mode:** CPU-Only, Read-Only Audit (Ongoing `run3` NOT interrupted; zero GPU usage; zero config/dataset edits)

---

## 1. Executive Verdict & Recommendation

- **Should `run3` continue?** **No — let `patience=5` stop it (currently `2/5`) or stop it manually.** Its best validation exact match (`17.71%` at Epoch 3) is below the unmodified handoff baseline (`20.41%` on `98` crops), and it is structurally handicapped by **`max_text_length: 25`**.
- **Runtime Compatibility:** **PASS** — `0` shape warnings (`968/968` matched), `28–31 samples/s` (~`2.5 min/epoch`), `VRAM=2,184 MB`, `patience=5` monitor working accurately (`Epoch 3 * BEST = 17.71%` → `Ep 4 patience 1/5` → `Ep 5 patience 2/5`).

---

## 2. Root Cause #1 (CRITICAL): `max_text_length: 25` Truncation & Filtering

- Confirmed in `configs/paddleocr_handwritten_v4_optimized.yaml`: **`Global.max_text_length: 25`** (while `48×640` supports up to `80` CTC time steps!).
- **Impact on `96` vs. `98` Validation Count:**
  - `14 / 98` validation lines exceed `25` characters (up to `73` chars), and `2` lines (`hw_val_00042.png`, `hw_val_00056.png`, both `73` chars) are dropped/exceeded during encoding/batching → exactly **`96`** evaluated samples (`8/96 = 8.33%`, `16/96 = 16.67%`, `17/96 = 17.71%`, `14/96 = 14.58%`).
- **Impact on Training (`IAM` 3,500 lines):**
  - `IAM_train_3500`: **`median = 42.0` chars**, `mean = 42.5`, `p90 = 54.0`, `max = 74`. Over **90%** of IAM training lines exceed `max_text_length: 25`!

---

## 3. Root Cause #2 (HIGH): Severe IAM-to-OFPHIL Domain & Length Mismatch

| Subset | Samples | Median Text Length (chars) | P90 Length | Median Image Width (px) |
| :--- | :---: | :---: | :---: | :---: |
| `IAM_train_3500` (`87.3%` of train) | 3,500 | **42.0** | 54.0 | **2,104 px** (max `3,913 px`) |
| `OFPHIL_train_510` (`12.7%` of train) | 510 | **14.5** | 57.0 | **370 px** |
| `OFPHIL_val_98` (`100%` of val) | 98 | **11.0** | 34.0 | ~370 px |

- `batch_em = 68.7%` is a **single 8-sample training batch** (mostly IAM prose lines), whereas `FULL_VAL_EM = 14.58%–17.71%` is evaluated on **96 institutional OFPHIL handwritten fields**. This gap reflects **IAM-to-OFPHIL domain shift + `max_text_length: 25` truncation**, not a checkpoint loading bug.
- Resizing `2,104–3,913 px` wide IAM lines into `48×640` compresses wide prose lines horizontally by `3.3–6.1×`, whereas short `370 px` OFPHIL fields are barely compressed.

---

## 4. Prioritized Corrective Actions (For Next Run)

1. **Increase `Global.max_text_length: 80`** (matching `48×640` CTC capacity) so all `98/98` validation crops and full IAM/OFPHIL lines are encoded without truncation.
2. **Fix Class/Domain Ratio:** Either run **Phase 2 OFPHIL-only adaptation** (`510` institutional crops, `10–15` epochs, `lr=1e-5`) immediately after Phase 1, OR oversample `OFPHIL_train_510` (`4×`) alongside a length-matched subset of IAM (`len <= 35` chars) so the model does not drift away from short OFPHIL handwritten fields.
3. **Preserve `handoff_v7_baseline` (`20.41%` EM / `51.75%` Char Acc on `98` crops)** as the active benchmark until a new handwritten checkpoint beats it on all `98` institutional validation crops.
