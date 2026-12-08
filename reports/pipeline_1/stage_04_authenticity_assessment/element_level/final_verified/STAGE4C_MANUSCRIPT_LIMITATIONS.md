# Stage 4C — Manuscript-Ready Limitations

1. **Unsupported Categories (`seal` and `dry_seal`):** Ink seals currently contain 61 verified authentic samples and 0 verified manipulated samples (single-class), while dry/embossed seals have 0 usable binary masks on disk. Both are excluded from supervised binary Random Forest training rather than fabricating manipulated samples.
2. **Separation of Weak vs. Verified Labels:** The 214 elements lacking explicit element-level verification were assigned only to `WEAK_AUTHENTIC_LABEL`, `WEAK_MANIPULATED_LABEL`, or `UNVERIFIED` and excluded from the primary verified training manifest (`STAGE4C_FINAL_VERIFIED_MANIFEST.csv`).
3. **Static Image Modality Constraint:** Binary signature stroke masks capture static geometry (width, perimeter, solidity, connected components, Hu moments, edge density) and do not measure dynamic writing pressure, speed, or stroke order.
