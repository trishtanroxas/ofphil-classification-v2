# Pipeline 2: Dataset Expansion Audit (2026-12-08)

The original files are unchanged: `charity-patient.csv`, `interview-qna-dataset.csv`, and the OPD CSV. Every new row is tagged, so it can be filtered out in one line.

| Output | Rows | Generator (seeded, re-runnable; refuses to overwrite) |
|---|---|---|
| `charity-patient-expanded-1390.csv` | 1,000 original + **390** new = **1,390** × 71 | `experiments/scripts/pipeline_2_interview_and_eligibility/data_expansion/expand_charity_patient_opd_1390.py` |
| `interview-qna-dataset-supplemented.csv` | 1,500 original + **540** new = **2,040** × 63 | `.../data_expansion/supplement_interview_qna_opd.py` |

## 1. `charity-patient-expanded-1390.csv`

**Source.** The OPD log has 6,509 visit rows and 2,423 unique patients (keyed on normalised `SURNAME, FIRST`).

**Candidate selection**
- 55 OPD patients whose names match a patient already in `charity-patient.csv` were excluded. Matching used the full name, or the surname plus the first given name.
- Each remaining patient was reduced to one representative visit. Visits with a performed procedure ranked first, then visits with a planned procedure (`REMARKS` "FOR PHACO OS" etc.), then visits with the most complete AGE/SEX, DX, AP, OLD/NEW and ADDRESS fields.
- 1,051 patients had a usable procedure. 390 were sampled from them (seed 20261208).

**Real vs. synthetic fields** (`data_source = OPD_DB_AUGMENTED`)

| Real, from the OPD log | Synthetic |
|---|---|
| age, sex (from `AGE/SEX`) | names (Filipino name pools; never an OPD or existing name) |
| address: the OPD records only city/province; normalised to e.g. "Pasig City, Metro Manila" | contact no. (valid PH mobile prefixes; none match the OPD or existing numbers) |
| diagnosis (`DX`, abbreviations expanded: CSI → CATARACT SENILE IMMATURE, PDR, DME, PCO…) | birthday (consistent with the real age and visit date), PhilHealth no. |
| procedure + type (`PROCEDURE` or the planned procedure → full name; Surgery/Outpatient) | socioeconomic profile, quotation and assistance amounts |
| laterality (OD/OS/OU parsed from the procedure, then DX) | document presence, MSW narratives, rating |
| `ap_consultant` / `doctor` (from "DR. EUL/CORCUERA" → `DR. EUL` / `Dr. Corcuera`) | status / eligibility |
| `patient_clinical_type` (OLD/NEW → Old/New) | |
| `date_registered` = visit date; `follow_up_date` = the patient's next logged visit, else the date written in the log | |
| `referred_by` = facility when written (AEI, OFPHIL, ERCI); otherwise `DR. REF` for Old patients and `Walk-in` for New | |

**Mapping decisions you should know about**
- **Post-op diagnoses replaced.** On surgery days the clinic records the post-op diagnosis ("S/P PHACO PCIOL OD"). A charity request needs the pre-op diagnosis, so these were replaced:
  - 101 rows use the same patient's earlier pre-op DX from the log.
  - 55 rows had none, and use a generic diagnosis derived from the procedure ("CATARACT OD", "VITREORETINAL DISEASE OS").
  - 234 rows use the visit's own DX.
- **Follow-up dates.** The log's `FOLLOW-UP DATE` column holds statuses ("ADVISED", "FOR SCHEDULING"), not dates. Real dates were found for 249 of 390 rows; the remaining 141 are blank.
- **Minors.** One sampled patient is recorded as age 5 with PRP. That is probably a typo in the log (e.g., 55), but the real value was kept, and the patient was given a minor profile (Single, Student).

**Outcome split: 130 / 130 / 130**

| eligibility | status (added rows) | Profile rule |
|---|---|---|
| ELIGIBLE 130 | FIRST-TIME 85, MAX 41, APPROVED 4 (same proportions as the existing 1,000) | per-capita income drawn around the AUTHENTIC eligible median, capped near the poverty line; expenses > income |
| INELIGIBLE 130 | DISAPPROVED 70, PROMISSORY 60 | per-capita income 1.9–4× PSA threshold (≥ ₱18k/month); expenses < income |
| PENDING 130 | PENDING | 95 full intakes awaiting indigency / ID / income proof; 35 quotation-only skeleton rows, the same style as `original_dataset.csv` rows 46–49 |

