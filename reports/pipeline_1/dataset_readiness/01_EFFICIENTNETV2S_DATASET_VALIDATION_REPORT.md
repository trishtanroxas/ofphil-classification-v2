# EfficientNetV2-S Dataset Validation Report (Corrected)

**Status:** **READY WITH LIMITATIONS**  
**Active Manifest (Updated in `scripts/train_efficientnetv2s_stage4.py`):** `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v1/manifest_locked.csv` (JPEG Q95)

- **Total Verified Images:** `1,322` (`Train: 675`, `Val: 267`, `Test: 380`), `0` missing/corrupt, `100%` genuine `.jpg` JPEG (`0` PNGs loaded).
- **Partition Change Explanation:** Moving from `790/263/269` to `675/267/380` resulted from hard-locking all `196/196` prior Stage 4A v3 + Stage 4B v4 test holdout images (and their connected `Hamming <= 10` Government ID groups) strictly into `test` (`0` prior holdout in `train` or `val`).
- **Leakage Audit:** `orig_sha256 = 0`, `std_sha256 = 0`, `group_id = 0`, `gov_dhash_le_10 = 0`, `supp_dhash_le_4 = 0`.
- **Remaining Limitations:** Format/EXIF/border-variance shortcuts are eliminated (`border_std`: `48.1` Auth vs `47.1` Syn), but camera-vs-digital sharpness (`lap@384`: `1671.2` vs `7723.2`) and saturation (`34.6` vs `55.0`) remain as documented dataset domain characteristics.
