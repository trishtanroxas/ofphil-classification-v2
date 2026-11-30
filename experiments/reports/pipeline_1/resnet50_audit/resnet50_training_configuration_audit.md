# ResNet-50 Training Configuration Audit

Inspected `experiments/scripts/pipeline_1_document_processing/classification/train_resnet50_classifier.py`:

- **Architecture & Init:** `torchvision.models.resnet50(weights=ResNet50_Weights.DEFAULT)`, 5-class `nn.Linear(2048, 5)` head, **23,518,277 trainable parameters** (`0` frozen).
- **Optimizer & LR:** `AdamW(lr=2e-4, weight_decay=1e-4)`, **no LR scheduler**.
- **Batch Size & Epochs:** `batch_size=16`, `epochs=8`, CUDA AMP (`GradScaler`), **no early stopping**.
- **Loss:** Class-weighted `CrossEntropyLoss` (`N / (K * counts)`).
- **Transforms:** Train: `Resize(256)` → `RandomResizedCrop(224, 0.8–1.0)` → `RandomRotation(8)` → `ColorJitter(0.15, 0.15)` → ImageNet norm. Val/Test: `Resize(224)` → ImageNet norm.
- **Selection & Seed:** Best `val_macro_f1`, `seed=42`.