All income comparisons below use the PSA 2023 NCR poverty threshold of ₱3,142.58 per capita per month.

**Grounding check: medians against the 160 AUTHENTIC rows**

| | Family income | Per-capita income | Support docs |
|---|---|---|---|
| AUTHENTIC eligible | ₱9,000 | ₱2,219 | 4 |
| New eligible | ₱9,300 | ₱2,272 | 3 |
| AUTHENTIC ineligible | ₱31,000 | ₱8,708 | 0 |
| New ineligible | ₱31,750 | ₱8,950 | 1 |

Each new row's document presence starts from the full document pattern of a random AUTHENTIC row with the same outcome. A few documents are then adjusted by outcome:
- ELIGIBLE: indigency certificate mostly present.
- INELIGIBLE: proof of income often present.
- PENDING: key documents withheld.

**Verification (script output)**

| Check | Result |
|---|---|
| Total rows / columns | 1,390 / 71 |
| Original 1,000 rows unchanged (cell-for-cell) | True |
| eligibility, all rows | ELIGIBLE 630, INELIGIBLE 630, PENDING 130 |
| status, all rows | FIRST-TIME 413, DISAPPROVED 341, PROMISSORY 289, MAX 197, PENDING 130, APPROVED 20 |
| data_source | SYNTHETIC 840, OPD_DB_AUGMENTED 390, AUTHENTIC 160 |
| Unique `charity_patient_no` in new rows | 390 / 390; 0 collisions with the original file |
| Exact duplicate rows among the 390 (with or without ID) | 0 / 0 |
| `household_size`, `number_of_dependents`, doc totals | all clean integers |
| `total_supporting_documents` | count of "Present" across the 10 supporting-document columns |
| `document_category_diversity` | number of categories with at least one present document (income, indigency/welfare, assistance, identity, residence, referral) |
| Real OPD names / phone numbers in output | 0 / 0 |

**Known limitations**
- The original 1,000 rows only reuse 127 distinct `charity_patient_no` values. The new IDs (`MSW_FA_MMYY-NN`, NN starting at 51) are unique, but the file as a whole still contains the original repeats.
- The original float artefacts (`household_size` 2.31 etc.) were left untouched in the first 1,000 rows, because they had to stay unchanged.
- `PENDING` is a new eligibility value. Existing binary training scripts must filter `eligibility != "PENDING"`, or treat it as an unlabelled/holdout class.
- The outcome labels of the 390 new rows are synthetic and have not been reviewed by an MSW. Report them as augmentation, never as observed clinic decisions.

## 2. `interview-qna-dataset-supplemented.csv`

**What was added**
- 54 new patient groups, `SPT0001`–`SPT0054`.
- Each group has 5 of the 10 question categories, and each category is used exactly 54 times.
- Each question has a PRE and a POST row, giving **540 rows**.
- Each group's clinical context (laterality, procedure → Surgery/Outpatient/Diagnostic, cost range) comes from a real OPD visit. The socioeconomic values are synthetic and anchored to the PSA 2023 NCR threshold.

**How the text was produced**
- Questions and answers were composed from new, hand-written English, Filipino and Taglish phrase banks. Each sentence combines a hedge, a core answer and an optional context sentence.
- No external public Q&A dataset was used; none with a compatible licence and Filipino coverage was available offline.
- **Hard negatives** are split three ways:
  - *Keyword-adjacent* (≈50%): same topic, different sub-question. For example, "Si anak po ang nagbabayad ng Meralco through GCash" answers a utilities-amount question by saying who pays.
  - *Cross-category* (≈32%): a valid answer to a different question.
  - *Off-topic* clinic talk (≈18%).
- **Labels** follow the original file's rules exactly:
  - relevance, completeness and reference agreement;
  - cross-field (dependents < household size; utilities ≤ household expenses);
  - POST clarification (RESOLVED / UNRESOLVED / NOT_ASSESSABLE when the PRE answer was not a match);
  - `scoring_justification` in the same format.

