# ResNet-50 Class-Level Evaluation Audit (Validation Only, `n = 123`)

**Important Checkpoint Finding:** `models/phase_04/resnet50/best_model.pt` currently on disk is the **historical Epoch 4 (324-image) checkpoint** (`val_macro_f1=0.858`, `val_accuracy=0.9149`), **not** the new Epoch 5 (824-image) checkpoint. Held-out test set (`n=132`) was **NOT** evaluated.

## Validation Support per Class (`group_split_manifest_resnet50.csv`, `val = 123`)
- `certificate_of_indigency`: 24
- `water_bill`: 19
- `government_id`: 55
- `electricity_bill`: 21
- `medical_certificate`: **4** *(high variance: 1 error = -25% recall)*

## Historical `best_model.pt` (Epoch 4, 324-img) on New 123-Image Validation Set
- **Accuracy:** `59.35%` | **Macro F1:** `0.6930` | **Weighted F1:** `0.5604`
- **Confusion Matrix (`[indigency, water, gov_id, elec, med]`):** `[[24,0,0,0,0], [0,19,0,0,0], [38,4,13,0,0], [0,8,0,13,0], [0,0,0,0,4]]` — 42 of 55 `government_id` samples (mostly new synthetic PNG IDs unseen in the 324-image cohort) were misclassified.
