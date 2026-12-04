# Data Protection & Retention Policy (Zones A, B, C)

| Zone | Path | Retention | Auto-Delete | Purpose |
|---|---|---:|---|---|
| **Zone A — Raw Document Storage** | `data/raw/supporting document/supporting_docu/` | 1,825 days | **Disabled** | Immutable original patient documents; restricted to `Admin`/`MSW` |
| **Zone B — Processing Storage** | `storage/secure_processing_tmp/` | 1 day (or immediate on exit) | **Enabled** | Temporary OCR crops, intermediate tensors, forensic heatmaps |
| **Zone C — Research Dataset Storage** | `data/interim/document_processing/ground_truth_annotations/` | 1,825 days | **Disabled** | Approved research annotations, splits, and held-out test manifests |

*Note: Standard filesystem deletion is used for Zone B temporary files; guaranteed physical SSD forensic erasure is NOT claimed.*
