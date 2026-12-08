# YOLO11n Stage 3: V3 vs V4 vs V4-tiled vs V5 (SEAL_OR_STAMP push)

**Result:** V4 at 1024 px, run as a single pass, stays the deployed Stage 3 model. Neither tiled inference nor the V5 retrain beat it on SEAL_OR_STAMP. V5 is not deployed.

Deployed weights: `models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v4/weights/best.pt` (imgsz 1024).

## Protocol

- **Test split:** every candidate is scored on the same locked, leak-free split, `data/processed/pipeline1_final_v4/stage3_yolo11n/images/test`. It has 123 images and 333 boxes with current labels (SIGNATURE 128, SEAL_OR_STAMP 78, LOGO 127). The V5 dataset hard-links byte-identical copies of the same files, and its audit confirms this (`passed_all_checks: true`).
- **Two scorers:**
  - **Official:** Ultralytics `val(split="test")`. P and R are taken at the max-F1 confidence; F1 = 2PR/(P+R).
  - **Harness:** `stage3_yolo11n_tiled_inference_eval.py`. This is the same predict-then-match pipeline used for both single-pass and tiled modes, so modes can be compared like for like. It uses the Ultralytics `ap_per_class` with IoU 0.50:0.95.
  - Absolute numbers differ slightly between the two scorers (letterboxing differs between `predict` and `val`). Compare rows within a table, not across tables.
- **Tiling:** 2×2 tiles with 20% overlap, each tile run at the model's imgsz.
  - Boxes cut by an interior tile edge are dropped.
  - Tile boxes are merged with the full-page pass using class-aware NMS (IoU 0.5) or WBF (IoU 0.55).
  - "seal" modes tile only SEAL_OR_STAMP; SIGNATURE and LOGO come from the full-page pass unchanged.
- **Recall by box size:** conf 0.25, IoU 0.5, bins by box area as a fraction of the page.
- **Timing:** GTX 1050 Ti, ms per image (CUDA-synchronised, preprocessing + NMS/merge included). All configurations were measured in the same session.

## 1. Official Ultralytics test metrics (123 images / 333 boxes)

| Model | Class | P | R | F1 | mAP@50 | mAP@50-95 |
|---|---|---|---|---|---|---|
| V3 (960) | ALL | 0.6953 | 0.5776 | 0.6310 | 0.5923 | 0.3275 |
| **V4 (1024)** | ALL | 0.7554 | 0.7027 | 0.7281 | 0.7305 | **0.4312** |
| V5 (1280) | ALL | 0.7712 | 0.6981 | 0.7328 | **0.7470** | 0.4283 |
| V3 (960) | SIGNATURE | 0.7869 | 0.7501 | 0.7680 | 0.7602 | 0.3794 |
| V4 (1024) | SIGNATURE | 0.8316 | 0.7891 | 0.8098 | 0.8234 | 0.4535 |
| V5 (1280) | SIGNATURE | 0.9140 | 0.7891 | 0.8470 | **0.8986** | **0.4634** |
| V3 (960) | SEAL_OR_STAMP | 0.5468 | 0.3846 | 0.4516 | 0.3860 | 0.2472 |
| **V4 (1024)** | SEAL_OR_STAMP | **0.6151** | 0.5000 | **0.5516** | **0.5106** | **0.3261** |
| V5 (1280) | SEAL_OR_STAMP | 0.5604 | 0.5256 | 0.5425 | 0.4864 | 0.3178 |
| V3 (960) | LOGO | 0.7524 | 0.5981 | 0.6664 | 0.6307 | 0.3560 |
| **V4 (1024)** | LOGO | 0.8195 | 0.8189 | 0.8192 | **0.8574** | **0.5139** |
| V5 (1280) | LOGO | 0.8393 | 0.7795 | 0.8083 | 0.8559 | 0.5039 |

V5 evaluated at 1024 instead of 1280 is no better: ALL mAP@50 0.7329, SEAL mAP@50 0.4528.

## 2. Single-pass vs tiled (harness)

| Config | ALL P | ALL R | ALL mAP@50 | ALL mAP@50-95 | SEAL P | SEAL R | SEAL mAP@50 | Seal <0.5% R (n=34) | ms/img |
|---|---|---|---|---|---|---|---|---|---|
| **V4 single (deployed)** | **0.7875** | 0.7144 | 0.7261 | 0.4212 | **0.7174** | 0.4883 | 0.5111 | 0.294 | **28** |
| V4 tiled all/NMS | 0.7697 | 0.6866 | 0.7166 | 0.4178 | 0.7304 | 0.4359 | 0.5181 | **0.353** | 118 |
| V4 tiled all/WBF | 0.7449 | 0.7253 | 0.7270 | 0.4186 | 0.7284 | 0.4815 | 0.5225 | 0.235 | 118 |
| V4 tiled seal/NMS | 0.7681 | 0.7141 | 0.7285 | **0.4245** | 0.6534 | 0.4872 | 0.5181 | **0.353** | 118 |
| V4 tiled seal/WBF | 0.7244 | **0.7409** | **0.7299** | 0.4187 | 0.6652 | **0.5000** | 0.5225 | 0.235 | 118 |
| V5 single | 0.7485 | 0.6721 | 0.7165 | 0.4098 | 0.5686 | 0.5070 | 0.4910 | 0.294 | 37 |
| V5 tiled all/NMS | 0.7329 | 0.6974 | 0.7137 | 0.3999 | 0.5090 | 0.5582 | 0.4585 | 0.294 | 166 |
| V5 tiled all/WBF | 0.7330 | 0.7146 | 0.7358 | 0.4117 | 0.4844 | 0.5513 | 0.5213 | 0.265 | 166 |
| V5 tiled seal/NMS | 0.7455 | 0.6762 | 0.7057 | 0.3987 | 0.5102 | 0.5641 | 0.4585 | 0.294 | 166 |
| V5 tiled seal/WBF | 0.7441 | 0.6922 | 0.7266 | 0.4140 | 0.6038 | 0.5080 | 0.5213 | 0.265 | 166 |

