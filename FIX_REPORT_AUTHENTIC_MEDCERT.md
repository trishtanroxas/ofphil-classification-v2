# Fix Report: Authentic Medical Certificate Annotations

**Scope:** `med_a_001`–`med_a_100` (`data/raw/supporting document/physical/authentic/medical_certificate/`).  
**Branch:** `fix/authentic-medcert-annotations`  
**Files changed:** `text_detection_annotations.csv`, `ocr_transcription_annotations.csv`, `image_quality_authenticity_annotations.csv` (only `med_a_` rows, plus the approved removal of the orphan `med_s_027.jpg` rows; checked against `HEAD` after every step).  
No image was deleted. No other document type or class was touched.

## Commits

| Commit | Fix type |
|---|---|
| f0c5642 | Remap classes that are not in the class list |
| 2139acf | Correct box types (`STAMP` → `STAMP_OR_SEAL`, logos → `LOGO`) |
| 19f1380 | Repair paths and image names; remove 12 duplicate boxes and the orphan `med_s_027.jpg` rows (approved) |
| 35ec969 | Correct mislabeled boxes, box types and transcriptions (visual review of 001–053) |
| 43c7843 | Split `patient_name` into first_name / middle_name or middle_initial / surname |
| 56f3f6f | Add missing boxes in 001–053 (see `ADDED_ANNOTATIONS_MEDCERT.md`) |
| abafa26 | Fully annotate 054–100, which had no annotations (see `ADDED_ANNOTATIONS_MEDCERT.md`) |
| bf6a0e8 | Relabel medication lists wrongly labelled `dosage_instructions` as `medication_name` |
| 9eb2215 | Refit boxes as tight 4-point polygons |

## Before and after

| Check | Before | After |
|---|---:|---:|
| Boxes | 1199 | 2382 |
| Images with boxes | 53 | 100 |
| Images with an image-level (quality/authenticity) row | 53 | 100 |
| Boxes with a label not in the class list | 27 | 0 |
| Boxes with a box type not in the type list | 61 | 0 |
| Rows with a stale image path | 617 | 0 |
| Duplicate box rows (no transcription twin) | 12 | 0 |
| Label mismatch between detection and transcription rows | 4 | 0 |
| Zero-area or out-of-bounds boxes | – | 0 |
| Detection rows without a transcription row (and the reverse) | – | 0 |
| Transcriptions left pending (field illegible, box kept with empty text) | – | 40 |

## Box counts per class

| Class | Before | After | Change | In class list |
|---|---:|---:|---:|---|
| medication_name | 6 | 181 | +175 | yes |
| remarks | 77 | 171 | +94 | yes |
| dosage_instructions | 37 | 142 | +105 | yes |
| surname | 0 | 126 | +126 | yes |
| date_issue | 79 | 125 | +46 | yes |
| first_name | 0 | 124 | +124 | yes |
| address | 72 | 123 | +51 | yes |
| doctor_signature | 62 | 123 | +61 | yes |
| hospital_name | 85 | 119 | +34 | yes |
| findings_or_diagnosis | 66 | 116 | +50 | yes |
| logo | 4 | 109 | +105 | yes |
| doctor_name | 76 | 107 | +31 | yes |
| license_no | 50 | 106 | +56 | yes |
| contact_no | 54 | 104 | +50 | yes |
| age | 50 | 101 | +51 | yes |
| sex | 37 | 88 | +51 | yes |
| document_title | 61 | 65 | +4 | yes |
| diagnosis | 38 | 43 | +5 | yes |
| procedure | 63 | 37 | -26 | yes |
| designation | 3 | 36 | +33 | yes |
| purpose | 26 | 35 | +9 | yes |
| ptr_no | 12 | 29 | +17 | yes |
| middle_initial | 0 | 24 | +24 | yes |
| admission_date | 22 | 22 | +0 | yes |
| middle_name | 0 | 18 | +18 | yes |
| document_number | 12 | 16 | +4 | yes |
| issuing_authority | 9 | 15 | +6 | yes |
| signatory_name | 15 | 11 | -4 | yes |
| patient_signature | 0 | 11 | +11 | yes |
| recipient | 4 | 8 | +4 | yes |
| hospital_stamp | 40 | 7 | -33 | yes |
| clinic_no | 0 | 6 | +6 | yes |
| date_of_birth | 4 | 6 | +2 | yes |
| account_number | 4 | 4 | +0 | yes |
| relationship | 4 | 4 | +0 | yes |
| amount_granted | 4 | 4 | +0 | yes |
| signatory_sign | 4 | 3 | -1 | yes |
| nationality | 0 | 2 | +2 | yes |
| occupation | 0 | 2 | +2 | yes |
| laterality | 2 | 2 | +0 | yes |
| family_member_name | 2 | 2 | +0 | yes |
| discharge_date | 2 | 2 | +0 | yes |
| date_of_issuance | 0 | 1 | +1 | yes |
| picture | 0 | 1 | +1 | yes |
| philhealth_membership | 0 | 1 | +1 | yes |
| checkbox | 5 | 0 | -5 | no |
| age_sex | 2 | 0 | -2 | no |
| hospital_address | 4 | 0 | -4 | no |
| signatory_title | 1 | 0 | -1 | no |
| patient_name | 82 | 0 | -82 | yes |
| med_cert_signature | 5 | 0 | -5 | no |
| charity_classification | 4 | 0 | -4 | yes |
| medical_expenses | 4 | 0 | -4 | no |
| email | 4 | 0 | -4 | no |
| department | 2 | 0 | -2 | no |

## Box counts per box type

| Box type | Before | After |
|---|---:|---:|
| HANDWRITTEN_ENTRY | 439 | 1092 |
| FORM_SECTION | 613 | 963 |
| SIGNATURE | 70 | 136 |
| LOGO | 0 | 109 |
| STAMP_OR_SEAL | 0 | 68 |
| CHECKMARK_OR_CHECKBOX | 14 | 14 |
| TABLE_CELL | 2 | 0 |
| STAMP | 61 | 0 |

## Class remap table

| Old label | New label | Boxes | Reason |
|---|---|---:|---|
| checkbox | remarks | 5 | no checkbox class; mapped to 'remarks' with box type CHECKMARK_OR_CHECKBOX (approved) |
| med_cert_signature | doctor_signature | 5 | alias: the certifying physician's signature; 'doctor_signature' is the official class |
| medical_expenses | findings_or_diagnosis | 4 | boxes hold laboratory results (values and reference ranges), not expenses; mapped to 'findings_or_diagnosis' (approved) |
| hospital_address | address | 4 | alias: 'address' is the official class (approved) |
| email | contact_no | 4 | email address is contact information; mapped to 'contact_no' (approved) |
| department | remarks | 2 | no class for a hospital department; mapped to 'remarks' (approved) |
| signatory_title | designation | 1 | alias: official's title; 'designation' is the official class |
| age_sex | age + sex | 2 | combined field split into the two official classes (name-split step) |

### Box type remap

| Old type | New type | Boxes |
|---|---|---:|
| STAMP | STAMP_OR_SEAL | 61 |
| FORM_SECTION | LOGO | 4 |

### Labels corrected in the visual review (001–053)

Labels that were valid classes but wrong for the content of the box.

| Old label | New label | Boxes |
|---|---|---:|
| procedure | findings_or_diagnosis | 30 |
| hospital_stamp | logo | 27 |
| hospital_name | logo | 9 |
| doctor_name | designation | 7 |
| patient_name | clinic_no | 6 |
| remarks | doctor_name | 5 |
| address | remarks | 5 |
| address | contact_no | 5 |
| contact_no | address | 5 |
| charity_classification | remarks | 4 |
| address | hospital_name | 4 |
| hospital_name | address | 4 |
| doctor_name | doctor_signature | 4 |
| signatory_name | patient_signature | 3 |
| signatory_sign | patient_signature | 3 |
| remarks | findings_or_diagnosis | 3 |
| remarks | doctor_signature | 3 |
| doctor_signature | doctor_name | 3 |
| doctor_signature | license_no | 3 |
| diagnosis | sex | 3 |
| hospital_name | doctor_name | 2 |
| procedure | remarks | 2 |
| remarks | dosage_instructions | 2 |
| document_number | address | 2 |
| date_issue | remarks | 2 |
| date_issue | address | 2 |
| age | patient_name | 2 |
| sex | age | 2 |
| diagnosis | purpose | 2 |
| findings_or_diagnosis | remarks | 2 |
| patient_name | contact_no | 2 |
| date_issue | document_title | 2 |
| patient_name | date_issue | 2 |
| medication_name | procedure | 2 |
| dosage_instructions | medication_name | 2 |
| document_title | contact_no | 2 |
| purpose | diagnosis | 2 |
| remarks | purpose | 2 |
| contact_no | hospital_name | 2 |
| remarks | date_issue | 2 |
| diagnosis | remarks | 2 |
| hospital_stamp | signatory_sign | 2 |
| findings_or_diagnosis | signatory_name | 2 |
| doctor_name | diagnosis | 2 |
| diagnosis | procedure | 1 |
| dosage_instructions | remarks | 1 |
| doctor_name | hospital_name | 1 |
| hospital_name | designation | 1 |
| document_title | date_issue | 1 |
| purpose | document_title | 1 |
| patient_name | purpose | 1 |
| purpose | sex | 1 |
| doctor_signature | designation | 1 |
| doctor_name | license_no | 1 |
| license_no | designation | 1 |
| hospital_name | patient_name | 1 |
| remarks | address | 1 |
| contact_no | remarks | 1 |
| doctor_name | remarks | 1 |
| license_no | findings_or_diagnosis | 1 |
| ptr_no | doctor_name | 1 |
| doctor_signature | ptr_no | 1 |
| remarks | contact_no | 1 |
| document_title | remarks | 1 |
| address | sex | 1 |
| diagnosis | contact_no | 1 |
| findings_or_diagnosis | diagnosis | 1 |
| medication_name | dosage_instructions | 1 |
| date_issue | procedure | 1 |
| medication_name | laterality | 1 |
| laterality | date_issue | 1 |
| doctor_name | document_title | 1 |
| hospital_stamp | hospital_name | 1 |
| patient_name | age | 1 |
| address | patient_name | 1 |
| age | date_issue | 1 |
| address | issuing_authority | 1 |
| document_title | address | 1 |
| age | contact_no | 1 |
| sex | document_title | 1 |
| address | age | 1 |
| remarks | patient_name | 1 |
| family_member_name | address | 1 |
| hospital_name | date_issue | 1 |
| admission_date | diagnosis | 1 |
| discharge_date | remarks | 1 |
| doctor_name | purpose | 1 |
| diagnosis | patient_name | 1 |
| hospital_stamp | date_issue | 1 |
| date_issue | doctor_signature | 1 |
| purpose | remarks | 1 |
| doctor_name | ptr_no | 1 |
| license_no | diagnosis | 1 |
| ptr_no | diagnosis | 1 |
| issuing_authority | hospital_name | 1 |
| hospital_stamp | contact_no | 1 |
| address | document_title | 1 |
| contact_no | patient_name | 1 |
| contact_no | age | 1 |
| document_title | sex | 1 |
| date_issue | nationality | 1 |
| patient_name | address | 1 |
| address | occupation | 1 |
| date_issue | family_member_name | 1 |
| age | hospital_name | 1 |
| diagnosis | admission_date | 1 |
| remarks | discharge_date | 1 |
| patient_name | diagnosis | 1 |
| date_issue | signatory_name | 1 |
| signatory_name | doctor_signature | 1 |
| findings_or_diagnosis | doctor_signature | 1 |
| findings_or_diagnosis | designation | 1 |
| signatory_name | designation | 1 |
| procedure | doctor_signature | 1 |
| logo | hospital_name | 1 |
| doctor_name | age | 1 |
| doctor_signature | purpose | 1 |
| license_no | remarks | 1 |
| logo | doctor_name | 1 |
| hospital_name | doctor_signature | 1 |
| address | logo | 1 |
| doctor_name | patient_name | 1 |
| diagnosis | age | 1 |
| remarks | sex | 1 |
| age_sex | diagnosis | 1 |
| remarks | license_no | 1 |
| age_sex | doctor_name | 1 |
| remarks | nationality | 1 |
| remarks | occupation | 1 |

### patient_name split

| Existing box became | Boxes |
|---|---:|
| surname | 40 |
| first_name | 36 |

| Component box added | Boxes |
|---|---:|
| first_name | 36 |
| surname | 34 |
| middle_initial | 18 |
| middle_name | 16 |
| age | 5 |
| sex | 5 |
| address | 2 |

## Full annotation of med_a_054 to med_a_100

These 47 images had no detection, transcription or image-level rows. Each was annotated from the image, and every box was checked on a rendered overlay. The conventions of 001–053 were kept:

- Printed text is `FORM_SECTION`; handwriting is `HANDWRITTEN_ENTRY`; typed prescriptions are `FORM_SECTION` throughout.
- A doctor's rubber stamp with name and licence is one `license_no` box of type `STAMP_OR_SEAL`, holding the full stamp text.
- Multi-line letterheads are one `hospital_name` box; clinic schedules and affiliation lists are not labelled.
- Patient names are split into first_name, middle_initial or middle_name, and surname.
- Pharmacy price, dispensing and margin notes are `remarks`.
- Clearance and referral notes use `purpose`, `findings_or_diagnosis`, `diagnosis` and `recipient`.
- Illegible fields keep a box with empty text; their transcription rows are `pending`.
- Content that belongs to another sheet in the photo (receipts, pages underneath, bleed-through) is not annotated.
- Image-level rows: `authentic/medical_certificate`, `AUTHENTIC`, `VERIFIED`; quality judged from the image (46 CLEAR, 1 LOW_RESOLUTION).

Fields with no class of their own were mapped to existing classes:

| Field | Class used | Files |
|---|---|---|
| S2 licence number | license_no | 087, 088 |
| PhilHealth number | philhealth_membership | 088 |
| Employer ("Company:") line | remarks | 096 |
| City Health Office receiving stamp | remarks (STAMP_OR_SEAL) | 090 |
| QR code | not labelled (no class) | 089 |

## Findings vs dosage review

Every `findings_or_diagnosis`, `dosage_instructions`, `diagnosis` and `medication_name` box was read against its text and, where unclear, the image.

- Drug lists had been labelled `dosage_instructions`. Each line names a drug (with strength, frequency and quantity where given), so it is `medication_name`, as in 054–100.
- No `findings_or_diagnosis` box holds a prescription. Boxes that mention drugs inside a history or diagnosis (med_a_006/033 b12/b15, 017 b13, 044 b13, 064 b13, 068 b11, 086 b9) describe the patient's condition and stay findings. The one mixed line is listed under NEEDS_REVIEW.
- The remaining `dosage_instructions` boxes are all directions (Sig. lines, 1-0-1 schedules, “continue medications”).

| File | Boxes | Old label | New label |
|---|---|---|---|
| med_a_008.jpg | 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0 | dosage_instructions | medication_name |
| med_a_009.jpg | 10.0, 11.0, 24.0 | dosage_instructions | medication_name |
| med_a_035.jpg | 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0 | dosage_instructions | medication_name |
| med_a_036.jpeg | 10.0, 23.0 | dosage_instructions | medication_name |

## Box geometry

All 2382 med_a boxes were refitted. 2345 are now tight 4-point polygons (`geometry_type` = `polygon`). The other 37 keep their axis-aligned rectangle (see NEEDS_REVIEW).

How the polygons were made:

1. Ink mask from an adaptive threshold, with long ruling lines removed for text boxes. Signatures, stamps and logos keep their lines.
2. Page skew from the projection profile of the text boxes in each image; each box's own angle searched within ±6° of the page skew.
3. Ink kept only from connected components lying mostly inside the original box. Single-line boxes are trimmed to their own text line, and multi-line boxes to as many lines as their transcription has.
4. The tightest rectangle at that angle, padded by a few pixels and pulled inside the original box where neighbouring ink had stretched it.
5. Every image was rendered with old and new geometry and checked by eye. 58 polygons were set by hand and 7 fitted polygons were rejected in that check.

Exception: in the second copy of the form on med_a_095.jpg, the original rectangles of boxes 17.0 (address), 18.0 and 19.0 (contact_no), 23.0 (age) and 24.0 (sex) were offset from the printed or handwritten text they transcribe. Their hand-set polygons follow that text, so they extend beyond the old rectangles. Labels and transcriptions are unchanged.

Columns written: `polygon_points` (TL, TR, BR, BL), `rotation_angle` (tilt of the top edge, degrees), `geometry_type` = `polygon`. `bbox_*` is the polygon's axis-aligned bounds, so tools that read only the bbox still get a box around the text.

Rotation angles range from -16.86° to 10.51°; 1353 polygons are tilted by 1° or more.
## NEEDS_REVIEW

3 deletion candidates kept by decision, 27 box-level items in 001–053, 44 image notes for 054–100 and 40 pending transcriptions. None of these were changed beyond what is stated.

### Deletion candidates kept (user decision)

These boxes were proposed for deletion. The user decided to keep them, so they remain in all three CSVs and were refitted like every other box.

| File | Box ID | Why it was proposed |
|---|---|---|
| med_a_002.jpg | 23.0 | 'signatory_sign' box duplicates the stamped name region of box 20 and holds unreadable OCR text |
| med_a_015.jpg | 13.0 | 'procedure' box covers the doctor-stamp / received-stamp area and repeats the tail of b12's text; no separate procedure text exists there |
| med_a_042.jpg | 15.0 | 'procedure' box covers the doctor-stamp / received-stamp area and repeats the tail of b13's text (same as med_a_015 b13) |

### Label review

| File | Box ID | Note |
|---|---|---|
| med_a_068.jpg | 12.0 | “Patient CAP-LR – May 9, Ciprofloxacin BID for 7 days” is past clinical course (a treated pneumonia), so it stays `findings_or_diagnosis`. It also states a drug regimen; relabel only if regimens in a history should count as `dosage_instructions`. |
| med_a_002.jpg / med_a_029.jpg | 18.0 / 19.0 | “CONTINUE MEDICATIONS.” is `dosage_instructions`, while similar lines in 020/021/026/047/048/053/097/098 (“Take medications as prescribed”, “continue other meds”) are `remarks`. Pick one class for these general instructions. |

### Boxes kept as rectangles

The fitted polygon failed a check: no ink, a sparse stamp or seal, or a fit that would leave the original box. Kept as the original rectangle.