**Audit (script output)**

| Check | Result |
|---|---|
| Rows | 1,500 original + 540 added = 2,040; original rows unchanged (True) |
| Language, added | English 180 / Filipino 180 / Taglish 180; total 680 each |
| Phase, added | PRE 270 / POST 270 |
| Relevance, added | RELEVANT 316, IRRELEVANT 173, MISSING_RESPONSE 51 |
| Scenario, added | irrelevant 173, match 158, conflict 70, partial 66, missing 51, no_evidence 22 |
| Clarification, added | NOT_APPLICABLE 341, UNRESOLVED 114, RESOLVED 77, NOT_ASSESSABLE 8 |
| Cross-field, added | NOT_APPLICABLE 324, NOT_ASSESSABLE 115, CONSISTENT 93, INCONSISTENT 8 |
| Split (by group), added | train 38 groups / 380 rows; validation 8 / 80; test 8 / 80 |
| `patient_group_id` and `case_id` overlap with original | 0 and 0 |
| Groups spanning more than one split | 0 |
| Duplicate (question, encoded_response) pairs | 0 among the added rows. The total of 24 is entirely pre-existing duplicates inside the original 1,500. |
| `template_family` overlap with the original (all / val+test) | 0 / 0 (all new families are prefixed `SUPP_`) |
| Exact question / response strings shared with the original | 0 / 0 |
| Distinct questions / responses, added | 273 / 463 |
| `label_source` / `reference_scope` | `SUPPLEMENTARY_SCENARIO_RULE` / `SUPPLEMENTARY_OPD_GROUNDED_SCENARIO` |

**Known limitations**
- The scenario mix differs from the original:
  - fewer `partial` answers (12% vs 25%), because partial answers exist only for numeric categories, matching the original rule;
  - more `match` answers (29% vs 12%).
  - Train on the combined file, or stratify by `label_source`, if the scenario priors matter.
- The text is composed, not transcribed from real interviews. It is more varied than the original templates, but it is still rule-labelled (`verification_status = UNREVIEWED_RULE_LABEL`).
- **Pre-existing defect, not fixed:** about 40 `expected_extraction` ranges in the original 1,500 rows were turned into dates by Excel ("2-Jan" means "1-2", "5-Mar" means "3-5"). The new rows use plain `lo-hi`.

## 3. Privacy and repository hygiene

- No OPD name, phone number or street address appears in either output. The OPD addresses were already city/province level.
- The OPD CSV (`2025-2026 OPD.xlsx - OPD AND PROCEDURES 2025.csv`) is **untracked and not covered by `.gitignore`**. Add it to `.gitignore`, or move it out of the repo, so that `git add .` cannot pick it up.
- Nothing was committed. Nothing under `backend/`, `frontend/`, `storage/` or the model folders was modified.

## 4. Final versions after the review fixes (2026-12-08)

Both final files are written with a UTF-8 BOM (`utf-8-sig`), so Excel shows `₱` correctly. The `*-expanded` and `*-supplemented` files remain as the earlier stages.

### `charity-patient-final-1390.csv` (1,390 × 70)

Built by `data_expansion/finalize_charity_patient_1390.py`.

- **`data_source` removed.** Provenance moved to `charity_patient_final_1390_provenance.csv` in this folder. It holds row, ID, origin and the previous ID only; no names or contacts. Origins:

  | Origin | Rows |
  |---|---|
  | AUTHENTIC | 155 |
  | SYNTHETIC_REIDENTIFIED | 807 |
  | OPD_DB_AUGMENTED | 390 |
  | OPD_DB_AUGMENTED_REPLACEMENT | 38 |

- **Whole numbers.**
  - `age`, `household_size` (≥1), `number_of_dependents` (≤ household_size − 1), `total_supporting_documents` and `document_category_diversity` (≤ total) are now Int64.
  - The two document counts were recomputed from the document columns for every non-AUTHENTIC row that has any document column filled. AUTHENTIC counts were kept as recorded.
  - The `11946.89` peso value (4 rows, 1 of them AUTHENTIC) was rounded to whole pesos.
