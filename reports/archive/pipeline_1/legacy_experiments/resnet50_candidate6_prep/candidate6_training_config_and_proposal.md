# ResNet-50 Candidate 6 — Training Configuration, Class Distribution & Approval Proposal

**Status:** **AWAITING EXPLICIT USER APPROVAL** (No training has been launched.)  
**Preservation Guarantee:** All Candidate 5 checkpoints, manifests, training logs, and audit reports remain completely untouched.

---

## 1. Expected Class Distribution (Candidate 6: `seed=606`, EXIF-Transposed `dHash <= 2`)

| Document Class | Train Images (`Comps`) | Val Images (`Comps`) | Test Images (`Comps`) | Total Images (`Comps`) | Split Ratio (Images) |
|---|---:|---:|---:|---:|---|
| `certificate_of_indigency` | `112` (`69`) | `24` (`17`) | `24` (`17`) | `160` (`103`) | `70.0% / 15.0% / 15.0%` |
| `electricity_bill` | `96` (`71`) | `21` (`19`) | `21` (`19`) | `138` (`109`) | `69.6% / 15.2% / 15.2%` |
| `government_id` | `260` (`246`) | `56` (`54`) | `55` (`53`) | `371` (`353`) | `70.1% / 15.1% / 14.8%` |
| `medical_certificate` | `19` (`19`) | `4` (`4`) | `4` (`4`) | `27` (`27`) | `70.4% / 14.8% / 14.8%` |
| `water_bill` | `90` (`74`) | `19` (`14`) | `19` (`17`) | `128` (`105`) | `70.3% / 14.8% / 14.8%` |
| **Total** | **`577` (`479`)** | **`124` (`108`)** | **`123` (`110`)** | **`824` (`697`)** | **`70.0% / 15.0% / 14.9%`** |

---

## 2. Proposed Training Configuration

Stored in `candidate6_training_config.json`:
- **Architecture:** `ResNet-50` (`ImageNet1K_V2` pretrained weights, 5-class classification head, dropout `0.2`).
- **Random Seed:** `606` (deterministic PyTorch / NumPy / Python seeds).
- **Loss Function:** Inverse-frequency class-weighted `CrossEntropyLoss` (justified by `13.7:1` imbalance between `government_id` (`260`) and `medical_certificate` (`19`) in train; `label_smoothing=0.05`).
- **Optimizer & Scheduler:** `AdamW` (`lr=1e-4`, `weight_decay=1e-4`), `CosineAnnealingLR(T_max=20, eta_min=1e-6)`.
- **Batch Size & Precision:** `batch_size=16`, AMP (`fp16`) enabled for 4 GB VRAM safety.
- **Max Epochs & Early Stopping:** `max_epochs=20`, early stopping `patience=6` monitoring **Validation Macro-F1** (primary) with Validation Loss tie-breaker.
- **Output Directory (Isolated):** `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate6/` and `experiments/reports/pipeline_1/resnet50_candidate6_results/`.
- **Evaluation Protocol:**
  - Test set (`n=123`) is **strictly locked** during training, hyperparameter selection, and checkpoint selection.
  - One-time held-out test evaluation runs **only** on the selected best validation checkpoint.
  - All 5 required honest graphs (Loss curves, Val Acc & Macro-F1 by epoch, Confusion Matrix, Per-class P/R/F1, Split class distribution) will be generated directly from recorded logs, followed by a direct comparison against Candidate 5.

---

## 3. Resource & Runtime Estimate

- **Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4 GB` VRAM), Python 3.12.10, PyTorch `2.5.1+cu121`.
- **Expected Peak VRAM:** `~1.8–2.2 GB` (`batch_size=16`, `224x224`, AMP `fp16`).
- **Expected Epoch Time:** `~12–18 seconds / epoch` (`577` train images = `37` steps/epoch + `124` val images).
- **Expected Total Training Runtime:** **`~3 to 6 minutes`** for `12–20` epochs (including early stopping, final one-time test evaluation, and graph generation).

---

## 4. Approval Gate

Please confirm if you approve launching **ResNet-50 Candidate 6** training with:
1. Manifest: `group_split_manifest_resnet50_candidate6_exif_dhash2_seed606.csv` (`0` cross-split SHA-256, `0` cross-split EXIF-transposed `dHash <= 2`).
2. Config: `candidate6_training_config.json` (seed `606`, class-weighted loss, training-only augmentation, validation Macro-F1 checkpoint selection).
3. Isolated checkpoint & report directories (preserving Candidate 5 completely).
