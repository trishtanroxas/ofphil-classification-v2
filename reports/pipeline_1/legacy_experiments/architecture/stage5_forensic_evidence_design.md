# Stage 5 — Supporting Forensic Evidence Design

- **5A NoisePrint++ (`run_noiseprint.py`):** Retains NoisePrint++ DnCNN residual extraction; does not claim full TruFor localization.
- **5B ORB + RANSAC (`run_orb_ransac.py`):** ORB keypoint matching filtered by spatial separation and RANSAC homography geometric consistency.
- **5C Metadata Analysis (`run_metadata_analysis.py`):** EXIF inspection; missing/stripped metadata returns `NOT_APPLICABLE`.
- **5D Error Level Analysis (`run_ela.py`):** Records source format and explicitly documents lossless PNG recompression caveats.
