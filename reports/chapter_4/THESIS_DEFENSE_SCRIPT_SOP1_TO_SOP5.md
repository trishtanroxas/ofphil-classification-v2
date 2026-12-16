# Thesis Defense Presentation Script — OFPHIL Charity Patient Eligibility & Document Verification Decision Support System (SOP 1 – SOP 5)

*(Estimated Speaking Time: 10–12 minutes | All metrics strictly verified against repository artifacts)*

---

## Opening (30 seconds)
> "Good morning/afternoon, esteemed members of the panel. Thank you for the opportunity to present our thesis: the **OFPHIL Decision Support System for Charity Patient Eligibility Classification and Supporting Document Verification**, developed for the **Ophthalmological Foundation of the Philippines (OFPHIL)**.
>
> Medical Social Workers (MSWs) manually review financial declarations, patient interviews, and supporting documents such as Certificates of Indigency, Government IDs, Medical Certificates, and Utility Bills. This manual workflow is time-consuming and vulnerable to clerical inconsistencies or altered documents. Our system provides an **explainable, human-in-the-loop Decision Support System**—designed to assist, never replace, authorized MSW judgment. Let me walk through our findings across Statements of the Problem 1 through 5."

---

## SOP 1 — Institutional Data Profile, Feature Selection & Dataset Composition (1.5 minutes)
> "**For Statement of the Problem 1**, we profiled the authentic institutional beneficiary records and supporting document datasets used to build the system.
>
> - On the tabular side, we analyzed **244 authentic, corroborated institutional patient records** representing **243 unique patients**: **157 Eligible (64.34%)** and **87 Ineligible (35.66%)**. No synthetic patient records were mixed into our descriptive statistics or eligibility models.
> - From the original raw fields, we removed direct identifiers, post-decision administrative outcomes (`status`, `approved_financial_assistance`, `assistance_type`), redundant document-availability flags, and high-missingness columns (such as `sectoral_membership` at 35.7% missing).
> - This yielded a clean, leakage-free **12-predictor schema**—**5 numerical predictors** (`household_size`, `number_of_dependents`, `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`) and **7 structured categorical predictors** (`employment_status`, `residence_status`, `housing_condition`, `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`).
> - On the document side, our dataset spans **five core supporting document categories**: Government ID, Certificate of Indigency, Medical Certificate, Electricity Bill, and Water Bill—comprising **500 authentic and 500 synthetic research images**, plus **440 validated multilingual interview Q&A pairs** (`284` train, `48` validation, `108` locked test) balanced evenly across **English, Filipino, and Taglish**."

---

