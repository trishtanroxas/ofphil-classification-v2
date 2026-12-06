# Multimodal Leakage Risk Report
1. **Fabricated Pairing Risk:** Randomly attaching unlinked documents or synthetic Q&A to patient rows creates spurious class-conditional shortcuts if sampled by eligibility label. Strictly prohibited.
2. **Dimensionality Reduction Leakage:** Any PCA/TruncatedSVD on high-dimensional visual (`2048-d` ResNet-50) or textual (`384-d` SBERT) embeddings **must** be fitted strictly inside each `StratifiedGroupKFold` training fold.
3. **Target Proxy Confusion:** Document authenticity probabilities (EfficientNetV2-S) and interview relevance probabilities (SBERT/RF) measure *document integrity* and *response relevance*—**not** patient eligibility. Treating them directly as eligibility probabilities introduces semantic and target-definition errors.
4. **Patient-Group Partitioning:** All future linked multimodal cohorts must partition strictly by `patient_group` so all encounters, documents, and transcripts of a patient remain in the same fold.
