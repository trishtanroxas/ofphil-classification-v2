# Stage 4C Random Forest Dataset & Model Review
**Date**: 2026-12-08 | **Decision**: **EXPERIMENTAL**
- **Active Bundles**: `stage4c_rf_signature_experimental.joblib`, `stage4c_rf_logo_experimental.joblib`, `stage4c_rf_stamp_experimental.joblib`.
- **12-Feature Schema**: `width, height, aspect_ratio, fg_pixels, fg_ratio, connected_components, perimeter, solidity, stroke_width_mean, stroke_width_std, edge_density, hu_moment_0_log` (auto Otsu mask from YOLO11n crop).
- **Unsupported Categories**: `ink_seal`, `dry_seal`, and ambiguous `SEAL_OR_STAMP` explicitly return `UNSUPPORTED_CATEGORY`.
- **Requirements for Promotion**: Larger multi-source labeled element crop dataset with strict source-document grouping and independent holdout evaluation; remains advisory-only (never definitive forgery proof or signer identity verification).