## SOP 2 — Automated Document Verification & Multilingual Interview Screening (3 minutes)
> "**For Statement of the Problem 2**, we designed a decoupled, multi-stage **Pipeline 1 (Document Verification)** and **Pipeline 2 Part A (Multilingual Interview Semantic Screening)**—each surfaced in its own dedicated verification tab so MSWs can inspect every stage transparently:
>
> 1. **Stage 1 — Document Classification (ResNet-50):** Achieves **95.12% accuracy**, **94.02% macro F1**, and **0.9973 macro ROC-AUC** (`n = 205`) across the five supporting document categories, automatically flagging category mismatches.
> 2. **Stage 2 — Text Detection & Recognition (Fine-Tuned PaddleOCR):** Using our Epoch 4 selected printed model combined with handwritten recognition on the **1,561-sample locked test set** (`1,478` printed + `83` handwritten), PaddleOCR achieves **86.87% Normalized Character Accuracy**, **13.13% CER**, **24.67% WER**, and **73.29% Exact Match Accuracy**. We paired this with category-specific structured field extraction, domain auto-correction, and a gibberish filter that routes unreadable handwritten fields to manual MSW review instead of displaying corrupted text.
> 3. **Stage 3 — Document Element Detection & Segmentation (YOLO11s-Seg):** Evaluated on **113 validation images (319 annotated instances)** across Signatures, Seals/Stamps, and Logos, achieving **75.92% Box mAP@50** and **74.00% Mask mAP@50** (`76.44%` Box precision, `74.25%` Box recall). Crucially, element presence is used strictly for **requirements checking**, never as proof of legal authenticity.
> 4. **Stage 4A & 4B — Whole-Document & Element-Level Manipulation Screening (EfficientNetV2-S) + Digital Forensics:**
>    - Whole-document authentic-vs-synthetic screening achieved **100% on the synthetic benchmark**, but our honest **66-pair matched stress test** revealed shortcut dependence on synthetic domain cues (`50.0%` accuracy). To address this scientifically, we prepared a **source-disjoint corrective matched-pair manipulation dataset** where EfficientNetV2-S achieved **77.27% accuracy / 0.8184 ROC-AUC** on the 66 locked pairs (V1) and **80.30% accuracy / 0.8524 ROC-AUC** on validation (V2), and we further prepared a **native-resolution overlapping patch pipeline** to recover subtle `<1%`-area blur and copy-move edits.
>    - For **Element-Level Manipulation Detection (Stage 4B)** across **2,129 validated element crops** (`n = 288` locked test), EfficientNetV2-S achieved **90.97% accuracy**, **94.78% precision**, **86.99% recall**, **90.71% F1-score**, and **0.9620 ROC-AUC** (`TN = 135, FP = 7, FN = 19, TP = 127`), with full disclosure of `~20.15%` crop contamination as a research limitation.
>    - These neural screens are complemented by **five deterministic digital forensic modules**—ELA, ORB Copy-Move, Noise Analysis, Metadata Inspection, and Edge Gradient Analysis—plus **rule-based cross-document information validation**.
> 5. **Patient Interview Semantic Screening (Fine-Tuned SBERT + Random Forest):** Using a fine-tuned multilingual MiniLM encoder extracting **40 semantic interaction and structured features** into a 500-tree Random Forest, our model achieves **90.74% accuracy**, **90.74% F1-score**, and **0.9698 ROC-AUC** on the balanced **108-sample locked test set** (`91.67%` English, `86.11%` Filipino, `94.44%` Taglish), with **0.0494 ECE** and `12.36 ms/pair` CPU inference."

---

## SOP 3 — Explainable Charity Eligibility Classification Architecture (2 minutes)
> "**For Statement of the Problem 3**, we developed an interpretable **Equal Soft-Voting Ensemble** combining **CatBoost** (`50%` weight, strong on categorical socioeconomic features) and an **Explainable Boosting Machine (EBM)** (`50%` weight, a glass-box Generalized Additive Model) using the leakage-free **12-predictor schema**.
>
> - Why 12 predictors instead of 16, 23, or the legacy 31 multimodal predictors?
>   - In our comparative audit against our v1 31-predictor model, the old ResNet/SBERT summary columns included near-constant unit norms (`l2norm ≈ 1.0`) and a constant `doc_indigency_verified = 1.0` column that actually degraded ROC-AUC.
>   - In our controlled 12 vs. 16 vs. 23 comparison and alternative-16 comparison (`+educational_attainment`, `+occupational_category`, `+cost_of_treatment`, `+patient_clinical_type`), the **12-predictor model** outperformed every expanded variant in accuracy, Brier score, and calibration while avoiding administrative proxy flags.
> - Every prediction provides **global and local explanations** via **CatBoost SHAP values** and **EBM additive term contributions**, allowing MSWs to see exactly *why* a patient was recommended as Eligible or Ineligible."

---

## SOP 4 — Rigorous Model Evaluation, Calibration, Ablation & Integrity Audits (2 minutes)
> "**For Statement of the Problem 4**, we evaluated all three eligibility models using **Patient-Level Stratified 10-Fold Cross-Validation** on the **195 authentic development records** (`0` cross-fold patient overlap), while keeping **49 held-out records strictly locked and untouched** to prevent test-set leakage.
>
> - **Canonical 10-Fold OOF Performance (`n = 195`, `shuffle=False` canonical / `shuffle=True` shuffled):**
>   - Canonical pooled OOF: **98.46% accuracy**, **99.19% precision**, **98.40% recall**, **98.80% F1-score**, and **0.9989 ROC-AUC**.
>   - Shuffled `StratifiedGroupKFold (seed=42)` pooled OOF: **99.49% accuracy**, **99.29% balanced accuracy**, **0.9991 ROC-AUC**, **0.0061 Brier score**, and **0.0079 ECE** (`TN = 69, FP = 1, FN = 0, TP = 125`).
> - **Critical Scientific Integrity & Feature Dependency Audit:** Because `98–99%` accuracy is unusually high for real-world clinical data, we proactively audited for leakage and rule circularity:
>   - Label permutation collapsed ROC-AUC to `0.50–0.53`, confirming **zero software or preprocessing leakage**.
>   - However, our **8-configuration feature ablation study** proved why performance is so high: **Monthly Per Capita Income (MPCI) alone achieves 95.38% accuracy**, a single unregularized MPCI threshold (`≤ ₱6,000`) reproduces **97.95%** of institutional labels, and simple Logistic Regression achieves **97.95%**—whereas removing income, utilities, and employment drops accuracy to **89.74%**.
>   - Even our single misclassified record (`PAT_163`) revealed a genuine MSW exception case: declared MPCI was `₱3,000`, yet recorded obligations were `₱37,200` (`3.1×` income), demonstrating why automated scores must remain **advisory** under human MSW oversight."

