# Signature Crop Quality Report

**Total Crops Audited:** 267 (`storage/secure_processing_tmp/signature_reference_audit_crops/`)

## Quality Distribution

| Crop Quality Status | Count | Share |
|---|---:|---:|
| `ACCEPTABLE` | **236** | 88.4% |
| `LOW_CONTRAST` (`grayscale_std < 18.0`) | **16** | 6.0% |
| `LOW_CONTRAST\|LOW_SHARPNESS` (`std < 18.0` and `Laplacian var < 25.0`) | **15** | 5.6% |
| `LOW_RESOLUTION` (`w < 80` or `h < 30`) | **0** | 0.0% |

- **236 / 267 crops** meet baseline resolution, contrast, and sharpness thresholds.
- **31 / 267 crops (11.6%)** are flagged `INSUFFICIENT_IMAGE_QUALITY` due to low ink/background contrast and/or blur and should be excluded from any future signature verification reference set.
- Full per-crop dimensions (`img_width`, `img_height`, `bbox_x/y/w/h`), `laplacian_sharpness`, and `contrast_std` are recorded in `signature_reference_inventory.csv`.
