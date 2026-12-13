# Remaining Limitations (Chapter 4 — SOP 2)

1. **Handwritten OCR Accuracy:** Handwritten cropped text recognition (`49.69%` Norm CA) remains substantially lower than printed text (`89.31%` Norm CA) due to cursive variability and low-contrast scans.
2. **Synthetic vs. Real-World Forgery:** Whole-document manipulation detection (`100.00%` on locked test `n = 146`) reflects controlled synthetic manipulations rather than confirmed real-world forgeries.
3. **Experimental Element-Level Contamination:** The experimental element-level classifier (`90.97%` Acc, `n = 288`) has `20.15%` documented non-element crop contamination and remains disabled in production.
4. **Synthetic Interview Corpus:** Sentence-BERT + Random Forest (`90.74%` Acc, `n = 108`) was evaluated on a validated synthetic multilingual corpus rather than live patient transcripts.
5. **Pending Artifacts:** Live anonymized UI screenshots (07, 11), matched patient-level missing-document evidence (10), HTTPS domain TLS certificate, and remediation of 3 failed assertions in `test_table422_security_validation.py`.