---

## SOP 5 — System Integration, Deployment, Security & Human-in-the-Loop Usability (1.5 minutes)
> "**For Statement of the Problem 5**, we integrated all pipelines into a production-ready **Next.js + FastAPI web application** deployed on **Microsoft Azure (`20.211.89.16`)** with a green-and-white clinical UI designed for Medical Social Workers:
>
> - **9-Tab Transparent Document Verification Modal:** Separates Classification, OCR & Structured Extraction, Element Detection, Element Binary Manipulation, Whole-Document Manipulation, Digital Forensics, Institutional Requirements Matrix, Cross-Field Information Validation, and a Rule-Based Overall Assessment—with full-screen zoom and accessible `rem`-based font scaling (`100%–130%` and Low-Vision mode).
> - **Data Privacy & Security (RA 10173 / Data Privacy Act Alignment):** Implements encrypted document storage, role-based access control, OTP session controls, masked ID numbers, and privacy-safe anonymized reporting—verified by **46 of 49 automated security pytest cases passing (93.88%)**, with the remaining 3 test assertions transparently documented.
> - **Human-in-the-Loop Safeguard:** The system never issues binding legal authenticity or charity denial decisions automatically; missing fields, unreadable handwriting, cross-document mismatches, and manipulation flags explicitly trigger **Requires Manual Review** for final MSW sign-off."

---

## Closing (20 seconds)
> "In summary, our study delivers not only an operational, explainable AI Decision Support System for OFPHIL, but also a scientifically rigorous, transparent evaluation that documents both its strong capabilities and its real-world limitations. Thank you very much, and we are ready for your questions."

---

## Quick Panel Q&A Cheat Sheet (High-Probability Questions)
1. **"Why is your eligibility accuracy 98.46%–99.49%? Isn't that overfitting or data leakage?"**
   - *Answer:* "No software leakage—label permutation dropped AUC to ~0.50 and patient-grouped CV had 0 cross-fold overlap. Our ablation proved it comes from **institutional financial-rule alignment**: MPCI alone (`≤ ₱6,000`) explains 97.95% of labels, and Logistic Regression gets 97.95%. That's why we disclose financial-rule dependency transparently and keep the 49 held-out records locked."
2. **"Why did EfficientNetV2-S get 100% earlier, then ~77–80% on matched pairs?"**
   - *Answer:* "Our 66-pair matched stress test caught that the initial 100% model relied on synthetic acquisition shortcuts. Retraining on matched unaltered-vs-manipulated pairs eliminated those shortcuts (`77.27%` locked test / `80.30%` val), and our diagnostic proved that `384×384` resizing erases `<1%`-area blur/splice edits—motivating our native-resolution patch-based extension."
3. **"Does your system prove a document is legally authentic?"**
   - *Answer:* "No—and we explicitly avoid claiming legal authenticity. Automated models provide risk screening, requirements completeness, and cross-field consistency indicators; final verification and charity eligibility remain strictly under authorized Medical Social Workers."
4. **"Why is handwritten OCR lower than printed OCR?"**
   - *Answer:* "Printed institutional text achieves `89.31%` Normalized Character Accuracy (`n=1,478`), whereas unconstrained doctor/patient handwriting (`n=83`) achieves `49.69%` due to cursive strokes and small sample size. To protect MSWs from gibberish, we added domain auto-correction and a gibberish detector that flags unreadable handwritten fields for manual review."
