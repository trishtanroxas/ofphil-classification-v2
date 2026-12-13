# Verified Model Configurations (SOP 2 — Manuscript-Facing Summary)

- **ResNet-50 (Document Classification):** ImageNet-1K pretrained, `224x224` RGB, 5 classes, AdamW, effective batch size `16`, dropout `0.3`, label smoothing `0.1`.
- **PaddleOCR (Text Extraction):** Pretrained mobile text detection + fine-tuned mobile printed recognition (`3x48x320`, AdamW, `lr=5e-5`, Cosine decay, 30 epochs, best Epoch 4, AMP, seed 42) + official pretrained handwritten recognition.
- **YOLO11s-Seg (Element Localization):** `960x960`, 3 classes (`Signature`, `Seal or Stamp`, `Logo`), batch `8`, AdamW (`lr0=0.0003`), Cosine LR, best Epoch 26, `mask_ratio=2`, AMP, seed 42.
- **EfficientNetV2-S (Whole-Document Manipulation):** `384x384` RGB, binary (`Authentic` vs. `Manipulated`), dropout `0.4`, temperature scaling `1.35`, validation-selected decision threshold.
- **EfficientNetV2-S (Experimental Element-Level Manipulation):** `288x288` RGB, binary (`Unaltered` vs. `Manipulated`), batch `12`, 30 epochs (best Epoch 14), AdamW (`lr=1.5e-4`), threshold `0.31`, disabled by default.
- **Sentence-BERT + Random Forest (Interview Semantic Screening):** Multilingual Sentence-BERT embeddings + engineered semantic similarity features -> Random Forest classifier (non-epoch tree ensemble, threshold `0.30`).
