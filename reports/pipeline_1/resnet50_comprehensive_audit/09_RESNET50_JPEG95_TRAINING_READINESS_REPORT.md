# OFPHIL — ResNet-50 JPEG Q95 Dataset Correction & Training Readiness Report

**Date**: 2026-12-08  
**Execution Mode**: CPU-only (2 threads; YOLO11s GPU training undisturbed; ResNet-50 training NOT started).  
**Training Readiness Verdict**: **READY** *(awaiting researcher approval after YOLO11s & EfficientNetV2-S complete)*.

---

## 1. Versioned JPEG Q95 Dataset Created
- **Directory**: `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/images/`
- **Locked Manifest**: `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v1_locked.csv`
- **Machine-Readable Audit**: `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/resnet50_jpeg95_audit.json`
- **Conversion**: All **`1,254 / 1,254`** images re-encoded to **100% JPEG Q95** (`subsampling=0`, EXIF-transposed RGB, metadata stripped; `0` missing, `0` corrupted; all original images preserved untouched).

## 2. Splits, Conservative Eligibility & Leakage Verification
| Partition | Full Locked Count | Conservative Clean Eligible | Notes |
|---|---:|---:|---|
| **Train** | `878` | `878` | All 5 document categories retained |
| **Validation** | `171` | **`137`** | Excludes `UNVERIFIED_REPEATED_ID_PROVENANCE` & Option C2 unresolved val IDs |
| **Test (Locked Holdout)** | `205` | **`161`** | 100% original holdout preserved; excludes unresolved repeated-ID test samples |
| **Total** | **`1,254`** | — | **Cross-split SHA-256 overlap: `0 / 0 / 0`** |

## 3. Existing `final_v3` Verification
- **Raw `test_predictions.csv` Recomputation (`n = 205`)**: **`accuracy = 0.9512`**, **`macro_f1 = 0.9402`** (exact match to reported `evaluation_metrics.json`).
- **Backend Class-Index Mapping**: Verified consistent 5-class mapping (`government_id`, `certificate_of_indigency`, `electricity_bill`, `water_bill`, `medical_certificate`) in `ResNet50DocumentClassifier`.

## 4. Proposed ResNet-50 Retraining Configuration (Fresh ImageNet Weights)
- **Backbone**: `torchvision.models.resnet50(weights=IMAGENET1K_V2)`, 5-class `nn.Linear(2048, 5)`, `CrossEntropyLoss` with label smoothing (`0.05`) + class weights.
- **Dataset**: `manifest_resnet50_jpeg95_v1_locked.csv` (`878` train, `137` conservative val for checkpoint selection, `161` conservative primary test + `205` full locked supplementary test).
- **Augmentation**: Symmetric document-appropriate training-only augmentation (no horizontal/vertical flips).
- **Targets**: `≥90%` Accuracy and `≥90%` Macro F1-score (accepting actual scientifically valid results).
- **Documented Limitations**: JPEG Q95 eliminates PNG-vs-JPEG encoding bias across categories, but orientation (`government_id` mixed vs supporting docs portrait), lighting/background, and synthetic specimen differences remain documented study limitations.