| File | Box ID | Label | Reason |
|---|---|---|---|
| med_a_001.jpg | 10.0 | remarks | rejected in visual check |
| med_a_001.jpg | 15.0 | doctor_signature | rejected in visual check |
| med_a_001.jpg | 16.0 | license_no | rejected in visual check |
| med_a_009.jpg | 7.0 | address | overflow |
| med_a_009.jpg | 8.0 | admission_date | overflow |
| med_a_011.jpeg | 2.0 | hospital_name | overflow |
| med_a_011.jpeg | 13.0 | findings_or_diagnosis | rejected in visual check |
| med_a_011.jpeg | 22.0 | doctor_name | overflow |
| med_a_015.jpg | 12.0 | procedure | rejected in visual check |
| med_a_028.jpg | 9.0 | remarks | overflow |
| med_a_028.jpg | 10.0 | findings_or_diagnosis | overflow |
| med_a_028.jpg | 15.0 | doctor_name | overflow |
| med_a_030.jpg | 8.0 | findings_or_diagnosis | overflow |
| med_a_036.jpeg | 6.0 | address | overflow |
| med_a_036.jpeg | 8.0 | admission_date | overflow |
| med_a_038.jpeg | 14.0 | findings_or_diagnosis | overflow |
| med_a_041.jpg | 14.0 | doctor_name | overflow |
| med_a_043.jpg | 17.0 | remarks | overflow |
| med_a_046.jpg | 16.0 | remarks | overflow |
| med_a_056.jpg | 10.0 | remarks | overflow |
| med_a_056.jpg | 12.0 | document_number | overflow |
| med_a_056.jpg | 13.0 | patient_signature | overflow |
| med_a_056.jpg | 16.0 | address | overflow |
| med_a_064.jpeg | 12.0 | purpose | overflow |
| med_a_064.jpeg | 13.0 | findings_or_diagnosis | overflow |
| med_a_064.jpeg | 19.0 | license_no | overflow |
| med_a_064.jpeg | 20.0 | doctor_signature | overflow |
| med_a_071.jpeg | 12.0 | medication_name | overflow |
| med_a_074.jpg | 2.0 | hospital_name | overflow |
| med_a_084.jpg | 23.0 | remarks | overflow |
| med_a_095.jpg | 1.0 | hospital_name | rejected in visual check |
| med_a_095.jpg | 16.0 | hospital_name | rejected in visual check |
| med_a_095.jpg | 28.0 | doctor_signature | overflow |
| med_a_097.jpg | 3.0 | remarks | overflow |
| med_a_097.jpg | 9.0 | purpose | overflow |
| med_a_098.jpg | 21.0 | ptr_no | overflow |
| med_a_100.jpg | 3.0 | remarks | overflow |

### Box level (001–053)

| File | Box ID | Reason |
|---|---|---|
| med_a_001.jpg | 11.0 | 'procedure' box covers the whole handwritten certification text; only 'cataract procedure' is a procedure, so the box cannot be relabeled or resized without guessing the intended field |
| med_a_005.jpg | 3.0 | date_issue text says 'April 16, 2024' but the handwritten year looks like '2026'; box 9 also says 2024; cannot confirm the year |
| med_a_006.jpg | split-age | age written after the name reads '71' or '31'; age box added without text |
| med_a_013.jpg | 10.0 | surname reading uncertain: stored text 'Da�eles' contains an encoding error and the handwriting looks closer to 'Anyales'; also confirm whether 'Roberto' is a second given name or a middle name |
| med_a_016.jpg | 18.0 | margin scribble near 'name for' (reads roughly 'TRANCY'); stored text 'MAY GO AHEAD CONTEMPLATED PROCEDURE' belongs to b17. Label and text left unchanged |
| med_a_016.jpg | 19.0 | line 2 of the findings looks like 'CXR: PTB Pul (W/ PREVIOUS Tx)' rather than the stored 'CXR: NO PNA / (W/ FIBROSIS R)'; stored text kept |
| med_a_015.jpg | 3.0 | Patient ID No. handwriting reads closer to '962571' than the stored '462571'; text kept |
| med_a_017.jpg | 10.0 | surname handwriting in b3/b10 starts with a 'B' (reads like 'Busalpa'); stored 'Rosalpa' kept |
| med_a_019.jpg | 12.0 | procedure handwriting read as 'comprehensive eye exam' (sentence: 'underwent ___ of the Both eyes on 4/22/25'); stored text was 'cyclopentolate eye drops'. Confirm reading; also confirm whether 4/22/25 (b14) should be date_issue or another date class |
| med_a_020.jpg | 9.0 | surname handwriting is hard to read (looks closer to 'Clamoño'); stored 'Clamoroso' kept |
| med_a_021.jpg | 9.0 | same patient as med_a_020; surname handwriting is hard to read, stored 'Clamoroso' kept |
| med_a_023.jpg | 9.0 | surname handwriting (b9/b26) reads closer to 'Bonagua' than the stored 'Bancayra'; stored text kept |
| med_a_025.jpg | * | De Los Santos Medical Center / ARISTEO M. TOVILLO annotations were attached to this image; that document may exist elsewhere in the dataset (e.g. med_a_052) and could be missing its annotations. Box geometry here matched med_a_025 and was kept |
| med_a_028.jpg | 12.0 | 'procedure' box covers the whole handwritten certification text (same issue as med_a_001 b11); left unchanged |
| med_a_032.jpeg | 3.0 | date_issue text says 'April 16, 2024' but the handwritten year looks like '2026' (b9 also says 2024); same open question as med_a_005 |
| med_a_033.jpeg | 6.0 | age reads '71' or '31' (same open question as med_a_006); stored '71' kept |
| med_a_040.jpg | 10.0 | same patient and open question as med_a_013 b10: stored surname 'Da�eles' has an encoding error and the handwriting looks closer to 'Anyales' |
| med_a_042.jpg | 3.0 | Patient ID No. handwriting reads closer to '962571' than the stored '462571' (same open question as med_a_015) |
| med_a_042.jpg | 14.0 | first word of the follow-up line is unclear ('Ff up' / 'F/up'); stored 'Fit up' kept |
| med_a_043.jpg | 22.0 | box sits on the margin scribble near 'name for' (reads roughly 'TRANCY'), labelled doctor_signature; same open question as med_a_016 b18 |
| med_a_043.jpg | 20.0 | line 2 of the findings looks like 'CXR: PTB Pul (W/ PREVIOUS Tx)' rather than the stored 'CXR: NO PNA / (W/ FIBROSIS R)' (same as med_a_016 b19) |
| med_a_044.jpg | 7.0 | surname handwriting in b7/b10 starts with a 'B' (reads like 'Busalpa'); stored 'Rosalpa' kept (same as med_a_017) |
| med_a_046.jpg | 13.0 | procedure handwriting read as 'comprehensive eye exam'; confirm (same open question as med_a_019 b12) |
| med_a_047.jpg | 9.0 | same patient as med_a_020/021; surname handwriting is hard to read, stored 'Clamoroso' kept |
| med_a_048.jpg | 9.0 | same patient as med_a_020/021; surname handwriting is hard to read, stored 'Clamoroso' kept |
| med_a_050.jpg | 26.0 | small handwritten mark before 'De Leon' on the 'by Dr.' line reads like '80'/'So' (same unclear mark as 'DR. 80' near the signature); transcribed as '80' |
| med_a_049.jpg | 9.0 | surname handwriting (b9/b26) reads closer to 'Bonagua' than the stored 'Bancayra' (same as med_a_023) |

### Readings to confirm (054–100)

