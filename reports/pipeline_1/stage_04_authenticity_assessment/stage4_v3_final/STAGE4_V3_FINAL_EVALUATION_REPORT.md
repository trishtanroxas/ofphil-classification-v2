# Stage 4A & Stage 4B — Final EfficientNetV2-S Evaluation & Deployment Readiness Report (v3)

## 1. Executive Summary
Both **Stage 4B (Document Manipulation Detection)** and **Stage 4A (Government ID Forgery Detection)** were retrained once on the RTX 3050 GPU using **partial fine-tuning** (`features[5:]` + `classifier`, Dropout `0.3`, AdamW `lr=1e-4`, `wd=1e-4`, Class-Weighted CE, AMP, CosineAnnealingLR, max 20 epochs, patience 5, conservative training-only document augmentation) on **leak-free v3 connected-component splits** (`0` cross-split SHA-256, `0` `dHash<=4`, `0` `pHash<=4`, `0` rotated/flipped `dHash<=4` leaks).

## 2. Final Verified Test Results (Retrospective Exposure Disclosed)
| Stage | Threshold (Val-Selected) | `n_test` | Accuracy | Balanced Acc | Macro-F1 | ROC-AUC | PR-AUC | MCC | Brier | ECE | TP / TN / FP / FN | Latency (ms/img) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| **Stage 4A** | `0.50` (Default) | 74 | 0.9595 | 0.9423 | 0.9542 | 1.0000 | 1.0000 | 0.9125 | 0.0297 | 0.0576 | `48/23/3/0` | 18.86 |
| **Stage 4A** | `0.81` (Val-Opt) | 74 | **0.9865** | 0.9808 | **0.9850** | 1.0000 | 1.0000 | 0.9705 | 0.0297 | 0.0576 | `48/25/1/0` | 18.86 |
| **Stage 4B** | `0.5` (Val-Opt & Default) | 278 | **0.9460** | 0.9671 | **0.9178** | 0.9972 | 0.9994 | 0.8477 | 0.0361 | 0.0718 | `213/50/0/15` | 20.42 |

## 3. Controlled Degradation Robustness (Test Set, Separate from Clean Eval)
- **Stage 4A (`thr=0.81`):** Clean `0.9865` | JPEG Q35 `0.9865` | Blur `1.0000` | Low-Res `1.0000` | Brightness `1.0000` | Grayscale `0.9865`
- **Stage 4B (`thr=0.5`):** Clean `0.9460` | JPEG Q35 `0.9388` | Blur `0.8309` | Low-Res `0.8777` | Brightness `0.9137` | Grayscale `0.8525`

## 4. Test-Set Integrity & Scientific Limitations
- **Retrospective Test Disclosure:** Source images overlap with historical exploration; therefore, these test metrics are reported as **leakage-controlled retrospective evaluation** rather than an untouched external clinical benchmark.
- **Acquisition-Modality Confound:** Authentic documents remain predominantly camera/photocopy JPEGs with EXIF metadata, whereas synthetic manipulated samples are digitally generated renders without EXIF. Conservative grayscale/JPEG/blur augmentation mitigates but cannot fully eliminate this confound.
- **Synthetic vs. Real-World Forgery:** Results validate **synthetic-manipulation screening**, not real-world physical counterfeit detection.
- **Grad-CAM Disclaimer:** Grad-CAM overlays (`fig20_gradcam_attention.png`) visualize spatial model attention only and do not constitute proof of pixel-level forgery localization.

## 5. FastAPI Deployment Compatibility Assessment
- **Checkpoints Ready:** `stage4a/best_model.pth` (77.84 MB) and `stage4b/best_model.pth` (77.84 MB) are standard PyTorch `torchvision.models.efficientnet_v2_s` state dicts (`224x224` RGB, ImageNet normalization, 2-class softmax).
- **Inference Footprint:** `18.86 ms/img` (Stage 4A) and `20.42 ms/img` (Stage 4B), peak GPU memory `< 500 MB` — directly compatible with FastAPI `document_authenticity_service.py` as drop-in replacements for unconfigured `EdgeDocForgeryService`.