## 3. SEAL_OR_STAMP recall by box size (conf 0.25, IoU 0.5)

| Config | <0.5% (n=34) | 0.5–1% (n=8) | 1–3% (n=24) | ≥3% (n=12) |
|---|---|---|---|---|
| V3 single | 0.206 | 0.500 | 0.583 | 0.500 |
| **V4 single** | 0.294 | 0.625 | 0.833 | 0.833 |
| V4 tiled all/NMS | 0.353 | 0.500 | 0.833 | 0.833 |
| V4 tiled seal/WBF | 0.235 | 0.625 | 0.792 | 0.833 |
| V5 single | 0.294 | 0.500 | 0.792 | 0.833 |
| V5 tiled all/NMS | 0.294 | 0.750 | 0.875 | 0.917 |

## 4. Decision against the acceptance rules

1. **Tiling on V4 (Step 1).**
   - Rule: SEAL mAP@50 must rise by at least 0.05, ALL mAP@50 must improve, and precision must not drop.
   - Best result: SEAL mAP@50 rose by only 0.011 (0.5111 → 0.5225).
   - Both modes that raised ALL mAP@50 lowered ALL precision: seal/NMS from 0.788 to 0.768, seal/WBF from 0.788 to 0.724.
   - Tiling is also 4.2× slower (28 → 118 ms).
   - **Fails.** This is why Step 2 (V5) was run.
2. **V5 (Step 2).**
   - V5 was trained at 1280 px, batch 2, with 503 train-only zoomed seal crops (scale 0.55 ×352, scale 0.33 ×151).
   - Its best checkpoint is epoch 117; early stopping ended training at epoch 137.
   - Gains:
     - Official ALL mAP@50 rose by 0.017, driven by SIGNATURE (+0.075).
     - SEAL recall rose by 0.026.
   - Losses on the target class:
     - SEAL mAP@50 fell by 0.024.
     - SEAL precision fell by 0.055.
     - ALL mAP@50-95 fell by 0.003.
     - LOGO mAP@50-95 fell by 0.010.
   - Recall on tiny seals (<0.5%) did not move: 0.294, 10 of 34.
   - Under the harness, V5 single-pass is below V4 on ALL mAP@50 as well (0.7165 vs 0.7261). It is also 1.3× slower.
   - **V5 does not beat V4, so it is not deployed.**
3. **Tiled V5:** the best mode reaches SEAL mAP@50 0.5213, still below the 0.5225 that tiled V4 reaches. Precision drops to 0.48–0.60.

**Why the tiny seals did not improve.** The 34 tiny seals are mostly faint or partial seals on low-resolution scans. Zoomed crops add apparent size, but they do not add the pixel detail those seals are missing. Tiling recovers 2 more of them (12/34), but each tile also produces extra false positives on texture and small print, which cancels the AP gain. Moving the <0.5% bin probably needs more labelled tiny-seal examples, or a dedicated seal second stage. Resolution and augmentation alone did not do it.

## 5. Deployment

- Updated: `backend/app/services/document_screening/detection/yolo_detector.py`.
- Resolution order: explicit `model_path` → `YOLO11N_WEIGHTS_PATH` / `YOLO_WEIGHTS_PATH` env → **V4 best.pt** → legacy `YOLO11N_CANDIDATES`.
- Inference runs at `imgsz=1024` in single-pass mode. No tiling path is enabled, because tiling lost.
- `stamp_seal_screening/` has no YOLO checkpoint references; it uses ORB and morphology, so it needed no change.
- **Not changed (out of scope / do-not-touch):** `automated_pipeline.py` loads YOLO directly through `checkpoints.resolve_yolo11n_checkpoint()`, which still lists V3 first. To move that path to V4, either set `YOLO11N_WEIGHTS_PATH=models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v4/weights/best.pt` or put the V4 path first in `YOLO11N_CANDIDATES`.

## Files

- `official_val_test_metrics.csv`: Table 1, plus V5 evaluated at 1024. Raw JSON is in `v5_test_1280.json` and `v5_test_1024.json`.
- `harness_single_vs_tiled_metrics.csv` and `harness_recall_by_box_size.csv`: Tables 2–3, per class.
- `v4_retime/`: V4 harness re-run in the same session as V5, for timing parity. Its metrics are identical to `../yolo11n_final_v4_tiled/`.
- V5 run: `models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v5/`.
- V5 dataset: `data/processed/pipeline1_final_v5/stage3_yolo11n/`, built by `dataset_preparation/prepare_yolo11n_final_v5.py`.
- V5 training script: `yolo11/stage3_yolo11n_final_v5_train.py`.
