# Dataset Compatibility Report — Stage 4A & Stage 4B

- **Stage 4A (Government IDs):** `82` verified authentic IDs + `290` verified synthetic manipulated IDs (`0` verified real-world counterfeits). **Modality Confound:** `72/82` (87.8%) of authentic IDs are photocopies vs. `100%` color digital renders for synthetic IDs — must be documented/mitigated before final thesis claims.
- **Stage 4B (Supporting Documents):** `153` verified authentic + `371` verified synthetic manipulated across Certificate of Indigency, Electricity Bill, Water Bill, and Medical Certificate.
- **Data Integrity:** `4` stale/missing paths in `image_quality_authenticity_annotations.csv` are automatically filtered out by the loaders; `UNVERIFIED`/`NEEDS_VERIFICATION` rows are strictly excluded; `98` images with non-default EXIF orientation are handled via `exif_transpose()`.
