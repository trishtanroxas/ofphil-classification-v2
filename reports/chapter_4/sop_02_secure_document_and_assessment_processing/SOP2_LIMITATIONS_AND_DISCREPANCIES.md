# SOP 2 — Limitations and Unresolved Discrepancies

1. **Synthetic Manipulation Provenance (Stage 4A/4B):** Manipulated documents in Stage 4A and Stage 4B are synthetically generated. Stage 4B V4's 100.00% test accuracy (including on outer-margin ablations) reflects global synthetic-rendering separability and does not guarantee zero-error generalization to physical forgeries.
2. **Historical Test-Set Exposure:** Stage 4A V3 and Stage 4B V4 re-partitioned the same underlying 493- and 650-image corpora used during V2 development.
3. **Stage 4C Verification Bottleneck:** Only 87 of 1,884 unique elements carry verified element-level authenticity labels; Random Forest training is deferred until manual verification completes.
4. **YOLO11n V2 vs. YOLOv8s-seg V1 Dataset Difference:** YOLO11n V2 was evaluated on 104 test images (276 boxes), whereas YOLOv8s-seg V1 was evaluated on 69 quality-filtered polygon test images (107 polygons).
5. **Synthetic Interview Evaluation & Missing Task C Pairs:** SBERT V3 and RF were evaluated on professionally validated synthetic Q&A data ($N=108$); `0` authentic paired pre/post interview transcripts exist for Task C.
6. **Security Scope:** Passing software-level security tests and implementing encryption/RBAC/masking do not constitute formal legal or regulatory compliance (e.g., Data Privacy Act audit certification).
