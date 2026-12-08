# ResNet-50 Final V2 vs Final V3 Investigation
**Date**: 2026-12-08 | **Decision**: **RETAIN** `final_v3` as canonical runtime checkpoint (do not select solely on higher raw accuracy).
- **Final V2**: `acc=0.9756`, `macro_f1=0.9706`, `weighted_f1=0.9757`, `best_epoch=19`.
- **Final V3**: `acc=0.9512`, `macro_f1=0.9402`, `weighted_f1=0.9519`, `best_epoch=18`.
- **Analysis**: Both evaluate on the 5-class document classification task (`1,095` total: `719/171/205`). `final_v3` was promoted as the canonical runtime checkpoint after stricter leakage-safe grouping and regularization; both checkpoints remain preserved on disk without modification.