- **Duplicates.**
  - The 38 extra copies of exact-duplicate rows were replaced with fresh OPD-grounded rows carrying the same eligibility and status. 5 of these copies were AUTHENTIC; the first copy of each was kept.
  - Every SYNTHETIC row had re-used an AUTHENTIC patient's name, phone, birthday, PhilHealth no. and street address. Each one now has:
    - a unique Filipino name,
    - a unique contact number,
    - a birthday consistent with its age,
    - re-randomised PhilHealth digits,
    - a barangay/city-level address.
  - The old surname/first name was also replaced inside that row's free-text fields.
- **IDs.**
  - Within the AUTHENTIC rows, IDs clashed (127 distinct IDs) and one ID was blank. The first holder of each ID kept it; 28 later AUTHENTIC rows were renumbered within the same `MMYY`. Old IDs are in the sidecar.
  - All 1,390 IDs are now unique.
- **Proof.**
  - 0 exact duplicate rows.
  - 0 decimals in any count column.
  - 0 duplicate (surname, first_name), 0 duplicate contacts and 0 copied AUTHENTIC addresses among non-AUTHENTIC rows.
  - 0 raw OPD names or phones in non-AUTHENTIC rows.
  - eligibility: ELIGIBLE 630 / INELIGIBLE 630 / PENDING 130.
- **Left as recorded.**
  - One AUTHENTIC patient appears twice, identical except for the ID (two applications).
  - 74 AUTHENTIC patients are the same real people found in the OPD log.
  - Both are real records, kept intact by instruction.

### `interview-qna-dataset-final-2040.csv` (2,040 × 63)

Built by `data_expansion/finalize_interview_qna_2040.py`.

- **Responses re-rendered.** Every non-missing `encoded_response` (1,877 rows) was re-rendered from its own labels as a natural one- or two-sentence answer:
  - match / conflict / no_evidence state `expected_extraction` exactly;
  - partial states the `lo-hi` range with a reason for the uncertainty;
  - irrelevant rows are hard negatives that never state the asked value;
  - missing rows stay blank.
- **Validation.** Every row passed: stated value equals the label, ranges contain both ends, and negatives do not contain the reference value.
- **Unchanged.** Labels, questions, IDs, splits and profile columns are byte-identical, apart from the range fix below.
- **Template families.** Frames are partitioned by split, and `template_family` was rewritten with the `NAT_` prefix. No family spans more than one split (0 of 953). In the original file, families were shared across splits.
- **Excel ranges.** 91 corrupted values were fixed ("4-Feb" → "2-4", "12-Oct" → "10-12"), not the ~40 first estimated. None remain.
- **Proof.**
  - 0 filler catchphrases.
  - 0 `â±` mojibake.
  - 0 duplicate (question, response) pairs.
  - 0 cross-split groups.
  - Average response length 13.7 → 17.6 words. Answered rows have a median of 20 words, and 99% fall within 12–30 words.
- **Caveat.** Responses are still composed from phrase banks; they are natural-sounding, not transcripts of real interviews. Questions were not rewritten, to keep question/label pairing stable.

## 5. Reduced 503-row charity dataset

Script: `experiments/scripts/pipeline_2_interview_and_eligibility/data_expansion/finalize_charity_patient_503.py` (seed 20261208).
Output: `charity-patient-final-503.csv` (503 × 70, utf-8-sig) and `charity_patient_final_503_provenance.csv` (no names or phones).

- Kept all 155 AUTHENTIC rows, dropped every legacy SYNTHETIC row, and sampled 348 of the 428 OPD-grounded rows (390 original + 38 replacement), stratified by `status` within each eligibility class.
- Eligibility: ELIGIBLE 228 (105 authentic + 123 OPD), INELIGIBLE 187 (50 + 137), PENDING 88 (0 + 88).
- Status: FIRST-TIME 147, PROMISSORY 100, PENDING 88, DISAPPROVED 87, MAX 71, APPROVED 10.
- All checks from section 4 re-run on the 503 file: 0 decimals, 0 duplicates, 503/503 unique IDs, 0 duplicate or copied names/phones/addresses among OPD-augmented rows, 0 raw OPD names or phones leaked.
- Rows are taken unchanged from `charity-patient-final-1390.csv`; their IDs and values were not altered.
