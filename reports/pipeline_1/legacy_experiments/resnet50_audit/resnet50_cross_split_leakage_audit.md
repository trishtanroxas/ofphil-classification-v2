# ResNet-50 Cross-Split Leakage Audit

**Manifest Audited:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50.csv` (`train: 570`, `val: 123`, `test: 132`; held-out test not evaluated).

## Exact Overlap Checks
- **SHA-256 overlap:** `train∩val = 0`, `train∩test = 0`, `val∩test = 0`.
- **`group_id` overlap:** `train∩val = 0`, `train∩test = 0`, `val∩test = 0`.
- **Filename stem overlap:** `train∩val = 0`.

## Perceptual Near-Duplicate / Same-Template Overlap (`dHash` Hamming `<= 6`, Train vs. Val)
- **219 near-duplicate pairs** detected between `train` and `val`, predominantly synthetic siblings sharing identical base templates:
  - `ind_f_034.jpg` (`train`) ↔ `ind_f_089.jpg` (`val`) — **Hamming distance = 1**
  - `ind_f_012.jpg` (`train`) ↔ `ind_f_089.jpg` (`val`) — **Hamming distance = 2**
  - `ind_f_023.jpg` (`train`) ↔ `ind_f_089.jpg` (`val`) — **Hamming distance = 3**
  - `ind_f_044.jpg` (`train`) ↔ `ind_f_088.jpg` (`val`) — **Hamming distance = 3**
- **Conclusion:** **Zero exact-file leakage**, but **confirmed template-level near-duplicate overlap** across `train` and `val`, which can inflate validation accuracy on synthetic documents.
