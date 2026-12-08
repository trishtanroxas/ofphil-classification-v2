# OFPHIL — Complete Dataset File-Type Audit (`STAGE4A_FILE_TYPE_AUDIT.md`)

**Audit Date:** 2026-12-08  
**Mode:** CPU-only, read-only audit (zero files modified, renamed, converted, or deleted; no training running).  
**Verification Method:** File extension + actual binary magic-byte header (`\xff\xd8\xff` = JPEG, `\x89PNG\r\n\x1a\n` = PNG) + PIL decoding.

---

## 1. Original Raw Government ID Dataset
**Path:** `data/raw/supporting document/physical/{authentic,fake}/government_id/`  
**Total:** `557` images | **Extension–Encoding Mismatches:** **`0`**

| Category | Class | JPG | JPEG | PNG | Other | Total | Actual Encoding |
|---|---|---:|---:|---:|---:|---:|---|
| `license` | Authentic | 70 | 0 | 0 | 0 | 70 | 70 JPEG |
| `license` | Synthetic | 1 | 0 | 99 | 0 | 100 | 99 PNG, 1 JPEG |
| `passport` | Authentic | 50 | 0 | 0 | 0 | 50 | 50 JPEG |
| `passport` | Synthetic | 0 | 0 | 100 | 0 | 100 | 100 PNG |
| `philid` | Authentic | 40 | 10 | 0 | 0 | 50 | 50 JPEG |
| `philid` | Synthetic | 3 | 0 | 67 | 0 | 70 | 67 PNG, 3 JPEG |
| `photocopy` | Authentic | 55 | 17 | 0 | 0 | 72 | 72 JPEG |
| `umid` | Authentic | 24 | 1 | 0 | 0 | 25 | 25 JPEG |
| `umid` | Synthetic | 4 | 0 | 16 | 0 | 20 | 16 PNG, 4 JPEG |
| **Subtotal** | **Authentic** | **239** | **28** | **0** | **0** | **267** | **100.0% JPEG** |
| **Subtotal** | **Synthetic** | **8** | **0** | **282** | **0** | **290** | **97.2% PNG, 2.8% JPEG** |

---

## 2. Original Raw Supporting Document Dataset
**Path:** `data/raw/supporting document/physical/{authentic,fake}/{certificate_of_indigency,electricity_bill,medical_certificate,water_bill}/`  
**Total:** `800` images | **Extension–Encoding Mismatches:** **`0`**

| Category | Class | JPG | JPEG | PNG | Other | Total | Actual Encoding |
|---|---|---:|---:|---:|---:|---:|---|
| `certificate_of_indigency` | Authentic | 74 | 26 | 0 | 0 | 100 | 100 JPEG |
| `certificate_of_indigency` | Synthetic | 100 | 0 | 0 | 0 | 100 | 100 JPEG |
| `electricity_bill` | Authentic | 95 | 5 | 0 | 0 | 100 | 100 JPEG |
| `electricity_bill` | Synthetic | 60 | 0 | 40 | 0 | 100 | 60 JPEG, 40 PNG |
| `medical_certificate` | Authentic | 84 | 16 | 0 | 0 | 100 | 100 JPEG |
| `medical_certificate` | Synthetic | 30 | 0 | 70 | 0 | 100 | 30 JPEG, 70 PNG |
| `water_bill` | Authentic | 92 | 8 | 0 | 0 | 100 | 100 JPEG |
| `water_bill` | Synthetic | 100 | 0 | 0 | 0 | 100 | 100 JPEG |
| **Subtotal** | **Authentic** | **345** | **55** | **0** | **0** | **400** | **100.0% JPEG** |
| **Subtotal** | **Synthetic** | **290** | **0** | **110** | **0** | **400** | **72.5% JPEG, 27.5% PNG** |

---

