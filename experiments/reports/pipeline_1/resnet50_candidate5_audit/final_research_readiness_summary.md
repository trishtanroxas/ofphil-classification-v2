# Final Research-Readiness Summary — ResNet-50 Candidate 5

- **Overall Verdict:** **B. CONDITIONALLY RESEARCH-READY**
- **Retraining Necessary?** **Not automatically** — conditional on inspecting the `33` cross-split `dHash <= 2` pairs before unlocking the one-time held-out test evaluation.
- **Selected Checkpoint:** `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5/best_model.pth` (Epoch 6, `seed=505`, SHA-256: `f0c334c05338b3cefd1cc0dd295ec67de5d3a3a5b6be124a028df98d780bff9c`).
- **Independently Verified Validation Metrics (`n=127`):** Accuracy **`98.43%`**, Macro-F1 **`94.08%`**, Weighted-F1 **`98.42%`** (exact match to training report; 2 misclassified: `med_p_016.jpg`, `water_p_017.jpg`).
- **Held-Out Test (`n=115`):** **BLOCKED** (not executed) due to `33` cross-split `dHash <= 2` pairs detected under EXIF-transposed `dHash` (while exact SHA-256 overlap is `0`).
- **JSON Artifacts Generated:** `checkpoint_integrity_report.json`, `dataset_integrity_report.json`, `split_leakage_report.json`, `dataset_bias_report.json`, `validation_reproduction_report.json` (all in `experiments/reports/pipeline_1/resnet50_candidate5_audit/`).
- **Recommended Next Step:** Audit the `33` cross-split `dHash <= 2` pairs to determine whether they are synthetic template siblings (proceed to held-out test without retraining) or genuine same-source copies (retrain on zero-leakage `candidate_split_5_dhash2_seed505.csv`).
