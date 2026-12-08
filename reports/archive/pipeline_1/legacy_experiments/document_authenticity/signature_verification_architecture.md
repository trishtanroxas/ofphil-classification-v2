# Module B — Signature Verification Architecture (Future Design)

**Recommended Architecture:** Siamese Neural Network with shared CNN backbone (e.g., ResNet-18 / EfficientNet-B0) + L2-normalized embedding + cosine/Euclidean distance comparison against verified genuine specimens of the **same identified signatory**.

## Key Constraints & Protocol
- **Static Image Limitation:** Static scans/photos do NOT capture writing speed, stroke order, or real pen pressure; never claim dynamic biometric verification.
- **Signer-Aware Splitting:** Never compare Doctor A against Doctor B as a genuine match; never leak specimens from the same document across train/val/test.
- **Metrics:** Report FAR, FRR, EER, and ROC-AUC once sufficient multi-specimen genuine + questioned pairs exist.
- **Outcomes:** `MATCH`, `MISMATCH`, `INCONCLUSIVE` (calibrated on validation thresholds). High similarity alone never proves document authenticity.