## 3. Standardized Dataset & Active Training Manifest (`stage4_standardized_v1`)
**Manifest:** `data/processed/authenticity/stage4_standardized_v1/manifest_standardized_v1_locked.csv`  
**Image Directory:** `data/processed/authenticity/stage4_standardized_v1/images/{train,val,test}/*.jpg`  
**Total:** `1,322` images | **Extension–Encoding Mismatches:** **`0`**

| Category | Class | JPG | JPEG | PNG | Other | Total | Actual Encoding |
|---|---|---:|---:|---:|---:|---:|---|
| `certificate_of_indigency` | Authentic | 100 | 0 | 0 | 0 | 100 | 100 JPEG |
| `certificate_of_indigency` | Synthetic | 97 | 0 | 0 | 0 | 97 | 97 JPEG |
| `electricity_bill` | Authentic | 100 | 0 | 0 | 0 | 100 | 100 JPEG |
| `electricity_bill` | Synthetic | 80 | 0 | 0 | 0 | 80 | 80 JPEG |
| `license` | Authentic | 68 | 0 | 0 | 0 | 68 | 68 JPEG |
| `license` | Synthetic | 96 | 0 | 0 | 0 | 96 | 96 JPEG |
| `medical_certificate` | Authentic | 100 | 0 | 0 | 0 | 100 | 100 JPEG |
| `medical_certificate` | Synthetic | 99 | 0 | 0 | 0 | 99 | 99 JPEG |
| `passport` | Authentic | 50 | 0 | 0 | 0 | 50 | 50 JPEG |
| `passport` | Synthetic | 97 | 0 | 0 | 0 | 97 | 97 JPEG |
| `philid` | Authentic | 50 | 0 | 0 | 0 | 50 | 50 JPEG |
| `philid` | Synthetic | 70 | 0 | 0 | 0 | 70 | 70 JPEG |
| `photocopy` | Authentic | 71 | 0 | 0 | 0 | 71 | 71 JPEG |
| `umid` | Authentic | 25 | 0 | 0 | 0 | 25 | 25 JPEG |
| `umid` | Synthetic | 20 | 0 | 0 | 0 | 20 | 20 JPEG |
| `water_bill` | Authentic | 99 | 0 | 0 | 0 | 99 | 99 JPEG |
| `water_bill` | Synthetic | 100 | 0 | 0 | 0 | 100 | 100 JPEG |
| **Total** | **All** | **1,322** | **0** | **0** | **0** | **1,322** | **100.0% Genuine JPEG** |

---

## 4. Training Loader & Consistency Verification

- **Active Training Script:** `scripts/train_efficientnetv2s_stage4.py`
- **Active Manifest Loaded:** `data/processed/authenticity/stage4_standardized_v1/manifest_standardized_v1_locked.csv`
- **Actual Paths Loaded by `DocumentDataset.__getitem__`:** `r["image_path"]` -> `data/processed/authenticity/stage4_standardized_v1/images/{train,val,test}/*.jpg`.
- **Original PNGs Loaded During Latest Run (`task-1012`):** **`0`** (100% genuine JPEG files).
- **Genuine Conversion vs. Renaming:** Confirmed genuine JPEG re-encoding via `PIL.Image.save(..., format="JPEG", quality=85, optimize=True)` with valid `\xff\xd8\xff` headers and `0` mismatches.
- **Note on Quality Setting:** `stage4_standardized_v1` used **JPEG Q=85** (not Q=95). If you prefer **JPEG Q=95**, we can regenerate `stage4_standardized_v1` at Q=95 on your approval.
- **Key Conclusion:** Because `task-1012` already loaded **100% genuine JPEG Q=85** images with **0 PNGs** and **0 EXIF**, the remaining high Epoch 1 accuracy (`98.13%`) is **NOT** caused by PNG-vs-JPEG file format — it is caused by the visual/imaging domain difference between physical camera photographs (Authentic) and digitally generated/rendered images (Synthetic).

Awaiting researcher approval before making any conversion or training changes.