| File | Notes |
|---|---|
| med_a_054.jpg | doctor_name read as 'michelle aranita md' and license digits as 126544 (4th digit written like a sigma, could be 3 or 5); confirm both |
| med_a_055.jpg | sticky note initials read as '2KA'; the typed checklist below y~2960 belongs to a different sheet under the prescription and was not annotated |
| med_a_056.jpg | last digit of the prescription license number is crossed by the signature (read as 5, OCR gave 4); confirm |
| med_a_058.jpg | faint copy: first name, age, the hospital address and medication 3 are illegible (boxes kept with empty text, status pending); medication 1 'Losartan', the license digits 0163188 and the reference SJMC-NBO-2025-00322 are best readings; the 'STUDY REPORT / A. BALUYOT / May 21, 2025' header above the prescription is a different sheet and was not annotated |
| med_a_059.jpg | handwriting readings to confirm: date 2/18/26 (overwritten), middle initial 'G.', right-page drug 'Amlodipine' (written 'amwdiline') and its timing 'at evening' (written 'ut erey'), 'back 7/20/26'; pharmacy dispensing notes (e.g. '-30 3/19') were labelled remarks |
| med_a_060.jpg | doctor middle name read as 'Melson' (partly covered by the signature); document number is cut off at the edge after 'SJMC-NSO-2024-000' |
| med_a_061.jpg | header contact lines are too faint to read (box kept, text empty); doctor's first names on the stamp are illegible; faint pencil dispensing notes beside each medicine were not annotated |
| med_a_064.jpeg | page is photographed about 15 degrees off-axis, so the axis-aligned boxes are loose and overlap; history line after '(-) fever' ('BCG ... (P) lonely?') not transcribed, and 'prior to', 'Surgical clips, apical density' and 'clear breath sounds' are best readings |
| med_a_065.jpeg | two OFPHIL prescriptions on one page; doctor names 'Leandro Rivera MD' and 'Jan Cerqueira, MD' and the first license number 0139401 are handwriting readings to confirm |
| med_a_066.jpeg | date day read as 21 (could be 01) |
| med_a_067.jpg | handwritten doctor name 'Delbric C. Langones', license 101318 and PTR 9591280 are readings to confirm; each printed drug line (drug, strength, frequency, quantity) is one medication_name box |
| med_a_068.jpg | first name 'Josiela' and the overwritten date day (19) are readings to confirm; clinic name is cut at the page edge; the 'INTERPRETATION: SINUS TACHYCARDIA' text at the bottom is on an ECG sheet under the prescription and was not annotated; DOH facility licence line and clinic hours were not labelled |
| med_a_069.jpg | faint pencil price notes beside each drug (e.g. '(19.75/tablet)') were not annotated; address is printed 'NAVOTS, CITY' as on the form |
| med_a_070.jpeg | table prescription: each row has a medication_name box (drug + QTY) and a dosage_instructions box (AM/NN/PM); patient name 'Rogel Antonio' (first name, surname assumed in that order), 'Arantha' and 'Clonipres' are readings to confirm; row 4 drug name is illegible (box kept, text empty) |
| med_a_071.jpeg | date is illegible (box kept, text empty); drug readings 'Silymarin (Liver Prime)' (written 'SILIMBN') and 'Movelax' are to confirm; pink 'quantity' notes and the '367.00' price were labelled remarks |
| med_a_072.jpg | name read as 'Adrales, Sonny / Roberto' (second given name written below; both kept in one first_name box); 'Amlodipine 5mg', age/sex '60/M' and the faint stamp name/licence 0133056 are readings to confirm |
| med_a_073.jpg | another photo of the 072 prescription (without the 'Roberto' line); same readings to confirm: 'Amlodipine 5mg', age/sex '60/M', stamp licence 0133056 |
| med_a_074.jpg | surname 'Aquino' and doctor surname 'ALABAN' are readings to confirm; brand/price notes ('TAMSID', '38.00/each', 'PROSTAZIN.') labelled remarks; circled dispensing tallies at the right edge not annotated |
| med_a_075.jpg | patient first name 'Alvin' and the stamp first name 'Monechelle' are readings to confirm; page is tilted so header boxes overlap |
| med_a_076.jpg | date is overwritten and cut off (box kept, text empty); procedure abbreviations 'EB PPV MP GFX EL / SO Avastin OD' are readings to confirm; handwritten name/licence under the signature is illegible and was kept inside the signature box; mirrored contract text bleeding through from the back and the IOL table at the bottom (another sheet) were not annotated |
| med_a_077.jpg | patient surname read as 'CLARONIÑO' (4th letter unclear, could be M; same patient as 078; compare the Clamoroso review items for 020/021/047/048); clinic schedules were not labelled |
| med_a_078.jpg | patient surname read as 'Claronino' (same patient as 077); stamp surname 'Cunanan' is partly covered by the signature; a crossed-out word in the insulin instructions was not transcribed; blue pharmacy check marks/dates at the right were not annotated |
| med_a_079.jpg | another photo of the 078 prescription with the faded Antipolo header; the small address/contact lines under the hospital name are illegible (box kept, text empty); same readings to confirm as 078 |
| med_a_080.jpg | same patient as 077-079 (surname read 'Claroniño'); ketoanalogue brand name in brackets is illegible and was left out of the text; stamp licence 127536 is partly covered by the signature; blue pharmacy dispensing notes labelled remarks |
| med_a_081.jpg | photocopy of the 080 prescription (left) with a continuation page (right): drug 4 name is illegible (box kept, text empty; '50mg # 150' visible); small header lines transcribed from the same printed form as 080 |
| med_a_082.jpg | photocopy on the back of another printed page (mirrored bleed-through text not annotated); brand names '(ATOMEX)', '(DILABLOC)' and '(Ketoxan)' and the stamp text (same doctor as 060) are readings to confirm |
| med_a_083.jpg | continuation page (items 7-12) with no header or patient name; Ranolazine strength is not written/legible; quantities confirmed from the blue unit-price/total notes (labelled remarks); stamp name is covered by the signature, only 'RMT, MD / Internal Medicine / Lic No. 0157182' transcribed |
| med_a_084.jpg | date read as '8/8/2-' (second digit could be 3; year not finished); medication 1 read as 'Ezetimibe'; stamp middle name hidden by the signature and licence digits unreadable here (same stamp as med_a_083, Lic No. 0157182); blue price notes labelled remarks; the 'For more information' footer belongs to another sheet and was not annotated |
| med_a_085.jpg | creased sheet, still legible; date read as '10/4' (the second part may be incomplete); brand in parentheses after Atorvastatin read as '(NORA)' and 'Vildaxil ... plus' quantity '# 200' are readings to confirm; clinic schedules and secretary numbers not labelled (as in 001-053) |
| med_a_086.jpg | cardiac pre-op risk note written on a prescription pad, not a prescription; handwriting is hard to read: 'ECE cms', 'cataract max', a line under it ('…/pk … amount') left out, '(-) for further …' unfinished, the risk figure '(0.1%)' and the follow-up 'Back to Ophtha for clearance' are readings to confirm; date year read as 2026; licence digits partly crossed by the signature; a purple dot covers part of the header |
| med_a_087.jpg | typed prescription (patient details and items are printed, so FORM_SECTION); 'Diseases' in the header is partly covered by a mark; the S2 licence number has no class of its own and is labelled license_no; the rubber stamp overlaps the typed footer, so both are boxed; brand names '(Ziltran E)' and '(Norpriexia Forte)' are transcribed as printed; clinic schedules and the 'Kindly call or text' note are not labelled |
| med_a_088.jpg | photocopy with a Mercury Drug receipt on the left (a separate document, not annotated); patient name, address, date, the clinic address/contact line, the top note above item 1, the rotated margin note beside item 2 and the '(S-W)'-style dose lines are illegible (empty text, pending); medication readings 'Valugan 40/5', 'Avator 20mg' and 'Acantis plus 50/500' are uncertain (the receipt lists 'VAL?AN TAB40/5', '?CANTHA+50/500mg', '?VATOR TAB 20MG'); timing notes '- lunch' / '- dinner' and margin notes 'High blood', '26', 'SUGAR' are readings to confirm; S2 number labelled license_no and the PhilHealth number philhealth_membership |
| med_a_089.jpg | pre-operative risk evaluation on a prescription pad, not a prescription; two punch holes cover part of the header name ('TIO?ANCO, M?'), completed from the printed footer 'Tioplanco MD'; patient surname read as 'Montemar' (the handwriting alone could be 'Martemar'; med_a_090's slips for the same patient read 'Montemar, Aldwin'); the QR code has no matching class and was not labelled; clinic schedules not labelled |
| med_a_090.jpg | photocopy of three prescription slips for the same patient (printed name 'Montemar, Aldwin', which also supports reading med_a_089's surname as 'Montemar'); small header lines are blurry: the address lines and the three doctor stamps ('RENEE … ULA, MD / Lic. No. …') are unreadable (empty text, pending); dates read '3/24/1…' with the year cut short; 'NaHCO3 600 mg', 'FeSO4 + FA', brand '(Xenta)' and the Febuxostat quantity '# 700' (could be 200) are readings to confirm; Atorvastatin brand in parentheses illegible and omitted; the third slip's header is cut off; the 'Mayor's Help Desk- CHO' receiving stamp is labelled remarks (day digits to confirm) |
| med_a_091.jpg | same slip as the left one in med_a_090 (patient Montemar, Aldwin); date year cut short ('3/24/1…'); 'NaHCO3 600 mg' and 'FeSO4 + FA' are readings to confirm; the doctor stamp ('RENEE … ULA, MD / Lic. No. …') and the phone/e-mail line under the address are unreadable (empty text, pending) |
| med_a_092.jpg | same slips as med_a_090 (patient Montemar, Aldwin): left is the third slip with its header and the Febuxostat brand cut off at the top edge, right is the Linagliptin/Atorvastatin slip; Febuxostat quantity '# 700' could be 200; Atorvastatin brand in parentheses illegible and omitted; date year cut short; doctor stamps and the phone/e-mail line unreadable (empty text, pending) |
| med_a_093.jpg | endocrine clearance note on an East Avenue Medical Center prescription form; date read as '9/12' (could be '01/12'); licence digits on the stamp '0148181' are partly covered by the signature; form number cut off at the right edge ('…/Marc'); the handwritten cardio-clearance note below the form is on a different sheet and was not annotated |
| med_a_094.jpg | referral letter on an Asian Eye Institute prescription form (same patient as med_a_093, Salimbagat, Liberty); salutation read as 'Dr. OFPHIL,'; handwritten PTR number '1008157' has an unclear last character; faint text showing through from another sheet and the branch/clinic-hour footer are not labelled |
| med_a_095.jpg | two OFPHIL slips for the same patient photographed together (a referral letter on top, a prescription below); the printed header is tilted, so its boxes overlap; first name read as 'MARIFI'; the operation date in '(12/06)' and 'Systane Ultra' are readings to confirm; the stamp's middle initial is hidden by the signature (left blank in the transcription); the printed Lic. No./PTR No. lines are empty |
| med_a_096.jpg | typed MediCard prescription; the 'Company:' line has no matching class and is labelled remarks; the circled handwritten '7' beside each item (dispensing count) is labelled remarks; doctor's printed name and numbers are typed in the footer |
| med_a_097.jpg | handwritten medication adjustment on Dr. Ramos's pad; patient name read as 'Mr. Aristeo Tovillo' (confirmed by the clearer photo med_a_100); age '76' is written over other letters; date read as '20/4/2026'; brand name '(Betam)' is an uncertain reading, the brand under Metformin is illegible and omitted, and '(Diumide K)' should be confirmed; licence and PTR digits are too small/blurred to read here (med_a_100 shows 74678 / 10470158) (empty text, pending); the signature runs off the right edge; clinic schedules not labelled |
| med_a_098.jpg | second photo of the same prescription as med_a_097 (whole sheet visible here); same readings to confirm: name 'Mr. Aristeo Tovillo' (confirmed by med_a_100), date '20/4/2026', brand '(Betam)', '(Diumide K)'; the brand under Metformin is illegible and omitted; licence and PTR digits too blurred to read here (med_a_100 shows 74678 / 10470158) (empty text, pending); clinic schedules not labelled |
| med_a_099.jpg | photocopy of two more Dr. Ramos slips for the patient in med_a_097/098, with a dark shadow over the lower half; the small printed designation, emergency line and licence/PTR digits are too blurred to read here (med_a_100 shows 74678 / 10470158) (empty text, pending); date read as '10/4/2026' (097/098 read '20/4/2026'); brand names '(Betam)', '(Telma)', '(Catapres)', '(Trajenta)' and the dose times are readings to confirm; the Metoprolol and Atorvastatin brands are illegible and omitted (item 5 and its duration confirmed from med_a_100); small circled marks beside items 3 and 5 not annotated |
| med_a_100.jpg | the two Dr. Ramos slips from med_a_099 photographed side by side, clearer here: patient 'Mr. Aristeo Tovillo' (this corrects the earlier 'Aniceto' reading in 097-099), item 5 is Atorvastatin 80mg #90 for 90 days; date read as '10/4/2026'; brands '(Betam)', '(Telma)', '(Catapres)', '(Trajenta)' are readings to confirm, the Metoprolol and Atorvastatin brands are illegible and omitted, and Metoprolol '#120' could be '#125'; the small note after Amlodipine '#60' is illegible (empty text, pending); circled '17'/'84', '51' and '8/24' are handwritten notes labelled remarks; the faint 'SUGAR' on the left slip is partly erased; clinic schedules not labelled |

### Cross-references between 001–053 and 054–100

Evidence from the newly annotated images that bears on open items above. No stored text was changed because of it.

| Open item | Evidence |
|---|---|
| med_a_023 b9 / med_a_049 b9: surname 'Bancayra' vs 'Bonagua' | med_a_084 is a prescription for patient 'Bonagua, Julian' |
| med_a_025: 'ARISTEO M. TOVILLO' annotations attached to this image | med_a_097–100 are Dr. Teodoro B. Ramos prescriptions for 'Mr. Aristeo Tovillo'; Dr. Ramos holds clinic at De Los Santos Medical Center |
| med_a_020/021/047/048: surname 'Clamoroso' | med_a_077–081 belong to one patient whose surname was read as 'Claronino'; compare the handwriting before deciding |

### Pending transcriptions (box kept, text illegible)

| File | Box ID | Class |
|---|---|---|
| med_a_006.jpg | 19.0 | age |
| med_a_056.jpg | 5.0 | picture |
| med_a_058.jpg | 3.0 | address |
| med_a_058.jpg | 5.0 | first_name |
| med_a_058.jpg | 6.0 | age |
| med_a_058.jpg | 12.0 | medication_name |
| med_a_061.jpg | 4.0 | contact_no |
| med_a_070.jpeg | 19.0 | medication_name |
| med_a_071.jpeg | 9.0 | date_issue |
| med_a_076.jpg | 5.0 | date_issue |
| med_a_079.jpg | 5.0 | address |
| med_a_081.jpg | 22.0 | medication_name |
| med_a_088.jpg | 5.0 | address |
| med_a_088.jpg | 6.0 | contact_no |
| med_a_088.jpg | 7.0 | first_name |
| med_a_088.jpg | 8.0 | surname |
| med_a_088.jpg | 9.0 | address |
| med_a_088.jpg | 10.0 | date_issue |
| med_a_088.jpg | 11.0 | remarks |
| med_a_088.jpg | 14.0 | dosage_instructions |
| med_a_088.jpg | 19.0 | dosage_instructions |
| med_a_088.jpg | 20.0 | remarks |
| med_a_088.jpg | 22.0 | dosage_instructions |
| med_a_088.jpg | 23.0 | dosage_instructions |
| med_a_090.jpg | 4.0 | address |
| med_a_090.jpg | 19.0 | address |
| med_a_091.jpg | 5.0 | contact_no |
| med_a_092.jpg | 15.0 | contact_no |
| med_a_097.jpg | 20.0 | license_no |
| med_a_097.jpg | 21.0 | ptr_no |
| med_a_098.jpg | 20.0 | license_no |
| med_a_098.jpg | 21.0 | ptr_no |
| med_a_099.jpg | 2.0 | designation |
| med_a_099.jpg | 3.0 | remarks |
| med_a_099.jpg | 24.0 | license_no |
| med_a_099.jpg | 25.0 | ptr_no |
| med_a_099.jpg | 27.0 | designation |
| med_a_099.jpg | 37.0 | license_no |
| med_a_099.jpg | 38.0 | ptr_no |
| med_a_100.jpg | 26.0 | remarks |

## Every change by file

Path and image-name repairs are given as counts per file. Boxes added in 054–100 and geometry refits are counted here and listed individually in `ADDED_ANNOTATIONS_MEDCERT.md`. Every other change is listed individually. Box IDs refer to `box_id` in both CSVs.

### med_a_001.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 15 boxes refitted as 4-point polygons (rotation -15.03° to -10.06°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 16.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | hospital_name | doctor_name | header holds the physician's name and specialty ('BELY UY MENEZ, MD / INTERNAL MEDICINE'), not a hospital name |
| Visual corrections | 13.0 | label_name | signatory_name | patient_signature | cursive 'Araceli B. Cruz' is the patient's signature, not a signatory name |
| Visual corrections | 13.0 | box_type | HANDWRITTEN_ENTRY | SIGNATURE | follows relabel to patient_signature |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 418.0, 747.0, 491.0, 155.0 | 465.0, 800.0, 175.0, 75.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | ARACELI BARROSA CRUZ | ARACELI | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 635, 785, 170, 75 “BARROSA” | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 800, 770, 140, 70 “CRUZ” | patient_name split into name components (requested) |

### med_a_002.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 32 boxes refitted as 4-point polygons (rotation -1.00° to 2.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 21.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 20.0 | removed box | remarks HANDWRITTEN_ENTRY [1431.0,2953.0,379.0,137.0] (annotation_id 3430) | — | duplicate box_id: near-identical twin of DET_med_p_002_20 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 2.0 | label_name | doctor_name | designation | 'Internal Medicine' is the physician's specialty line, not a doctor name |
| Visual corrections | 13.0 | bbox [x,y,w,h] | 876.0, 2467.0, 1003.0, 119.0 | 878.0, 2468.0, 990.0, 55.0 | box covered both the Laboratory Results and Assessment lines; resized to the Laboratory Results line |
| Visual corrections | 13.0 | transcription | 12LECG - INC RBBB , CHEST (N) FBS 6.19 CBC (N) | 12LECG - INC RBBB, CHEST (N) FBS 6.19 CBC (N) | text matches the Laboratory Results line |
| Visual corrections | 14.0 | label_name | diagnosis | procedure | box covers the Procedure line; label and text were shifted from the next box |
| Visual corrections | 14.0 | transcription | HPN II DM II CONTROLLED | MAJOR RETINA SURGERY | box covers the Procedure line |
| Visual corrections | 15.0 | label_name | charity_classification | remarks | 'MODERATE' is the surgical risk class in the Disposition line, not a charity classification |
| Visual corrections | 16.0 | label_name | procedure | remarks | box covers the '< 5%' morbidity/mortality figure; label and text were shifted from the previous box |
| Visual corrections | 16.0 | transcription | MAJOR RETINA SURGERY | < 5% | box covers the '< 5%' morbidity/mortality figure |
| Visual corrections | 17.0 | label_name | charity_classification | remarks | box covers the first Recommendations line; label and text were shifted |
| Visual corrections | 17.0 | transcription | < 5% | BP MONITORING PRIOR TO PROCEDURE | box covers the first Recommendations line |
| Visual corrections | 18.0 | label_name | remarks | dosage_instructions | box covers 'CONTINUE MEDICATIONS.'; label and text were shifted |
| Visual corrections | 18.0 | transcription | BP MONITORING PRIOR TO PROCEDURE | CONTINUE MEDICATIONS. | box covers 'CONTINUE MEDICATIONS.' |
| Visual corrections | 19.0 | label_name | dosage_instructions | remarks | box covers 'CP CLEARED'; label and text were shifted |
| Visual corrections | 19.0 | transcription | CONTINUE MEDICATIONS. | CP CLEARED | box covers 'CP CLEARED' |
| Visual corrections | 20.0 | label_name | remarks | doctor_name | box covers the physician's name stamp under the signature, not a remark |
| Visual corrections | 20.0 | box_type | HANDWRITTEN_ENTRY | STAMP_OR_SEAL | rubber-stamped name and license |
| Visual corrections | 20.0 | transcription | CP CLEARED | Ma. Glenda P. Guinto, M.D. / License No. 110914 | box covers the physician's name stamp |
| Visual corrections | 21.0 | bbox [x,y,w,h] | 1422.0, 3060.0, 357.0, 80.0 | 1450.0, 3082.0, 250.0, 45.0 | box covered the printed name and license lines; resized to the license line |
| Visual corrections | 21.0 | box_type | STAMP_OR_SEAL | FORM_SECTION | printed text, not a stamp |
| Visual corrections | 21.0 | transcription | Ma. Glenda Paras-Guinto M.D.\nLicense No: 110914 | License No: 110914 | box covers the printed license line |
| Name split | 7.0 | label_name | patient_name | first_name | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 7.0 | bbox [x,y,w,h] | 678.0, 2093.0, 1140.0, 68.0 | 678.0, 2093.0, 138.0, 68.0 | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 7.0 | transcription | MIEL V BOQUILA 50/M FROM SAN LORENZO STA ROSA LAGUNA | MIEL | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 24.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 816, 2093, 42, 68 “V” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 25.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 875, 2093, 190, 68 “BOQUILA” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 26.0 | added box | — | age / HANDWRITTEN_ENTRY @ 1092, 2093, 70, 68 “50” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 27.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 1160, 2093, 68, 68 “M” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Name split | 28.0 | added box | — | address / HANDWRITTEN_ENTRY @ 1370, 2093, 450, 68 “SAN LORENZO STA ROSA” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' is written below the line outside the box) |
| Additions | 29.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 878, 2522, 470, 56 “HPN II DM II CONTROLLED” | Assessment line was not annotated separately |
| Additions | 30.0 | added box | — | doctor_name / FORM_SECTION @ 1415, 3050, 375, 38 “Ma. Glenda Paras-Guinto M.D.” | printed physician name above the license line was not annotated |
| Additions | 31.0 | added box | — | logo / LOGO @ 595, 1290, 185, 172 “” | Sta. Rosa Hospital and Medical Center logo was not annotated |
| Additions | 32.0 | added box | — | logo / LOGO @ 1597, 1278, 205, 152 “” | First Cabuyao Hospital and Medical Center logo was not annotated |

### med_a_003.jpeg

Repairs: relative_path ×1, image_name ×1

Geometry: 15 boxes refitted as 4-point polygons (rotation 0.00° to 1.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 11.0 | removed box | license_no FORM_SECTION [849.0,2642.0,335.0,214.0] (annotation_id 3443) | — | duplicate box_id: near-identical twin of DET_med_p_003_11 with no transcription row; the transcription-paired row is kept (approved) |
| Repair | 12.0 | removed box | doctor_signature SIGNATURE [891.0,2645.0,330.0,318.0] (annotation_id 3444) | — | duplicate box_id: near-identical twin of DET_med_p_003_12 with no transcription row; the transcription-paired row is kept (approved) |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 1432.0, 1682.0, 684.0, 152.0 | 1432.0, 1682.0, 320.0, 152.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | Santiago, Berneenel | Santiago | patient_name split into name components (requested) |
| Name split | 13.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1780, 1682, 336, 152 “Berneenel” | patient_name split into name components (requested) |
| Additions | 14.0 | added box | — | logo / LOGO @ 242, 580, 452, 178 “” | OFPHIL eye logo was not annotated |
| Additions | 15.0 | added box | — | designation / FORM_SECTION @ 425, 2860, 564, 96 “Attending Ophthalmologist” | printed designation under the signature line was not annotated |

### med_a_004.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 55 boxes refitted as 4-point polygons (rotation -4.75° to -0.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 26.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 27.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 10.0 | removed box | signatory_name FORM_SECTION [342.0,1623.0,301.0,71.0] (annotation_id 3454) | — | duplicate box_id: near-identical twin of DET_med_p_004_10 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 31.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 32.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 33.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 34.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 35.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 36.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 37.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 42.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 43.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 44.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 45.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 46.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 47.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 48.0 | label_name | procedure | findings_or_diagnosis | laboratory result rows (test, value, reference range) are findings, not procedures (same mapping as the approved medical_expenses -> findings_or_diagnosis) |
| Visual corrections | 7.0 | label_name | address | remarks | 'OPD' is the value of the 'Bed no.' field (outpatient), not an address |
| Visual corrections | 23.0 | label_name | address | remarks | 'OPD' is the value of the 'Bed no.' field (outpatient), not an address |
| Visual corrections | 26.0 | label_name | hospital_stamp | logo | box covers the printed SJMC hospital logo in the header, not a stamp impression |
| Visual corrections | 26.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 27.0 | label_name | hospital_stamp | logo | box covers the printed SJMC hospital logo in the header, not a stamp impression |
| Visual corrections | 27.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 40.0 | label_name | document_number | address | box covers the hospital's street address 'N. Domingo st., San Juan City', not a document number |
| Visual corrections | 40.0 | transcription | 38 | N. Domingo st., San Juan City | text matches the printed address in the box |
| Visual corrections | 41.0 | label_name | document_number | address | box covers the hospital's street address 'N. Domingo st., San Juan City', not a document number |
| Visual corrections | 41.0 | transcription | 38 | N. Domingo st., San Juan City | text matches the printed address in the box |
| Visual corrections | 3.0 | transcription | CLINICAL CHEMISTRY SECTION | CLINICAL CHEMISTRY | box covers the large title 'CLINICAL CHEMISTRY'; 'CLINICAL CHEMISTRY SECTION' is the smaller header line in boxes 28/38 |
| Visual corrections | 19.0 | transcription | CLINICAL CHEMISTRY SECTION | CLINICAL CHEMISTRY | box covers the large title 'CLINICAL CHEMISTRY'; 'CLINICAL CHEMISTRY SECTION' is the smaller header line in boxes 28/38 |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 466.0, 917.0, 585.0, 71.0 | 466.0, 917.0, 206.0, 71.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | VERDEJO, RAQUEL DOLLESCO | VERDEJO, | patient_name split into name components (requested) |
| Name split | 50.0 | added box | — | first_name / FORM_SECTION @ 668, 917, 170, 71 “RAQUEL” | patient_name split into name components (requested) |
| Name split | 51.0 | added box | — | middle_name / FORM_SECTION @ 833, 917, 215, 71 “DOLLESCO” | patient_name split into name components (requested) |
| Name split | 20.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 20.0 | bbox [x,y,w,h] | 476.0, 2587.0, 593.0, 67.0 | 476.0, 2587.0, 200.0, 67.0 | patient_name split into name components (requested) |
| Name split | 20.0 | transcription | VERDEJO, RAQUEL DOLLESCO | VERDEJO, | patient_name split into name components (requested) |
| Name split | 52.0 | added box | — | first_name / FORM_SECTION @ 673, 2587, 168, 67 “RAQUEL” | patient_name split into name components (requested) |
| Name split | 53.0 | added box | — | middle_name / FORM_SECTION @ 839, 2587, 212, 67 “DOLLESCO” | patient_name split into name components (requested) |
| Additions | 54.0 | added box | — | logo / LOGO @ 1635, 650, 105, 155 “” | printed figure logo at the right of the first header was not annotated |
| Additions | 55.0 | added box | — | logo / LOGO @ 1632, 2330, 106, 155 “” | printed figure logo at the right of the second header was not annotated |

### med_a_005.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -1.25° to 0.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 8.0 | label_name | date_issue | remarks | box covers the circled option 'examined/treated' in the printed sentence, not a date |
| Visual corrections | 8.0 | box_type | FORM_SECTION | CHECKMARK_OR_CHECKBOX | the option is marked by circling |
| Visual corrections | 8.0 | transcription | was examined/treated by the | examined/treated | box covers the circled option |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 667.0, 1227.0, 597.0, 120.0 | 667.0, 1227.0, 226.0, 120.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | Edgardo P. Marilao | Edgardo | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 930, 1227, 48, 120 “P.” | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1038, 1227, 215, 120 “Marilao” | patient_name split into name components (requested) |

### med_a_006.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 20 boxes refitted as 4-point polygons (rotation -5.00° to 0.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 15.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 15.0 | label_name | hospital_stamp | logo | box covers a printed emblem in the letterhead (health department seal / San Juan city seal), not a stamp impression |
| Visual corrections | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 16.0 | label_name | hospital_stamp | logo | box covers a printed emblem in the letterhead (health department seal / San Juan city seal), not a stamp impression |
| Visual corrections | 16.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |
| Name split | 4.0 | bbox [x,y,w,h] | 860.0, 1775.0, 522.0, 78.0 | 860.0, 1775.0, 180.0, 78.0 | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |
| Name split | 4.0 | transcription | BALUYOT, ERLINDA A. | BALUYOT, | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |
| Name split | 17.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1055, 1775, 148, 78 “ERLINDA” | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1218, 1775, 36, 78 “A.” | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |
| Name split | 19.0 | added box | — | age / HANDWRITTEN_ENTRY @ 1280, 1775, 45, 78 “” | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |
| Name split | 20.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 1332, 1775, 35, 78 “F” | patient_name split into name components (requested); box also held age/sex written as '?1/F'; split into age and sex boxes |

### med_a_007.jpeg

Repairs: relative_path ×1, image_name ×1

Geometry: 27 boxes refitted as 4-point polygons (rotation -3.25° to 2.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 14.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 22.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 3.0 | label_name | patient_name | clinic_no | box covers the 'Patient ID No.' value (a hospital record number), not a patient name |
| Visual corrections | 22.0 | label_name | hospital_stamp | logo | box covers the large printed hospital logo behind the signature block, not a stamp impression |
| Visual corrections | 22.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 23.0 | label_name | signatory_sign | patient_signature | margin signature 'Francisca Falcon' is the patient's signature |
| Visual corrections | 24.0 | label_name | signatory_sign | patient_signature | margin signature 'Francisca Falcon' is the patient's signature |
| Visual corrections | 25.0 | label_name | signatory_sign | patient_signature | margin signature 'Francisca Falcon' is the patient's signature |
| Visual corrections | 19.0 | label_name | signatory_name | patient_signature | box covers the patient's signature on the 'Received by' line, not a signatory name |
| Visual corrections | 19.0 | box_type | HANDWRITTEN_ENTRY | SIGNATURE | follows relabel to patient_signature |
| Name split | 6.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 6.0 | bbox [x,y,w,h] | 944.0, 1386.0, 852.0, 100.0 | 944.0, 1386.0, 240.0, 100.0 | patient_name split into name components (requested) |
| Name split | 6.0 | transcription | Falcon, Francisca Francia | Falcon, | patient_name split into name components (requested) |
| Name split | 26.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1210, 1386, 305, 100 “Francisca” | patient_name split into name components (requested) |
| Name split | 27.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 1510, 1386, 286, 100 “Francia” | patient_name split into name components (requested) |

### med_a_008.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 30 boxes refitted as 4-point polygons (rotation 0.00° to 1.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 27.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 1.0 | label_name | hospital_name | logo | 'nephroplus' is the company logo, not a hospital name line |
| Visual corrections | 1.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Name split | 7.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 7.0 | bbox [x,y,w,h] | 700.0, 1543.0, 625.0, 82.0 | 700.0, 1543.0, 272.0, 82.0 | patient_name split into name components (requested) |
| Name split | 7.0 | transcription | EVANGELISTA, EDGAR SUMALJAG | EVANGELISTA, | patient_name split into name components (requested) |
| Name split | 28.0 | added box | — | first_name / FORM_SECTION @ 967, 1543, 140, 82 “EDGAR” | patient_name split into name components (requested) |
| Name split | 29.0 | added box | — | middle_name / FORM_SECTION @ 1103, 1543, 222, 82 “SUMALJAG” | patient_name split into name components (requested) |
| Name split | 21.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Name split | 22.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 22.0 | bbox [x,y,w,h] | 252.0, 2760.0, 392.0, 73.0 | 252.0, 2760.0, 172.0, 73.0 | patient_name split into name components (requested) |
| Name split | 22.0 | transcription | EDGAR SUMALJAG | EDGAR | patient_name split into name components (requested) |
| Name split | 30.0 | added box | — | middle_name / FORM_SECTION @ 421, 2760, 223, 73 “SUMALJAG” | patient_name split into name components (requested) |
| Label swap | 9.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 10.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 11.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 12.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 13.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 14.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 15.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 16.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 17.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 18.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 19.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |

### med_a_009.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 29 boxes refitted as 4-point polygons (rotation 0.50° to 7.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 1.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 2.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 26.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 1.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression |
| Visual corrections | 1.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 2.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression |
| Visual corrections | 2.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 16.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression |
| Visual corrections | 16.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 17.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression |
| Visual corrections | 17.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 13.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | box covers the doctor's inked name/licence stamp, same as b26 on the second certificate |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 5.0 | bbox [x,y,w,h] | 1071.0, 967.0, 624.0, 133.0 | 1071.0, 967.0, 404.0, 133.0 | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 5.0 | transcription | EZEKIEL LLOYD C. PAGA | EZEKIEL LLOYD | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1490, 985, 70, 110 “C.” | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 29.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1570, 980, 125, 115 “PAGA” | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 19.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 19.0 | bbox [x,y,w,h] | 1002.0, 2233.0, 478.0, 79.0 | 1002.0, 2233.0, 220.0, 79.0 | patient_name split into name components (requested) |
| Name split | 19.0 | transcription | FROILAN J. PAGA | FROILAN | patient_name split into name components (requested) |
| Name split | 30.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1265, 2233, 85, 79 “J.” | patient_name split into name components (requested) |
| Name split | 31.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1360, 2233, 120, 79 “PAGA” | patient_name split into name components (requested) |
| Label swap | 10.0 | label_name | dosage_instructions | medication_name | bare drug name(s) with no dose or directions; medication_name, not dosage_instructions |
| Label swap | 11.0 | label_name | dosage_instructions | medication_name | bare drug name(s) with no dose or directions; medication_name, not dosage_instructions |
| Label swap | 24.0 | label_name | dosage_instructions | medication_name | bare drug name(s) with no dose or directions; medication_name, not dosage_instructions |

### med_a_010.jpeg

Repairs: relative_path ×1, image_name ×1

Geometry: 21 boxes refitted as 4-point polygons (rotation -2.50° to 2.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 11.0 | transcription | 03-12-24 - 2025 | 03-24-2025 | handwritten date reads 03-24-2025 (year overwritten); previous text '03-12-24 - 2025' did not match the image |
| Name split | 7.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 7.0 | bbox [x,y,w,h] | 1576.0, 1488.0, 630.0, 119.0 | 1576.0, 1488.0, 295.0, 119.0 | patient_name split into name components (requested) |
| Name split | 7.0 | transcription | JOCELYN CUENCA | JOCELYN | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1880, 1488, 326, 119 “CUENCA” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component; honorific 'MRS.' kept in the text as written |
| Additions | 21.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 681, 3159, 1160, 277 “COLOR DOPPLER STUDY / Mitral Regurgitation, Moderate to Severe / Tricuspid Regurgitation, Mild / Pulmonic Regurgitation, Mild / Normal mitral inflow pattern and mitral annular e' velocities” | printed Color Doppler study findings at the bottom of the page were not annotated |

### med_a_011.jpeg

Repairs: relative_path ×1, image_name ×1

Geometry: 25 boxes refitted as 4-point polygons (rotation -9.75° to -4.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 18.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 20.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 21.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 22.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 5.0 | label_name | patient_name | clinic_no | box covers the 'Hospital No.' value (a hospital record number), not a patient name |
| Visual corrections | 5.0 | transcription | 600714 | 868714 | printed Hospital No. reads 868714 |
| Visual corrections | 4.0 | transcription | MC-192-04-2025 | MC-132-04-2025 | printed Certificate No. reads MC-132-04-2025 |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 8.0 | bbox [x,y,w,h] | 749.0, 1327.0, 332.0, 82.0 | 749.0, 1327.0, 150.0, 82.0 | patient_name split into name components (requested) |
| Name split | 8.0 | transcription | JULIUS R. PUNO | JULIUS | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | middle_initial / FORM_SECTION @ 900, 1327, 58, 82 “R.” | patient_name split into name components (requested) |
| Name split | 25.0 | added box | — | surname / FORM_SECTION @ 962, 1327, 119, 82 “PUNO” | patient_name split into name components (requested) |
| Name split | 14.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 14.0 | bbox [x,y,w,h] | 618.0, 2202.0, 311.0, 63.0 | 618.0, 2202.0, 130.0, 63.0 | patient_name split into name components (requested) |
| Name split | 14.0 | transcription | JULIUS R. PUNO | JULIUS | patient_name split into name components (requested) |
| Name split | 26.0 | added box | — | middle_initial / FORM_SECTION @ 748, 2202, 38, 63 “R.” | patient_name split into name components (requested) |
| Name split | 27.0 | added box | — | surname / FORM_SECTION @ 790, 2202, 139, 63 “PUNO” | patient_name split into name components (requested) |
| Additions | 28.0 | added box | — | logo / LOGO @ 285, 500, 195, 230 “” | printed RITM seal in the letterhead was not annotated |

### med_a_012.jpeg

Repairs: relative_path ×1, image_name ×1

Geometry: 19 boxes refitted as 4-point polygons (rotation -2.00° to 0.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 15.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | doctor_name | designation | 'Internal Medicine - Endocrinology' is the doctor's specialty, not a name |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 8.0 | bbox [x,y,w,h] | 1633.0, 1518.0, 510.0, 89.0 | 1633.0, 1518.0, 250.0, 89.0 | patient_name split into name components (requested) |
| Name split | 8.0 | transcription | Roger Antonio | Roger | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1925, 1518, 218, 89 “Antonio” | patient_name split into name components (requested) |
| Additions | 18.0 | added box | — | logo / LOGO @ 1090, 812, 82, 76 “” | printed Chinese General Hospital logo was not annotated |
| Additions | 19.0 | added box | — | logo / LOGO @ 2075, 790, 72, 62 “” | printed JDMH logo was not annotated |

### med_a_013.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 18 boxes refitted as 4-point polygons (rotation 1.25° to 1.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 2.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal in the letterhead, not a stamp impression |
| Visual corrections | 2.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 6.0 | label_name | address | contact_no | box holds the Gmail address (same email -> contact_no mapping as the remap step) |
| Name split | 10.0 | label_name | patient_name | surname | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |
| Name split | 10.0 | bbox [x,y,w,h] | 1203.0, 1327.0, 677.0, 88.0 | 1203.0, 1327.0, 210.0, 88.0 | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |
| Name split | 10.0 | transcription | Dañeles , Sonny Roberto | Da�eles , | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1480, 1327, 400, 88 “Sonny Roberto” | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |

### med_a_014.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 17 boxes refitted as 4-point polygons (rotation 7.08° to 10.51°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | doctor_name | designation | 'ADULT CARDIOLOGY AND ELECTROPHYSIOLOGY' is the doctor's specialty, not a name |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 5.0 | bbox [x,y,w,h] | 600.0, 1044.0, 298.0, 105.0 | 600.0, 1044.0, 155.0, 90.0 | patient_name split into name components (requested) |
| Name split | 5.0 | transcription | Edgardo Balaoro | Edgardo | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | surname / FORM_SECTION @ 755, 1065, 143, 84 “Balaoro” | patient_name split into name components (requested) |

### med_a_015.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 20 boxes refitted as 4-point polygons (rotation -3.00° to 1.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 3.0 | label_name | patient_name | clinic_no | box covers the 'Patient ID No.' value (a hospital record number), not a patient name |
| Visual corrections | 15.0 | label_name | license_no | designation | printed 'Attending Physician' is a title line, not a licence number |
| Name split | 6.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 6.0 | bbox [x,y,w,h] | 779.0, 1380.0, 568.0, 118.0 | 779.0, 1380.0, 180.0, 118.0 | patient_name split into name components (requested) |
| Name split | 6.0 | transcription | Ramiro , Alvin Pico | Ramiro , | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1050, 1380, 135, 118 “Alvin” | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 1210, 1380, 137, 118 “Pico” | patient_name split into name components (requested) |
| Additions | 21.0 | added box | — | logo / LOGO @ 175, 440, 130, 145 “” | printed Rizal Medical Center logo was not annotated |

### med_a_016.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 25 boxes refitted as 4-point polygons (rotation 1.50° to 3.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 2.0 | label_name | doctor_name | hospital_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 2.0 | transcription | IM - PULMONOLOGY | Veterans Memorial Medical Center | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | label_name | hospital_name | designation | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | transcription | Veterans Memorial Medical Center / North Avenue, Diliman, Quezon City | IM - PULMONOLOGY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | label_name | address | hospital_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | transcription | North Avenue, Diliman, Quezon City | Pasig Doctors Medical Center | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | label_name | hospital_name | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | transcription | The Medical City East Ortigas | Eulogio Amang Rodriguez Ave., Pas | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | transcription | Tricity Medical Center | The Medical City East Ortigas | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | transcription | Pasig Doctors Medical Center | Tricity Medical Center | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 8.0 | label_name | date_issue | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 8.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 8.0 | transcription | NOV 7, 2025 | C. Raymundo, Pasig City | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | label_name | document_title | date_issue | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | transcription | MEDICAL CERTIFICATE | NOV 7, 2025 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | label_name | purpose | document_title | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | transcription | CARDIO PULMONARY CLEARANCE | MEDICAL CERTIFICATE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | label_name | patient_name | purpose | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | transcription | ANTONIO AGUSTIN | CARDIO PULMONARY CLEARANCE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | label_name | age | patient_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | transcription | 66 | ANTONIO AGUSTIN | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | label_name | sex | age | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | transcription | MALE | 66 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | label_name | purpose | sex | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | transcription | FOR RETINA SURGERY | MALE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | label_name | diagnosis | purpose | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | transcription | HYPERTENSION; PULMONARY FIBROSIS (R) | FOR RETINA SURGERY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | label_name | remarks | findings_or_diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | transcription | PATIENT IS ASYMPTOMATIC. CAR FINDINGS: NEGATIVE | HYPERTENSION; PULMONARY FIBROSIS (R) | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | transcription | NO PREVIOUS INFECTION. PATIENT IS STRATIFIED AS LOW RISK FOR PERIOPERATIVE CARDIOVASCULAR COMPLICATIONS. | PATIENT IS ASYMPTOMATIC. CXR FINDINGS DUE TO PREVIOUS INFECTION. PATIENT IS STRATIFIED AS LOW RISK FOR HAVING CARDIOPULMONARY COMPLICATIONS. MAY GO AHEAD c CONTEMPLATED PROCEDURE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | label_name | remarks | findings_or_diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | transcription | CONTEMPLATED PROCEDURE | NORMAL CBC + RBS / CXR: NO PNA / (W/ FIBROSIS R) / ECG: UNREMARKABLE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | label_name | findings_or_diagnosis | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | transcription | NORMAL CBC + RBS / CXR: NO PNA / (W/ FIBROSIS R) / ECG: UNREMARKABLE | NO HISTORY OF MI + STROKE / 120/70 > 76 RR 18 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | label_name | remarks | doctor_signature | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | box_type | HANDWRITTEN_ENTRY | SIGNATURE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | transcription | NO HISTORY OF MI + STROKE / 120/70 > 76 RR 18 |  | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | label_name | doctor_signature | doctor_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | box_type | SIGNATURE | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | transcription |  | Norbert Domingo, MD, FPCP, FPCCP | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 23.0 | label_name | doctor_signature | designation | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 23.0 | box_type | SIGNATURE | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 23.0 | transcription |  | IM - PULMONOLOGY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 24.0 | label_name | doctor_name | license_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 24.0 | transcription | Norbert Domingo, MD, FPCP, FPCCP | License No.: 127901 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 8.0 | bbox [x,y,w,h] | 1600.0, 679.0, 442.0, 90.0 | 1700.0, 682.0, 295.0, 40.0 | box also covered the clinic-hours line; trimmed to the address line |
| Name split | 12.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 12.0 | bbox [x,y,w,h] | 1133.0, 966.0, 418.0, 99.0 | 1133.0, 966.0, 200.0, 99.0 | patient_name split into name components (requested) |
| Name split | 12.0 | transcription | ANTONIO AGUSTIN | ANTONIO | patient_name split into name components (requested) |
| Name split | 25.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1350, 966, 201, 99 “AGUSTIN” | patient_name split into name components (requested) |

### med_a_017.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 25 boxes refitted as 4-point polygons (rotation -2.25° to 0.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 3.0 | label_name | hospital_name | patient_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | transcription | GAPAN CITY DOCTOR'S CLINIC | Apolonio Rosalpa | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | label_name | address | hospital_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | transcription | Alexandra Bldg., Tinio St., Gapan City, N.E. | GAPAN CITY DOCTOR'S CLINIC | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | label_name | remarks | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | transcription | Monday to Friday, 9:00am - 3:00pm | Alexandra Bldg., Tinio St., Gapan City, N.E. | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | label_name | contact_no | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | transcription | 0917 867 7770 | Monday to Friday, 9:00am - 3:00pm | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | label_name | patient_name | contact_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | transcription | Apolonio Rosalpa | 0917 867 7770 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | transcription | diagnosed DM, on insulin / HbA1c: 11% FBS 269 | diagnosed DM, on insulin | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | label_name | remarks | findings_or_diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | transcription | nonsmoker / nonalcohol drinker | HbA1c: 11% FBS 269 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | transcription | (-) chest pain (-) SOB (-) palpitations | nonsmoker | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | label_name | findings_or_diagnosis | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | transcription | BP: 120/70 HR: 75 bpm / CR: unremarkable | nonalcohol drinker | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | label_name | doctor_name | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | transcription | Marissa M. Diego-Cruz, MD | (-) chest pain (-) SOB (-) palpitations | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | label_name | license_no | findings_or_diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | transcription | 70277 | BP: 120/70 HR: 75 bpm / CR: unremarkable | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | label_name | ptr_no | doctor_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | transcription | 5007345 | Marissa M. Diego-Cruz, MD | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | label_name | doctor_signature | license_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | box_type | SIGNATURE | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | transcription |  | 70277 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | label_name | doctor_signature | ptr_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | box_type | SIGNATURE | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | transcription |  | 5007345 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Name split | 3.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 3.0 | bbox [x,y,w,h] | 1101.0, 1121.0, 468.0, 94.0 | 1101.0, 1121.0, 225.0, 94.0 | patient_name split into name components (requested) |
| Name split | 3.0 | transcription | Apolonio Rosalpa | Apolonio | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1365, 1121, 204, 94 “Rosalpa” | patient_name split into name components (requested) |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 10.0 | bbox [x,y,w,h] | 972.0, 1417.0, 975.0, 111.0 | 972.0, 1417.0, 250.0, 111.0 | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 10.0 | transcription | Apolonio Rosalpa, 69M with | Apolonio | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 23.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1330, 1417, 260, 111 “Rosalpa,” | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 24.0 | added box | — | age / HANDWRITTEN_ENTRY @ 1605, 1417, 62, 111 “69” | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 25.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 1665, 1417, 45, 111 “M” | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |

### med_a_018.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 32 boxes refitted as 4-point polygons (rotation -0.50° to 0.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | 28.0 | removed box | license_no FORM_SECTION [1071.0,3015.0,519.0,64.0] (annotation_id 3788) | — | duplicate box_id: near-identical twin of DET_med_p_018_28 with no transcription row; the transcription-paired row is kept (approved) |
| Repair | 29.0 | removed box | doctor_signature SIGNATURE [1066.0,3079.0,480.0,39.0] (annotation_id 3789) | — | duplicate box_id: near-identical twin of DET_med_p_018_29 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 2.0 | label_name | address | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 2.0 | transcription | 35 F. BLUMENTRITT STREET, BARANGAY PEDRO CRUZ, SAN JUAN CITY, MANILA, 1500 | *A non-stock, non-profit & PCNC Accredited* | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 27.0 | label_name | doctor_name | doctor_signature | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 27.0 | box_type | FORM_SECTION | SIGNATURE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 27.0 | transcription | JARD EVANS GARCIA, MD |  | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | label_name | contact_no | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | transcription | 09175009629/ 09616206380/ 89420266 | 35 F. BLUMENTRITT STREET, BARANGAY PEDRO CRUZ, SAN JUAN CITY, MANILA, 1500 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | transcription | ofphil_medicalteam@yahoo.com | 09175009629/ 09616206380/ 89420266 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | label_name | remarks | contact_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | transcription | FACEBOOK: OPHTHALMOLOGICAL FOUNDATION OF THE PHILIPPINES | ofphil_medicalteam@yahoo.com | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | label_name | document_title | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | transcription | MEDICAL CERTIFICATE | FACEBOOK: OPHTHALMOLOGICAL FOUNDATION OF THE PHILIPPINES | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | label_name | date_issue | document_title | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | transcription | OCTOBER 29, 2025 | MEDICAL CERTIFICATE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 8.0 | label_name | patient_name | date_issue | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 8.0 | transcription | ARALAR, ADORABLE PARALEJAS | OCTOBER 29, 2025 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | label_name | age | patient_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | transcription | 55 | ARALAR, ADORABLE PARALEJAS | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | label_name | sex | age | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | transcription | FEMALE | 55 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | label_name | address | sex | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | transcription | SITIO HULO, PILA PILA BINANGONAN RIZAL | FEMALE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | label_name | contact_no | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | transcription | 09071395222 | SITIO HULO, PILA PILA BINANGONAN RIZAL | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | label_name | diagnosis | contact_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | transcription | BLURRING OF VISION | 09071395222 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | transcription | PROLIFERATIVE DIABETIC RETINOPATHY HIGH RISK, TRACTIONAL RETINAL DETACHMENT LEFT EYE | BLURRING OF VISION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | label_name | findings_or_diagnosis | diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | transcription | RIGHT EYE (OD) : COUNTING FINGERS AT 2 FEET | PROLIFERATIVE DIABETIC RETINOPATHY HIGH RISK, TRACTIONAL RETINAL DETACHMENT LEFT EYE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | transcription | LEFT EYE (OS) : 20/50-2 | RIGHT EYE (OD) : COUNTING FINGERS AT 2 FEET | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | transcription | PIN HOLE: NOT IMPROVED | LEFT EYE (OS) : 20/50-2 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | label_name | procedure | findings_or_diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | transcription | OCTOBER 14, 2025- ANTI- VEGF INJECTION, RIGHT EYE FOR PROLIFERATIVE DIABETIC RETINOPATHY, TRACTIONAL RETINAL DETACHMENT | PIN HOLE: NOT IMPROVED | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | transcription | OCTOBER 20, 2025- PHACOEMULSIFICATION WITH MONOFOCAL IOL, LEFT EYE FOR CATARACT | OCTOBER 14, 2025- ANTI- VEGF INJECTION, RIGHT EYE FOR PROLIFERATIVE DIABETIC RETINOPATHY, TRACTIONAL RETINAL DETACHMENT | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | transcription | OCTOBER 29, 2025- ANTI-VEGF INJECTION, LEFT EYE FOR PROLIFERATIVE DIABETIC RETINOPATHY HIGH RISK, TRACTIONAL RETINAL DETACHMENT | OCTOBER 20, 2025- PHACOEMULSIFICATION WITH MONOFOCAL IOL, LEFT EYE FOR CATARACT | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | label_name | medication_name | procedure | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | transcription | MOXIFLOXACIN EYE DROPS | OCTOBER 29, 2025- ANTI-VEGF INJECTION, LEFT EYE FOR PROLIFERATIVE DIABETIC RETINOPATHY HIGH RISK, TRACTIONAL RETINAL DETACHMENT | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | label_name | dosage_instructions | medication_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | transcription | 1 DROP 4 TIMES A DAY TO FOR SEVEN (7) DAYS | MOXIFLOXACIN EYE DROPS | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 23.0 | label_name | medication_name | dosage_instructions | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 23.0 | transcription | PREDNISOLONE ACETATE EYE DROPS | 1 DROP 4 TIMES A DAY TO FOR SEVEN (7) DAYS | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 24.0 | label_name | dosage_instructions | medication_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 24.0 | transcription | 1 DROP EVERY 2 HOURS TO LEFT EYE | PREDNISOLONE ACETATE EYE DROPS | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 25.0 | label_name | remarks | dosage_instructions | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 25.0 | transcription | ADVISED TO UNDERGO PAN RETINAL PHOTOCOAGULATION, LEFT EYE AND FOR PARS PLANA VITRECTOMY, LEFT EYE THEN RIGHT EYE | 1 DROP EVERY 2 HOURS TO LEFT EYE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 26.0 | label_name | procedure | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 26.0 | transcription | VITRECTOMY | ADVISED TO UNDERGO PAN RETINAL PHOTOCOAGULATION, LEFT EYE AND FOR PARS PLANA VITRECTOMY, LEFT EYE THEN RIGHT EYE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 820.0, 1252.0, 958.0, 73.0 | 820.0, 1252.0, 262.0, 73.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | ARALAR, ADORABLE PARALEJAS | ARALAR, | patient_name split into name components (requested) |
| Name split | 30.0 | added box | — | first_name / FORM_SECTION @ 1115, 1252, 300, 73 “ADORABLE” | patient_name split into name components (requested) |
| Name split | 31.0 | added box | — | middle_name / FORM_SECTION @ 1445, 1252, 333, 73 “PARALEJAS” | patient_name split into name components (requested) |
| Additions | 32.0 | added box | — | logo / LOGO @ 88, 600, 410, 180 “” | printed OFPHIL eye logo was not annotated |

### med_a_019.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -4.50° to 7.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 12.0 | label_name | date_issue | procedure | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | transcription | 4/22/25 | comprehensive eye exam | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | label_name | medication_name | laterality | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | transcription | cyclopentolate eye drops | Both | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | label_name | laterality | date_issue | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | transcription | Both | 4/22/25 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 3.0 | bbox [x,y,w,h] | 895.0, 1365.0, 309.0, 88.0 | 895.0, 1365.0, 175.0, 88.0 | patient_name split into name components (requested) |
| Name split | 3.0 | transcription | Atienza, Ramon | Atienza, | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1090, 1365, 114, 88 “Ramon” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 1354.0, 2184.0, 337.0, 75.0 | 1354.0, 2184.0, 180.0, 75.0 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | Atienza, Ramon | Atienza, | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1545, 2184, 146, 75 “Ramon” | patient_name split into name components (requested) |

### med_a_020.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 18 boxes refitted as 4-point polygons (rotation -3.00° to 0.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 1.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 1.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal in the letterhead, not a stamp impression |
| Visual corrections | 1.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 1374.0, 1658.0, 338.0, 64.0 | 1374.0, 1658.0, 125.0, 64.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Edgar Clamoroso | Edgar | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1530, 1658, 182, 64 “Clamoroso” | patient_name split into name components (requested) |

### med_a_021.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 18 boxes refitted as 4-point polygons (rotation -1.50° to 0.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 1.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 16.0 | removed box | doctor_name FORM_SECTION [1640.0,2695.0,329.0,186.0] (annotation_id 3843) | — | duplicate box_id: near-identical twin of DET_med_p_021_16 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 1.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal in the letterhead, not a stamp impression |
| Visual corrections | 1.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 1414.0, 1544.0, 364.0, 51.0 | 1414.0, 1544.0, 155.0, 51.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Edgar Clamoroso | Edgar | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1585, 1544, 193, 51 “Clamoroso” | patient_name split into name components (requested) |

### med_a_022.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 36 boxes refitted as 4-point polygons (rotation -0.75° to 1.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 31.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 28.0 | removed box | remarks HANDWRITTEN_ENTRY [173.0,2906.0,1839.0,86.0] (annotation_id 3872) | — | duplicate box_id: near-identical twin of DET_med_p_022_28 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 3.0 | label_name | hospital_name | logo | 'SJMC' box is the printed San Juan Medical Center monogram logo, not a hospital-name text line |
| Visual corrections | 3.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Visual corrections | 17.0 | label_name | hospital_name | logo | 'SJMC' box is the printed San Juan Medical Center monogram logo, not a hospital-name text line |
| Visual corrections | 17.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 681.0, 1124.0, 544.0, 118.0 | 681.0, 1124.0, 275.0, 118.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Duran, Lorna | Duran, | patient_name split into name components (requested) |
| Name split | 33.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 990, 1124, 235, 118 “Lorna” | patient_name split into name components (requested) |
| Name split | 25.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 25.0 | bbox [x,y,w,h] | 661.0, 2582.0, 461.0, 94.0 | 661.0, 2582.0, 225.0, 94.0 | patient_name split into name components (requested) |
| Name split | 25.0 | transcription | DURAN, LORNA | DURAN, | patient_name split into name components (requested) |
| Name split | 34.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 920, 2582, 202, 94 “LORNA” | patient_name split into name components (requested) |
| Additions | 35.0 | added box | — | logo / LOGO @ 1590, 650, 205, 168 “” | printed figure logo at the right of the letterhead was not annotated |
| Additions | 36.0 | added box | — | logo / LOGO @ 1570, 2095, 208, 160 “” | printed figure logo at the right of the second letterhead was not annotated |

### med_a_023.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 37 boxes refitted as 4-point polygons (rotation -4.75° to 2.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 34.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 34.0 | removed box | remarks HANDWRITTEN_ENTRY [1617.0,2916.0,229.0,124.0] (annotation_id 3910) | — | duplicate box_id: near-identical twin of DET_med_p_023_34 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 3.0 | label_name | address | hospital_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | transcription | 71 N. Domingo St., Balong Bato, San Juan City | (Dr. Lorenzo M. Hocson Memorial Hospital) | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | label_name | contact_no | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 4.0 | transcription | 8725-9412/ 8725-3765/ 87254064 | 71 N. Domingo St., Balong Bato, San Juan City | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | transcription | Email: sanjuan.medicalcenter@yahoo.com | 8725-9412/ 8725-3765/ 87254064 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | label_name | document_title | contact_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | transcription | MEDICAL CERTIFICATE | Email: sanjuan.medicalcenter@yahoo.com | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | label_name | doctor_name | document_title | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 7.0 | transcription | Cassandra Joy P. Areglado, RMT, MD / Internal Medicine / Lic No: 0157182 | MEDICAL CERTIFICATE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | transcription | 64/m | 64 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | label_name | diagnosis | sex | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | transcription | CAD; HFrEF | m | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | label_name | purpose | diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | transcription | for medical & financial assistance | CAD; HFrEF | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | label_name | remarks | purpose | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | box_type | CHECKMARK_OR_CHECKBOX | HANDWRITTEN_ENTRY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | transcription | Internal Medicine | for medical & financial assistance | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | transcription |  | Internal Medicine | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 27.0 | transcription | 64/m | 64 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 28.0 | label_name | diagnosis | sex | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 28.0 | transcription | CAD; HFrEF | m | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 31.0 | label_name | purpose | diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 31.0 | transcription | for medical & financial assistance | CAD; HFrEF | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 2.0 | label_name | hospital_name | logo | 'SJMC' box is the printed San Juan Medical Center monogram logo, not a hospital-name text line |
| Visual corrections | 2.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Visual corrections | 19.0 | label_name | hospital_name | logo | 'SJMC' box is the printed San Juan Medical Center monogram logo, not a hospital-name text line |
| Visual corrections | 19.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 820.0, 1037.0, 463.0, 135.0 | 820.0, 1037.0, 215.0, 135.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Bancayra, Julian | Bancayra, | patient_name split into name components (requested) |
| Name split | 36.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1075, 1037, 208, 135 “Julian” | patient_name split into name components (requested) |
| Name split | 26.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 26.0 | bbox [x,y,w,h] | 815.0, 2421.0, 360.0, 122.0 | 815.0, 2421.0, 180.0, 122.0 | patient_name split into name components (requested) |
| Name split | 26.0 | transcription | Bancayra, Julian | Bancayra, | patient_name split into name components (requested) |
| Name split | 37.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1030, 2421, 145, 122 “Julian” | patient_name split into name components (requested) |

### med_a_024.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -2.25° to -1.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 3.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 19.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 19.0 | removed box | signatory_name FORM_SECTION [1457.0,2678.0,461.0,155.0] (annotation_id 3930) | — | duplicate box_id: near-identical twin of DET_med_p_024_19 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 2.0 | label_name | hospital_name | logo | box covers the printed City of Antipolo seal, not the hospital-name line |
| Visual corrections | 2.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Visual corrections | 3.0 | label_name | hospital_stamp | hospital_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | box_type | STAMP_OR_SEAL | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | transcription |  | ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 5.0 | transcription | achsmambugan@yahoo.com | (8)687-1118-19 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 6.0 | transcription | (8)687-1118-19 | achsmambugan@yahoo.com | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | label_name | patient_name | age | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 9.0 | transcription | MONTEMAR, ALDWIN | 55 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | label_name | address | patient_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | transcription | ANTIPOLO CITY | MONTEMAR, ALDWIN | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | label_name | date_issue | address | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | transcription | APRIL 16, 2026 | ANTIPOLO CITY | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | label_name | age | date_issue | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | transcription | 55 | APRIL 16, 2026 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | label_name | doctor_name | doctor_signature | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | box_type | FORM_SECTION | SIGNATURE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | transcription | RENEE MARI C. GULA, MD / NEPHROLOGIST / LIC # 127596 |  | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Name split | 10.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 10.0 | bbox [x,y,w,h] | 1280.0, 1434.0, 721.0, 75.0 | 1280.0, 1434.0, 432.0, 75.0 | patient_name split into name components (requested) |
| Name split | 10.0 | transcription | MONTEMAR, ALDWIN | MONTEMAR , | patient_name split into name components (requested) |
| Name split | 21.0 | added box | — | first_name / FORM_SECTION @ 1715, 1434, 286, 75 “ALDWIN” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 1401.0, 2242.0, 544.0, 85.0 | 1401.0, 2242.0, 326.0, 85.0 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | MONTEMAR, ALDWIN | MONTEMAR , | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | first_name / FORM_SECTION @ 1728, 2242, 217, 85 “ALDWIN” | patient_name split into name components (requested) |
| Additions | 23.0 | added box | — | logo / LOGO @ 1690, 365, 218, 220 “” | printed Antipolo City Hospital System emblem at the right of the letterhead was not annotated |

### med_a_025.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -2.00° to 0.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 18.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 19.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 17.0 | removed box | hospital_stamp STAMP_OR_SEAL [355.0,2643.0,618.0,382.0] (annotation_id 3948) | — | duplicate box_id: near-identical twin of DET_med_p_025_17 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 1.0 | label_name | hospital_name | logo | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 1.0 | box_type | FORM_SECTION | LOGO | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 1.0 | transcription | De Los Santos Medical Center |  | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | label_name | address | issuing_authority | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | transcription | 201 E. Rodriguez Sr. Blvd. Quezon City | Republic of the Philippines | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | label_name | contact_no | hospital_name | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | transcription | 889-DLSMC (889-35762) | ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | label_name | document_title | address | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | transcription | MEDICAL CERTIFICATE | #224 Sumulong Highway Brgy Mambugan, Antipolo City | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 5.0 | label_name | patient_name | contact_no | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 5.0 | transcription | ARISTEO M. TOVILLO | (8)687-1118-19 | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 6.0 | label_name | age | contact_no | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 6.0 | transcription | 76 | achsmambugan@yahoo.com | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 7.0 | label_name | sex | document_title | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 7.0 | transcription | MALE | MEDICAL CERTIFICATE | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 8.0 | label_name | remarks | date_issue | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 8.0 | transcription | FILIPINO | APRIL 16, 2026 | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 9.0 | label_name | address | age | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 9.0 | transcription | 338 S. VELOSO STREET SALAPAN, SAN JUAN CITY, METRO MANILA PHILIPPINES 1500 | 55 | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | label_name | remarks | patient_name | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | transcription | NONE | MONTEMAR, ALDWIN | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | label_name | family_member_name | address | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | box_type | TABLE_CELL | FORM_SECTION | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | transcription | CARMELITA TOVILLO | ANTIPOLO CITY | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | label_name | hospital_name | date_issue | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | transcription | DE LOS SANTOS MEDICAL CENTER | APRIL 16, 2026 | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 13.0 | label_name | admission_date | diagnosis | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 13.0 | transcription | 07/01/2026 | CHRONIC KIDNEY DISEASE | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | label_name | discharge_date | remarks | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | transcription | 07/03/2026 | ADVISED | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | label_name | doctor_name | purpose | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | transcription | TEODORO BASAS RAMOS | MEDICAL/FINANCIAL | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 16.0 | label_name | diagnosis | patient_name | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 16.0 | transcription | I10.9 - ESSENTIAL HYPERTENSION; MALIGNANT HYPERTENSION; I10.1 - HYPERTENSION STAGE II; E11.9 - NON-INSULIN-DEPENDENT DIABETES MELLITUS WITHOUT COMPLICATIONS; | MONTEMAR, ALDWIN | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | label_name | hospital_stamp | date_issue | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | box_type | STAMP_OR_SEAL | HANDWRITTEN_ENTRY | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | transcription |  | 4/23/26 | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | label_name | date_issue | doctor_signature | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | box_type | FORM_SECTION | SIGNATURE | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | transcription | 07/03/2026. |  | labels/text described a different document (De Los Santos Medical Center, patient TOVILLO); the image is the Antipolo City Hospital certificate for MONTEMAR, ALDWIN (same document as med_a_024), so each box is relabelled to the content it covers |
| Name split | 10.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 10.0 | bbox [x,y,w,h] | 1243.0, 1574.0, 546.0, 85.0 | 1243.0, 1574.0, 327.0, 85.0 | patient_name split into name components (requested) |
| Name split | 10.0 | transcription | MONTEMAR, ALDWIN | MONTEMAR , | patient_name split into name components (requested) |
| Name split | 21.0 | added box | — | first_name / FORM_SECTION @ 1575, 1574, 214, 85 “ALDWIN” | patient_name split into name components (requested) |
| Name split | 16.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 16.0 | bbox [x,y,w,h] | 1282.0, 2331.0, 498.0, 59.0 | 1282.0, 2331.0, 298.0, 59.0 | patient_name split into name components (requested) |
| Name split | 16.0 | transcription | MONTEMAR, ALDWIN | MONTEMAR , | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | first_name / FORM_SECTION @ 1583, 2331, 197, 59 “ALDWIN” | patient_name split into name components (requested) |
| Additions | 23.0 | added box | — | logo / LOGO @ 1555, 695, 180, 175 “” | printed Antipolo City Hospital System emblem at the right of the letterhead was not annotated |

### med_a_026.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 27 boxes refitted as 4-point polygons (rotation -1.50° to -0.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 2.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | hospital_stamp | logo | box covers the printed MediCard logo, not a stamp impression |
| Visual corrections | 2.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 14.0 | label_name | diagnosis | purpose | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 14.0 | transcription | Dx9708 - DIABETES MELLITUS TYPE 2 | ENDOCRINE CLEARANCE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | label_name | diagnosis | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | transcription | 2 WITH UNSPECIFIED COMPLICATIONS - Type 2 DM, non-insulin requiring, uncontrolled (but improved) - Dyslipidemia | IM-Endocrine wise, no absolute contraindications to planned vitrectomy. Advised to hold oral hypoglycemic agents on day of surgery if patient will not have oral / food intake | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | label_name | purpose | remarks | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | transcription | : ENDOCRINE CLEARANCE | This certification is issued upon the request of the patient for whatever purpose it may serve except medico legal. | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | label_name | remarks | doctor_signature | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | box_type | FORM_SECTION | SIGNATURE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 17.0 | transcription | IM-Endocrine wise, no absolute contraindications to planned vitrectomy. Advised to hold oral hypoglycemic agents on day of surgery if patient will not have oral / food intake |  | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | label_name | remarks | doctor_name | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 18.0 | transcription | This certification is issued upon the request of the patient for whatever purpose it may serve except medico legal. | LOU ERIKA M. RUBION, MD | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | label_name | doctor_signature | license_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | box_type | SIGNATURE | FORM_SECTION | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 19.0 | transcription |  | Lic. No: 123417 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | label_name | doctor_name | ptr_no | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 20.0 | transcription | LOU ERIKA M. RUBION, MD | PTR No: 33981569 | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | label_name | license_no | diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 21.0 | transcription | Lic. No: 123417 | Dx9708 - DIABETES MELLITUS TYPE | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | label_name | ptr_no | diagnosis | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Visual corrections | 22.0 | transcription | PTR No: 33981569 | 2 WITH UNSPECIFIED COMPLICATIONS - Type 2 DM, non-insulin requiring, uncontrolled (but improved) - Dyslipidemia | label/text were shifted onto the neighbouring box; reassigned to the content this box actually covers |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 10.0 | bbox [x,y,w,h] | 385.0, 1417.0, 338.0, 53.0 | 385.0, 1417.0, 115.0, 53.0 | patient_name split into name components (requested) |
| Name split | 10.0 | transcription | CELSO M. KATIGBAK | CELSO | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | middle_initial / FORM_SECTION @ 500, 1417, 45, 53 “M.” | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | surname / FORM_SECTION @ 545, 1417, 178, 53 “KATIGBAK” | patient_name split into name components (requested) |
| Additions | 25.0 | added box | — | remarks / FORM_SECTION @ 209, 1838, 600, 54 “Recommended bed rest for N/A days.” | printed recommendation line was not annotated |
| Additions | 26.0 | added box | — | remarks / FORM_SECTION @ 127, 2072, 654, 62 “Continue meds for now - see prescription” | printed recommendation line was not annotated |
| Additions | 27.0 | added box | — | remarks / FORM_SECTION @ 136, 2369, 494, 65 “FF up April 2026 with new labs” | printed recommendation line was not annotated |

### med_a_027.jpg

Repairs: relative_path ×1, image_name ×1

Geometry: 24 boxes refitted as 4-point polygons (rotation -1.00° to 2.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 3.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 16.0 | removed box | purpose FORM_SECTION [519.0,2616.0,653.0,463.0] (annotation_id 3989) | — | duplicate box_id: near-identical twin of DET_med_p_027_16 with no transcription row; the transcription-paired row is kept (approved) |
| Visual corrections | 1.0 | label_name | issuing_authority | hospital_name | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 1.0 | transcription | Republic of the Philippines | De Los Santos Medical Center | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | label_name | hospital_name | address | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | transcription | ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | 201 E. Rodriguez Sr. Blvd. Quezon City | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | label_name | hospital_stamp | contact_no | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | box_type | STAMP_OR_SEAL | FORM_SECTION | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | transcription |  | Tel No: 889-DLSMC (889-35762) | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | label_name | address | document_title | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | transcription | #224 Sumulong Highway Brgy Mambugan, Antipolo City | MEDICAL CERTIFICATE | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 5.0 | label_name | contact_no | patient_name | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 5.0 | transcription | achsmambugan@yahoo.com | ARISTEO M. TOVILLO | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 6.0 | label_name | contact_no | age | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 6.0 | transcription | (8)687-1118-19 | 76 | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 7.0 | label_name | document_title | sex | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 7.0 | transcription | MEDICAL CERTIFICATE | MALE | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 8.0 | label_name | date_issue | nationality | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 8.0 | transcription | APRIL 16, 2026 | FILIPINO | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 9.0 | label_name | patient_name | address | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 9.0 | transcription | MONTEMAR, ALDWIN | 338 S. VELOSO STREET SALAPAN, SAN JUAN CITY, METRO MANILA PHILIPPINES 1500 | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | label_name | address | occupation | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | transcription | ANTIPOLO CITY | NONE | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | label_name | date_issue | family_member_name | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | transcription | APRIL 16, 2026 | CARMELITA TOVILLO | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | label_name | age | hospital_name | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | transcription | 55 | DE LOS SANTOS MEDICAL CENTER | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 13.0 | label_name | diagnosis | admission_date | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 13.0 | transcription | CHRONIC KIDNEY DISEASE | 07/01/2026 | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | label_name | remarks | discharge_date | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | transcription | ADVISED | 07/03/2026 | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | label_name | patient_name | diagnosis | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | transcription | MONTEMAR, ALDWIN | I10.9 - ESSENTIAL HYPERTENSION; MALIGNANT HYPERTENSION; I10.1 - HYPERTENSION STAGE II; E11.9 - NON-INSULIN-DEPENDENT DIABETES MELLITUS WITHOUT COMPLICATIONS; | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 17.0 | label_name | hospital_stamp | signatory_sign | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 17.0 | box_type | STAMP_OR_SEAL | SIGNATURE | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | label_name | date_issue | signatory_name | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | box_type | HANDWRITTEN_ENTRY | STAMP_OR_SEAL | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | transcription | 4/23/26 | Nena B. Sumagaysay / Medical Records Staff | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | label_name | signatory_name | doctor_signature | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | box_type | FORM_SECTION | SIGNATURE | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | transcription | Records Clerk |  | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | transcription | RENEE MARI C. GULA, MD / NEPHROLOGIST / LIC # 127596 | TEODORO BASAS RAMOS | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 21.0 | label_name | doctor_signature | license_no | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 21.0 | box_type | SIGNATURE | FORM_SECTION | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 21.0 | transcription |  | PRC No. : 0074678 | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 22.0 | label_name | remarks | date_issue | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Visual corrections | 22.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | labels/text described a different document (Antipolo City Hospital, patient MONTEMAR - they belong to med_a_025, whose own labels were the ones for this image); the image is the De Los Santos Medical Center certificate for ARISTEO M. TOVILLO, so each box is relabelled to the content it covers |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 5.0 | bbox [x,y,w,h] | 1074.0, 1169.0, 449.0, 68.0 | 1074.0, 1169.0, 190.0, 68.0 | patient_name split into name components (requested) |
| Name split | 5.0 | transcription | ARISTEO M. TOVILLO | ARISTEO | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | middle_initial / FORM_SECTION @ 1264, 1169, 46, 68 “M.” | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | surname / FORM_SECTION @ 1312, 1169, 211, 68 “TOVILLO” | patient_name split into name components (requested) |

### med_a_028.jpg

Repairs: image_name ×1

Geometry: 15 boxes refitted as 4-point polygons (rotation -12.00° to -9.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 1.0 | label_name | hospital_name | doctor_name | header holds the physician's name and specialty ('BELY UY MENEZ, MD / INTERNAL MEDICINE'), not a hospital name (same as med_a_001 b2) |
| Visual corrections | 13.0 | label_name | signatory_name | patient_signature | cursive 'Araceli B. Cruz' is the patient's signature, not a signatory name (same as med_a_001 b13) |
| Visual corrections | 13.0 | box_type | HANDWRITTEN_ENTRY | SIGNATURE | follows relabel to patient_signature |
| Visual corrections | 11.0 | label_name | procedure | findings_or_diagnosis | box covers the handwritten '(+) poor vision bilateral' note, not a procedure |
| Visual corrections | 11.0 | transcription | Cataract procedure under Nine II | (+) poor vision bilateral | text did not match the box; the box covers the '(+) poor vision bilateral' note |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 1493.0, 1845.0, 1504.0, 467.0 | 1580.0, 2110.0, 525.0, 175.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | ARACELI BARROSA CRUZ | ARACELI | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 2150, 2020, 470, 200 “BARROSA” | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 2690, 1940, 305, 175 “CRUZ” | patient_name split into name components (requested) |

### med_a_029.jpeg

Repairs: image_name ×1

Geometry: 30 boxes refitted as 4-point polygons (rotation -0.50° to 2.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 2.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | hospital_stamp | logo | box covers the printed Sta. Rosa Hospital and Medical Center logo, not a stamp impression |
| Visual corrections | 2.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 3.0 | label_name | doctor_name | designation | 'Internal Medicine' is the physician's specialty line, not a doctor name (same as med_a_002 b2) |
| Visual corrections | 13.0 | bbox [x,y,w,h] | 2786.0, 5754.0, 3072.0, 368.0 | 2786.0, 5754.0, 3072.0, 190.0 | box covered both the Laboratory Results and Assessment lines; resized to the Laboratory Results line (Assessment has its own box b14) |
| Visual corrections | 13.0 | transcription | 12LECG - INC RBBB , CHEST (N) FBS 6.19 CBC (N) | 12LECG - INC RBBB, CHEST (N) FBS 6.19 CBC (N) | normalised spacing to match med_a_002 |
| Visual corrections | 16.0 | label_name | charity_classification | remarks | 'MODERATE' is the surgical risk class in the Disposition line, not a charity classification (same as med_a_002) |
| Visual corrections | 17.0 | label_name | charity_classification | remarks | '< 5%' is the morbidity/mortality figure, not a charity classification (same as med_a_002) |
| Visual corrections | 21.0 | label_name | doctor_signature | doctor_name | box covers the physician's rubber-stamped name and license (signature b23 is drawn over it) |
| Visual corrections | 21.0 | box_type | SIGNATURE | STAMP_OR_SEAL | follows relabel to doctor_name |
| Visual corrections | 21.0 | transcription |  | Ma. Glenda P. Guinto, M.D. / License No. 110914 | stamped name and license text (same as med_a_002 b20) |
| Visual corrections | 22.0 | bbox [x,y,w,h] | 4445.0, 7496.0, 1022.0, 292.0 | 4530.0, 7635.0, 710.0, 85.0 | box covered the printed name and license lines; resized to the license line |
| Visual corrections | 22.0 | transcription | Ma. Glenda Paras-Guinto M.D.\nLicense No: 110914 | License No: 110914 | box covers the printed license line |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 8.0 | bbox [x,y,w,h] | 2209.0, 4634.0, 3444.0, 409.0 | 2209.0, 4640.0, 300.0, 200.0 | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 8.0 | transcription | MIEL V BOQUILA 50/M FROM SAN LORENZO STA ROSA LAGUNA | MIEL | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 24.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 2550, 4640, 130, 200 “V” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 25.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 2830, 4640, 535, 200 “BOQUILA” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 26.0 | added box | — | age / HANDWRITTEN_ENTRY @ 3460, 4640, 160, 200 “50” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 27.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 3690, 4640, 150, 200 “M” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Name split | 28.0 | added box | — | address / HANDWRITTEN_ENTRY @ 4330, 4640, 1320, 200 “SAN LORENZO STA ROSA” | patient_name split into name components (requested); box also held age/sex ('50/M') and address; these were split into their own boxes ('FROM' excluded; 'LAGUNA' and the PMHx line below are outside the new boxes) |
| Additions | 29.0 | added box | — | doctor_name / FORM_SECTION @ 4440, 7505, 1075, 85 “Ma. Glenda Paras-Guinto M.D.” | printed physician name above the license line was not annotated |
| Additions | 30.0 | added box | — | logo / LOGO @ 5035, 2060, 665, 505 “” | First Cabuyao Hospital and Medical Center logo was not annotated |

### med_a_030.jpg

Repairs: image_name ×1

Geometry: 15 boxes refitted as 4-point polygons (rotation 1.75° to 8.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Name split | 1.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1322.0, 1254.0, 592.0, 120.0 | 1322.0, 1254.0, 250.0, 120.0 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | Santiago, Berneenel | Santiago | patient_name split into name components (requested) |
| Name split | 14.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1610, 1254, 304, 120 “Berneenel” | patient_name split into name components (requested) |
| Additions | 15.0 | added box | — | logo / LOGO @ 245, 195, 420, 180 “” | OFPHIL eye logo was not annotated |
| Additions | 16.0 | added box | — | designation / FORM_SECTION @ 424, 2223, 498, 85 “Attending Ophthalmologist” | printed designation under the signature line was not annotated |

### med_a_031.jpeg

Repairs: image_name ×1

Geometry: 56 boxes refitted as 4-point polygons (rotation -2.50° to 1.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 10.0 | label_name | medical_expenses | findings_or_diagnosis | boxes hold laboratory results (values and reference ranges), not expenses; mapped to 'findings_or_diagnosis' (approved) |
| Remap classes | 11.0 | label_name | medical_expenses | findings_or_diagnosis | boxes hold laboratory results (values and reference ranges), not expenses; mapped to 'findings_or_diagnosis' (approved) |
| Remap classes | 12.0 | label_name | medical_expenses | findings_or_diagnosis | boxes hold laboratory results (values and reference ranges), not expenses; mapped to 'findings_or_diagnosis' (approved) |
| Remap classes | 13.0 | label_name | medical_expenses | findings_or_diagnosis | boxes hold laboratory results (values and reference ranges), not expenses; mapped to 'findings_or_diagnosis' (approved) |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title; 'designation' is the official class |
| Box types | 21.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 22.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 10.0 | label_name | findings_or_diagnosis | doctor_signature | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | box_type | FORM_SECTION | SIGNATURE | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 10.0 | transcription | 96 |  | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | label_name | findings_or_diagnosis | signatory_name | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 11.0 | transcription | 75 - 115 mg/dL | ANGELITO D. BALSADO JR, RMT / PRC LIC#0046404 | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | label_name | findings_or_diagnosis | designation | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 12.0 | transcription | 5.33 | MEDICAL TECHNOLOGIST | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | label_name | findings_or_diagnosis | signatory_name | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 13.0 | transcription | 4.16 - 6.38 mmol/L | ANGELICA H. REYES, RMT / PRC LIC#0081082 | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | label_name | signatory_name | designation | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 15.0 | transcription | ANGELICA H. REYES, RMT | MEDICAL TECHNOLOGIST | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 16.0 | transcription | FRANCISCO PAULO V. ARCILLA JR,MD,FPSP | FRANCISCO PAULO V. ARCILLA JR,MD,FPSP / PRC LIC#0877087 | label/text were shifted from the lab-result rows onto the signature-block boxes; reassigned to the content this box actually covers |
| Visual corrections | 3.0 | transcription | CLINICAL CHEMISTRY SECTION | CLINICAL CHEMISTRY | box covers the large title 'CLINICAL CHEMISTRY'; 'CLINICAL CHEMISTRY SECTION' is the smaller header line (same as med_a_004) |
| Visual corrections | 23.0 | transcription | CLINICAL CHEMISTRY SECTION | CLINICAL CHEMISTRY | box covers the large title 'CLINICAL CHEMISTRY'; 'CLINICAL CHEMISTRY SECTION' is the smaller header line (same as med_a_004) |
| Visual corrections | 7.0 | label_name | address | remarks | 'OPD' is the value of the 'Bed no.' field (outpatient), not an address (same as med_a_004) |
| Visual corrections | 26.0 | label_name | address | remarks | 'OPD' is the value of the 'Bed no.' field (outpatient), not an address (same as med_a_004) |
| Visual corrections | 21.0 | label_name | hospital_stamp | logo | box covers the printed SJMC hospital logo in the header, not a stamp impression (same as med_a_004) |
| Visual corrections | 21.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 22.0 | label_name | hospital_stamp | logo | box covers the printed SJMC hospital logo in the header, not a stamp impression (same as med_a_004) |
| Visual corrections | 22.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 32.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 33.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 34.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 35.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 36.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 37.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 38.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 43.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 44.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 45.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 46.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 47.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 48.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Visual corrections | 49.0 | label_name | procedure | findings_or_diagnosis | lab result row (test, result, reference range) is a finding, not a procedure (same as med_a_004) |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 1574.0, 1361.0, 1642.0, 244.0 | 1574.0, 1361.0, 525.0, 244.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | VERDEJO, RAQUEL DOLLESCO | VERDEJO, | patient_name split into name components (requested) |
| Name split | 51.0 | added box | — | first_name / FORM_SECTION @ 2120, 1361, 495, 244 “RAQUEL” | patient_name split into name components (requested) |
| Name split | 52.0 | added box | — | middle_name / FORM_SECTION @ 2630, 1361, 586, 244 “DOLLESCO” | patient_name split into name components (requested) |
| Name split | 24.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 24.0 | bbox [x,y,w,h] | 1388.0, 6411.0, 1653.0, 186.0 | 1388.0, 6411.0, 515.0, 186.0 | patient_name split into name components (requested) |
| Name split | 24.0 | transcription | VERDEJO, RAQUEL DOLLESCO | VERDEJO, | patient_name split into name components (requested) |
| Name split | 53.0 | added box | — | first_name / FORM_SECTION @ 1920, 6411, 495, 186 “RAQUEL” | patient_name split into name components (requested) |
| Name split | 54.0 | added box | — | middle_name / FORM_SECTION @ 2425, 6411, 616, 186 “DOLLESCO” | patient_name split into name components (requested) |
| Additions | 55.0 | added box | — | logo / LOGO @ 5045, 710, 295, 435 “” | printed figure logo at the right of the first header was not annotated |
| Additions | 56.0 | added box | — | logo / LOGO @ 4795, 5745, 295, 425 “” | printed figure logo at the right of the second header was not annotated |

### med_a_032.jpeg

Repairs: image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -0.50° to 1.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 8.0 | label_name | date_issue | remarks | box covers the circled option 'examined/treated' in the printed sentence, not a date (same as med_a_005) |
| Visual corrections | 8.0 | box_type | FORM_SECTION | CHECKMARK_OR_CHECKBOX | follows relabel to remarks |
| Visual corrections | 8.0 | transcription | was examined/treated by the | examined/treated | box covers the circled option |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 4.0 | bbox [x,y,w,h] | 1821.0, 1627.0, 1586.0, 349.0 | 1821.0, 1650.0, 580.0, 320.0 | patient_name split into name components (requested) |
| Name split | 4.0 | transcription | Edgardo P. Marilao | Edgardo | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 2540, 1650, 120, 320 “P.” | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 2840, 1650, 567, 320 “Marilao” | patient_name split into name components (requested) |

### med_a_033.jpeg

Repairs: image_name ×1

Geometry: 19 boxes refitted as 4-point polygons (rotation -5.25° to 0.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 2.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | hospital_stamp | logo | box covers a printed emblem in the letterhead (San Juan health department seal), not a stamp impression (same as med_a_006) |
| Visual corrections | 2.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 5.0 | bbox [x,y,w,h] | 2419.0, 3999.0, 1098.0, 215.0 | 2419.0, 3999.0, 465.0, 215.0 | patient_name split into name components (requested) |
| Name split | 5.0 | transcription | BALUYOT, ERLINDA A. | BALUYOT, | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 2920, 3999, 440, 215 “ERLINDA” | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 3410, 3999, 107, 215 “A.” | patient_name split into name components (requested) |
| Additions | 19.0 | added box | — | logo / LOGO @ 4495, 2115, 710, 750 “” | printed Barangay Balong-Bato seal at the right of the letterhead was not annotated |

### med_a_034.jpg

Repairs: image_name ×1

Geometry: 24 boxes refitted as 4-point polygons (rotation -5.75° to 0.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 3.0 | label_name | patient_name | clinic_no | box covers the 'Patient ID No.' value (a hospital record number), not a patient name (same as med_a_007) |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 5.0 | bbox [x,y,w,h] | 820.0, 1199.0, 712.0, 108.0 | 820.0, 1199.0, 200.0, 108.0 | patient_name split into name components (requested) |
| Name split | 5.0 | transcription | Falcon, Francisca Francia | Falcon, | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1030, 1199, 270, 108 “Francisca” | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 1300, 1199, 232, 108 “Francia” | patient_name split into name components (requested) |
| Additions | 20.0 | added box | — | patient_signature / SIGNATURE @ 1945, 1118, 475, 122 “” | margin signature 'Francisca Falcon' (patient) was not annotated (same as med_a_007 b23-25) |
| Additions | 21.0 | added box | — | patient_signature / SIGNATURE @ 1955, 1618, 500, 108 “” | margin signature 'Francisca Falcon' (patient) was not annotated (same as med_a_007 b23-25) |
| Additions | 22.0 | added box | — | patient_signature / SIGNATURE @ 2015, 2192, 450, 112 “” | margin signature 'Francisca Falcon' (patient) was not annotated (same as med_a_007 b23-25) |
| Additions | 23.0 | added box | — | patient_signature / SIGNATURE @ 1600, 2425, 192, 88 “” | patient's signature on the 'Received by' line of the records stamp was not annotated (same as med_a_007 b19) |
| Additions | 24.0 | added box | — | logo / LOGO @ 418, 548, 65, 75 “” | printed Rizal Medical Center logo was not annotated |

### med_a_035.jpg

Repairs: image_name ×1

Geometry: 32 boxes refitted as 4-point polygons (rotation -1.25° to 0.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 27.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 1.0 | label_name | hospital_name | logo | 'nephroplus' is the company logo, not a hospital name line (same as med_a_008) |
| Visual corrections | 1.0 | box_type | FORM_SECTION | LOGO | follows relabel to logo |
| Visual corrections | 6.0 | label_name | address | contact_no | box holds the e-mail address (same email -> contact_no mapping as the remap step) |
| Name split | 8.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 8.0 | bbox [x,y,w,h] | 336.0, 687.0, 406.0, 35.0 | 336.0, 687.0, 148.0, 35.0 | patient_name split into name components (requested) |
| Name split | 8.0 | transcription | EVANGELISTA, EDGAR SUMALJAG | EVANGELISTA, | patient_name split into name components (requested) |
| Name split | 30.0 | added box | — | first_name / FORM_SECTION @ 482, 687, 70, 35 “EDGAR” | patient_name split into name components (requested) |
| Name split | 31.0 | added box | — | middle_name / FORM_SECTION @ 553, 687, 189, 35 “SUMALJAG” | patient_name split into name components (requested) |
| Name split | 23.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Name split | 24.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 24.0 | bbox [x,y,w,h] | 104.0, 1429.0, 220.0, 27.0 | 104.0, 1429.0, 90.0, 27.0 | patient_name split into name components (requested) |
| Name split | 24.0 | transcription | EDGAR SUMALJAG | EDGAR | patient_name split into name components (requested) |
| Name split | 32.0 | added box | — | middle_name / FORM_SECTION @ 194, 1429, 130, 27 “SUMALJAG” | patient_name split into name components (requested) |
| Label swap | 11.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 12.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 13.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 14.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 15.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 16.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 17.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 18.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 19.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 20.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |
| Label swap | 21.0 | label_name | dosage_instructions | medication_name | drug line (name, strength, frequency, quantity) in the 'currently maintained with the following medications' list; medication_name per the 054-100 convention, not dosage_instructions |

### med_a_036.jpeg

Repairs: image_name ×1

Geometry: 28 boxes refitted as 4-point polygons (rotation -1.25° to 6.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 3.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 4.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 3.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression (same as med_a_009) |
| Visual corrections | 3.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 4.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression (same as med_a_009) |
| Visual corrections | 4.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 14.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression (same as med_a_009) |
| Visual corrections | 14.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 15.0 | label_name | hospital_stamp | logo | box covers the printed Pasig City seal in the letterhead, not a stamp impression (same as med_a_009) |
| Visual corrections | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 12.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | box covers the doctor's inked name/licence stamp (same as med_a_009) |
| Visual corrections | 25.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | box covers the doctor's inked name/licence stamp (same as med_a_009) |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 5.0 | bbox [x,y,w,h] | 2574.0, 1524.0, 1803.0, 313.0 | 2574.0, 1524.0, 1180.0, 313.0 | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 5.0 | transcription | EZEKIEL LLOYD C. PAGA | EZEKIEL LLOYD | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 3800, 1524, 180, 313 “C.” | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 28.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 4020, 1524, 357, 313 “PAGA” | patient_name split into name components (requested); 'EZEKIEL LLOYD' is a two-word given name |
| Name split | 18.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 18.0 | bbox [x,y,w,h] | 2656.0, 5043.0, 1234.0, 198.0 | 2656.0, 5043.0, 520.0, 198.0 | patient_name split into name components (requested) |
| Name split | 18.0 | transcription | FROILAN J. PAGA | FROILAN | patient_name split into name components (requested) |
| Name split | 29.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 3300, 5043, 220, 198 “J.” | patient_name split into name components (requested) |
| Name split | 30.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 3560, 5043, 330, 198 “PAGA” | patient_name split into name components (requested) |
| Label swap | 10.0 | label_name | dosage_instructions | medication_name | bare drug name(s) with no dose or directions; medication_name, not dosage_instructions |
| Label swap | 23.0 | label_name | dosage_instructions | medication_name | bare drug name(s) with no dose or directions; medication_name, not dosage_instructions |

### med_a_037.jpg

Repairs: image_name ×1

Geometry: 20 boxes refitted as 4-point polygons (rotation -1.50° to 0.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 10.0 | transcription | 03-12-24 - 2025 | 03-24-2025 | handwritten date reads 03-24-2025 (year overwritten); previous text '03-12-24 - 2025' did not match the image (same as med_a_010) |
| Name split | 6.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 6.0 | bbox [x,y,w,h] | 1438.0, 1142.0, 529.0, 122.0 | 1438.0, 1142.0, 262.0, 122.0 | patient_name split into name components (requested) |
| Name split | 6.0 | transcription | JOCELYN CUENCA | JOCELYN | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1712, 1142, 255, 122 “CUENCA” | patient_name split into name components (requested) |
| Name split | 14.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component; honorific 'MRS.' kept in the text as written |
| Additions | 20.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 632, 2634, 1034, 240 “COLOR DOPPLER STUDY / Mitral Regurgitation, Moderate to Severe / Tricuspid Regurgitation, Mild / Pulmonic Regurgitation, Mild / Normal mitral inflow pattern and mitral annular e' velocities” | printed Color Doppler study findings at the bottom of the page were not annotated (same as med_a_010) |

### med_a_038.jpeg

Repairs: image_name ×1

Geometry: 27 boxes refitted as 4-point polygons (rotation -8.75° to -3.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 6.0 | label_name | patient_name | clinic_no | box covers the 'Hospital No.' value (a hospital record number), not a patient name (same as med_a_011) |
| Visual corrections | 6.0 | transcription | 600714 | 868714 | printed Hospital No. reads 868714 (same document as med_a_011) |
| Visual corrections | 5.0 | transcription | MC-192-04-2025 | MC-132-04-2025 | printed Certificate No. reads MC-132-04-2025 (same document as med_a_011) |
| Visual corrections | 8.0 | label_name | hospital_stamp | logo | box covers the printed RITM seal in the letterhead, not a stamp impression |
| Visual corrections | 8.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 718.0, 1095.0, 306.0, 63.0 | 718.0, 1095.0, 125.0, 63.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | JULIUS R. PUNO | JULIUS | patient_name split into name components (requested) |
| Name split | 25.0 | added box | — | middle_initial / FORM_SECTION @ 843, 1095, 40, 63 “R.” | patient_name split into name components (requested) |
| Name split | 26.0 | added box | — | surname / FORM_SECTION @ 884, 1095, 140, 63 “PUNO” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 581.0, 1838.0, 265.0, 63.0 | 581.0, 1838.0, 118.0, 63.0 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | JULIUS R. PUNO | JULIUS | patient_name split into name components (requested) |
| Name split | 27.0 | added box | — | middle_initial / FORM_SECTION @ 699, 1838, 22, 63 “R.” | patient_name split into name components (requested) |
| Name split | 28.0 | added box | — | surname / FORM_SECTION @ 722, 1838, 124, 63 “PUNO” | patient_name split into name components (requested) |

### med_a_039.jpg

Repairs: image_name ×1

Geometry: 19 boxes refitted as 4-point polygons (rotation -3.51° to -2.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 2.0 | label_name | doctor_name | designation | 'Internal Medicine - Endocrinology' is the doctor's specialty, not a name (same as med_a_012) |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 8.0 | bbox [x,y,w,h] | 901.0, 739.0, 287.0, 77.0 | 901.0, 739.0, 120.0, 77.0 | patient_name split into name components (requested) |
| Name split | 8.0 | transcription | Roger Antonio | Roger | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1040, 739, 148, 77 “Antonio” | patient_name split into name components (requested) |
| Additions | 18.0 | added box | — | logo / LOGO @ 522, 330, 46, 46 “” | printed Chinese General Hospital logo was not annotated |
| Additions | 19.0 | added box | — | logo / LOGO @ 1135, 298, 45, 42 “” | printed JDMH logo was not annotated |

### med_a_040.jpg

Repairs: image_name ×1

Geometry: 18 boxes refitted as 4-point polygons (rotation -5.50° to 0.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 3.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 3.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal in the letterhead, not a stamp impression (same as med_a_013) |
| Visual corrections | 3.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 6.0 | label_name | address | contact_no | box holds the Gmail address (same email -> contact_no mapping as the remap step) |
| Name split | 10.0 | label_name | patient_name | surname | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |
| Name split | 10.0 | bbox [x,y,w,h] | 712.0, 715.0, 409.0, 53.0 | 712.0, 715.0, 125.0, 53.0 | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |
| Name split | 10.0 | transcription | Dañeles , Sonny Roberto | Da�eles , | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 880, 715, 241, 53 “Sonny Roberto” | patient_name split into name components (requested); 'Sonny Roberto' kept together as the given name |

### med_a_041.jpg

Repairs: image_name ×1

Geometry: 16 boxes refitted as 4-point polygons (rotation 7.25° to 8.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 2.0 | label_name | doctor_name | designation | 'ADULT CARDIOLOGY AND ELECTROPHYSIOLOGY' is the doctor's specialty, not a name (same as med_a_014) |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 5.0 | bbox [x,y,w,h] | 323.0, 384.0, 200.0, 59.0 | 323.0, 384.0, 100.0, 59.0 | patient_name split into name components (requested) |
| Name split | 5.0 | transcription | Edgardo Balaoro | Edgardo | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | surname / FORM_SECTION @ 424, 384, 99, 59 “Balaoro” | patient_name split into name components (requested) |

### med_a_042.jpg

Repairs: image_name ×1

Geometry: 22 boxes refitted as 4-point polygons (rotation -3.25° to 3.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 3.0 | label_name | patient_name | clinic_no | box covers the 'Patient ID No.' value (a hospital record number), not a patient name (same as med_a_015) |
| Visual corrections | 14.0 | transcription | Fit up on July 8, 2024 | Fit up on July 8, 2025 | handwritten year reads 2025, not 2024 |
| Name split | 6.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 6.0 | bbox [x,y,w,h] | 755.0, 1057.0, 589.0, 99.0 | 755.0, 1057.0, 215.0, 99.0 | patient_name split into name components (requested) |
| Name split | 6.0 | transcription | Ramiro , Alvin Pico | Ramiro , | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1060, 1057, 125, 99 “Alvin” | patient_name split into name components (requested) |
| Name split | 21.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 1215, 1057, 129, 99 “Pico” | patient_name split into name components (requested) |
| Additions | 22.0 | added box | — | logo / LOGO @ 268, 172, 117, 128 “” | printed Rizal Medical Center logo was not annotated |

### med_a_043.jpg

Repairs: image_name ×1

Geometry: 26 boxes refitted as 4-point polygons (rotation 1.75° to 4.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 2.0 | label_name | doctor_name | designation | 'IM - PULMONOLOGY' is the doctor's specialty line, not a doctor name |
| Visual corrections | 3.0 | transcription | Veterans Memorial Medical Center / North Avenue, Diliman, Quezon City | Veterans Memorial Medical Center | box covers the hospital-name line; the street line has its own box b4 |
| Visual corrections | 16.0 | transcription | PATIENT IS ASYMPTOMATIC. CAR FINDINGS: NEGATIVE | PATIENT IS ASYMPTOMATIC. CXR FINDINGS DUE | text did not match the first Recommendation line (same reading as med_a_016 b17) |
| Visual corrections | 17.0 | transcription | NO PREVIOUS INFECTION. PATIENT IS STRATIFIED AS LOW RISK FOR PERIOPERATIVE CARDIOVASCULAR COMPLICATIONS. | TO PREVIOUS INFECTION. PATIENT IS STRATIFIED AS LOW RISK FOR | text did not match the second Recommendation line |
| Visual corrections | 18.0 | transcription | MAY GO AHEAD CONTEMPLATED PROCEDURE | HAVING CARDIOPULMONARY COMPLICATIONS. MAY GO AHEAD c | text did not match the third Recommendation line |
| Name split | 11.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 11.0 | bbox [x,y,w,h] | 1414.0, 725.0, 402.0, 111.0 | 1414.0, 725.0, 185.0, 111.0 | patient_name split into name components (requested) |
| Name split | 11.0 | transcription | ANTONIO AGUSTIN | ANTONIO | patient_name split into name components (requested) |
| Name split | 27.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1620, 725, 196, 111 “AGUSTIN” | patient_name split into name components (requested) |

### med_a_044.jpg

Repairs: image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -1.50° to 1.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Name split | 7.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 7.0 | bbox [x,y,w,h] | 1276.0, 675.0, 565.0, 129.0 | 1276.0, 675.0, 260.0, 129.0 | patient_name split into name components (requested) |
| Name split | 7.0 | transcription | Apolonio Rosalpa | Apolonio | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1600, 675, 241, 129 “Rosalpa” | patient_name split into name components (requested) |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 10.0 | bbox [x,y,w,h] | 1188.0, 1027.0, 1049.0, 100.0 | 1188.0, 1027.0, 250.0, 100.0 | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 10.0 | transcription | Apolonio Rosalpa, 69M with | Apolonio | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 21.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1555, 1027, 270, 100 “Rosalpa,” | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 22.0 | added box | — | age / HANDWRITTEN_ENTRY @ 1865, 1027, 62, 100 “69” | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |
| Name split | 23.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 1927, 1027, 58, 100 “M” | patient_name split into name components (requested); line also holds age/sex '69M', boxed separately |

### med_a_045.jpg

Repairs: image_name ×1

Geometry: 32 boxes refitted as 4-point polygons (rotation -1.00° to 0.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 26.0 | label_name | procedure | doctor_signature | box covers the physician's signature drawn over the Management line, not a procedure (same as med_a_018 b27) |
| Visual corrections | 26.0 | box_type | FORM_SECTION | SIGNATURE | follows relabel to doctor_signature |
| Visual corrections | 26.0 | transcription | VITRECTOMY |  | signature box carries no transcription |
| Name split | 8.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 8.0 | bbox [x,y,w,h] | 994.0, 992.0, 1167.0, 97.0 | 994.0, 992.0, 345.0, 97.0 | patient_name split into name components (requested) |
| Name split | 8.0 | transcription | ARALAR, ADORABLE PARALEJAS | ARALAR, | patient_name split into name components (requested) |
| Name split | 29.0 | added box | — | first_name / FORM_SECTION @ 1365, 992, 360, 97 “ADORABLE” | patient_name split into name components (requested) |
| Name split | 30.0 | added box | — | middle_name / FORM_SECTION @ 1745, 992, 416, 97 “PARALEJAS” | patient_name split into name components (requested) |
| Additions | 31.0 | added box | — | logo / LOGO @ 185, 258, 470, 215 “” | printed OFPHIL eye logo was not annotated |
| Additions | 32.0 | added box | — | remarks / FORM_SECTION @ 1023, 423, 892, 71 “*A non-stock, non-profit & PCNC Accredited*” | printed accreditation line under the header was not annotated (same as med_a_018 b2) |

### med_a_046.jpg

Repairs: image_name ×1

Geometry: 22 boxes refitted as 4-point polygons (rotation -0.25° to 5.50°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Visual corrections | 13.0 | label_name | medication_name | procedure | box covers the handwritten procedure in 'underwent ___ of the Both eyes', not a medication (same as med_a_019 b12) |
| Visual corrections | 13.0 | transcription | cyclopentolate eye drops | comprehensive eye exam | text did not match the box (same reading as med_a_019 b12) |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 3.0 | bbox [x,y,w,h] | 1225.0, 1083.0, 344.0, 113.0 | 1225.0, 1083.0, 180.0, 113.0 | patient_name split into name components (requested) |
| Name split | 3.0 | transcription | Atienza, Ramon | Atienza, | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1420, 1083, 149, 113 “Ramon” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 1722.0, 1946.0, 364.0, 133.0 | 1722.0, 1946.0, 195.0, 133.0 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | Atienza, Ramon | Atienza, | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1940, 1946, 146, 133 “Ramon” | patient_name split into name components (requested) |

### med_a_047.jpg

Repairs: image_name ×1

Geometry: 18 boxes refitted as 4-point polygons (rotation -2.00° to 3.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 1.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 1.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal in the letterhead, not a stamp impression (same as med_a_020/021) |
| Visual corrections | 1.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 862.0, 800.0, 226.0, 33.0 | 862.0, 800.0, 90.0, 33.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Edgar Clamoroso | Edgar | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 970, 800, 118, 33 “Clamoroso” | patient_name split into name components (requested) |

### med_a_048.jpg

Repairs: image_name ×1

Geometry: 18 boxes refitted as 4-point polygons (rotation 0.00° to 3.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 1.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 1.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal in the letterhead, not a stamp impression (same as med_a_020/021) |
| Visual corrections | 1.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 899.0, 764.0, 260.0, 40.0 | 899.0, 764.0, 95.0, 40.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Edgar Clamoroso | Edgar | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1015, 764, 144, 40 “Clamoroso” | patient_name split into name components (requested) |

### med_a_049.jpg

Repairs: image_name ×1

Geometry: 37 boxes refitted as 4-point polygons (rotation -5.25° to 2.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 2.0 | label_name | hospital_address | address | alias: 'address' is the official class (approved) |
| Remap classes | 6.0 | label_name | email | contact_no | email address is contact information; mapped to 'contact_no' (approved) |
| Remap classes | 13.0 | label_name | checkbox | remarks | no checkbox class; mapped to 'remarks' with box type CHECKMARK_OR_CHECKBOX (approved) |
| Remap classes | 15.0 | label_name | med_cert_signature | doctor_signature | alias: the certifying physician's signature; 'doctor_signature' is the official class |
| Remap classes | 19.0 | label_name | hospital_address | address | alias: 'address' is the official class (approved) |
| Remap classes | 22.0 | label_name | email | contact_no | email address is contact information; mapped to 'contact_no' (approved) |
| Remap classes | 29.0 | label_name | med_cert_signature | doctor_signature | alias: the certifying physician's signature; 'doctor_signature' is the official class |
| Remap classes | 32.0 | label_name | checkbox | remarks | no checkbox class; mapped to 'remarks' with box type CHECKMARK_OR_CHECKBOX (approved) |
| Remap classes | 33.0 | label_name | checkbox | remarks | no checkbox class; mapped to 'remarks' with box type CHECKMARK_OR_CHECKBOX (approved) |
| Remap classes | 35.0 | label_name | med_cert_signature | doctor_signature | alias: the certifying physician's signature; 'doctor_signature' is the official class |
| Box types | 3.0 | box_type | FORM_SECTION | LOGO | logo boxes use the LOGO box type |
| Box types | 17.0 | box_type | FORM_SECTION | LOGO | logo boxes use the LOGO box type |
| Visual corrections | 1.0 | label_name | hospital_name | logo | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 1.0 | box_type | FORM_SECTION | LOGO | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 1.0 | transcription | San Juan Medical Center |  | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | label_name | address | hospital_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | transcription | N. Domingo St., San Juan City | SAN JUAN MEDICAL CENTER | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | label_name | logo | hospital_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | box_type | LOGO | FORM_SECTION | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | transcription | SJMC | (Dr. Lorenzo M. Hocson Memorial Hospital) | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | label_name | contact_no | address | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | transcription | Tel. No. 8725-9764 * 8724-9247 * 8725-3765 * 8725-9412 | 71 N. Domingo St., Balong Bato, San Juan City | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 5.0 | transcription | 8725-3928 * 8725-4064 | 8725-9412/ 8725-3765/ 87254064 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 8.0 | transcription | 10/2/24 | 8/8/24 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 9.0 | transcription | Duran, Lorna | Bancayra, Julian | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | label_name | doctor_name | age | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | transcription | Dr. Adorable Wagen/ Fuentes | 64 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | label_name | diagnosis | sex | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | transcription | T2DM on insulin | m | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | label_name | remarks | doctor_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | transcription | No absolute contraindications to contemplated cataract surgery | Cassandra Joy P. Areglado, RMT, MD / Internal Medicine / Lic No: 0157182 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 13.0 | label_name | remarks | doctor_signature | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 13.0 | box_type | CHECKMARK_OR_CHECKBOX | SIGNATURE | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | label_name | doctor_name | diagnosis | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | transcription | Dr. Adorable Wagen/ Fuentes MD | CAD; HFrEF | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | label_name | doctor_signature | purpose | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | box_type | SIGNATURE | HANDWRITTEN_ENTRY | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | transcription |  | for medical & financial assistance | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 16.0 | label_name | license_no | remarks | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 16.0 | box_type | HANDWRITTEN_ENTRY | CHECKMARK_OR_CHECKBOX | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 16.0 | transcription | 121021 | Internal Medicine | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 17.0 | label_name | logo | doctor_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 17.0 | box_type | LOGO | FORM_SECTION | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 17.0 | transcription | SJMC | Cassandra Joy P. Areglado, RMT, MD / Internal Medicine / Lic No: 0157182 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | label_name | hospital_name | doctor_signature | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | box_type | FORM_SECTION | SIGNATURE | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 18.0 | transcription | San Juan Medical Center |  | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | label_name | address | logo | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | box_type | FORM_SECTION | LOGO | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | transcription | N. Domingo St., San Juan City |  | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | label_name | contact_no | hospital_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | transcription | Tel. No. 8725-9764 * 8724-9247 * 8725-3765 * 8725-9412 | SAN JUAN MEDICAL CENTER | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 21.0 | label_name | contact_no | address | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 21.0 | transcription | 8725-3928 * 8725-4064 | 71 N. Domingo St., Balong Bato, San Juan City | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 22.0 | transcription | Email: sanjuan.medicalcenter@yahoo.com | 8725-9412/ 8725-3765/ 87254064 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 23.0 | label_name | document_title | contact_no | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 23.0 | transcription | MEDICAL CERTIFICATE | Email: sanjuan.medicalcenter@yahoo.com | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 24.0 | label_name | date_issue | document_title | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 24.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 24.0 | transcription | 10/3/2024 | MEDICAL CERTIFICATE | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 25.0 | label_name | patient_name | date_issue | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 25.0 | transcription | DURAN, LORNA | 8/8/24 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 26.0 | label_name | doctor_name | patient_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 26.0 | transcription | Dr. De Leon | Bancayra, Julian | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 27.0 | label_name | diagnosis | age | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 27.0 | transcription | Neovascular glaucoma (to consider absolute eye), left eye | 64 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 28.0 | label_name | remarks | sex | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 28.0 | transcription | Stratified as intermediate risk in developing CP complications for eye surgery | m | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 29.0 | label_name | doctor_signature | doctor_name | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 29.0 | box_type | SIGNATURE | FORM_SECTION | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 29.0 | transcription |  | Cassandra Joy P. Areglado, RMT, MD / Internal Medicine / Lic No: 0157182 | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 30.0 | label_name | doctor_name | doctor_signature | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 30.0 | box_type | HANDWRITTEN_ENTRY | SIGNATURE | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 30.0 | transcription | DR. 80 |  | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 31.0 | label_name | doctor_name | diagnosis | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 31.0 | transcription | ANGELA E. DE LEON, MD | CAD; HFrEF | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 32.0 | label_name | remarks | purpose | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 32.0 | box_type | CHECKMARK_OR_CHECKBOX | HANDWRITTEN_ENTRY | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 32.0 | transcription |  | for medical & financial assistance | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 33.0 | transcription |  | Internal Medicine | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Visual corrections | 34.0 | box_type | HANDWRITTEN_ENTRY | STAMP_OR_SEAL | labels/text described a different document (San Juan Medical Center certificate for Duran, Lorna - they belong to med_a_050, whose own labels were the ones for this image); the image is the certificate for Bancayra, Julian (same document as med_a_023), so each box is relabelled to the content it covers |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 894.0, 582.0, 493.0, 133.0 | 894.0, 582.0, 235.0, 133.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Bancayra, Julian | Bancayra, | patient_name split into name components (requested) |
| Name split | 36.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1170, 582, 217, 133 “Julian” | patient_name split into name components (requested) |
| Name split | 26.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 26.0 | bbox [x,y,w,h] | 848.0, 2128.0, 457.0, 138.0 | 848.0, 2128.0, 232.0, 138.0 | patient_name split into name components (requested) |
| Name split | 26.0 | transcription | Bancayra, Julian | Bancayra, | patient_name split into name components (requested) |
| Name split | 37.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1110, 2128, 195, 138 “Julian” | patient_name split into name components (requested) |

### med_a_050.jpg

Repairs: image_name ×1

Geometry: 35 boxes refitted as 4-point polygons (rotation -1.75° to 0.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 3.0 | label_name | hospital_address | address | alias: 'address' is the official class (approved) |
| Remap classes | 6.0 | label_name | email | contact_no | email address is contact information; mapped to 'contact_no' (approved) |
| Remap classes | 13.0 | label_name | med_cert_signature | doctor_signature | alias: the certifying physician's signature; 'doctor_signature' is the official class |
| Remap classes | 15.0 | label_name | department | remarks | no class for a hospital department; mapped to 'remarks' (approved) |
| Remap classes | 16.0 | label_name | checkbox | remarks | no checkbox class; mapped to 'remarks' with box type CHECKMARK_OR_CHECKBOX (approved) |
| Remap classes | 20.0 | label_name | hospital_address | address | alias: 'address' is the official class (approved) |
| Remap classes | 22.0 | label_name | email | contact_no | email address is contact information; mapped to 'contact_no' (approved) |
| Remap classes | 30.0 | label_name | med_cert_signature | doctor_signature | alias: the certifying physician's signature; 'doctor_signature' is the official class |
| Remap classes | 32.0 | label_name | department | remarks | no class for a hospital department; mapped to 'remarks' (approved) |
| Remap classes | 33.0 | label_name | checkbox | remarks | no checkbox class; mapped to 'remarks' with box type CHECKMARK_OR_CHECKBOX (approved) |
| Box types | 5.0 | box_type | FORM_SECTION | LOGO | logo boxes use the LOGO box type |
| Box types | 18.0 | box_type | FORM_SECTION | LOGO | logo boxes use the LOGO box type |
| Visual corrections | 1.0 | transcription | SAN JUAN MEDICAL CENTER | San Juan Medical Center | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | label_name | hospital_name | address | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 2.0 | transcription | (Dr. Lorenzo M. Hocson Memorial Hospital) | N. Domingo St., San Juan City | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | label_name | address | contact_no | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 3.0 | transcription | 71 N. Domingo St., Balong Bato, San Juan City | Tel. No. 8725-9764 * 8724-9247 * 8725-3765 * 8725-9412 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 4.0 | transcription | 8725-9412/ 8725-3765/ 87254064 | 8725-3928 * 8725-4064 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 8.0 | transcription | 8/8/24 | 10/2/24 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 9.0 | transcription | Bancayra, Julian | Duran, Lorna | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 10.0 | transcription | Cassandra Joy P. Areglado, RMT, MD | Dr. Adorable Wagen/ Fuentes | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | label_name | age_sex | diagnosis | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 11.0 | transcription | 64/m | T2DM on insulin | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | label_name | diagnosis | remarks | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 12.0 | transcription | CAD; HFrEF | No absolute contraindications to contemplated cataract surgery | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | label_name | remarks | doctor_name | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 14.0 | transcription | for medical & financial assistance | Dr. Adorable Wagen/ Fuentes MD | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | label_name | remarks | license_no | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 15.0 | transcription | Internal Medicine | 121021 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 17.0 | transcription | SAN JUAN MEDICAL CENTER | San Juan Medical Center | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | label_name | hospital_name | address | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 19.0 | transcription | (Dr. Lorenzo M. Hocson Memorial Hospital) | N. Domingo St., San Juan City | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | label_name | address | contact_no | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 20.0 | transcription | 71 N. Domingo St., Balong Bato, San Juan City | Tel. No. 8725-9764 * 8724-9247 * 8725-3765 * 8725-9412 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 21.0 | transcription | 8725-9412/ 8725-3765/ 87254064 | 8725-3928 * 8725-4064 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 24.0 | transcription | 8/8/24 | 10/3/2024 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 25.0 | transcription | Bancayra, Julian | DURAN, LORNA | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 26.0 | transcription | Cassandra Joy P. Areglado, RMT, MD | 80 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 27.0 | label_name | age_sex | doctor_name | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 27.0 | transcription | 64/m | De Leon | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 28.0 | transcription | CAD; HFrEF | Neovascular glaucoma (to consider absolute eye), left eye | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 29.0 | transcription | for medical & financial assistance | Stratified as intermediate risk in developing CP complications for eye surgery | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 31.0 | transcription | Cassandra Joy P. Areglado, RMT, MD | DR. 80 | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 32.0 | label_name | remarks | doctor_name | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 32.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Visual corrections | 32.0 | transcription | Internal Medicine | ANGELA E. DE LEON, MD | labels/text described a different document (certificate for Bancayra, Julian - they belong to med_a_049); the image is the San Juan Medical Center certificate for Duran, Lorna (same document as med_a_022), so each box is relabelled to the content it covers |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 221.0, 240.0, 185.0, 30.0 | 221.0, 240.0, 90.0, 30.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | Duran, Lorna | Duran, | patient_name split into name components (requested) |
| Name split | 34.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 318, 240, 88, 30 “Lorna” | patient_name split into name components (requested) |
| Name split | 25.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 25.0 | bbox [x,y,w,h] | 216.0, 728.0, 155.0, 26.0 | 216.0, 728.0, 92.0, 26.0 | patient_name split into name components (requested) |
| Name split | 25.0 | transcription | DURAN, LORNA | DURAN, | patient_name split into name components (requested) |
| Name split | 35.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 306, 728, 65, 26 “LORNA” | patient_name split into name components (requested) |

### med_a_051.jpg

Repairs: image_name ×1

Geometry: 23 boxes refitted as 4-point polygons (rotation -0.75° to 5.25°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 3.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 3.0 | label_name | hospital_stamp | logo | box covers the printed City of Antipolo seal, not a stamp impression (same as med_a_024) |
| Visual corrections | 3.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 19.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | follows relabel to signatory_name |
| Visual corrections | 19.0 | transcription | Records Clerk | RENE MARI C. GULA, MD / NEPHROLOGIST / LIC # 127596 | text of the stamp (same as med_a_024 b19) |
| Visual corrections | 20.0 | label_name | doctor_name | doctor_signature | box covers the signature drawn over the stamp, not a printed name (same as med_a_024 b20) |
| Visual corrections | 20.0 | box_type | FORM_SECTION | SIGNATURE | follows relabel to doctor_signature |
| Visual corrections | 20.0 | transcription | RENEE MARI C. GULA, MD / NEPHROLOGIST / LIC # 127596 |  | signature box carries no transcription |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 9.0 | bbox [x,y,w,h] | 730.0, 743.0, 335.0, 34.0 | 730.0, 743.0, 205.0, 34.0 | patient_name split into name components (requested) |
| Name split | 9.0 | transcription | MONTEMAR, ALDWIN | MONTEMAR , | patient_name split into name components (requested) |
| Name split | 21.0 | added box | — | first_name / FORM_SECTION @ 938, 743, 127, 34 “ALDWIN” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 738.0, 1203.0, 324.0, 51.0 | 738.0, 1203.0, 206.0, 51.0 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | MONTEMAR, ALDWIN | MONTEMAR , | patient_name split into name components (requested) |
| Name split | 22.0 | added box | — | first_name / FORM_SECTION @ 945, 1203, 117, 51 “ALDWIN” | patient_name split into name components (requested) |
| Additions | 23.0 | added box | — | logo / LOGO @ 925, 182, 115, 100 “” | printed Antipolo City Hospital System emblem at the right of the letterhead was not annotated |

### med_a_052.jpg

Repairs: image_name ×1

Geometry: 25 boxes refitted as 4-point polygons (rotation -1.00° to 0.75°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 17.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 18.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 8.0 | label_name | remarks | nationality | 'FILIPINO' is the Citizenship field value; the class list has 'nationality' |
| Visual corrections | 10.0 | label_name | remarks | occupation | 'NONE' is the Occupation field value; the class list has 'occupation' |
| Visual corrections | 11.0 | box_type | TABLE_CELL | FORM_SECTION | printed field value on a form line, not a table cell (same as med_a_027 b11) |
| Visual corrections | 18.0 | label_name | hospital_stamp | signatory_sign | box covers the records staff's signature over the certified-true-copy stamp (same as med_a_027 b17) |
| Visual corrections | 18.0 | box_type | STAMP_OR_SEAL | SIGNATURE | follows relabel to signatory_sign |
| Visual corrections | 19.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | name and title are part of the rubber stamp (same as med_a_027 b18) |
| Visual corrections | 20.0 | transcription | 07/03/2026. | 07/03/2026 | trailing period is not in the image |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 5.0 | bbox [x,y,w,h] | 674.0, 392.0, 295.0, 64.0 | 674.0, 392.0, 126.0, 64.0 | patient_name split into name components (requested) |
| Name split | 5.0 | transcription | ARISTEO M. TOVILLO | ARISTEO | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | middle_initial / FORM_SECTION @ 800, 392, 27, 64 “M.” | patient_name split into name components (requested) |
| Name split | 25.0 | added box | — | surname / FORM_SECTION @ 828, 392, 141, 64 “TOVILLO” | patient_name split into name components (requested) |

### med_a_053.jpg

Repairs: image_name ×1

Geometry: 27 boxes refitted as 4-point polygons (rotation -0.25° to 1.00°).

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 2.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual corrections | 2.0 | label_name | hospital_stamp | logo | box covers the printed MediCard logo, not a stamp impression (same as med_a_026) |
| Visual corrections | 2.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual corrections | 14.0 | transcription | Dx9708 - DIABETES MELLITUS TYPE 2 | Dx9708 - DIABETES MELLITUS TYPE | box covers the end of line 1 only; the '2' starts line 2 (b15) (same as med_a_026) |
| Visual corrections | 16.0 | transcription | : ENDOCRINE CLEARANCE | ENDOCRINE CLEARANCE | box covers only the value; the colon belongs to the printed field label |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 10.0 | bbox [x,y,w,h] | 219.0, 636.0, 214.0, 44.0 | 219.0, 636.0, 62.0, 44.0 | patient_name split into name components (requested) |
| Name split | 10.0 | transcription | CELSO M. KATIGBAK | CELSO | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | middle_initial / FORM_SECTION @ 282, 636, 20, 44 “M.” | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | surname / FORM_SECTION @ 303, 636, 130, 44 “KATIGBAK” | patient_name split into name components (requested) |
| Additions | 25.0 | added box | — | remarks / FORM_SECTION @ 110, 905, 385, 45 “Recommended bed rest for N/A days.” | printed recommendation line was not annotated (same as med_a_026) |
| Additions | 26.0 | added box | — | remarks / FORM_SECTION @ 54, 1060, 415, 42 “Continue meds for now - see prescription” | printed recommendation line was not annotated (same as med_a_026) |
| Additions | 27.0 | added box | — | remarks / FORM_SECTION @ 55, 1252, 314, 36 “FF up April 2026 with new labs” | printed recommendation line was not annotated (same as med_a_026) |

### med_a_054.jpg

Full annotation: 13 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 13 boxes refitted as 4-point polygons (rotation -2.25° to 0.75°).


### med_a_055.jpg

Full annotation: 12 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 12 boxes refitted as 4-point polygons (rotation -3.00° to -0.25°).


### med_a_056.jpg

Full annotation: 31 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 27 boxes refitted as 4-point polygons (rotation -7.00° to -4.25°).


### med_a_057.jpg

Full annotation: 12 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 12 boxes refitted as 4-point polygons (rotation -1.50° to 2.75°).


### med_a_058.jpg

Full annotation: 21 boxes added; image-level row added (LOW_RESOLUTION, AUTHENTIC, VERIFIED).

Geometry: 21 boxes refitted as 4-point polygons (rotation -6.00° to 1.25°).


### med_a_059.jpg

Full annotation: 37 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 37 boxes refitted as 4-point polygons (rotation -6.00° to -1.25°).


### med_a_060.jpg

Full annotation: 20 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 20 boxes refitted as 4-point polygons (rotation -1.00° to 3.00°).


### med_a_061.jpg

Full annotation: 17 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 17 boxes refitted as 4-point polygons (rotation -3.50° to 0.25°).


### med_a_062.jpg

Full annotation: 19 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 19 boxes refitted as 4-point polygons (rotation -1.25° to 3.50°).


### med_a_063.jpg

Full annotation: 19 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 19 boxes refitted as 4-point polygons (rotation -4.25° to 1.00°).


### med_a_064.jpeg

Full annotation: 20 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 16 boxes refitted as 4-point polygons (rotation -16.86° to -14.03°).


### med_a_065.jpeg

Full annotation: 28 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 28 boxes refitted as 4-point polygons (rotation -1.00° to 7.00°).


### med_a_066.jpeg

Full annotation: 13 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 13 boxes refitted as 4-point polygons (rotation -2.25° to 5.00°).


### med_a_067.jpg

Full annotation: 29 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 29 boxes refitted as 4-point polygons (rotation -2.00° to 2.00°).


### med_a_068.jpg

Full annotation: 15 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 15 boxes refitted as 4-point polygons (rotation -3.00° to -0.50°).


### med_a_069.jpg

Full annotation: 27 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 27 boxes refitted as 4-point polygons (rotation -0.50° to 0.25°).


### med_a_070.jpeg

Full annotation: 35 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 35 boxes refitted as 4-point polygons (rotation -2.25° to 1.25°).


### med_a_071.jpeg

Full annotation: 26 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 25 boxes refitted as 4-point polygons (rotation -7.50° to 1.00°).


### med_a_072.jpg

Full annotation: 14 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 14 boxes refitted as 4-point polygons (rotation -3.50° to 0.00°).


### med_a_073.jpg

Full annotation: 14 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 14 boxes refitted as 4-point polygons (rotation -2.75° to 4.75°).


### med_a_074.jpg

Full annotation: 18 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 17 boxes refitted as 4-point polygons (rotation -9.00° to -0.25°).


### med_a_075.jpg

Full annotation: 21 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 21 boxes refitted as 4-point polygons (rotation -0.25° to 7.00°).


### med_a_076.jpg

Full annotation: 19 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 19 boxes refitted as 4-point polygons (rotation -1.25° to 3.50°).


### med_a_077.jpg

Full annotation: 19 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 19 boxes refitted as 4-point polygons (rotation -1.75° to 2.00°).


### med_a_078.jpg

Full annotation: 12 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 12 boxes refitted as 4-point polygons (rotation -3.25° to 0.00°).


### med_a_079.jpg

Full annotation: 17 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 17 boxes refitted as 4-point polygons (rotation -4.25° to -0.25°).


### med_a_080.jpg

Full annotation: 21 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 21 boxes refitted as 4-point polygons (rotation -9.50° to -1.50°).


### med_a_081.jpg

Full annotation: 25 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 25 boxes refitted as 4-point polygons (rotation -6.25° to 0.50°).


### med_a_082.jpg

Full annotation: 19 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 19 boxes refitted as 4-point polygons (rotation 1.00° to 6.25°).


### med_a_083.jpg

Full annotation: 20 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 20 boxes refitted as 4-point polygons (rotation -8.50° to -1.00°).


### med_a_084.jpg

Full annotation: 31 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 30 boxes refitted as 4-point polygons (rotation -9.00° to 3.00°).


### med_a_085.jpg

Full annotation: 15 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 15 boxes refitted as 4-point polygons (rotation 0.50° to 1.00°).


### med_a_086.jpg

Full annotation: 14 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 14 boxes refitted as 4-point polygons (rotation 0.00° to 7.00°).


### med_a_087.jpg

Full annotation: 20 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 20 boxes refitted as 4-point polygons (rotation -0.75° to 0.50°).


### med_a_088.jpg

Full annotation: 31 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 31 boxes refitted as 4-point polygons (rotation -5.50° to -0.25°).


### med_a_089.jpg

Full annotation: 16 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 16 boxes refitted as 4-point polygons (rotation -2.50° to -0.25°).


### med_a_090.jpg

Full annotation: 41 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 41 boxes refitted as 4-point polygons (rotation -4.50° to 1.50°).


### med_a_091.jpg

Full annotation: 16 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 16 boxes refitted as 4-point polygons (rotation -3.25° to 1.25°).


### med_a_092.jpg

Full annotation: 26 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 26 boxes refitted as 4-point polygons (rotation -4.00° to 0.75°).


### med_a_093.jpg

Full annotation: 16 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 16 boxes refitted as 4-point polygons (rotation -1.00° to 0.00°).


### med_a_094.jpg

Full annotation: 15 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 15 boxes refitted as 4-point polygons (rotation 0.00° to 2.00°).


### med_a_095.jpg

Full annotation: 28 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 25 boxes refitted as 4-point polygons (rotation -8.30° to -2.61°).


### med_a_096.jpg

Full annotation: 30 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 30 boxes refitted as 4-point polygons (rotation -2.25° to -0.75°).


### med_a_097.jpg

Full annotation: 21 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 19 boxes refitted as 4-point polygons (rotation -3.75° to -1.25°).


### med_a_098.jpg

Full annotation: 21 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 20 boxes refitted as 4-point polygons (rotation -2.00° to 1.50°).


### med_a_099.jpg

Full annotation: 38 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 38 boxes refitted as 4-point polygons (rotation -9.00° to 0.00°).


### med_a_100.jpg

Full annotation: 44 boxes added; image-level row added (CLEAR, AUTHENTIC, VERIFIED).

Geometry: 43 boxes refitted as 4-point polygons (rotation -4.00° to 4.50°).

