# OFPHIL — Final SBERT & Interview Random Forest Evaluation Report (`N = 1,500` Master Dataset)

- **Provenance Disclosure:** All `1,500` records (`150` groups) are fictional synthetic research scenarios with provisional researcher-developed rule annotations (`UNREVIEWED_RULE_LABEL`), not authentic clinical transcripts.
- **Missing-Response Gate:** `112` blank responses handled deterministically; `1,388` non-blank pairs (`train=971`, `val=225`, `test=192`) used for semantic modeling.
- **Leakage Verification:** `0` patient-group overlap across splits; group-aware 5-fold OOF SBERT scalar features used for Random Forest training; validation-only threshold selection.
- **Multimodal Architecture:** Approved as **Multimodal Evidence Integration with Decision-Level Soft Voting** (joint multimodal training deferred; SBERT/RF provide interview evidence-validation findings, not eligibility probabilities).
- **Training Duration:** `1153.49 s`
