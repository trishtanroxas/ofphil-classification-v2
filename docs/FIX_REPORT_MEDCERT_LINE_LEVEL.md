# Fix Report: Medical Certificate Line-Level Annotations (med_f)

**Scope:** `med_f_001`–`med_f_100` (`data/raw/supporting document/physical/fake/medical_certificate/`), plus a geometry-format change to 24 `med_a` boxes (commit 880fa55).  
**Branch:** `fix/medcert-line-level-annotations` (baseline `0e91ece`).  
**Files changed:** `text_detection_annotations.csv`, `ocr_transcription_annotations.csv`, `image_quality_authenticity_annotations.csv` (only `med_f_` rows, plus the `med_a` geometry format), and `previews/med_f_*.jpg`. Rows of every other document type are identical to the baseline; this was checked after every batch.  
No image was deleted. The only rows deleted, each after explicit approval, are 14 empty duplicate boxes (see NEEDS_REVIEW, Deleted empty duplicates) and the 21 orphan rows of `med_f_030.png`, an image that is not on disk (10 detection, 10 transcription and 1 image-level row). Unsure cases were not guessed; they are listed under NEEDS_REVIEW.

## Commits

| Commit | Change |
|---|---|
| e9d1206 | Batch 1: line-level polygons for med_f_001–005 |
| 880fa55 | Store the remaining 24 `med_a` rectangles as axis-aligned 4-point polygons (positions unchanged) |
| 3319e3c | Batch 2: med_f_006–013 and 027–029 |
| acd254f | Batch 3: med_f_014–026 |
| 6a385fb | Batch 4: med_f_031–040 |
| 4b6d3a9 | Batch 5: med_f_030.jpg and med_f_041–050 |
| db30fe7 | Batch 6: med_f_051–060 |
| 62bbb0f | Batch 7: med_f_061–071 |
| 3262e8d | Batch 8: med_f_072–080 (no annotations before; annotated from the image) |
| b8616d8 | Batch 9: med_f_081–090 (no annotations before) |
| 2699198 | Batch 10: med_f_091–100 (no annotations before) |
| b519b78 | Split `patient_name` into surname / first_name / middle_initial or middle_name; all previews re-rendered against `0e91ece` |
| a2bb11e | Retype the two `STAMP` rows of the orphan `med_f_030.png` to `STAMP_OR_SEAL` |
| 5026ee4 | This report |
| e59a1a7 | Delete the 14 empty duplicate boxes (approved); previews and this report updated |
| (this commit) | Delete the orphan `med_f_030.png` rows (no image on disk; the image is `med_f_030.jpg`) and update this report |

Each batch commit adds before/after previews in `previews/med_f_<n>.jpg` (left: baseline `0e91ece`, right: final boxes with class names).

## Before and after

Counts over all `med_f_` rows of the three CSVs (the 100 images on disk; the before column also includes the orphan `med_f_030.png` rows, since deleted).

| Check | Before (`0e91ece`) | After |
|---|---:|---:|
| Boxes (detection rows) | 857 | 2746 |
| Images on disk with boxes | 71 | 100 |
| Images with an image-level (quality/authenticity) row | 100 | 100 |
| Boxes stored as 4-point polygons | 0 | 2746 |
| Boxes stored as rectangles | 857 | 0 |
| Boxes with a label not in the class list | 0 | 0 |
| Boxes with a box type not in the type list | 92 | 0 |
| `patient_name` boxes | 66 | 0 |
| Transcriptions with more than one line | 20 | 0 |
| Rows with a stale `relative_path` (image on disk) | 1694 | 0 |
| Zero-area or out-of-bounds boxes (image on disk) | 0 | 0 |
| Detection rows without a transcription row (and the reverse) | 0 | 0 |
| Label / box type mismatch between detection and transcription rows | 0 | 0 |

Every remaining box is a 4-point polygon and no `patient_name` box remains: the last rectangles and the last unsplit `patient_name` box were orphan `med_f_030.png` rows, which have been deleted.

## Box counts per class

| Class | Before | After | Change | In class list |
|---|---:|---:|---:|---|
| findings_or_diagnosis | 62 | 505 | +443 | yes |
| remarks | 64 | 351 | +287 | yes |
| address | 66 | 248 | +182 | yes |
| contact_no | 0 | 134 | +134 | yes |
| hospital_name | 61 | 119 | +58 | yes |
| document_title | 63 | 108 | +45 | yes |
| designation | 0 | 105 | +105 | yes |
| first_name | 0 | 101 | +101 | yes |
| surname | 0 | 101 | +101 | yes |
| age | 63 | 100 | +37 | yes |
| date_issue | 61 | 99 | +38 | yes |
| middle_initial | 0 | 98 | +98 | yes |
| doctor_signature | 50 | 94 | +44 | yes |
| license_no | 70 | 94 | +24 | yes |
| hospital_stamp | 91 | 91 | +0 | yes |
| ptr_no | 62 | 79 | +17 | yes |
| doctor_name | 34 | 76 | +42 | yes |
| logo | 2 | 73 | +71 | yes |
| sex | 31 | 49 | +18 | yes |
| diagnosis | 6 | 30 | +24 | yes |
| purpose | 0 | 30 | +30 | yes |
| document_number | 0 | 27 | +27 | yes |
| procedure | 3 | 16 | +13 | yes |
| recipient | 0 | 4 | +4 | yes |
| clinic_no | 0 | 3 | +3 | yes |
| marital_status | 1 | 3 | +2 | yes |
| medication_name | 0 | 3 | +3 | yes |
| occupation | 0 | 3 | +3 | yes |
| date_of_birth | 0 | 1 | +1 | yes |
| middle_name | 0 | 1 | +1 | yes |
| patient_name | 66 | 0 | -66 | yes |
| picture | 1 | 0 | -1 | yes |
| **Total** | **857** | **2746** | **+1889** | |

## Box counts per box type

| Box type | Before | After | In type list |
|---|---:|---:|---|
| HANDWRITTEN_ENTRY | 99 | 1621 | yes |
| FORM_SECTION | 613 | 858 | yes |
| STAMP_OR_SEAL | 0 | 99 | yes |
| SIGNATURE | 49 | 94 | yes |
| LOGO | 2 | 73 | yes |
| CHECKMARK_OR_CHECKBOX | 2 | 1 | yes |
| SEAL | 1 | 0 | no |
| STAMP | 91 | 0 | no |

## One box per text line

112 multi-line boxes were split into 285 single-line polygons (173 new line rows, ids `<annotation_id>_L<n>`). Every other existing box was refitted as one tight 4-point polygon around its single line (TL, TR, BR, BL in reading order, 3 px padding).

| Label of the new line rows | Rows |
|---|---:|
| remarks | 112 |
| findings_or_diagnosis | 47 |
| address | 5 |
| procedure | 4 |
| diagnosis | 2 |
| doctor_name | 1 |
| hospital_name | 1 |
| first_name | 1 |

| Lines per split box | Boxes |
|---|---:|
| 2 | 75 |
| 3 | 27 |
| 4 | 6 |
| 5 | 2 |
| 8 | 1 |
| 12 | 1 |

Geometry refits logged: 847 existing boxes (rectangles → 4-point polygons). Boxes added from scratch are fitted the same way.

## Remap tables

### Box type remap

| Old type | New type | Boxes | Reason |
|---|---|---:|---|
| FORM_SECTION | HANDWRITTEN_ENTRY | 402 | the date is handwritten on the 'Date:' line, not a printed form section |
| STAMP | STAMP_OR_SEAL | 91 | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| STAMP_OR_SEAL | SIGNATURE | 7 | the box covers the doctor's handwritten signature (its text was already '[signature]'); the stamp lines it also covered are now separate boxes |
| STAMP_OR_SEAL | HANDWRITTEN_ENTRY | 5 | the value is written in a handwriting-style pen entry, not a printed form section |
| FORM_SECTION | STAMP_OR_SEAL | 4 | the line is part of the doctor's rubber stamp block, not a printed form section |
| STAMP_OR_SEAL | FORM_SECTION | 3 | the box covered the typed, ticked recommendations checklist, not a stamp; one box per ticked line (the unticked follow-up line is left unboxed) |
| SIGNATURE | STAMP_OR_SEAL | 2 | the box covers the clinic's round rubber stamp (its text was already '[stamp]'), not a signature |
| SEAL | STAMP_OR_SEAL | 1 | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| CHECKMARK_OR_CHECKBOX | FORM_SECTION | 1 | the box held the recommendation text lines, not a checkbox; one box per ticked line (unticked options are not boxed) |

### Label corrections

Label changes made in the line-level batches (the `patient_name` split is listed separately below). Each row's reason is the first one logged; every individual change is listed under *Every change by file*.

| Old label | New label | Boxes | Example reason |
|---|---|---:|---|
| hospital_stamp | doctor_signature | 6 | the box covers the doctor's handwritten signature (its text was already '[signature]'); the stamp lines it also covered are now separate boxes |
| diagnosis | findings_or_diagnosis | 3 | 'DM II' is the second line of the Assessment / Diagnosis entry (box 7), so it takes that field's class |
| hospital_name | doctor_name | 3 | the letterhead line is the doctor's name, not a hospital name |
| hospital_stamp | remarks | 3 | the box covered the typed, ticked recommendations checklist, not a stamp; one box per ticked line (the unticked follow-up line is left unboxed) |
| hospital_stamp | ptr_no | 3 | the box holds the printed PTR number '8419205', not a stamp |
| address | age | 2 | box covers the handwritten '52' before 'years old', i.e. the age, not an address; value is handwritten |
| doctor_signature | hospital_stamp | 2 | the box covers the clinic's round rubber stamp (its text was already '[stamp]'), not a signature |
| picture | remarks | 1 | box covers the 2nd and 3rd lines of the handwritten Recommendations, not a picture |
| patient_name | address | 1 | box covers the handwritten address on the 'Address:' line, not the patient name |
| remarks | patient_name | 1 | box covers the handwritten name on the 'Patient's Name:' line, not remarks |
| remarks | age | 1 | box covers the handwritten '63' on the 'Age:' line, not remarks |
| doctor_name | designation | 1 | 'Attending Physician' is the doctor's title under the printed name, not a doctor name |
| sex | age | 1 | box covers the handwritten '44' on the 'Age:' line, not the sex; value is handwritten |
| age | surname | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |
| license_no | hospital_stamp | 1 | the box covers the blue 'Attending Ophthalmologist' rubber stamp (its text was already '[stamp]'), not a license number |
| age | patient_name | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |
| hospital_stamp | doctor_name | 1 | the box held the doctor's rubber stamp block; each stamp line is now its own box, this one is the doctor's name (as in med_a_003) |
| hospital_stamp | procedure | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |
| remarks | diagnosis | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |
| procedure | remarks | 1 | the handwritten sentence is a clearance recommendation, not a procedure entry; relabelled remarks as in med_f_038/044 |
| remarks | findings_or_diagnosis | 1 | the handwritten lines state the clinical findings and diagnoses, not remarks |
| marital_status | address | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |
| diagnosis | marital_status | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |
| hospital_stamp | license_no | 1 | label follows the field the box actually covers (its transcription); the reason logged with it describes the box-type change made at the same time |

Labels not in the class list at the baseline: none. Box types not in the type list at the baseline: {'STAMP': 91, 'SEAL': 1}.

Stale paths: 71 files had their `relative_path` (and `image_path`) moved from `supporting_docu/fake/medical_certificate` to `physical/fake/medical_certificate`, where the images are.

## patient_name split

Each `patient_name` line was split into its name components, following the `med_a` convention: tokens are kept as written (the comma stays with the surname, the period with the initial) and a multi-word first name stays in one box. The existing row takes the first component in reading order; the other components are new rows (`DET_<stem>_name_<n>` / `TRN_<stem>_name_<n>`). Each component is a tight 4-point polygon (3 px padding) cut from the line at the blank gap between words, with no overlaps.

| Existing box became | Boxes |
|---|---:|
| surname | 58 |
| first_name | 42 |

| Component box added | Boxes |
|---|---:|
| middle_initial | 98 |
| first_name | 58 |
| surname | 42 |
| middle_name | 1 |

Order on the form: `Surname, First M.` lines (comma) give surname → first_name → middle_initial; `First M. Surname` lines give first_name → middle_initial → surname. Particles stay with the surname (`Dela Cruz`, `De Leon`, `Del Rosario`, `Dela Vega`).

Not split: `med_f_037.png` box 1.0 (empty duplicate, since deleted) and `med_f_030.png` box 5.0 (orphan row with no image, since deleted; its text was `32`).

Word gaps were found from the ink profile of each line. For 13 lines (005, 006, 012, 030.jpg, 031, 046, 049, 066, 078, 088, 091, 092, 099; cursive joins, underlines or label residue inside the old polygon), the cut points were set by hand from the measured gaps and checked on zoomed crops. Two boxes were trimmed by 1 px to remove a sliver overlap with the line below (014 box 4.0, 031 box 38.0).

## ADDED_ANNOTATIONS

1541 boxes were added in the line-level batches (775 of them on med_f_072–100, which had no annotations). The `patient_name` split added 199 more. Every added box is listed per file under *Every change by file*.

| Label | Added (batches) |
|---|---:|
| findings_or_diagnosis | 393 |
| address | 178 |
| remarks | 174 |
| contact_no | 134 |
| designation | 104 |
| logo | 71 |
| hospital_name | 61 |
| document_title | 46 |
| doctor_signature | 40 |
| date_issue | 39 |
| doctor_name | 38 |
| age | 36 |
| patient_name | 35 |
| purpose | 30 |
| hospital_stamp | 27 |
| document_number | 27 |
| diagnosis | 25 |
| license_no | 25 |
| sex | 19 |
| ptr_no | 14 |
| procedure | 9 |
| recipient | 4 |
| occupation | 3 |
| clinic_no | 3 |
| medication_name | 3 |
| marital_status | 2 |
| date_of_birth | 1 |

| Batch | Added |
|---|---:|
| Batch 1 | 36 |
| Batch 2 | 80 |
| Batch 3 | 154 |
| Batch 4 | 100 |
| Batch 5 | 132 |
| Batch 6 | 149 |
| Batch 7 | 70 |
| Batch 8 | 307 |
| Batch 9 | 287 |
| Batch 10 | 226 |

Conventions used for added boxes: letterhead doctor → `doctor_name`; specialty and printed “Attending Physician” → `designation`; clinic addresses → `address`; Tel / email / web → `contact_no`; clinic schedules → `remarks` (as med_a_017); MC / Ref No. → `document_number` (as med_a_001); vitals, physical exam and findings → `findings_or_diagnosis`; past medical history → `diagnosis`; purpose → `purpose`; ticked recommendation lines → `remarks` (unticked lines not boxed); clinic rubber stamps → `hospital_stamp` / `STAMP_OR_SEAL`; doctor stamp blocks split per printed line (`doctor_name` / `designation` / `license_no` / `ptr_no`, box type `STAMP_OR_SEAL`); handwritten fills → `HANDWRITTEN_ENTRY`; a cursive “Dr. …” name with no separate signature → `doctor_name` (`HANDWRITTEN_ENTRY`).

## NEEDS_REVIEW

### Deleted empty duplicates (approved)

These boxes were empty duplicates (no text and nothing under them). Their removal was approved and they have been deleted from the detection and transcription CSVs; each deletion is logged in the per-file tables below.

| File | Box ID | Label | Why it was deleted |
|---|---|---|---|
| med_f_036.png | 9.0 | hospital_stamp | box 9 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 10 |
| med_f_037.png | 1.0 | patient_name | box 1 (patient_name, empty text) sits above the paper at y 0-56 where there is no text; it duplicates box 13 |
| med_f_037.png | 9.0 | hospital_stamp | box 9 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 10 |
| med_f_054.png | 10.0 | hospital_stamp | box 10 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 9 and 11 |
| med_f_058.png | 10.0 | hospital_stamp | box 10 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 9 and 11 |
| med_f_059.png | 11.0 | hospital_stamp | box 11 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 12 |
| med_f_060.png | 9.0 | hospital_stamp | box 9 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 11 |
| med_f_061.png | 11.0 | hospital_stamp | box 11 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 12 |
| med_f_062.png | 10.0 | hospital_stamp | box 10 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 11 and 12 |
| med_f_063.png | 9.0 | hospital_stamp | box 9 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 10 |
| med_f_064.png | 10.0 | hospital_stamp | box 10 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 11 and 12 |
| med_f_065.png | 9.0 | hospital_stamp | box 9 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 11 |
| med_f_070.png | 10.0 | hospital_stamp | box 10 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 11 and 12 |
| med_f_071.png | 7.0 | hospital_stamp | box 7 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 9 |

### Orphan rows and duplicate images

| Item | Rows | Note |
|---|---:|---|
| `med_f_030.png` | 10 (+1 image-level) | No image on disk (the image is `med_f_030.jpg`, whose own rows are annotated); the rows hold a different certificate ('RIVERDALE EYE GENERAL CLINIC'). Deleted after approval, together with their transcription rows and the image-level row. |
| `rx_p_*` | 795 | Detection rows whose images are not on disk. Out of scope (another document type); not touched. |
| `med_f_030.jpg` | – | Byte-identical to `med_f_005.jpg` (same image under two names). Both are annotated the same way; consider dropping one from training/evaluation splits. |

### Left unboxed on purpose

- Secondary dates: exam / consultation dates in the body text when a separate issue date exists (user decision); where no issue date exists, the exam date is boxed as `date_issue` (noted per file).
- Taglines / service lines under the clinic name (no class fits).
- Printed captions (`Rx`, `Main Clinic:`, `Branch Clinic:`, `Attending Physician:` used as a field caption).
- Unticked checkbox lines.
- `S2 No.` licence lines (no class fits; `license_no` is the PRC licence) and signatory `Clinic ID` numbers (`clinic_no` is for patient chart numbers).
- Synthetic disclaimers: diagonal / rectangular “SAMPLE — NOT A VALID MEDICAL CERTIFICATE.” and “SYNTHETIC …” stamps, watermarks and footer banners.

### Inherent overlaps

Text boxes do not overlap except where the ink itself overlaps: signature strokes that cross printed lines or a stamp (028, 032, 034, 036, 040; on 044 the signature crosses the clinic stamp) and a few descender/ascender contacts between tightly set lines in 001, 011 and 013. These are noted per file below.

### Notes per file (from the review of each image)

Batch 1 (001–005) kept no separate notes; its decisions are in the change list.

| File | Note |
|---|---|
| med_f_006.jpg | exam date '01/09/26' after 'was seen and examined on' left unboxed (no class; user decision) |
| med_f_010.jpg | printed tagline 'Medical & Cardiovascular Outpatient Services' under the clinic name left unboxed (no clear class) |
| med_f_011.jpg | the Rx note's exam date '11/14/25' sits inside the remarks line 'Patient is seen & examined on 11/14/25' (kept in that line, not boxed separately) |
| med_f_028.jpg | the doctor stamp name line is a garbled synthetic print; transcribed literally as 'Johe G. Mattisr, MD DIF60' |
| med_f_028.jpg | the doctor's signature loop crosses the stamp block and the printed 'Attending Ophthalmologist' line, and the blue rubber stamp touches the signature; these overlaps cannot be removed with one box per element |
| med_f_028.jpg | the age is read as '37' (kept); the authentic counterpart med_a_003 has '39' |
| med_f_029.jpg | the exam date '04/08/26' sits inside the remarks line 'Seen and examined patient on 04/08/26.' (kept in that line, not boxed separately) |
| med_f_029.jpg | the printed 'Rx' symbol is left unboxed (no matching class) |
| med_f_014.jpg | tagline 'Family Medicine • Comprehensive Diagnostics • Occupational Health' left unboxed (no clear class) |
| med_f_014.jpg | exam date 'November 29, 2026' after 'examined at this clinic on' left unboxed (user decision) |
| med_f_015.jpg | tagline 'Dedicated to Compassionate Care and Community Healing' left unboxed (no clear class) |
| med_f_015.jpg | exam date 'November 29, 2026' after 'treated at ... on' left unboxed (user decision) |
| med_f_016.jpg | tagline 'Comprehensive Family Care & Accurate Diagnostics' left unboxed (no clear class) |
| med_f_016.jpg | exam date 'November 24, 2025' after 'examined at this clinic on' left unboxed (user decision) |
| med_f_017.jpg | tagline 'Quality Healthcare for SOCCSKSARGEN • Tertiary General Hospital' left unboxed (no clear class) |
| med_f_017.jpg | exam date 'November 24, 2026' after 'was examined at ... on' left unboxed (user decision) |
| med_f_018.jpg | tagline 'Primary Care • Family Medicine • Pediatrics • Diagnostics' left unboxed (no clear class) |
| med_f_018.jpg | exam date 'October 14, 2025' after 'examined and treated at this clinic on' left unboxed (user decision) |
| med_f_019.jpg | tagline 'Dedicated Care for the Southern Community' left unboxed (no clear class) |
| med_f_019.jpg | exam date 'November 14, 2025' after 'was examined at this hospital on' left unboxed (user decision) |
| med_f_020.jpg | tagline 'Comprehensive Family Medicine • Diagnostics • Consultations' left unboxed (no clear class) |
| med_f_020.jpg | exam date 'November 24, 2025' after 'examined and treated at this clinic on' left unboxed (user decision) |
| med_f_021.jpg | tagline 'Dedicated Care in the Highlands • Quality Healthcare for All' left unboxed (no clear class) |
| med_f_021.jpg | exam date 'October 14, 2025' after 'was examined at ... on' left unboxed (user decision) |
| med_f_021.jpg | the old remarks transcription listed 'Avoid strenuous activity / heavy lifting' as advice, but its checkbox is empty on the image; it is no longer boxed |
| med_f_022.jpg | tagline 'Family Practice & Ambulatory Care' left unboxed (no clear class) |
| med_f_022.jpg | exam date 'November 24, 2025' after 'was examined at this clinic on' left unboxed (user decision) |
| med_f_023.jpg | exam date 'November 15, 2025' after 'was examined at Metro Bacolod Medical Center on' left unboxed (user decision) |
| med_f_023.jpg | the old remarks transcription listed 'Avoid strenuous activity', but its checkbox is empty on the image; it is no longer boxed |
| med_f_024.jpg | exam date 'November 10, 2025' after 'examined at this hospital on' left unboxed (user decision) |
| med_f_025.jpg | exam date 'October 28, 2025' after 'was examined at this clinic on' left unboxed (user decision) |
| med_f_026.jpg | tagline 'Specialist Consultation • Diagnostics • Ambulatory Care' left unboxed (no clear class) |
| med_f_026.jpg | exam date 'November 29, 2025' after 'examined and treated at this clinic on' left unboxed (user decision) |
| med_f_026.jpg | 'S2 No. 4921-820' (S2 licence) left unboxed; no class is clearly right for it (license_no is for the PRC licence) |
| med_f_026.jpg | the header contact line prints as 'Tek ... inlo@ayalasalcedoclinis,ph' (blurred synthetic print); transcribed as the intended 'Tel: ... info@ayalasalcedoclinic.ph' |
| med_f_031.png | tagline 'Comprehensive Eye Care and General Consultation' left unboxed (no clear class) |
| med_f_031.png | 'S2 No.: 7891234 (Fictional)' lines (letterhead and stamp) left unboxed; no class is clearly right for an S2 licence |
| med_f_031.png | printed 'Rx' symbol and the 'Main Clinic:' / 'Branch Clinic:' / 'Clinic Schedule:' captions left unboxed |
| med_f_032.png | tagline 'General & Cardiopulmonary Services' left unboxed (no clear class) |
| med_f_032.png | the handwritten precautions ('Continue maintenance meds ...', 'Monitor BP perioperatively.') sit under an unticked 'Cleared with the following precautions' option; boxed as remarks |
| med_f_032.png | the doctor's signature crosses the printed 'Attending Physician' line, so those two boxes overlap |
| med_f_033.png | exam date 'Nov. 18, 2026' after 'examined on' left unboxed (user decision) |
| med_f_033.png | the doctor name on the 'Physician:' line reads 'Dr. E. Ramos' (the initial is unclear on the scan) |
| med_f_034.png | tagline 'General Medicine • Family Care • Minor Procedures' left unboxed (no clear class) |
| med_f_034.png | 'S2 No.: FM-246810' lines (letterhead and signature block) left unboxed; no class is clearly right for an S2 licence |
| med_f_034.png | the rubber stamp also holds a stamped date 'NOV 24 2026' and a 'Received by' scribble; kept inside the one hospital_stamp box |
| med_f_034.png | the doctor's signature stroke runs into the printed name line under it |
| med_f_035.png | tagline 'Cardiology • Pulmonology • Adult Medicine' left unboxed (no clear class) |
| med_f_035.png | the first recommendation reads 'May proced ...' on the image; the misspelling is kept as written |
| med_f_036.png | exam date '03/14/25' after 'examined on' left unboxed (user decision) |
| med_f_036.png | box 9 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 10. Deleted after approval |
| med_f_037.png | exam date '03/14/25' after 'examined on' left unboxed (user decision) |
| med_f_037.png | box 1 (patient_name, empty text) sits above the paper at y 0-56 where there is no text; it duplicates box 13. Deleted after approval |
| med_f_037.png | box 9 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 10. Deleted after approval |
| med_f_038.png | printed 'Rx' symbol and the 'Assessment:' / 'Recommendation:' captions left unboxed |
| med_f_038.png | the clearance statement mentions the procedure ('cataract surgery (phaco/IOL) OD'); kept as remarks lines, not split into a procedure box |
| med_f_039.png | 'Date of Procedure: 03/21/25' left unboxed; there is no class for a procedure date |
| med_f_040.png | exam date '03/14/25' after 'examined on' left unboxed (user decision) |
| med_f_040.png | the doctor's signature stroke runs across the printed 'Attending Physician' line, so those boxes overlap |
| med_f_030.jpg | med_f_030.jpg is a byte-identical copy of med_f_005.jpg; re-annotated identically at line level so no med_f image on disk retains block-level rectangles |
| med_f_030.jpg | exam date '12/01/24' after 'was seen and examined on' left unboxed (user decision) |
| med_f_030.jpg | 10 orphan rows in the CSVs have no image on disk (different text: 'RIVERDALE EYE GENERAL CLINIC'); deleted after approval |
| med_f_041.png | printed 'Rx' symbol left unboxed |
| med_f_042.png | the doctor's signature stroke reaches the printed 'Attending Physician' line |
| med_f_043.png | exam date '03/14/25' after 'was seen and examined on' left unboxed (no class; user decision) |
| med_f_043.png | the 'DIAGNOSIS:' entry is kept as findings_or_diagnosis (existing class); confirm whether it should be diagnosis |
| med_f_044.png | printed 'Rx' symbol and the 'Main Clinic:' / 'Branch Clinic:' captions left unboxed |
| med_f_044.png | the signature stroke crosses the clinic rubber stamp (inherent overlap) |
| med_f_045.png | tagline 'Ophthalmology • Eye Surgery • Vision Care' left unboxed (no clear class) |
| med_f_045.png | PTR No. line holds only a dash ('-'); left unboxed |
| med_f_046.png | tagline 'Ophthalmology and Eye Surgery Services' left unboxed (no clear class) |
| med_f_046.png | exam date '04/18/25' after 'examined on' left unboxed (user decision) |
| med_f_046.png | the doctor's signature crosses the printed 'Attending Physician' line and touches the stamp (inherent overlap) |
| med_f_047.png | printed 'Rx' symbol and 'Main Clinic:' / 'Branch Clinic:' / 'Clinic Schedule:' captions left unboxed |
| med_f_047.png | 'PTR No.:' line is blank; left unboxed |
| med_f_048.png | the doctor's signature stroke crosses the printed 'Attending Physician' line (inherent overlap) |
| med_f_049.png | red 'SYNTHETIC NOT A REAL MEDICAL RECORD' stamp is part of the synthetic disclaimer/watermark, not a clinic stamp; left unboxed |
| med_f_049.png | unticked history and plan checkboxes left unboxed (as in med_f_014-026) |
| med_f_049.png | the signature stroke crosses 'Clinic Physician' (inherent overlap) |
| med_f_050.png | unticked management checkboxes left unboxed |
| med_f_050.png | the doctor's signature crosses the stamped 'DR. A. SANTOS (FICTIONAL)' line |
| med_f_051.png | unticked sex, history, plan and clearance checkboxes left unboxed |
| med_f_052.png | tagline 'Eye Care • Cataract • Glaucoma • Retina' and 'Page: 1 of 1' left unboxed (no clear class) |
| med_f_052.png | unticked history and plan checkboxes left unboxed |
| med_f_053.png | red 'SYNTHETIC NOT A REAL MEDICAL RECORD' stamp in top right is synthetic disclaimer/watermark, left unboxed |
| med_f_053.png | unticked history and plan checkboxes left unboxed |
| med_f_054.png | exam date '03/14/2025' after 'in this clinic on' left unboxed (user decision) |
| med_f_054.png | box 10 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 9 and 11. Deleted after approval |
| med_f_054.png | the doctor's signature crosses 'ATTENDING PHYSICIAN' (inherent overlap) |
| med_f_055.png | unticked PMHx and clearance checkboxes left unboxed |
| med_f_056.png | tagline 'Comprehensive Eye Care and Surgery' left unboxed (no clear class) |
| med_f_056.png | exam date '03/14/25' after 'examined at ... on' left unboxed (user decision) |
| med_f_057.png | tagline 'Ophthalmology & Visual Health Services' left unboxed (no clear class) |
| med_f_057.png | exam date '03/14/25' after 'examined on' left unboxed (user decision) |
| med_f_058.png | exam date '04/22/2025' after 'examined on' left unboxed (user decision) |
| med_f_058.png | box 10 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 9 and 11. Deleted after approval |
| med_f_059.png | tagline 'Ophthalmology and Vision Center' left unboxed (no clear class) |
| med_f_059.png | exam date '03/17/25' after 'examined on' left unboxed (user decision) |
| med_f_059.png | box 11 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 12. Deleted after approval |
| med_f_060.png | exam date '05/03/2025' after 'examined on' left unboxed (user decision) |
| med_f_060.png | box 9 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 11. Deleted after approval |
| med_f_061.png | exam date '05/10/2025' after 'examined on' left unboxed (user decision) |
| med_f_061.png | box 11 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 12. Deleted after approval |
| med_f_062.png | exam date '03/18/2025' after 'examined on' left unboxed (user decision) |
| med_f_062.png | box 10 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 11 and 12. Deleted after approval |
| med_f_063.png | exam date '03/18/2025' after 'examined on' left unboxed (user decision) |
| med_f_063.png | box 9 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 10. Deleted after approval |
| med_f_064.png | exam date '03/14/2025' after 'examined on' left unboxed (user decision) |
| med_f_064.png | box 10 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 11 and 12. Deleted after approval |
| med_f_065.png | exam date '03/18/2025' after 'examined on' left unboxed (user decision) |
| med_f_065.png | box 9 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 10 and 11. Deleted after approval |
| med_f_066.png | exam date '03/14/25' after 'examined on' left unboxed (user decision) |
| med_f_066.png | fragmented fill-in date 'Issued this 14th day of March, 2025' left unboxed; confirm whether 3 separate boxes or 1 span box is preferred |
| med_f_066.png | the rubber stamp also holds 'ISSUED 03/14/25' and a 'By:' scribble; kept inside the one hospital_stamp box (as in med_f_034) |
| med_f_067.png | exam date '03/12/25' after 'examined on' left unboxed (user decision) |
| med_f_067.png | box 5 (date_issue '03/12/25') lies inside rubber stamp box 4 (kept as separate box, matching existing annotation) |
| med_f_068.png | tagline 'Ophthalmology • Eye Surgery • Vision Care' left unboxed (no clear class) |
| med_f_068.png | exam date '03/14/25' after 'examined on' left unboxed (user decision) |
| med_f_068.png | the rubber stamp also holds stamped date 'MAR 14 2025' and initials; kept inside the one hospital_stamp box (as in med_f_034) |
| med_f_069.png | tagline 'Eye and Vision Care Services' left unboxed (no clear class) |
| med_f_069.png | exam date '04/28/25' after 'examined on' left unboxed (user decision) |
| med_f_070.png | tagline 'Eye and Vision Specialty Services' left unboxed (no clear class) |
| med_f_070.png | exam date '04/21/25' after 'examined on' left unboxed (user decision) |
| med_f_070.png | box 10 (hospital_stamp/STAMP, empty text) covers the licence and PTR lines where there is no stamp; it duplicates boxes 11 and 12. Deleted after approval |
| med_f_071.png | exam date '03/18/25' after 'examined on' left unboxed (user decision) |
| med_f_071.png | box 7 (hospital_stamp/STAMP, empty text) covers 'Attending Physician' and the licence and PTR lines where there is no stamp; it duplicates boxes 8 and 9. Deleted after approval |
| med_f_072.png | tagline 'General Medicine • Preventive Care • Wellness' left unboxed (no clear class) |
| med_f_072.png | 'Date of Examination: Mar 18, 2025' left unboxed (separate 'Date Issued:' is already present; user decision on exam dates) |
| med_f_072.png | unticked squares beside the 4 handwritten recommendation lines excluded from the text boxes |
| med_f_073.png | tagline 'Family Medicine & Occupational Health' left unboxed (no clear class) |
| med_f_073.png | signatory 'Clinic ID No.: RHC-00987' left unboxed (clinic_no is for patient chart numbers; confirm class if needed) |
| med_f_073.png | unticked 'Other:' and clearance checkboxes left unboxed |
| med_f_074.png | tagline 'Family Medicine • Occupational Health • Preventive Care' left unboxed (no clear class) |
| med_f_074.png | signatory 'Clinic ID No.: RHC-0975' left unboxed (clinic_no is for patient chart numbers; confirm class if needed) |
| med_f_074.png | unticked 'With Findings (see remarks)' checkbox left unboxed |
| med_f_075.png | tagline 'PRIMARY CARE • SURGERY CLEARANCE • WELLNESS' left unboxed (no clear class) |
| med_f_075.png | 'Evaluation Date: Apr. 10, 2025' and 'Target Date: Apr. 24, 2025' left unboxed ('Date Signed: Apr. 10, 2025' is boxed as date_issue; no class for procedure/exam dates) |
| med_f_075.png | unticked assessment and clearance checkboxes left unboxed |
| med_f_076.png | tagline 'Ophthalmology • Cataract & Refractive Care • Retina • Glaucoma' left unboxed (no clear class) |
| med_f_076.png | 'Date of Examination : Apr. 22, 2025' boxed as date_issue because no separate issue date appears on this certificate |
| med_f_076.png | signatory 'Clinic ID : VPEI-00457' left unboxed (clinic_no is for patient chart numbers; confirm class if needed) |
| med_f_077.png | tagline 'Adult Care • Preventive Care • Chronic Disease Management' left unboxed (no clear class) |
| med_f_077.png | 'Date of Consultation : March 18, 2025' left unboxed (separate 'Date Issued:' is already present) |
| med_f_077.png | the doctor's signature loop crosses 'Attending Physician' (inherent overlap) |
| med_f_078.png | tagline 'Family Medicine • Outpatient Care • Preventive Health' left unboxed (no clear class) |
| med_f_078.png | 'Date of Consultation: Apr. 10, 2025' boxed as date_issue because no separate issue date appears on this certificate |
| med_f_078.png | signatory 'Clinic ID: RHC-OUT-0762' left unboxed (clinic_no is for patient chart numbers; confirm class if needed) |
| med_f_079.png | tagline 'Family Medicine • Preventive Care • Minor Procedures' left unboxed (no clear class) |
| med_f_079.png | 'Date of Examination: Mar. 18, 2025' left unboxed (separate 'Date Issued:' is already present) |
| med_f_080.png | tagline 'Family Care • Internal Medicine • Minor Surgery' left unboxed (no clear class) |
| med_f_080.png | 'Date of Consultation : Mar. 18, 2025' and leave period 'From: Mar. 18, 2025' / 'To: Mar. 21, 2025' left unboxed (no dedicated consultation/leave-range date class; '4 (four) days' boxed as remarks) |
| med_f_081.png | tagline 'MEDICAL SERVICES & DIAGNOSTIC CENTER' left unboxed (no clear class) |
| med_f_081.png | 'Date of Visit: Apr. 16, 2025' boxed as date_issue because no separate issue date appears on this slip |
| med_f_082.png | tagline 'OPHTHALMOLOGY • VISUAL HEALTH • EYE SURGERY' left unboxed (no clear class) |
| med_f_082.png | exam date 'Apr 22, 2025' after 'was examined at VistaView Eye Clinic on' left unboxed (user decision) |
| med_f_083.png | tagline 'FAMILY MEDICINE • GENERAL PRACTICE • PREVENTIVE CARE' left unboxed (no clear class) |
| med_f_083.png | 'Date of Examination: March 17, 2025' left unboxed (separate 'Date Issued:' is already present) |
| med_f_084.png | tagline 'General Medicine • Preventive Care • Occupational Health' left unboxed (no clear class) |
| med_f_084.png | 'Date of Examination : Mar. 12, 2025' boxed as date_issue because no separate issue date appears on this certificate |
| med_f_084.png | signatory 'Clinic ID No.: RFC-2025-019' and printed vital reference ranges left unboxed |
| med_f_085.png | tagline 'General Medicine • Eye Care • Minor Surgery' left unboxed (no clear class) |
| med_f_085.png | 'Examination Date: Mar. 18, 2025' boxed as date_issue (sole form date); prose 'on Mar. 18, 2025' left unboxed (user decision) |
| med_f_086.png | tagline 'General Medicine • Preventive Care • Minor Surgery' left unboxed (no clear class) |
| med_f_086.png | 'Date of Consultation: Mar. 18, 2025' and prose 'on Mar. 18, 2025' left unboxed (separate 'Date Issued:' is already present) |
| med_f_087.png | tagline 'PRIMARY CARE & OCCUPATIONAL HEALTH' and caption 'Physician Signature' left unboxed (form labels / no clear class) |
| med_f_088.png | tagline 'OUTPATIENT CARE & FAMILY MEDICINE' and header 'Clinic ID: SITC-0037' left unboxed (clinic_no is reserved for patient clinic IDs) |
| med_f_088.png | prose 'on Mar 14, 2025' left unboxed (user decision) |
| med_f_089.png | tagline 'Family Medicine • Minor Surgery • Preventive Care' left unboxed (no clear class) |
| med_f_089.png | 'Date of Consultation: Mar 18, 2025' left unboxed (separate 'Date Issued:' is already present) |
| med_f_090.png | tagline 'General Medicine • Ophthalmology • Surgery • Diagnostics' left unboxed (no clear class) |
| med_f_090.png | 'Time: 10:42 AM' and prose 'on March 17, 2025' left unboxed (no time class; user decision) |
| med_f_091.png | tagline 'General Medicine • Preventive Care • Minor Procedures' left unboxed (no clear class) |
| med_f_091.png | 'Date of Examination: April 08, 2025' left unboxed (separate 'Date Issued:' is already present) |
| med_f_091.png | printed caption 'Attending Physician:' left unboxed (field caption before the handwritten doctor name) |
| med_f_092.png | tagline 'General Medicine and Diagnostic Services' left unboxed (no clear class) |
| med_f_092.png | exam date 'March 18, 2025' after 'was examined by the undersigned on' left unboxed (separate 'Date:' is already present) |
| med_f_092.png | no separate signature mark; the cursive 'Dr. Alvin M. Santos' line is boxed as doctor_name (HANDWRITTEN_ENTRY) |
| med_f_092.png | diagonal 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' watermark and the bottom banner left unboxed (watermarks) |
| med_f_093.png | tagline 'General Medicine • Wellness • Laboratory' left unboxed (no clear class) |
| med_f_093.png | exam date 'March 20, 2025' after 'assessed by the undersigned on' left unboxed (separate 'Date:' is already present) |
| med_f_093.png | 'found to be medically fit to resume work.' boxed as findings_or_diagnosis ('medically fit') and purpose ('resume work.'); confirm |
| med_f_093.png | no signature mark or stamp; the cursive 'Dr. Adrian M. Velasco' line is boxed as doctor_name (HANDWRITTEN_ENTRY) |
| med_f_093.png | diagonal 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' watermark and the bottom banner left unboxed (watermarks) |
| med_f_094.png | tagline 'PRIMARY CARE & DIAGNOSTIC SERVICES' left unboxed (no clear class) |
| med_f_094.png | exam date 'April 10, 2025' after 'examined on' left unboxed (separate 'Date:' is already present) |
| med_f_094.png | no signature mark; the cursive 'Dr. Julian P. Cortez' line is boxed as doctor_name (HANDWRITTEN_ENTRY) |
| med_f_094.png | red rectangular 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' stamp is a synthetic disclaimer, not a clinic stamp; left unboxed (as med_f_049/053) |
| med_f_095.png | tagline 'GENERAL MEDICINE & DIAGNOSTIC SERVICES' left unboxed (no clear class) |
| med_f_095.png | exam date 'March 18, 2025' after 'examined in this clinic on' left unboxed (separate 'Date:' is already present) |
| med_f_095.png | unticked 'Other:' checkbox line left unboxed; no printed or handwritten doctor name on this certificate |
| med_f_095.png | diagonal 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' watermark and the bottom banner left unboxed (watermarks) |
| med_f_096.png | tagline 'General Medicine & Preventive Care' left unboxed (no clear class) |
| med_f_096.png | exam date 'March 18, 2025' after 'examined in this clinic on' left unboxed (separate 'Date:' is already present) |
| med_f_096.png | unticked 'Others:' checkbox line left unboxed |
| med_f_096.png | diagonal 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' watermark and the bottom banner left unboxed (watermarks) |
| med_f_097.png | tagline 'General Medicine • Outpatient Services • Health Assessment' left unboxed (no clear class) |
| med_f_097.png | exam date 'March 18, 2025' after 'examined at this clinic on' left unboxed (separate 'Date Issued:' is already present) |
| med_f_097.png | unticked 'Follow up after ___ day(s) or if symptoms persist.' line left unboxed |
| med_f_097.png | no signature mark; the cursive 'Dr. Marco D. Villanueva' line is boxed as doctor_name (HANDWRITTEN_ENTRY) |
| med_f_097.png | red diagonal 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' stamp is a synthetic disclaimer; left unboxed (as med_f_049/053) |
| med_f_098.png | tagline 'General Medicine • Preventive Care • Minor Surgery' left unboxed (no clear class) |
| med_f_098.png | exam date 'March 14, 2025' after 'examined in this clinic on' left unboxed (separate 'Date:' is already present) |
| med_f_098.png | no signature mark; the cursive 'Dr. Marco D. Reyes' line is boxed as doctor_name (HANDWRITTEN_ENTRY) |
| med_f_098.png | red rectangular 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' stamp is a synthetic disclaimer; left unboxed (as med_f_049/053) |
| med_f_099.png | tagline 'GENERAL MEDICINE & FAMILY CARE' left unboxed (no clear class) |
| med_f_099.png | exam date 'March 18, 2025' after 'evaluated at Rivermere Medical Clinic on' left unboxed (separate 'Date:' is already present) |
| med_f_099.png | no patient address field and no doctor name on this certificate; the signature loop reaches the 'Attending Physician' line |
| med_f_099.png | diagonal 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' watermark left unboxed (watermark) |
| med_f_100.png | tagline 'General Medicine • Diagnostic Services • Preventive Care' left unboxed (no clear class) |
| med_f_100.png | exam date 'April 2, 2025' after 'was examined on' left unboxed (separate 'Date:' is already present) |
| med_f_100.png | no signature mark; the cursive 'Dr. Miguel R. Santos' line is boxed as doctor_name (HANDWRITTEN_ENTRY) |
| med_f_100.png | red rectangular 'SAMPLE — NOT A VALID MEDICAL CERTIFICATE.' stamp is a synthetic disclaimer; left unboxed (as med_f_049/053) |

## Every change by file

Geometry refits and path repairs are counted per file. Every other change (added box, line split, label, box type, transcription, name split) is listed. Box IDs refer to `box_id` in both CSVs; boxes added are given as label / box type / bbox [x, y, w, h] / text.

### med_f_001.jpg

`relative_path` repaired; 15 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 1 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 340, 443, 785, 88 “SAN LUCAS COMMUNITY MEDICAL CENTER” | printed clinic name in the header was not annotated |
| Batch 1 | 16.0 | added box | — | address / FORM_SECTION @ 504, 501, 467, 68 “302 Kalayaan St., Nuevo Pasig” | printed clinic address in the header was not annotated |
| Batch 1 | 17.0 | added box | — | recipient / HANDWRITTEN_ENTRY @ 452, 741, 786, 89 “Dr. Clarissa T. Mendoza, MD / Ophthalmology” | handwritten addressee after 'DEAR DOCTOR:' was not annotated (recipient, as in med_a) |
| Batch 1 | 18.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 325, 993, 984, 110 “(+) HPN St. II on Telmisartan; (+) DM II on Gliclazide” | handwritten past medical history (PMHx) line was not annotated (diagnosis, as PMHx lines in med_a) |
| Batch 1 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 295, 1165, 147, 61 “130/80” | handwritten vital sign (BP) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 1 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 634, 1151, 62, 57 “76” | handwritten vital sign (CR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 1 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 922, 1135, 49, 45 “18” | handwritten vital sign (RR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 1 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 1188, 1108, 133, 54 “36.6 C” | handwritten vital sign (Temp) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 1 | 12.0 | label_name | diagnosis | findings_or_diagnosis | 'DM II' is the second line of the Assessment / Diagnosis entry (box 7), so it takes that field's class |
| Batch 1 | 14.0 | label_name | picture | remarks | box covers the 2nd and 3rd lines of the handwritten Recommendations, not a picture |
| Batch 1 | 14.0 | transcription | Aspirin 5 days pre-op. Continue other maintenace meds & monitor BP prior to surgery. | aspirin 5 days pre-op. Continue other maintenance meds & | box split per line; this line reads 'aspirin 5 days pre-op. Continue other maintenance meds &' ('maintenace' was a typo) |
| Batch 1 | 23.0 | line box (from 14.0) | — | remarks “monitor BP prior to surgery.” | line 2 of box 14.0 (multi-line box split into one box per line) |
| Batch 1 | 24.0 | added box | — | doctor_name / FORM_SECTION @ 972, 1828, 369, 63 “Dr. Victor P. Alcaraz, MD” | printed doctor name under the signature was not annotated |
| Batch 1 | 25.0 | added box | — | designation / FORM_SECTION @ 937, 1865, 460, 69 “Internal Medicine - Pulmonology” | printed specialty under the doctor name was not annotated |
| Batch 1 | 26.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 285, 1851, 399, 267 “[stamp]” | rubber stamp 'NEW HORIZON VERIFIED' was not annotated |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Salazar, Soledad H. | Salazar, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 520, 910, 160, 59 “Soledad” | name component split from patient_name box 5.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 693, 906, 48, 51 “H.” | name component split from patient_name box 5.0 |

### med_f_002.jpg

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 1 | 13.0 | added box | — | doctor_name / FORM_SECTION @ 383, 407, 808, 65 “Dr. Armando L. Reyes, MD,” | printed doctor name in the letterhead was not annotated |
| Batch 1 | 14.0 | added box | — | designation / FORM_SECTION @ 598, 483, 381, 46 “FAMILY MEDICINE” | printed specialty in the letterhead was not annotated |
| Batch 1 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 200, 570, 509, 35 “VALLEY RIDGE MEDICAL SUITE” | printed clinic name (left) in the letterhead was not annotated |
| Batch 1 | 16.0 | added box | — | address / FORM_SECTION @ 252, 612, 405, 43 “51 Narra Rd., Antipolo City” | printed clinic address (left) in the letterhead was not annotated |
| Batch 1 | 17.0 | added box | — | remarks / FORM_SECTION @ 264, 657, 397, 35 “MWF: 9:00 AM - 12:00 NN” | printed clinic hours (left) were not annotated (remarks, as clinic hours in med_a_017) |
| Batch 1 | 18.0 | added box | — | hospital_name / FORM_SECTION @ 806, 561, 567, 44 “NEW HORIZON OUTPATIENT CLINIC” | printed clinic name (right) in the letterhead was not annotated |
| Batch 1 | 19.0 | added box | — | address / FORM_SECTION @ 862, 604, 456, 46 “94 Pag-asa Ave., Cainta, Rizal” | printed clinic address (right) in the letterhead was not annotated |
| Batch 1 | 20.0 | added box | — | remarks / FORM_SECTION @ 901, 646, 381, 44 “TThS: 2:00 PM - 5:00 PM” | printed clinic hours (right) were not annotated (remarks, as clinic hours in med_a_017) |
| Batch 1 | 8.0 | transcription | Mendozaz, Arturo V. | Mendoza, Arturo V. | transcription had a stray 'z' ('Mendozaz'); the image reads 'Mendoza, Arturo V.' |
| Batch 1 | 9.0 | label_name | patient_name | address | box covers the handwritten address on the 'Address:' line, not the patient name |
| Batch 1 | 12.0 | transcription | This is to certify that was seen & examined on 02/09/25. Dx: HPN St. I, controlled DMI patient | This is to certify that patient was seen & | box split per line; the old text was garbled ('...that was seen & examined on 02/09/25. Dx: HPN St. I, controlled DMI patient'); this line reads 'This is to certify that patient was seen &' |
| Batch 1 | 21.0 | line box (from 12.0) | — | remarks “examined on 02/09/25. Dx: HPN St. II,” | line 2 of box 12.0 (multi-line box split into one box per line) |
| Batch 1 | 22.0 | line box (from 12.0) | — | remarks “controlled; DM II.” | line 3 of box 12.0 (multi-line box split into one box per line) |
| Batch 1 | 3.0 | transcription | Advice: wLplanned phacoemulsification OS. Hold aspirin 5 days pre-op. Continue other mainte-  / mance meds. | Advice: May proceed w/ planned | box split per line; the old text was garbled ('Advice: wLplanned ...'); this line reads 'Advice: May proceed w/ planned' |
| Batch 1 | 23.0 | line box (from 3.0) | — | remarks “phacoemulsification, OS. Hold aspirin” | line 2 of box 3.0 (multi-line box split into one box per line) |
| Batch 1 | 24.0 | line box (from 3.0) | — | remarks “5 days pre-op. Continue other mainte-” | line 3 of box 3.0 (multi-line box split into one box per line) |
| Batch 1 | 25.0 | line box (from 3.0) | — | remarks “mance meds.” | line 4 of box 3.0 (multi-line box split into one box per line) |
| Batch 1 | 5.0 | transcription | Dr: Armando Reyes, MD | Dr. Armando L. Reyes, MD | transcription read 'Dr: Armando Reyes, MD'; the image reads 'Dr. Armando L. Reyes, MD' |
| Batch 1 | 26.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 196, 1848, 472, 307 “[stamp]” | rubber stamp 'VALLEY RIDGE CLINIC RECEIVED' was not annotated |
| Name split | 8.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Mendoza, Arturo V. | Mendoza, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 589, 761, 149, 62 “Arturo” | name component split from patient_name box 8.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 753, 762, 47, 56 “V.” | name component split from patient_name box 8.0 |

### med_f_003.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 1 | 14.0 | added box | — | address / FORM_SECTION @ 526, 457, 508, 45 “45 Halimbawa St., Quezon City” | printed clinic address in the header was not annotated |
| Batch 1 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the date is handwritten on the 'Date:' line, not a printed form section |
| Batch 1 | 8.0 | transcription | Cleared for outpatient eye surgery. Continue all other maintenance meds. Monitor BP. | Cleared for outpatient eye surgery. Continue | transcription corrected to the text on the image |
| Batch 1 | 15.0 | line box (from 8.0) | — | remarks “all other maintenance meds. Monitor BP.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 1 | 10.0 | transcription | Dr. Victor P. Alcaraz; MD | Dr. Victor P. Alcaraz, MD | transcription read 'Dr. Victor P. Alcaraz; MD'; the image has a comma |
| Batch 1 | 16.0 | added box | — | designation / FORM_SECTION @ 820, 1857, 549, 52 “Internal Medicine - Pulmonology” | printed specialty under the doctor name was not annotated |
| Batch 1 | 17.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 235, 1828, 427, 249 “[stamp]” | rubber stamp 'BAYANIHAN CLINIC RECEIVED OUTPATIENT DEPT' was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Velasco, Rosario S. | Velasco, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 769, 807, 156, 51 “Rosario” | name component split from patient_name box 4.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 947, 807, 43, 49 “S.” | name component split from patient_name box 4.0 |

### med_f_004.jpg

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 1 | 13.0 | added box | — | doctor_name / FORM_SECTION @ 373, 457, 794, 60 “Dr. Armando L. Reyes, MD” | printed doctor name in the letterhead was not annotated |
| Batch 1 | 14.0 | added box | — | designation / FORM_SECTION @ 596, 531, 348, 42 “FAMILY MEDICINE” | printed specialty in the letterhead was not annotated |
| Batch 1 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 220, 613, 483, 33 “VALLEY RIDGE MEDICAL SUITE” | printed clinic name (left) in the letterhead was not annotated |
| Batch 1 | 16.0 | added box | — | address / FORM_SECTION @ 271, 649, 383, 43 “51 Narra Rd., Antipolo City” | printed clinic address (left) in the letterhead was not annotated |
| Batch 1 | 17.0 | added box | — | remarks / FORM_SECTION @ 273, 690, 378, 36 “MWF: 9:00 AM - 12:00 NN” | printed clinic hours (left) were not annotated (remarks, as clinic hours in med_a_017) |
| Batch 1 | 18.0 | added box | — | hospital_name / FORM_SECTION @ 787, 608, 546, 38 “NEW HORIZON OUTPATIENT CLINIC” | printed clinic name (right) in the letterhead was not annotated |
| Batch 1 | 19.0 | added box | — | address / FORM_SECTION @ 842, 648, 437, 42 “94 Pag-asa Ave., Cainta, Rizal” | printed clinic address (right) in the letterhead was not annotated |
| Batch 1 | 20.0 | added box | — | remarks / FORM_SECTION @ 879, 687, 364, 38 “TThS: 2:00 PM - 5:00 PM” | printed clinic hours (right) were not annotated (remarks, as clinic hours in med_a_017) |
| Batch 1 | 9.0 | label_name | remarks | patient_name | box covers the handwritten name on the 'Patient's Name:' line, not remarks |
| Batch 1 | 10.0 | label_name | remarks | age | box covers the handwritten '63' on the 'Age:' line, not remarks |
| Batch 1 | 12.0 | transcription | 14 Molave St., Brgy San Isidro, Antipolo City | 74 Molave St., Brgy. | box split per line; the house number on the image is '74', not '14' |
| Batch 1 | 21.0 | line box (from 12.0) | — | address “San Isidro, Antipolo City” | line 2 of box 12.0 (multi-line box split into one box per line) |
| Batch 1 | 3.0 | transcription | This is to certify that patient was seen & examined On 02/13/26. Dx: Mature Cataract; OS; HPN St H,_controlled DM II. | This is to certify that patient was seen & | box split per line; the old text had reading errors ('examined On 02/13/26', 'Cataract; OS', 'St H,_controlled'); the image reads 'examined on 02/17/26. Dx: Mature Cataract, / OS; HPN St. II, controlled; DM II.' |
| Batch 1 | 22.0 | line box (from 3.0) | — | remarks “examined on 02/17/26. Dx: Mature Cataract,” | line 2 of box 3.0 (multi-line box split into one box per line) |
| Batch 1 | 23.0 | line box (from 3.0) | — | remarks “OS; HPN St. II, controlled; DM II.” | line 3 of box 3.0 (multi-line box split into one box per line) |
| Batch 1 | 4.0 | transcription | Advice: May proceed w/ planned cataract extraction, OS; continue antihypertensive & oral hypoglycemic meds. | Advice: May proceed w/ planned cataract | transcription corrected to the text on the image |
| Batch 1 | 24.0 | line box (from 4.0) | — | remarks “extraction, OS; continue antihypertensive &” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 1 | 25.0 | line box (from 4.0) | — | remarks “oral hypoglycemic meds.” | line 3 of box 4.0 (multi-line box split into one box per line) |
| Batch 1 | 6.0 | transcription | Dr; Armando LReyes, MD | Dr. Armando L. Reyes, MD | transcription read 'Dr; Armando LReyes, MD'; the image reads 'Dr. Armando L. Reyes, MD' |
| Batch 1 | 26.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 186, 1983, 416, 195 “[stamp]” | rubber stamp 'VALLEY RIDGE CLINIC RECEIVED' was not annotated |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 9.0 | transcription | Alcantara, Rodolfo G. | Alcantara, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 713, 789, 160, 57 “Rodolfo” | name component split from patient_name box 9.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 889, 789, 49, 55 “G.” | name component split from patient_name box 9.0 |

### med_f_005.jpg

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 1 | 12.0 | added box | — | hospital_name / FORM_SECTION @ 402, 521, 704, 57 “NEW HORIZON OUTPATIENT CLINIC” | printed clinic name in the header was not annotated |
| Batch 1 | 13.0 | added box | — | address / FORM_SECTION @ 487, 569, 539, 58 “94 Pag-asa Ave., Vista Verde City” | printed clinic address in the header was not annotated |
| Batch 1 | 7.0 | transcription | May undergo contemplated pterygium excision, OS. Continue antihypertensive & lipid-lowering meds. Hold aspirin 5 days pre-op. | May undergo contemplated pterygium excision, | transcription corrected to the text on the image |
| Batch 1 | 14.0 | line box (from 7.0) | — | remarks “OS. Continue antihypertensive & lipid-lowering” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 1 | 15.0 | line box (from 7.0) | — | remarks “meds. Hold aspirin 5 days pre-op.” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 1 | 9.0 | transcription | Dr. Elena M: Villareal, MD | Dr. Elena M. Villareal, MD | transcription read 'Dr. Elena M: Villareal, MD'; the image has a period after 'M' |
| Batch 1 | 16.0 | added box | — | designation / FORM_SECTION @ 853, 1897, 468, 53 “Internal Medicine - Cardiology” | printed specialty under the doctor name was not annotated |
| Batch 1 | 17.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 275, 1848, 375, 220 “[stamp]” | rubber stamp 'NEW HORIZON VERIFIED' was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Alcantara, Nestor J. | Alcantara, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 821, 950, 160, 59 “Nestor” | name component split from patient_name box 3.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 979, 949, 32, 55 “J.” | name component split from patient_name box 3.0 |

### med_f_006.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 8.0 | transcription | MAY GO AHEAD W/ PLANNED AHMED VALVE IMPLANTATION, OS; CONTINUE EYE DROPS | MAY GO AHEAD W/ PLANNED AHMED VALVE | box split per line; this is line 1 |
| Batch 2 | 14.0 | line box (from 8.0) | — | remarks “IMPLANTATION, OS; CONTINUE EYE DROPS” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 2 | 10.0 | transcription | Dr; Clarissa T Mendoza; MD | Dr. Clarissa T. Mendoza, MD | transcription read 'Dr; Clarissa T Mendoza; MD'; the image reads 'Dr. Clarissa T. Mendoza, MD' |
| Batch 2 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 15.0 | added box | — | address / FORM_SECTION @ 543, 592, 488, 39 “45 Katipunan Ext., Marikina City” | printed clinic address in the header was not annotated |
| Batch 2 | 16.0 | added box | — | designation / FORM_SECTION @ 961, 1868, 243, 47 “Ophthalmology” | printed specialty under the doctor name was not annotated |
| Batch 2 | 17.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 1054, 1979, 180, 43 “6482910” | handwritten PTR no. was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | VILLANUEVA, TERESITA M. | VILLANUEVA, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 838, 979, 171, 35 “TERESITA” | name component split from patient_name box 4.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1028, 979, 56, 37 “M.” | name component split from patient_name box 4.0 |

### med_f_007.jpg

`relative_path` repaired; 15 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 1.0 | transcription | ST; JUDE HEALTH & CARDIOVASCULAR CENTER | ST. JUDE HEALTH & CARDIOVASCULAR CENTER | box split per line; 'ST;' corrected to 'ST.' |
| Batch 2 | 15.0 | line box (from 1.0) | — | address “12 Sampaguita St., Brgy. Malaya, Quezon City” | line 2 of box 1.0 (multi-line box split into one box per line); the header box covered the clinic name and the printed clinic address line under it; the address line is labelled address |
| Batch 2 | 9.0 | transcription | Cleared for elective ophthalmologic procedure; continue maintenance meds w/ BP monitoring pre-op. | Cleared for elective ophthalmologic procedure; | box split per line; this is line 1 |
| Batch 2 | 16.0 | line box (from 9.0) | — | remarks “continue maintenance meds w/ BP monitoring pre-op.” | line 2 of box 9.0 (multi-line box split into one box per line) |
| Batch 2 | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 17.0 | added box | — | recipient / HANDWRITTEN_ENTRY @ 463, 785, 628, 107 “Ophthalmic Surgeon / Attending” | handwritten addressee after 'DEAR DOCTOR:' was not annotated (recipient, as in med_a) |
| Batch 2 | 18.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 346, 1086, 863, 115 “(+) HPN x 10 yrs on Telmisartan, (+) DM II on” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 1 of 2 |
| Batch 2 | 19.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 347, 1173, 365, 86 “Metformin, CKD III” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 2 of 2 |
| Batch 2 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 296, 1273, 144, 66 “140/90” | handwritten vital sign (BP) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 671, 1257, 57, 49 “82” | handwritten vital sign (CR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 944, 1239, 48, 47 “18” | handwritten vital sign (RR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 1212, 1212, 136, 54 “36.5 C” | handwritten vital sign (Temp) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 24.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 594, 1529, 348, 64 “Cataract Surgery” | handwritten proposed procedure was not annotated |
| Batch 2 | 25.0 | added box | — | designation / FORM_SECTION @ 920, 1939, 475, 76 “Internal Medicine - Cardiology” | printed specialty under the doctor name was not annotated |
| Name split | 6.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 6.0 | transcription | Hernandez, Danilo S. | Hernandez, | transcription limited to this name component |
| Name split | 26.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 677, 961, 127, 56 “Danilo” | name component split from patient_name box 6.0 |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 814, 956, 45, 51 “S.” | name component split from patient_name box 6.0 |

### med_f_008.jpg

`relative_path` repaired; 16 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 2.0 | transcription | For Phacoemulsisification w/ IOL implantation, OD; continue maintenance meds | For Phacoemulsisification w/ IOL | box split per line; this is line 1 |
| Batch 2 | 16.0 | line box (from 2.0) | — | remarks “implantation, OD; continue maintenance meds” | line 2 of box 2.0 (multi-line box split into one box per line) |
| Batch 2 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 14.0 | label_name | doctor_name | designation | 'Attending Physician' is the doctor's title under the printed name, not a doctor name |
| Batch 2 | 17.0 | added box | — | hospital_name / FORM_SECTION @ 348, 345, 900, 73 “SAN MATEO EYE & MEDICAL CLINIC” | printed clinic name in the header was not annotated |
| Batch 2 | 18.0 | added box | — | address / FORM_SECTION @ 543, 405, 516, 58 “18 Yakal St., San Mateo, Rizal” | printed clinic address in the header was not annotated |
| Name split | 8.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Pascual, Ernesto L. | Pascual, | transcription limited to this name component |
| Name split | 19.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 1118, 829, 200, 64 “Ernesto” | name component split from patient_name box 8.0 |
| Name split | 20.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1329, 827, 56, 64 “L.” | name component split from patient_name box 8.0 |

### med_f_009.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | box covers the handwritten '52' before 'years old', i.e. the age, not an address; value is handwritten |
| Batch 2 | 5.0 | label_name | address | age | box covers the handwritten '52' before 'years old', i.e. the age, not an address; value is handwritten |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | transcription | Cleared for contemplated eye procedure. Continue regular maintenance meds w/ BP monitoring. | Cleared for contemplated eye procedure. | box split per line; this is line 1 |
| Batch 2 | 14.0 | line box (from 7.0) | — | remarks “Continue regular maintenance meds w/ BP monitoring.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 2 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 10.0 | transcription | Dr; Andres Santos, MD | Dr. Andres G. Santos, MD | transcription read 'Dr; Andres Santos, MD'; the image reads 'Dr. Andres G. Santos, MD' |
| Batch 2 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 15.0 | added box | — | address / FORM_SECTION @ 436, 514, 688, 48 “14 Bonifacio St., Brgy. San Juan, Pasig City” | printed clinic address in the header was not annotated |
| Batch 2 | 16.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 1098, 850, 43, 52 “M” | handwritten sex 'M' written above the age was not annotated |
| Batch 2 | 17.0 | added box | — | designation / FORM_SECTION @ 869, 1979, 289, 42 “Internal Medicine” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Ramos, Eduardo P. | Ramos, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 772, 904, 180, 58 “Eduardo” | name component split from patient_name box 4.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 977, 904, 37, 56 “P.” | name component split from patient_name box 4.0 |

### med_f_010.jpg

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | transcription | May proceed w/ planned phacoemulsification, OS under local anesthesia; continue maintenance meds w/ strict BP monitoring pre-op. | May proceed w/ planned phacoemulsification, | box split per line; this is line 1 |
| Batch 2 | 13.0 | line box (from 7.0) | — | remarks “OS under local anesthesia; continue maintenance meds w/” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 2 | 14.0 | line box (from 7.0) | — | remarks “strict BP monitoring pre-op.” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 2 | 9.0 | transcription | Elena M Villareal, | Dr. Elena M. Villareal, MD (FICTIONAL) | transcription held only part of the printed name ('Elena M Villareal,'); the line reads 'Dr. Elena M. Villareal, MD (FICTIONAL)' |
| Batch 2 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 356, 408, 693, 117 “ST. CLAIRE POLYCLINIC (FICTIONAL)” | printed clinic name in the header was not annotated |
| Batch 2 | 16.0 | added box | — | address / FORM_SECTION @ 616, 525, 200, 55 “Metro Bayan” | printed clinic address in the header was not annotated |
| Batch 2 | 17.0 | added box | — | recipient / HANDWRITTEN_ENTRY @ 441, 757, 633, 126 “Dr. Santos / Ophthalmology Dept.” | handwritten addressee after 'DEAR DOCTOR:' was not annotated (recipient, as in med_a) |
| Batch 2 | 18.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 1251, 882, 40, 48 “M” | handwritten sex was not annotated |
| Batch 2 | 19.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 316, 1115, 974, 186 “(+) HPN x 8 yrs on Losartan 50mg OD; (+) DM II” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a) |
| Batch 2 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 284, 1310, 145, 74 “130/80” | handwritten vital sign (BP) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 652, 1280, 60, 51 “76” | handwritten vital sign (CR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 929, 1247, 45, 47 “18” | handwritten vital sign (RR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 1217, 1194, 136, 65 “36.6 C” | handwritten vital sign (Temp) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 24.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 592, 1479, 638, 134 “Phacoemulsification w/ IOL, OS” | handwritten proposed procedure was not annotated |
| Batch 2 | 25.0 | added box | — | designation / FORM_SECTION @ 1010, 1943, 423, 91 “Internal Medicine - Cardiology” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Dimaculangan, Gilberto F. | Dimaculangan, | transcription limited to this name component |
| Name split | 26.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 712, 933, 162, 69 “Gilberto” | name component split from patient_name box 4.0 |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 882, 926, 42, 52 “F.” | name component split from patient_name box 4.0 |

### med_f_011.jpg

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 1.0 | label_name | hospital_name | doctor_name | the letterhead line is the doctor's name, not a hospital name |
| Batch 2 | 1.0 | transcription | Dr. Victor P. Alcaraz; MD | Dr. Victor P. Alcaraz, MD | ';' corrected to ',' |
| Batch 2 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | transcription | 88 Maharlika Rd., Brgy. Bagong Silang, Quezon City | 88 Maharlika Rd., Brgy. | box split per line; this is line 1 |
| Batch 2 | 12.0 | line box (from 4.0) | — | address “Bagong Silang, Quezon City” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | transcription | Dx: Senile Cataract, OD; HPN St. I (controlled). Clear for planned phacoemulsification, OD. | Dx: Senile Cataract, OD; HPN St. I (controlled). | box split per line; this is line 1 |
| Batch 2 | 13.0 | line box (from 7.0) | — | remarks “Clear for planned phacoemulsification, OD.” | line 2 of box 7.0 (multi-line box split into one box per line); line 2 is a recommendation ('Clear for planned phacoemulsification'), not a finding |
| Batch 2 | 9.0 | transcription | Dr. Victor P: Alcaraz, MD | Dr. Victor P. Alcaraz, MD | transcription read 'Dr. Victor P: Alcaraz, MD' |
| Batch 2 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 11.0 | transcription | 9812453 | 9812457 | the last digit on the image is 7 ('9812457'), not 3 |
| Batch 2 | 14.0 | added box | — | designation / FORM_SECTION @ 363, 516, 701, 104 “INTERNAL MEDICINE / PULMONOLOGY” | printed specialty in the letterhead was not annotated |
| Batch 2 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 203, 635, 441, 74 “MARIKINA MEDICAL CLINIC” | printed clinic name (left) in the letterhead was not annotated |
| Batch 2 | 16.0 | added box | — | address / FORM_SECTION @ 194, 666, 479, 83 “12 Sampaguita St., Marikina City” | printed clinic address (left), line 1 in the letterhead was not annotated |
| Batch 2 | 17.0 | added box | — | address / FORM_SECTION @ 308, 713, 255, 53 “Markina, Finsuoy” | printed clinic address (left), line 2 in the letterhead was not annotated |
| Batch 2 | 18.0 | added box | — | remarks / FORM_SECTION @ 246, 737, 378, 71 “Saturday, 9:00 - 8:00 PM” | printed clinic hours (left) in the letterhead was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 19.0 | added box | — | hospital_name / FORM_SECTION @ 812, 574, 422, 74 “ST. JUDE HEALTH CENTER” | printed clinic name (right) in the letterhead was not annotated |
| Batch 2 | 20.0 | added box | — | address / FORM_SECTION @ 807, 607, 441, 78 “88 Maharlika Rd., Quezon City” | printed clinic address (right), line 1 in the letterhead was not annotated |
| Batch 2 | 21.0 | added box | — | address / FORM_SECTION @ 882, 647, 299, 61 “Samordon, Medicina” | printed clinic address (right), line 2 in the letterhead was not annotated |
| Batch 2 | 22.0 | added box | — | remarks / FORM_SECTION @ 870, 678, 324, 68 “Friday, 6:00 - 7:00 PM” | printed clinic hours (right) in the letterhead was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 313, 1142, 982, 163 “Patient is seen & examined on 11/14/25” | first handwritten line of the Rx note was not annotated (remarks, as the same certification line in med_f_002/004) |
| Batch 2 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 340, 1426, 717, 132 “Hold aspirin 5 days pre-op.” | handwritten recommendation line was not annotated |
| Batch 2 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 344, 1483, 858, 157 “Continue other maintenance meds.” | handwritten recommendation line was not annotated |
| Batch 2 | 26.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 245, 1866, 501, 160 “[stamp]” | rubber stamp 'MARIKINA MEDICAL CLINIC OUTPATIENT RECEIVING' was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Magsaysay, Rosalinda C. | Magsaysay, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 717, 781, 196, 72 “Rosalinda” | name component split from patient_name box 3.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 928, 776, 50, 54 “C.” | name component split from patient_name box 3.0 |

### med_f_012.jpg

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 1.0 | label_name | hospital_name | doctor_name | the letterhead line is the doctor's name, not a hospital name |
| Batch 2 | 1.0 | transcription | Dr: Roberto C. Santos, MD | Dr. Roberto C. Santos, MD (FICTIONAL) | transcription read 'Dr: Roberto C. Santos, MD'; the letterhead reads 'Dr. Roberto C. Santos, MD (FICTIONAL)' |
| Batch 2 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 13.0 | line box (from 10.0) | — | doctor_name “(FICTIONAL)” | line 2 of box 10.0 (multi-line box split into one box per line) |
| Batch 2 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 14.0 | added box | — | designation / FORM_SECTION @ 488, 594, 614, 33 “INTERNAL MEDICINE & CARDIOLOGY” | printed specialty in the letterhead was not annotated |
| Batch 2 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 236, 669, 464, 38 “METRO CARE CLINIC (FICTIONAL)” | printed clinic name (left) in the letterhead was not annotated |
| Batch 2 | 16.0 | added box | — | address / FORM_SECTION @ 329, 705, 280, 32 “123 Mabini St., Manila” | printed clinic address (left) in the letterhead was not annotated |
| Batch 2 | 17.0 | added box | — | remarks / FORM_SECTION @ 234, 738, 468, 33 “Schedules: Manena Aber. & 12:00 pm” | printed clinic schedule (left), line 1 in the letterhead was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 18.0 | added box | — | remarks / FORM_SECTION @ 230, 771, 477, 34 “Schedule: 7:00 am - 1:00 m - 5:00 pm” | printed clinic schedule (left), line 2 in the letterhead was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 19.0 | added box | — | hospital_name / FORM_SECTION @ 783, 672, 575, 33 “BAYANIHAN HEALTH CENTER (FICTIONAL)” | printed clinic name (right) in the letterhead was not annotated |
| Batch 2 | 20.0 | added box | — | address / FORM_SECTION @ 876, 707, 388, 32 “45 Halimbawa St., Sample City” | printed clinic address (right) in the letterhead was not annotated |
| Batch 2 | 21.0 | added box | — | remarks / FORM_SECTION @ 870, 741, 402, 29 “Schedule:: Tonin St., Pamporom” | printed clinic schedule (right), line 1 in the letterhead was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 22.0 | added box | — | remarks / FORM_SECTION @ 867, 774, 406, 29 “Schedule:: 10:00 am - 10:00 pm.” | printed clinic schedule (right), line 2 in the letterhead was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 349, 1273, 941, 61 “Patient is seen & examined on 05/23/25.” | first handwritten line of the Rx note was not annotated (remarks, as the same certification line in med_f_002/004) |
| Batch 2 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 349, 1459, 943, 49 “Patient is advised to continue maintenance” | handwritten recommendation (line 1 of 3) was not annotated |
| Batch 2 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 347, 1517, 770, 61 “meds w/ strict BP & blood sugar” | handwritten recommendation (line 2 of 3) was not annotated |
| Batch 2 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 347, 1579, 577, 65 “monitoring before surgery.” | handwritten recommendation (line 3 of 3) was not annotated |
| Name split | 2.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Dimaculangan, Erlinda P. | Dimaculangan, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 788, 875, 136, 48 “Erlinda” | name component split from patient_name box 2.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 939, 874, 33, 47 “P.” | name component split from patient_name box 2.0 |

### med_f_013.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | box covers the handwritten '44' on the 'Age:' line, not the sex; value is handwritten |
| Batch 2 | 4.0 | label_name | sex | age | box covers the handwritten '44' on the 'Age:' line, not the sex; value is handwritten |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | transcription | HPN St. II, w/ good BP control; OA knees. Cleared for outpatient eye surgery w/ routine monitoring. Continue regular maintenance meds. | HPN St. II, w/ good BP control; OA knees | box split per line; this is line 1 |
| Batch 2 | 14.0 | line box (from 6.0) | — | remarks “Cleared for outpatient eye surgery w/ routine” | line 2 of box 6.0 (multi-line box split into one box per line); the box ran from the Diagnosis line through the handwritten Recommendations; recommendation lines are labelled remarks |
| Batch 2 | 15.0 | line box (from 6.0) | — | remarks “monitoring. Continue regular maintenance” | line 3 of box 6.0 (multi-line box split into one box per line); the box ran from the Diagnosis line through the handwritten Recommendations; recommendation lines are labelled remarks |
| Batch 2 | 16.0 | line box (from 6.0) | — | remarks “meds.” | line 4 of box 6.0 (multi-line box split into one box per line); the box ran from the Diagnosis line through the handwritten Recommendations; recommendation lines are labelled remarks |
| Batch 2 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 10.0 | transcription | SYN_924156 | SYN-924156 | transcription had '_' for the hyphen |
| Batch 2 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 11.0 | transcription | 912451 | 9812457 | transcription read '912451'; the image reads '9812457' |
| Batch 2 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 17.0 | added box | — | hospital_name / FORM_SECTION @ 397, 499, 650, 91 “SAN LUCAS COMMUNITY CARE” | printed clinic name in the header was not annotated |
| Batch 2 | 18.0 | added box | — | address / FORM_SECTION @ 499, 557, 462, 72 “302 Kalayaan St., Nuevo Pasig” | printed clinic address in the header was not annotated |
| Batch 2 | 19.0 | added box | — | designation / FORM_SECTION @ 886, 1901, 498, 80 “Internal Medicine - Pulmonology” | printed specialty under the doctor name was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Ocampo, Dolores B. | Ocampo, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 735, 929, 147, 55 “Dolores” | name component split from patient_name box 3.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 897, 925, 46, 45 “B.” | name component split from patient_name box 3.0 |

### med_f_014.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 1.0 | transcription | TAGUIG BGC PRIME CARE DIAGNOSTIC CENTER | TAGUIG BGC PRIME CARE & DIAGNOSTIC CENTER | the '&' was missing |
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | label_name | address | age | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | Acute Allergic Rhinitis; Seasonal exacerbation | Acute Allergic Rhinitis | box split per line; this is line 1 |
| Batch 3 | 13.0 | line box (from 6.0) | — | findings_or_diagnosis “Seasonal exacerbation” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 7.0 | box_type | STAMP_OR_SEAL | FORM_SECTION | the box covered the typed, ticked recommendations checklist, not a stamp; one box per ticked line (the unticked follow-up line is left unboxed) |
| Batch 3 | 7.0 | label_name | hospital_stamp | remarks | the box covered the typed, ticked recommendations checklist, not a stamp; one box per ticked line (the unticked follow-up line is left unboxed) |
| Batch 3 | 7.0 | transcription | [X] Rest at home for 2 days (Nov 29-30, 2026); [X] Continue prescribed medications (antihistamines, nasal spray); [X] Avoid known allergens and environmental triggers | [X] Rest at home for 2 days (Nov 29-30, 2026) | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 7.0) | — | remarks “[X] Continue prescribed medications (antihistamines, nasal spray)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “[X] Avoid known allergens and environmental triggers” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | Dr. Patricia Anne Reyes, M.D. | Dr. Patricia Anne L. Reyes, M.D. | the middle initial 'L.' was missing |
| Batch 3 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 11.0 | transcription | Unit15B, Grand Hamptons Tower 2, 31st St., Bonifacio Global City, Taguig | Unit 15B, Grand Hamptons Tower 2, 31st St., Bonifacio Global City, Taguig | missing space in 'Unit15B' |
| Batch 3 | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 16.0 | added box | — | logo / LOGO @ 120, 125, 94, 95 “” | the clinic logo in the header was not annotated |
| Batch 3 | 17.0 | added box | — | address / FORM_SECTION @ 227, 186, 500, 16 “3rd Floor, High Street Corporate Plaza, 26th Street, Bonifacio Global City, Taguig, Metro Manila” | printed clinic address in the header was not annotated |
| Batch 3 | 18.0 | added box | — | contact_no / FORM_SECTION @ 229, 203, 315, 17 “Tel: (02) 8845-2190 \| Email: contact@bgcprimecare.com.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 19.0 | added box | — | document_number / FORM_SECTION @ 611, 294, 132, 19 “BGC-2026-04812” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 292, 498, 58, 26 “118/78” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 291, 522, 26, 22 “76” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 293, 546, 39, 19 “36.5” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 293, 568, 21, 19 “16” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 599, 828, 65, 20 “medical” | purpose of the certificate was not annotated; line 1 of 2 |
| Batch 3 | 25.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 117, 849, 186, 24 “clearance / sick leave” | purpose of the certificate was not annotated; line 2 of 2 |
| Batch 3 | 26.0 | added box | — | doctor_signature / SIGNATURE @ 472, 905, 292, 31 “[signature]” | the doctor's signature was not annotated |
| Batch 3 | 27.0 | added box | — | designation / FORM_SECTION @ 481, 959, 263, 19 “Family Medicine / General Practitioner” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Mark Anthony D. Santos | Mark Anthony | transcription limited to this name component |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 392, 392, 17, 20 “D.” | name component split from patient_name box 4.0 |
| Name split | 29.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 416, 391, 58, 21 “Santos” | name component split from patient_name box 4.0 |

### med_f_015.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | transcription | Mild Acute Gastroenteritis; Dehydration, mild (improving) | Mild Acute Gastroenteritis | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 7.0) | — | findings_or_diagnosis “Dehydration, mild (improving)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | Rest at home for 2 to 3 days (Nov 29 - Dec 1, 2026); Maintain oral rehydration (ORS) and soft, bland diet; Continue prescribed medications as directed | Rest at home for 2 to 3 days (Nov 29 - Dec 1, 2026) | box split per line; this is line 1 |
| Batch 3 | 15.0 | line box (from 8.0) | — | remarks “Maintain oral rehydration (ORS) and soft, bland diet” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 8.0) | — | remarks “Continue prescribed medications as directed” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 10.0 | transcription | Dr; Andres Ilagan, M.D. | Dr. Andres G. Ilagan, M.D. | 'Dr;' corrected to 'Dr.' and the middle initial 'G.' restored |
| Batch 3 | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 12.0 | box_type | STAMP_OR_SEAL | FORM_SECTION | the box holds the printed PTR number '8419205', not a stamp |
| Batch 3 | 12.0 | label_name | hospital_stamp | ptr_no | the box holds the printed PTR number '8419205', not a stamp |
| Batch 3 | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 17.0 | added box | — | hospital_name / FORM_SECTION @ 201, 183, 258, 19 “MEDICAL & GENERAL HOSPITAL” | second line of the printed hospital name was not annotated |
| Batch 3 | 18.0 | added box | — | logo / LOGO @ 123, 150, 73, 73 “” | the clinic logo in the header was not annotated |
| Batch 3 | 19.0 | added box | — | address / FORM_SECTION @ 547, 157, 187, 15 “Bayshore Boulevard, Brgy. Sta. Clara,” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 3 | 20.0 | added box | — | address / FORM_SECTION @ 584, 173, 154, 15 “Batangas City, Batangas 4200” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 3 | 21.0 | added box | — | contact_no / FORM_SECTION @ 530, 188, 208, 15 “Tel. No.: (043) 723-8940 \| (043) 723-8945” | printed clinic contact line in the header was not annotated |
| Batch 3 | 22.0 | added box | — | contact_no / FORM_SECTION @ 518, 203, 220, 15 “Email: info@batangasbayshoremed.com.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 23.0 | added box | — | document_number / FORM_SECTION @ 598, 306, 110, 17 “BBM-2026-0428” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 310, 515, 107, 23 “110/70 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 309, 537, 63, 25 “78 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 311, 561, 60, 20 “36.7 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 310, 582, 58, 25 “16 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 28.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 562, 823, 163, 20 “sick leave clearance” | purpose of the certificate was not annotated |
| Batch 3 | 29.0 | added box | — | designation / FORM_SECTION @ 477, 936, 236, 17 “Attending Physician - Family Medicine” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Ramon Miguel D. Castillo | Ramon Miguel | transcription limited to this name component |
| Name split | 30.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 398, 395, 19, 21 “D.” | name component split from patient_name box 4.0 |
| Name split | 31.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 419, 395, 61, 21 “Castillo” | name component split from patient_name box 4.0 |

### med_f_016.jpg

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | transcription | Tension Headache / Mild Fatigue (overwork / physical exhaustion) | Tension Headache | box split per line; this is line 1 |
| Batch 3 | 13.0 | line box (from 7.0) | — | findings_or_diagnosis “Mild Fatigue (overwork / physical exhaustion)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | Rest at home for two (2) days (Nov 24 - Nov 25, 2025); Continue prescribed medications (analgesics, multivitamins); Adequate rest, hydration, and stress reduction | Rest at home for two (2) days (Nov 24 - Nov 25, 2025) | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 8.0) | — | remarks “Continue prescribed medications (analgesics, multivitamins)” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 15.0 | line box (from 8.0) | — | remarks “Adequate rest, hydration, and stress reduction” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 16.0 | added box | — | hospital_name / FORM_SECTION @ 183, 183, 237, 20 “FAMILY & DIAGNOSTIC CLINIC” | second line of the printed clinic name was not annotated |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 103, 155, 78, 59 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 487, 165, 261, 14 “Real Street cor. Independence St., Tacloban City, Leyte 6500” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 458, 177, 290, 15 “Tel. No.: (053) 321-4820 \| Email: contact@taclobanleytegulfclinic.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | address / FORM_SECTION @ 627, 190, 121, 14 “Leyte Province, Philippines” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 3 | 21.0 | added box | — | document_number / FORM_SECTION @ 608, 297, 105, 20 “TLG-2025-0941” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 289, 493, 106, 19 “110/70 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 290, 515, 60, 19 “76 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 288, 537, 63, 19 “36.6 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 290, 559, 56, 19 “16 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 286, 576, 363, 24 “Mild pericranial muscle tenderness, exhaustion.” | physical exam finding was not annotated (findings_or_diagnosis, as exam findings in med_a_002) |
| Batch 3 | 27.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 583, 812, 102, 25 “sick leave /” | purpose of the certificate was not annotated; line 1 of 2 |
| Batch 3 | 28.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 136, 843, 167, 23 “workplace clearance” | purpose of the certificate was not annotated; line 2 of 2 |
| Batch 3 | 29.0 | added box | — | designation / FORM_SECTION @ 491, 934, 249, 20 “Family Medicine / General Practitioner” | printed specialty under the doctor name was not annotated |
| Batch 3 | 30.0 | added box | — | license_no / FORM_SECTION @ 683, 955, 57, 17 “0128453” | printed PRC license number was not annotated |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Maria Elena L. Romualdez | Maria Elena | transcription limited to this name component |
| Name split | 31.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 378, 389, 19, 21 “L.” | name component split from patient_name box 5.0 |
| Name split | 32.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 401, 388, 86, 21 “Romualdez” | name component split from patient_name box 5.0 |

### med_f_017.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | label_name | age | patient_name | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | Acute Viral Upper Respiratory Tract Infection (URTI); Mild Pharyngitis | Acute Viral Upper Respiratory Tract Infection (URTI) | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 6.0) | — | findings_or_diagnosis “Mild Pharyngitis” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | Rest at home for 2 to 3 days (Nov 24 - 26, 2026); Continue prescribed medications (symptomatic treatment); Adequate oral hydration and rest | Rest at home for 2 to 3 days (Nov 24 - 26, 2026) | box split per line; this is line 1 |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “Continue prescribed medications (symptomatic treatment)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 7.0) | — | remarks “Adequate oral hydration and rest” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 9.0 | transcription | Dr.Patricia Anne L. Miranda, M.D. | Dr. Patricia Anne L. Miranda, M.D. | missing space after 'Dr.' |
| Batch 3 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 11.0 | box_type | STAMP_OR_SEAL | FORM_SECTION | the box holds the printed PTR number '8943201B', not a stamp |
| Batch 3 | 11.0 | label_name | hospital_stamp | ptr_no | the box holds the printed PTR number '8943201B', not a stamp |
| Batch 3 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 146, 165, 85, 81 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 240, 208, 423, 15 “J. Catolico Sr. Avenue, Brgy. Lagao, General Santos City, South Cotabato 9500” | printed clinic address in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 238, 224, 311, 15 “Tel. No.: (083) 552-3840 \| Email: contact@gsscmc.gov.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | document_number / FORM_SECTION @ 567, 313, 147, 17 “GSSCMC-2026-08142” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 277, 515, 57, 19 “120/80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 286, 534, 22, 19 “76” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 280, 553, 46, 19 “37.4” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 288, 572, 19, 19 “16” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 569, 808, 202, 24 “sick leave / work clearance” | purpose of the certificate was not annotated |
| Batch 3 | 26.0 | added box | — | designation / FORM_SECTION @ 489, 928, 240, 17 “Attending Physician / Family Medicine” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Mateo Joshua B. Alcantara | Mateo Joshua | transcription limited to this name component |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 394, 398, 17, 21 “B.” | name component split from patient_name box 4.0 |
| Name split | 28.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 417, 398, 81, 21 “Alcantara” | name component split from patient_name box 4.0 |

### med_f_018.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | Acute Viral Upper Respiratory Tract Infection; Mild Acute Rhinopharyngitis | Acute Viral Upper Respiratory Tract Infection | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 6.0) | — | findings_or_diagnosis “Mild Acute Rhinopharyngitis” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | [X] Rest at home for 2 to 3 days (October 14 - 16, 2025); [X] Continue prescribed medications (symptomatic treatment); [X] Adequate hydration and rest | [X] Rest at home for 2 to 3 days (October 14 - 16, 2025) | box split per line; this is line 1 |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “[X] Continue prescribed medications (symptomatic treatment)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 7.0) | — | remarks “[X] Adequate hydration and rest” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 9.0 | transcription | No. 8593021B | 8593021B | the printed 'No.' caption is not part of the value |
| Batch 3 | 10.0 | box_type | SIGNATURE | STAMP_OR_SEAL | the box covers the clinic's round rubber stamp (its text was already '[stamp]'), not a signature |
| Batch 3 | 10.0 | label_name | doctor_signature | hospital_stamp | the box covers the clinic's round rubber stamp (its text was already '[stamp]'), not a signature |
| Batch 3 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 13.0 | transcription | Unit 12B, Sunshine Tower Brgy. Sta.Mesa Heights, Quezon City | Unit 12B, Sunshine Tower, Brgy. Sta. Mesa Heights, Quezon City | missing comma after 'Tower' and space in 'Sta.Mesa' |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 148, 142, 93, 79 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 252, 192, 345, 15 “742 Banawe St., Brgy. Sienna, Quezon City, Metro Manila” | printed clinic address in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 252, 209, 371, 15 “Tel. No.: (02) 8741-2580 \| Email: info@banawefamilyhealth.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | document_number / FORM_SECTION @ 587, 295, 117, 17 “BFHC-2025-0648” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 292, 486, 100, 21 “118/75 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 293, 510, 57, 21 “72 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 293, 535, 58, 20 “36.6 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 294, 559, 53, 21 “16 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 569, 801, 167, 21 “sick leave / excuse letter” | purpose of the certificate was not annotated |
| Batch 3 | 26.0 | added box | — | designation / FORM_SECTION @ 478, 917, 236, 17 “Family Medicine / General Practitioner” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Mateo Alfonso T. Perez | Mateo Alfonso | transcription limited to this name component |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 388, 381, 15, 21 “T.” | name component split from patient_name box 4.0 |
| Name split | 28.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 408, 381, 43, 21 “Perez” | name component split from patient_name box 4.0 |

### med_f_019.jpg

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | transcription | Acute Gastroenteritis, resolving; Mild Dehydration | Acute Gastroenteritis, resolving | box split per line; this is line 1 |
| Batch 3 | 13.0 | line box (from 5.0) | — | findings_or_diagnosis “Mild Dehydration” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 3 | 6.0 | box_type | CHECKMARK_OR_CHECKBOX | FORM_SECTION | the box held the recommendation text lines, not a checkbox; one box per ticked line (unticked options are not boxed) |
| Batch 3 | 6.0 | transcription | Restathomefor2days (Nov14-15,2025) Continue oral rehydration salts & prescribed medications Regular follow-up if symptoms persist Others: | Rest at home for 2 days (Nov 14-15, 2025) | box split per ticked line; word spaces restored and the unticked options dropped |
| Batch 3 | 14.0 | line box (from 6.0) | — | remarks “Continue oral rehydration salts & prescribed medications” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | Jose Maria Mendoza, MD: | Dr. Jose Maria P. Mendoza, M.D. | transcription read 'Jose Maria Mendoza, MD:'; the image reads 'Dr. Jose Maria P. Mendoza, M.D.' |
| Batch 3 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 219, 170, 255, 27 “CEBU SOUTHSIDE” | printed hospital name (line 1) was not annotated |
| Batch 3 | 16.0 | added box | — | hospital_name / FORM_SECTION @ 218, 198, 255, 19 “COMMUNITY MEDICAL CENTER” | printed hospital name (line 2) was not annotated |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 118, 152, 92, 94 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 568, 169, 174, 15 “N. Bacalso Avenue, Brgy. Basak” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 3 | 19.0 | added box | — | address / FORM_SECTION @ 582, 184, 161, 15 “San Nicolas, Cebu City, 6000” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 3 | 20.0 | added box | — | contact_no / FORM_SECTION @ 519, 200, 223, 15 “Tel. No.: (032) 418-2900 / (032) 261-4552” | printed clinic contact line in the header was not annotated |
| Batch 3 | 21.0 | added box | — | contact_no / FORM_SECTION @ 524, 215, 218, 15 “Email: info@cebusouthsidemed.com.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 22.0 | added box | — | document_number / FORM_SECTION @ 625, 320, 91, 17 “2025-0842-CS” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 302, 521, 114, 21 “118 / 74 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 307, 545, 59, 21 “74 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 305, 569, 63, 20 “36.6 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 306, 592, 58, 23 “17 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 27.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 575, 851, 207, 21 “sick leave / workplace clearance” | purpose of the certificate was not annotated |
| Batch 3 | 28.0 | added box | — | designation / FORM_SECTION @ 485, 963, 241, 17 “Attending Physician / Family Medicine” | printed specialty under the doctor name was not annotated |
| Name split | 3.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Ramon Miguel T. Abad | Ramon Miguel | transcription limited to this name component |
| Name split | 29.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 394, 410, 18, 21 “T.” | name component split from patient_name box 3.0 |
| Name split | 30.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 415, 410, 42, 21 “Abad” | name component split from patient_name box 3.0 |

### med_f_020.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 1.0 | transcription | DAVAO WELLNESS PRIMARY CARE CLINIC | DAVAO WELLNESS & PRIMARY CARE CLINIC | the '&' was missing |
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | Acute Pharyngitis / Tension Headache (mild) | Acute Pharyngitis | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 6.0) | — | findings_or_diagnosis “Tension Headache (mild)” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | [X] Rest at home for 2 days; [X] Continue prescribed medications (paracetamol & oral rehydration); [ ] Avoid strenuous activity | [X] Rest at home for 2 days | box split per ticked line; the unticked option '[ ] Avoid strenuous activity' is not boxed |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “[X] Continue prescribed medications (paracetamol & oral rehydration)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | Dr. Teresa M: Castillo M.D. | Dr. Teresa M. Castillo, M.D. | 'M:' corrected to 'M.' and the comma before 'M.D.' restored |
| Batch 3 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 11.0 | transcription | Blk 14 Lot 8, Mahogany St. Brgy. Buhangin, Davao City | Blk 14 Lot 8, Mahogany St., Brgy. Buhangin, Davao City | missing comma after 'St.' |
| Batch 3 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 16.0 | added box | — | logo / LOGO @ 140, 143, 94, 74 “” | the clinic logo in the header was not annotated |
| Batch 3 | 17.0 | added box | — | address / FORM_SECTION @ 243, 192, 401, 17 “2nd Floor, Medina Bldg., J.P. Laurel Avenue, Bajada, Davao City, 8000” | printed clinic address in the header was not annotated |
| Batch 3 | 18.0 | added box | — | contact_no / FORM_SECTION @ 244, 209, 375, 15 “Tel. No.: (082) 224-8195 \| Email: contact@davaowellnessclinic.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 19.0 | added box | — | document_number / FORM_SECTION @ 590, 307, 113, 17 “DVO-2025-0741” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 280, 509, 105, 19 “120/80 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 285, 529, 59, 23 “72 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 284, 550, 61, 20 “36.4 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 285, 570, 56, 22 “16 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 147, 862, 220, 21 “sick leave / work clearance” | purpose of the certificate was not annotated |
| Batch 3 | 25.0 | added box | — | designation / FORM_SECTION @ 471, 961, 255, 17 “Family Medicine / General Practitioner” | printed specialty under the doctor name was not annotated |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Antonio P. Del Rosario | Antonio | transcription limited to this name component |
| Name split | 26.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 346, 406, 18, 21 “P.” | name component split from patient_name box 5.0 |
| Name split | 27.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 367, 405, 94, 22 “Del Rosario” | name component split from patient_name box 5.0 |

### med_f_021.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | Acute Bronchitis (mild) / Tension Headache | Acute Bronchitis (mild) | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 6.0) | — | findings_or_diagnosis “Tension Headache” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | Rest at home for three (3) days; Continue prescribed medications as indicated (antibiotics, antitussives); Avoid strenuous activity / heavy lifting | Rest at home for three (3) days | box split per ticked line; 'Avoid strenuous activity / heavy lifting' is unticked on the image and is not boxed |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “Continue prescribed medications as indicated (antibiotics, antitussives)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 9.0 | transcription | Dr. Teresa M: Baguilat, M.D. | Dr. Teresa M. Baguilat, M.D. | 'M:' corrected to 'M.' |
| Batch 3 | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 13.0 | transcription | 18 Purok4 Gibraltar Road, Baguio City | 18 Purok 4, Gibraltar Road, Baguio City | missing space in 'Purok4' and comma after 'Road' |
| Batch 3 | 16.0 | added box | — | hospital_name / FORM_SECTION @ 254, 136, 473, 24 “DIAGNOSTIC & GENERAL HOSPITAL” | second line of the printed hospital name was not annotated |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 130, 98, 114, 109 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 458, 187, 270, 15 “Leonard Wood Road, Baguio City, Benguet 2600” | printed clinic address in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 362, 202, 367, 15 “Tel. No.: (074) 442-8921 \| Email: info@baguiohighlandhospital.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | contact_no / FORM_SECTION @ 550, 218, 179, 15 “www.baguiohighlandhospital.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 21.0 | added box | — | document_number / FORM_SECTION @ 633, 298, 98, 17 “BH-2025-0749” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 291, 504, 59, 19 “130/85” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 267, 524, 24, 19 “82” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 284, 543, 40, 19 “36.8” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 305, 563, 19, 19 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 26.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 581, 815, 174, 21 “sick leave clearance” | purpose of the certificate was not annotated |
| Batch 3 | 27.0 | added box | — | designation / FORM_SECTION @ 480, 940, 265, 17 “Internal Medicine - General Practitioner” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Juanito P. De Guzman | Juanito | transcription limited to this name component |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 336, 389, 15, 21 “P.” | name component split from patient_name box 4.0 |
| Name split | 29.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 359, 389, 100, 21 “De Guzman” | name component split from patient_name box 4.0 |

### med_f_022.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | Acute Bronchitis / Tension Headache | Acute Bronchitis | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 6.0) | — | findings_or_diagnosis “Tension Headache” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | Rest at home for 3 days (Nov 24 - 26, 2025); Take prescribed medications as directed (Mucolytics, Bronchodilator, Paracetamol); Adequate hydration and rest | Rest at home for 3 days (Nov 24 - 26, 2025) | box split per ticked line; the unticked follow-up option is not boxed |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “Take prescribed medications as directed (Mucolytics, Bronchodilator, Paracetamol)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 7.0) | — | remarks “Adequate hydration and rest” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 9.0 | transcription | Dr. Maria Elena Santos, M.D. | Dr. Maria Elena C. Santos, M.D. | the middle initial 'C.' was missing |
| Batch 3 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 12.0 | transcription | BIk 4 Lot15, Tramo St., Brgy. 143, Pasay City | Blk 4 Lot 15, Tramo St., Brgy. 143, Pasay City | 'BIk' corrected to 'Blk' and missing space in 'Lot15' |
| Batch 3 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 143, 128, 69, 64 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 222, 157, 313, 20 “2380 Taft Avenue Extension, Pasay City, Metro Manila” | printed clinic address in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 238, 177, 95, 17 “(02) 8831-2940” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | document_number / FORM_SECTION @ 547, 260, 112, 19 “PMC-2025-1039” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 286, 466, 57, 17 “130/85” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 304, 485, 23, 17 “82” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 298, 505, 37, 17 “36.8” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 307, 525, 19, 17 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 146, 823, 276, 23 “sick leave / employment excuse” | purpose of the certificate was not annotated |
| Batch 3 | 26.0 | added box | — | designation / FORM_SECTION @ 505, 926, 146, 19 “General Practitioner” | printed specialty under the doctor name was not annotated |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Fernando S. Macaraeg | Fernando | transcription limited to this name component |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 366, 355, 17, 19 “S.” | name component split from patient_name box 5.0 |
| Name split | 28.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 390, 354, 83, 19 “Macaraeg” | name component split from patient_name box 5.0 |

### med_f_023.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | transcription | Acute Viral Gastroenteritis / Mild Dehydration | Acute Viral Gastroenteritis | box split per line; this is line 1 |
| Batch 3 | 14.0 | line box (from 7.0) | — | findings_or_diagnosis “Mild Dehydration” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | Bed rest at home for 2 days  / Oral rehydration salts & soft diet  / Continue medications as prescribed / Avoid strenuous activity | Bed rest at home for 2 days | box split per ticked line; 'Avoid strenuous activity' is unticked on the image and is not boxed |
| Batch 3 | 15.0 | line box (from 8.0) | — | remarks “Oral rehydration salts & soft diet” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 8.0) | — | remarks “Continue medications as prescribed” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 11.0 | transcription | Dr. Roberto Villaluz, MD. | Dr. Roberto L. Villaluz, M.D. | the middle initial 'L.' was missing and 'MD.' corrected to 'M.D.' |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 146, 140, 64, 67 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 239, 165, 366, 19 “Lacson St. cor. B.S. Aquino Drive, Bacolod City, Negros Occidental” | printed clinic address in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 267, 183, 316, 17 “(034) 433-1288 info@metrobacolodmed.com.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | document_number / FORM_SECTION @ 572, 277, 129, 20 “MBMC-2025-0724” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 285, 494, 53, 19 “118/76” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 295, 514, 25, 20 “74” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 289, 535, 39, 19 “36.6” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 297, 555, 21, 19 “16” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 139, 848, 248, 25 “medical excuse / sick leave” | purpose of the certificate was not annotated |
| Batch 3 | 26.0 | added box | — | designation / FORM_SECTION @ 464, 953, 273, 20 “Internal Medicine / Attending Physician” | printed specialty under the doctor name was not annotated |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Eduardo V. Gonzaga | Eduardo | transcription limited to this name component |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 363, 372, 18, 19 “V.” | name component split from patient_name box 5.0 |
| Name split | 28.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 388, 371, 75, 20 “Gonzaga” | name component split from patient_name box 5.0 |

### med_f_024.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 7.0 | transcription | - Acute Upper Respiratory Tract Infection (URTI) / - Pharyngitis | Acute Upper Respiratory Tract Infection (URTI) | box split per line; the bullet dashes are not boxed |
| Batch 3 | 14.0 | line box (from 7.0) | — | findings_or_diagnosis “Pharyngitis” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 8.0 | transcription | [X] Stricthomerestfor2days  / [X] Symptomatic medications s（paracetamol,antihistamine) / [X] Increase fluid intake and warm saline gargles  / [] Follow-up check-up if symptoms persist | [X] Strict home rest for 2 days | box split per ticked line; word spaces restored; the unticked follow-up option is not boxed |
| Batch 3 | 15.0 | line box (from 8.0) | — | remarks “[X] Symptomatic medications (paracetamol, antihistamine)” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 8.0) | — | remarks “[X] Increase fluid intake and warm saline gargles” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 3 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 17.0 | added box | — | hospital_name / FORM_SECTION @ 237, 136, 283, 24 “& HEALTHCARE CENTER” | second line of the printed hospital name was not annotated |
| Batch 3 | 18.0 | added box | — | logo / LOGO @ 123, 103, 99, 101 “” | the clinic logo in the header was not annotated |
| Batch 3 | 19.0 | added box | — | address / FORM_SECTION @ 236, 164, 274, 17 “Veterans Avenue, Zamboanga City, 7000” | printed clinic address in the header was not annotated |
| Batch 3 | 20.0 | added box | — | contact_no / FORM_SECTION @ 256, 184, 333, 17 “(062) 991-2345 contact@zcgh-healthcare.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 21.0 | added box | — | document_number / FORM_SECTION @ 558, 291, 127, 17 “ZCGH-2025-1102” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 261, 509, 63, 19 “110/70” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 229, 530, 25, 19 “72” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 242, 552, 43, 19 “37.2” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 273, 574, 22, 19 “17” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 26.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 640, 838, 90, 21 “sick leave” | purpose of the certificate was not annotated; line 1 of 2 |
| Batch 3 | 27.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 131, 862, 88, 21 “clearance” | purpose of the certificate was not annotated; line 2 of 2 |
| Batch 3 | 28.0 | added box | — | designation / FORM_SECTION @ 466, 969, 278, 17 “General Practitioner / Family Medicine” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Mariam K. Abdul | Mariam | transcription limited to this name component |
| Name split | 29.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 359, 390, 23, 20 “K.” | name component split from patient_name box 4.0 |
| Name split | 30.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 384, 390, 58, 20 “Abdul” | name component split from patient_name box 4.0 |

### med_f_025.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 1.0 | transcription | PAMPANGA REGIONAL MEDICAL DIAGNOSTIC CLINIC | PAMPANGA REGIONAL MEDICAL & DIAGNOSTIC CLINIC | the '&' was missing |
| Batch 3 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 6.0 | transcription | - Acute Musculoskeletal Strain (Lower Back) / - Muscle Spasm, mild | Acute Musculoskeletal Strain (Lower Back) | box split per line; the bullet dashes are not boxed |
| Batch 3 | 14.0 | line box (from 6.0) | — | findings_or_diagnosis “Muscle Spasm, mild” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | Rest from strenuous physica lwork for 3 days / Continue prescribed muscle relacant & analgesics  / apply warm compress and rest | Rest from strenuous physical work for 3 days | box split per ticked line; typos corrected ('physica lwork', 'relacant'); the unticked follow-up option is not boxed |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “Continue prescribed muscle relaxant & analgesics” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 16.0 | line box (from 7.0) | — | remarks “Apply warm compress and rest” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 9.0 | transcription | Dr. Emmanuel  T. Santos, M.D. | Dr. Emmanuel T. Santos, M.D. | double space removed |
| Batch 3 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 3 | 12.0 | transcription | 8Lot 22, Brgy. Dolores, City of San Fernando, Pampanga, | Blk 8 Lot 22, Brgy. Dolores, City of San Fernando, Pampanga | transcription read '8Lot 22, ...'; the image reads 'Blk 8 Lot 22, ...' |
| Batch 3 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 17.0 | added box | — | logo / LOGO @ 101, 116, 83, 83 “” | the clinic logo in the header was not annotated |
| Batch 3 | 18.0 | added box | — | address / FORM_SECTION @ 191, 121, 424, 47 “McArthur Highway, Brgy. San Agustin, City of San Fernando, Pampanga” | printed clinic address in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 192, 162, 97, 21 “(045) 961-4820” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | document_number / FORM_SECTION @ 563, 231, 135, 26 “PRMC-2025-0814” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 276, 458, 64, 23 “130/80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 289, 480, 27, 21 “80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 282, 501, 42, 21 “36.5” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 294, 523, 22, 20 “16” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 151, 816, 299, 43 “medical clearance / work excuse” | purpose of the certificate was not annotated |
| Batch 3 | 26.0 | added box | — | designation / FORM_SECTION @ 457, 903, 326, 46 “General Practitioner / Occupational Medicine” | printed specialty under the doctor name was not annotated |
| Name split | 5.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Jose Maria C. Pineda | Jose Maria | transcription limited to this name component |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 380, 349, 23, 19 “C.” | name component split from patient_name box 5.0 |
| Name split | 28.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 406, 344, 63, 23 “Pineda” | name component split from patient_name box 5.0 |

### med_f_026.jpg

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 3 | 6.0 | transcription | Acute Gastritis / Mild Dyspepsia | Acute Gastritis | box split per line; the bullet points are not boxed |
| Batch 3 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “Mild Dyspepsia” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 3 | 7.0 | transcription | Strict bed rest for 2 days (November 29-30, 2025) /  Soft, bland diet; avoidance of spicy, fatty, and acidic foods / Take prescribed medications as directed (proton pump inhibitors, antacids) / Return for follow-up evaluation if symptoms persist or worsen | [X] Strict bed rest for 2 days (November 29-30, 2025) | box split per ticked line; the '[X]' tick marks are part of each line |
| Batch 3 | 13.0 | line box (from 7.0) | — | remarks “[X] Soft, bland diet; avoidance of spicy, fatty, and acidic foods” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 14.0 | line box (from 7.0) | — | remarks “[X] Take prescribed medications as directed (proton pump inhibitors, antacids)” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 15.0 | line box (from 7.0) | — | remarks “[X] Return for follow-up evaluation if symptoms persist or worsen” | line 4 of box 7.0 (multi-line box split into one box per line) |
| Batch 3 | 9.0 | transcription | DR: REGINA ISABEL S. SANTOS M.D. | DR. REGINA ISABEL S. SANTOS, M.D. | 'DR:' corrected to 'DR.' and the comma before 'M.D.' restored |
| Batch 3 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 3 | 16.0 | added box | — | logo / LOGO @ 205, 186, 77, 70 “” | the clinic logo in the header was not annotated |
| Batch 3 | 17.0 | added box | — | address / FORM_SECTION @ 289, 218, 329, 11 “Suite 408, Tower 1, Ayala Avenue cor. Salcedo St., Makati City, Metro Manila” | printed clinic address in the header was not annotated |
| Batch 3 | 18.0 | added box | — | contact_no / FORM_SECTION @ 289, 230, 241, 11 “Tel: (02) 8612-5904 \| Email: info@ayalasalcedoclinic.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 19.0 | added box | — | contact_no / FORM_SECTION @ 288, 242, 121, 11 “www.ayalasalcedoclinic.ph” | printed clinic contact line in the header was not annotated |
| Batch 3 | 20.0 | added box | — | document_number / FORM_SECTION @ 589, 310, 89, 14 “AS-2025-0492” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 3 | 21.0 | added box | — | age / FORM_SECTION @ 551, 384, 40, 15 “32” | patient age '32' ('and aged ... years old') was not annotated |
| Batch 3 | 22.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 309, 478, 90, 17 “110/75 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 23.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 309, 494, 54, 17 “78 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 24.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 309, 510, 54, 17 “36.6 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 25.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 308, 526, 55, 17 “16 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 3 | 26.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 308, 542, 362, 17 “Epigastric tenderness upon superficial palpation, mild nausea,” | physical examination finding was not annotated (findings_or_diagnosis, as exam findings in med_a_002); line 1 of 2 |
| Batch 3 | 27.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 308, 558, 83, 17 “hyperacidity.” | physical examination finding was not annotated (findings_or_diagnosis, as exam findings in med_a_002); line 2 of 2 |
| Batch 3 | 28.0 | added box | — | purpose / FORM_SECTION @ 571, 755, 141, 20 “sick leave and medical” | purpose of the certificate was not annotated; line 1 of 2 |
| Batch 3 | 29.0 | added box | — | purpose / FORM_SECTION @ 144, 779, 65, 19 “clearance” | purpose of the certificate was not annotated; line 2 of 2 |
| Batch 3 | 30.0 | added box | — | designation / FORM_SECTION @ 496, 883, 226, 17 “Internal Medicine - Gastroenterology” | printed specialty under the doctor name was not annotated |
| Batch 3 | 31.0 | added box | — | license_no / FORM_SECTION @ 658, 901, 64, 17 “0138421” | printed PRC license number was not annotated |
| Name split | 4.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | CARLOS MIGUEL V. DE LEON | CARLOS MIGUEL | transcription limited to this name component |
| Name split | 32.0 | added box | — | middle_initial / FORM_SECTION @ 400, 386, 13, 14 “V.” | name component split from patient_name box 4.0 |
| Name split | 33.0 | added box | — | surname / FORM_SECTION @ 414, 385, 57, 15 “DE LEON” | name component split from patient_name box 4.0 |

### med_f_027.jpg

`relative_path` repaired; 15 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 1.0 | transcription | ST; JUDE HEALTH CARDIOVASCULAR CENTER | ST. JUDE HEALTH & CARDIOVASCULAR CENTER | box split per line; 'ST;' corrected to 'ST.' and the missing '&' restored |
| Batch 2 | 15.0 | line box (from 1.0) | — | address “12 Sampaguita St., Brgy. Malaya, Quezon City” | line 2 of box 1.0 (multi-line box split into one box per line); the header box covered the clinic name and the printed clinic address line under it; the address line is labelled address |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 9.0 | transcription | Cleared for elective ophthalmologic procedure. Continue regular maintenance meds w/ BP monitoring pre-op. | Cleared for elective ophthalmologic | box split per line; this is line 1 |
| Batch 2 | 16.0 | line box (from 9.0) | — | remarks “procedure. Continue regular maintenance meds w/ BP” | line 2 of box 9.0 (multi-line box split into one box per line) |
| Batch 2 | 17.0 | line box (from 9.0) | — | remarks “monitoring pre-op.” | line 3 of box 9.0 (multi-line box split into one box per line) |
| Batch 2 | 11.0 | transcription | Dr, Elena M. Villareal, MD | Dr. Elena M. Villareal, MD | 'Dr,' corrected to 'Dr.' |
| Batch 2 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 12.0 | transcription | OJ SYN-983142 | SYN-983142 | leading 'OJ' was an OCR artefact of the printed 'No.:' |
| Batch 2 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 14.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 18.0 | added box | — | recipient / HANDWRITTEN_ENTRY @ 448, 754, 623, 71 “Ophthalmic Surgeon / Attending” | handwritten addressee after 'DEAR DOCTOR:' was not annotated (recipient, as in med_a) |
| Batch 2 | 19.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 315, 1092, 984, 72 “(+) HPN x 10 yrs on Telmisartan, (+) DM II on” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 1 of 2 |
| Batch 2 | 20.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 375, 1160, 412, 60 “Metformin, CKD III” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 2 of 2 |
| Batch 2 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 259, 1237, 157, 67 “140/90” | handwritten vital sign (BP) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 649, 1238, 64, 51 “82” | handwritten vital sign (CR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 950, 1237, 45, 46 “18” | handwritten vital sign (RR) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 1254, 1231, 151, 49 “36.5 C” | handwritten vital sign (Temp) was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 2 | 25.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 562, 1474, 403, 83 “Cataract Surgery” | handwritten proposed procedure was not annotated |
| Batch 2 | 26.0 | added box | — | designation / FORM_SECTION @ 900, 2024, 511, 51 “Internal Medicine - Cardiology” | printed specialty under the doctor name was not annotated |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Hernandez, Danilo S. | Hernandez, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 678, 924, 153, 59 “Danilo” | name component split from patient_name box 5.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 856, 923, 51, 56 “S.” | name component split from patient_name box 5.0 |

### med_f_028.jpg

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 13.0 | line box (from 1.0) | — | hospital_name “*A non-stock, non-profit & PCNC Accredited*” | line 2 of box 1.0 (multi-line box split into one box per line) |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | label_name | age | surname | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | transcription | Santiago, Bernard | Santiago | box split into surname and first name |
| Batch 2 | 14.0 | line box (from 4.0) | — | first_name “Bernard” | line 2 of box 4.0 (multi-line box split into one box per line); the box held the patient name, not the age; split into surname and first name as in med_a_003 |
| Batch 2 | 5.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | the line is part of the doctor's rubber stamp block, not a printed form section |
| Batch 2 | 5.0 | transcription | 4 471613 | License # 427573 | transcription read '4 471613'; the stamp reads 'License # 427573' |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 9.0 | label_name | diagnosis | findings_or_diagnosis | the findings after 'was found to have' are labelled findings_or_diagnosis in the authentic counterpart med_a_003 |
| Batch 2 | 9.0 | transcription |  | Advanced Glaucoma, OU -> S/P Trabeculectomy, OU. | transcription was empty; filled from the image, one line per box |
| Batch 2 | 15.0 | line box (from 9.0) | — | findings_or_diagnosis “Failed Trabeculectomy, OD.” | line 2 of box 9.0 (multi-line box split into one box per line) |
| Batch 2 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 10.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covers the doctor's handwritten signature (its text was already '[signature]'); the stamp lines it also covered are now separate boxes |
| Batch 2 | 10.0 | label_name | hospital_stamp | doctor_signature | the box covers the doctor's handwritten signature (its text was already '[signature]'); the stamp lines it also covered are now separate boxes |
| Batch 2 | 11.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | the box covers the blue 'Attending Ophthalmologist' rubber stamp (its text was already '[stamp]'), not a license number |
| Batch 2 | 11.0 | label_name | license_no | hospital_stamp | the box covers the blue 'Attending Ophthalmologist' rubber stamp (its text was already '[stamp]'), not a license number |
| Batch 2 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 12.0 | transcription | SYN- 124S73 | SYN-127573 | transcription read 'SYN- 124S73'; the image reads 'SYN-127573' |
| Batch 2 | 16.0 | added box | — | logo / LOGO @ 75, 395, 265, 110 “” | the eye logo in the header was not annotated (logo, as in med_a_003) |
| Batch 2 | 17.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 325, 1316, 741, 60 “For Ahmed Valve Implantation, OD.” | handwritten advised procedure was not annotated (procedure, as in med_a_003) |
| Batch 2 | 18.0 | added box | — | purpose / FORM_SECTION @ 435, 1529, 376, 39 “(Except Medico-Legal Purpose)” | printed purpose clause was not annotated (purpose, as in med_a_003) |
| Batch 2 | 19.0 | added box | — | doctor_name / STAMP_OR_SEAL @ 445, 1619, 210, 38 “Johe G. Mattisr, MD DIF60” | doctor stamp block line 1 (name) was not annotated separately |
| Batch 2 | 20.0 | added box | — | designation / STAMP_OR_SEAL @ 472, 1661, 126, 36 “Ophthalmology” | doctor stamp block line 2 (specialty) was not annotated separately |
| Batch 2 | 21.0 | added box | — | designation / FORM_SECTION @ 197, 1747, 320, 38 “Attending Ophthalmologist” | printed signatory title was not annotated (designation, as in med_a_003) |

### med_f_029.jpg

`relative_path` repaired; 15 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 2 | 1.0 | label_name | hospital_name | doctor_name | the letterhead line is the doctor's name, not a hospital name |
| Batch 2 | 1.0 | transcription | Dr: Fernando G. Ocampo, MD | Dr. Fernando G. Ocampo, MD | 'Dr:' corrected to 'Dr.' |
| Batch 2 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 4.0 | transcription | 38 Kamagong St., Brgy. Sta. Nino, Marikina City | 38 Kamagong St., Brgy. | box split per line; 'Sta.' corrected to 'Sto.' as written |
| Batch 2 | 15.0 | line box (from 4.0) | — | address “Sto. Nino, Marikina City” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 2 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 7.0 | transcription | Dx: Bilateral Senile Cataract, OU; DM II, controlled; HPN St. I. | Dx: Bilateral Senile Cataract, OU; DM II, | box split per line; this is line 1 |
| Batch 2 | 16.0 | line box (from 7.0) | — | findings_or_diagnosis “controlled; HPN St. I.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 2 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 8.0 | transcription | Advice: Cleared for planned phacoemulsification, OD under local anesthesia; continue Metformin & Losartan. | Advice: Cleared for planned phacoemulsifi- | box split per line; this is line 1 |
| Batch 2 | 17.0 | line box (from 8.0) | — | remarks “cation, OD under local anesthesia;” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 2 | 18.0 | line box (from 8.0) | — | remarks “continue Metformin & Losartan.” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 2 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 2 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is handwritten in pen, not a printed form section |
| Batch 2 | 19.0 | added box | — | designation / FORM_SECTION @ 484, 596, 601, 33 “INTERNAL MEDICINE - DIABETOLOGY” | printed specialty under the letterhead doctor name was not annotated |
| Batch 2 | 20.0 | added box | — | hospital_name / FORM_SECTION @ 235, 663, 502, 36 “SOLARIS MEDICAL DIAGNOSTICS” | printed clinic name in the header was not annotated |
| Batch 2 | 21.0 | added box | — | address / FORM_SECTION @ 261, 700, 451, 39 “210 Silangan Blvd., Marikina City” | printed clinic address in the header was not annotated |
| Batch 2 | 22.0 | added box | — | remarks / FORM_SECTION @ 307, 736, 360, 37 “MWF: 9:00 AM - 12:00 NN” | printed clinic hours were not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 23.0 | added box | — | hospital_name / FORM_SECTION @ 817, 663, 523, 35 “SAN MATEO FAMILY HEALTH SUITE” | printed clinic name in the header was not annotated |
| Batch 2 | 24.0 | added box | — | address / FORM_SECTION @ 874, 700, 410, 34 “18 Yakal St., San Mateo, Rizal” | printed clinic address in the header was not annotated |
| Batch 2 | 25.0 | added box | — | remarks / FORM_SECTION @ 905, 737, 347, 34 “TThS: 2:00 PM - 5:00 PM” | printed clinic hours were not annotated (remarks, as clinic hours in med_a_017) |
| Batch 2 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 332, 1258, 940, 66 “Seen and examined patient on 04/08/26.” | handwritten certification line was not annotated (remarks, as in med_f_011/012) |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Soriano, Milagros T. | Soriano, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 683, 835, 178, 56 “Milagros” | name component split from patient_name box 3.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 879, 834, 44, 51 “T.” | name component split from patient_name box 3.0 |

### med_f_030.jpg

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | transcription | HPN St. I; Dyslipidemia; s/p PTB (2023) | HPN St. I.; Dyslipidemia; s/p PTB (2023) | transcription corrected to the text on the image |
| Batch 5 | 8.0 | transcription | May undergo contemplated pterygium excision, OS. Continue antihypertensive & lipid-lowering meds. Hold aspirin 5 days pre-op. | May undergo contemplated pterygium excision, | box split per line; this is line 1 |
| Batch 5 | 14.0 | line box (from 8.0) | — | remarks “OS. Continue antihypertensive & lipid-lowering” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 5 | 15.0 | line box (from 8.0) | — | remarks “meds. Hold aspirin 5 days pre-op.” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 5 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 9.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covers the handwritten doctor signature, not a stamp |
| Batch 5 | 9.0 | transcription | [stamp] | [signature] | placeholder updated from '[stamp]' to '[signature]' |
| Batch 5 | 10.0 | transcription | Dr. Elena M: Villareal, MD | Dr. Elena M. Villareal, MD | transcription read 'Dr. Elena M: Villareal, MD'; the image has a period after 'M' |
| Batch 5 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 16.0 | added box | — | address / FORM_SECTION @ 487, 569, 539, 58 “94 Pag-asa Ave., Vista Verde City” | printed clinic address in the header was not annotated |
| Batch 5 | 17.0 | added box | — | designation / FORM_SECTION @ 853, 1897, 468, 53 “Internal Medicine - Cardiology” | printed specialty under the doctor name was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Alcantara, Nestor J. | Alcantara, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 821, 950, 160, 59 “Nestor” | name component split from patient_name box 4.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 979, 949, 32, 55 “J.” | name component split from patient_name box 4.0 |

### med_f_030.png

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Orphan 030 retype | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL (orphan row, no image on disk; geometry left unchanged) |
| Orphan 030 retype | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL (orphan row, no image on disk; geometry left unchanged) |
| Orphan 030 removal | 1.0 | removed box | hospital_name FORM_SECTION [223.0,205.0,448.0,51.0] 'RIVERDALE EYE GENERAL CLINIC' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 2.0 | removed box | document_title FORM_SECTION [336.0,325.0,389.0,49.0] 'MEDICAL CERTIFICATE' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 3.0 | removed box | date_issue FORM_SECTION [719.0,377.0,190.0,44.0] '12/01/24' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 4.0 | removed box | age FORM_SECTION [769.0,521.0,46.0,34.0] 'Alcantara, Nestor J.' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 5.0 | removed box | patient_name FORM_SECTION [367.0,522.0,320.0,40.0] '32' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 6.0 | removed box | address FORM_SECTION [247.0,562.0,628.0,44.0] '140 Acacia St., Brgy. Masagana, Bayan Norte' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 7.0 | removed box | findings_or_diagnosis FORM_SECTION [176.0,690.0,389.0,79.0] 'HPN St. I; Dyslipidemia; s/p PTB (2023)' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 8.0 | removed box | hospital_stamp STAMP_OR_SEAL [764.0,796.0,245.0,145.0] 'May undergo contemplated pterygium excision, OS. Continue antihypertensive & lipid-lowering meds. Hold aspirin 5 days pre-op.' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 9.0 | removed box | hospital_stamp STAMP_OR_SEAL [736.0,1139.0,150.0,151.0] '' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | 10.0 | removed box | license_no FORM_SECTION [755.0,1225.0,131.0,39.0] '0123456' | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |
| Orphan 030 removal | image | removed image-level row | CLEAR SYNTHETIC_MANIPULATED | — | orphan row: med_f_030.png is not on disk (the image is med_f_030.jpg, annotated separately); deletion approved by the user |

### med_f_031.png

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | transcription | Rivermere Eye General Clinic | Rivermere Eye & General Clinic (FICTIONAL) | transcription dropped the '&' and '(FICTIONAL)' |
| Batch 4 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 7.0 | label_name | hospital_stamp | doctor_name | the box held the doctor's rubber stamp block; each stamp line is now its own box, this one is the doctor's name (as in med_a_003) |
| Batch 4 | 7.0 | transcription | [stamp] | DR. ADRIAN M. DE LEON, M.D. | stamp block split per line; this is the name line |
| Batch 4 | 8.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | the licence line is part of the doctor's rubber stamp |
| Batch 4 | 8.0 | transcription | 0123456 | Lic. No.: 0123456 (Fictional) | the whole stamp line is transcribed, as in med_a_003 |
| Batch 4 | 9.0 | box_type | FORM_SECTION | STAMP_OR_SEAL | the PTR line is part of the doctor's rubber stamp |
| Batch 4 | 9.0 | transcription | 6543210 | PTR No.: 6543210 (Fictional) | the whole stamp line is transcribed, as in med_a_003 |
| Batch 4 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the body text is handwritten, not a printed form section |
| Batch 4 | 10.0 | transcription | This is to certify that the above-named patient was seen and examined today for eye and generat evaluation. / Findings: VA OD 20/20, OS 20/20. NO significant abnormal noted. Overall, BP 120/80 mmHg, PR 76 hpm, atebrile. / This certification is issued upon the patients request for whatever legal puropor it may serve. | This is to certify that the above-named | box split per line; OCR slips corrected ('generat', 'abnormal', 'hpm', 'atebrile', 'puropor') |
| Batch 4 | 13.0 | line box (from 10.0) | — | remarks “patient was seen and examined today” | line 2 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 14.0 | line box (from 10.0) | — | remarks “for eye and general evaluation.” | line 3 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 15.0 | line box (from 10.0) | — | findings_or_diagnosis “Findings: VA OD 20/20, OS 20/20. No” | line 4 of box 10.0 (multi-line box split into one box per line); the findings sentence (VA, BP, PR) is labelled findings_or_diagnosis, as findings in med_a |
| Batch 4 | 16.0 | line box (from 10.0) | — | findings_or_diagnosis “significant abnormality noted. Overall, BP” | line 5 of box 10.0 (multi-line box split into one box per line); the findings sentence (VA, BP, PR) is labelled findings_or_diagnosis, as findings in med_a |
| Batch 4 | 17.0 | line box (from 10.0) | — | findings_or_diagnosis “120/80 mmHg, PR 76 bpm, afebrile.” | line 6 of box 10.0 (multi-line box split into one box per line); the findings sentence (VA, BP, PR) is labelled findings_or_diagnosis, as findings in med_a |
| Batch 4 | 18.0 | line box (from 10.0) | — | remarks “He is medically fit / cleared to return” | line 7 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 19.0 | line box (from 10.0) | — | remarks “to work / school and may resume his” | line 8 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 20.0 | line box (from 10.0) | — | remarks “usual activities.” | line 9 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 21.0 | line box (from 10.0) | — | remarks “This certification is issued upon the” | line 10 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 22.0 | line box (from 10.0) | — | remarks “patient's request for whatever legal purpose” | line 11 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 23.0 | line box (from 10.0) | — | remarks “it may serve.” | line 12 of box 10.0 (multi-line box split into one box per line) |
| Batch 4 | 12.0 | transcription | MEDICAL CERTTETCATE | MEDICAL CERTIFICATE | 'CERTTETCATE' corrected to 'CERTIFICATE' |
| Batch 4 | 24.0 | added box | — | doctor_name / FORM_SECTION @ 143, 238, 288, 41 “Dr. Adrian M. De Leon, M.D.” | printed letterhead doctor name was not annotated |
| Batch 4 | 25.0 | added box | — | designation / FORM_SECTION @ 142, 268, 285, 37 “Ophthalmologist – General Medicine” | printed letterhead specialty was not annotated |
| Batch 4 | 26.0 | added box | — | license_no / FORM_SECTION @ 146, 293, 221, 29 “Lic. No.: 0123456 (Fictional)” | printed letterhead licence line was not annotated |
| Batch 4 | 27.0 | added box | — | ptr_no / FORM_SECTION @ 143, 317, 227, 26 “PTR No.: 6543210 (Fictional)” | printed letterhead PTR line was not annotated |
| Batch 4 | 28.0 | added box | — | address / FORM_SECTION @ 468, 276, 213, 30 “2/F Sunvale Bldg., Commonwealth Ave.,” | printed main-clinic address was not annotated; line 1 of 2 |
| Batch 4 | 29.0 | added box | — | address / FORM_SECTION @ 470, 295, 160, 23 “Tandang Sora, Quezon City” | printed main-clinic address was not annotated; line 2 of 2 |
| Batch 4 | 30.0 | added box | — | remarks / FORM_SECTION @ 471, 338, 200, 18 “Mon – Fri: 9:00 AM – 5:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 31.0 | added box | — | remarks / FORM_SECTION @ 467, 354, 171, 16 “Sat: 9:00 AM – 12:00 NN” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 32.0 | added box | — | address / FORM_SECTION @ 749, 295, 161, 21 “Unit 103, Northview Plaza,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 4 | 33.0 | added box | — | address / FORM_SECTION @ 749, 312, 139, 20 “Fairview, Quezon City” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 4 | 34.0 | added box | — | remarks / FORM_SECTION @ 749, 354, 197, 16 “Mon – Fri: 1:00 PM – 8:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 35.0 | added box | — | remarks / FORM_SECTION @ 750, 369, 158, 15 “Sat: 9:00 AM – 3:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 36.0 | added box | — | designation / STAMP_OR_SEAL @ 553, 1262, 303, 25 “Ophthalmologist – General Medicine” | doctor stamp block line 2 (specialty) was not annotated separately |
| Name split | 3.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Mark Joseph R. Villanueva | Mark Joseph | transcription limited to this name component |
| Name split | 37.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 473, 401, 40, 35 “R.” | name component split from patient_name box 3.0 |
| Name split | 38.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 513, 402, 120, 37 “Villanueva” | name component split from patient_name box 3.0 |

### med_f_032.png

`relative_path` repaired; 9 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 2.0 | transcription | Hypertension, controlled. No signs of acute cardiopulmonary compromise. Cardiopulmonary fitness: acceptable. | Hypertension, controlled. | box split per line; this is line 1 |
| Batch 4 | 9.0 | line box (from 2.0) | — | findings_or_diagnosis “No signs of acute cardiopulmonary compromise.” | line 2 of box 2.0 (multi-line box split into one box per line) |
| Batch 4 | 10.0 | line box (from 2.0) | — | findings_or_diagnosis “Cardiopulmonary fitness: acceptable.” | line 3 of box 2.0 (multi-line box split into one box per line) |
| Batch 4 | 3.0 | box_type | SIGNATURE | STAMP_OR_SEAL | the box covers the clinic's rubber stamp (its text was already '[stamp]'), not a signature |
| Batch 4 | 3.0 | label_name | doctor_signature | hospital_stamp | the box covers the clinic's rubber stamp (its text was already '[stamp]'), not a signature |
| Batch 4 | 4.0 | transcription | Dela Cruz Manicel T. | Dela Cruz, Maricel T. | transcription read 'Dela Cruz Manicel T.'; the image reads 'Dela Cruz, Maricel T.' |
| Batch 4 | 7.0 | transcription | BIk 5 Lot12 Brgy. Fairview, QC | Blk 5 Lot 12, Brgy. Fairview, QC | 'BIk' corrected to 'Blk', spacing and comma restored |
| Batch 4 | 11.0 | added box | — | logo / LOGO @ 168, 98, 116, 99 “” | the clinic logo in the header was not annotated |
| Batch 4 | 12.0 | added box | — | hospital_name / FORM_SECTION @ 333, 113, 526, 47 “Rivermount Cardio-Pulmo Clinic (FICTIONAL)” | printed clinic name in the header was not annotated |
| Batch 4 | 13.0 | added box | — | address / FORM_SECTION @ 353, 170, 453, 34 “Unit 2, San Isidro St., Brgy. San Roque, Quezon City, Philippines” | printed clinic address in the header was not annotated |
| Batch 4 | 14.0 | added box | — | contact_no / FORM_SECTION @ 497, 199, 173, 25 “Tel. No.: (02) 8891-7740” | printed clinic contact line in the header was not annotated |
| Batch 4 | 15.0 | added box | — | document_title / FORM_SECTION @ 353, 272, 404, 38 “MEDICAL CERTIFICATE” | printed document title was not annotated |
| Batch 4 | 16.0 | added box | — | document_title / FORM_SECTION @ 336, 317, 439, 28 “CARDIOPULMONARY CLEARANCE” | printed document subtitle was not annotated |
| Batch 4 | 17.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 416, 586, 445, 42 “HTN (2019), mild asthma (childhood),” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 1 of 2 |
| Batch 4 | 18.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 217, 629, 611, 39 “no DM, no known heart disease, no previous surgery.” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 2 of 2 |
| Batch 4 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 283, 720, 86, 37 “140/90” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 594, 718, 39, 25 “82” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 857, 712, 34, 26 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 22.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 287, 904, 398, 48 “Planned: Cataract extraction (OD)” | handwritten planned procedure was not annotated |
| Batch 4 | 23.0 | added box | — | remarks / FORM_SECTION @ 206, 1002, 268, 21 “Cleared for the above procedure.” | the ticked recommendation was not annotated |
| Batch 4 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 240, 1043, 560, 53 “Continue maintenance meds (Amlodipine 5mg OD)” | handwritten precaution was not annotated; line 1 of 2 |
| Batch 4 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 240, 1083, 284, 45 “Monitor BP perioperatively.” | handwritten precaution was not annotated; line 2 of 2 |
| Batch 4 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 285, 1249, 229, 47 “Fit for procedure.” | handwritten remark was not annotated |
| Batch 4 | 27.0 | added box | — | designation / FORM_SECTION @ 744, 1331, 164, 32 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Dela Cruz, Maricel T. | Dela Cruz, | transcription limited to this name component |
| Name split | 28.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 411, 408, 95, 34 “Maricel” | name component split from patient_name box 4.0 |
| Name split | 29.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 520, 411, 27, 28 “T.” | name component split from patient_name box 4.0 |

### med_f_033.png

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | transcription | BRIGHTVISION EYE CLINIC | BRIGHTVISION EYE CLINIC (FICTIONAL) | transcription dropped '(FICTIONAL)' |
| Batch 4 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | transcription | - Acute Conjunctivitis, OU / - R/O Allergic component | Acute Conjunctivitis, OU | box split per line; the bullet dashes are not boxed |
| Batch 4 | 14.0 | line box (from 7.0) | — | findings_or_diagnosis “R/O Allergic component” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 4 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 8.0 | transcription | - ofloxacin eye drops 1 gtt ou QID x 7 days. / - Artificial tears 1 gtt OU PRN / - Cold compress 10-15 mins BID / - Ophthalmology folloy-up in 1 week or earlier if symptoms persist. | Ofloxacin eye drops 1 gtt OU QID x 7 days | box split per line; the bullet dashes are not boxed and 'folloy' corrected |
| Batch 4 | 15.0 | line box (from 8.0) | — | remarks “Artificial tears 1 gtt OU PRN” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 4 | 16.0 | line box (from 8.0) | — | remarks “Cold compress 10-15 mins BID” | line 3 of box 8.0 (multi-line box split into one box per line) |
| Batch 4 | 17.0 | line box (from 8.0) | — | remarks “Ophthalmology follow-up in 1 week or earlier” | line 4 of box 8.0 (multi-line box split into one box per line) |
| Batch 4 | 18.0 | line box (from 8.0) | — | remarks “if symptoms persist.” | line 5 of box 8.0 (multi-line box split into one box per line) |
| Batch 4 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 11.0 | transcription | 98765 | 9876543 | transcription read '98765'; the image reads '9876543' |
| Batch 4 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 19.0 | added box | — | logo / LOGO @ 113, 146, 124, 64 “” | the clinic logo in the header was not annotated |
| Batch 4 | 20.0 | added box | — | address / FORM_SECTION @ 315, 163, 494, 47 “Unit 3, J.P. Rizal St., Brgy. Central, Quezon City, Philippines” | printed clinic address in the header was not annotated |
| Batch 4 | 21.0 | added box | — | contact_no / FORM_SECTION @ 451, 197, 209, 32 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Alvarez, Marco D. | Alvarez, | transcription limited to this name component |
| Name split | 22.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 524, 489, 89, 36 “Marco” | name component split from patient_name box 5.0 |
| Name split | 23.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 632, 488, 34, 32 “D.” | name component split from patient_name box 5.0 |

### med_f_034.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 8.0 | transcription | Adrian M.Villacorta, M.D. | Adrian M. Villacorta, M.D. (FICTIONAL) | missing space after 'M.' and '(FICTIONAL)' restored |
| Batch 4 | 9.0 | transcription | This is to clarify that the above-named patient was seen and examined today. Due to complaint of productive cough, colds, and mild fever for 3 days. / A/P: Acute URTI, likely viral. / The patients is clinically stable, afebrile, and fit to return to worl/school: / This serves as a medical clearance. | This is to certify that the above-named | box split per line; OCR slips corrected ('clarify', 'patients', 'worl') |
| Batch 4 | 13.0 | line box (from 9.0) | — | remarks “patient was seen and examined today” | line 2 of box 9.0 (multi-line box split into one box per line) |
| Batch 4 | 14.0 | line box (from 9.0) | — | remarks “due to complaint of productive cough, colds” | line 3 of box 9.0 (multi-line box split into one box per line) |
| Batch 4 | 15.0 | line box (from 9.0) | — | remarks “and mild fever for 3 days.” | line 4 of box 9.0 (multi-line box split into one box per line) |
| Batch 4 | 16.0 | line box (from 9.0) | — | findings_or_diagnosis “A/P: Acute URTI, likely viral.” | line 5 of box 9.0 (multi-line box split into one box per line); the assessment line 'A/P: Acute URTI, likely viral.' is a diagnosis (findings_or_diagnosis) |
| Batch 4 | 17.0 | line box (from 9.0) | — | remarks “The patient is clinically stable, afebrile,” | line 6 of box 9.0 (multi-line box split into one box per line) |
| Batch 4 | 18.0 | line box (from 9.0) | — | remarks “and fit to return to work/school.” | line 7 of box 9.0 (multi-line box split into one box per line) |
| Batch 4 | 19.0 | line box (from 9.0) | — | remarks “This serves as a medical clearance.” | line 8 of box 9.0 (multi-line box split into one box per line) |
| Batch 4 | 11.0 | transcription | Family Clinic Rivermere M | Rivermere Family Clinic (FICTIONAL) | transcription read 'Family Clinic Rivermere M'; the image reads 'Rivermere Family Clinic (FICTIONAL)' |
| Batch 4 | 12.0 | transcription | [logo] |  | logo boxes carry no transcription |
| Batch 4 | 20.0 | added box | — | address / FORM_SECTION @ 208, 227, 205, 28 “Unit 2B, Laurel Plaza Bldg.,” | printed main-clinic address was not annotated; line 1 of 2 |
| Batch 4 | 21.0 | added box | — | address / FORM_SECTION @ 209, 242, 279, 33 “P. Gomez St., Sta. Lucia, Quezon City” | printed main-clinic address was not annotated; line 2 of 2 |
| Batch 4 | 22.0 | added box | — | remarks / FORM_SECTION @ 209, 275, 237, 29 “Mon – Sat: 8:00 AM – 6:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 23.0 | added box | — | remarks / FORM_SECTION @ 209, 295, 201, 27 “Sun: 8:00 AM – 12:00 NN” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 24.0 | added box | — | address / FORM_SECTION @ 633, 206, 190, 32 “2/F Delos Reyes Arcade,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 4 | 25.0 | added box | — | address / FORM_SECTION @ 635, 222, 235, 35 “Mabini Ave., San Mateo, Rizal” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 4 | 26.0 | added box | — | remarks / FORM_SECTION @ 636, 251, 235, 36 “Mon – Fri: 9:00 AM – 5:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 27.0 | added box | — | remarks / FORM_SECTION @ 637, 275, 187, 31 “Sat: 9:00 AM – 2:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 28.0 | added box | — | doctor_name / FORM_SECTION @ 258, 327, 599, 56 “Dr. Adrian M. Villacorta, M.D. (FICTIONAL)” | printed letterhead doctor name was not annotated |
| Batch 4 | 29.0 | added box | — | designation / FORM_SECTION @ 452, 375, 173, 31 “Family Medicine” | printed letterhead specialty was not annotated |
| Batch 4 | 30.0 | added box | — | license_no / FORM_SECTION @ 445, 403, 78, 25 “1234567” | printed letterhead PRC number was not annotated |
| Batch 4 | 31.0 | added box | — | ptr_no / FORM_SECTION @ 621, 396, 89, 25 “9876543” | printed letterhead PTR number was not annotated |
| Batch 4 | 32.0 | added box | — | designation / FORM_SECTION @ 769, 1242, 140, 28 “Family Medicine” | printed specialty under the doctor name was not annotated |
| Batch 4 | 33.0 | added box | — | license_no / FORM_SECTION @ 831, 1264, 97, 26 “1234567” | printed PRC number under the signature was not annotated |
| Name split | 3.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Juan Carlo D. Reyes | Juan Carlo | transcription limited to this name component |
| Name split | 34.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 466, 562, 35, 36 “D.” | name component split from patient_name box 3.0 |
| Name split | 35.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 523, 559, 85, 39 “Reyes” | name component split from patient_name box 3.0 |

### med_f_035.png

`relative_path` repaired; 16 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | transcription | HTN, controlled. Cardiopulmonary status stable | HTN, controlled. Cardiopulmonary status stable. | box split per line; the second assessment line was missing |
| Batch 4 | 16.0 | line box (from 4.0) | — | findings_or_diagnosis “Fit for procedure.” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 4 | 5.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 5.0 | box_type | STAMP_OR_SEAL | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | label_name | hospital_stamp | procedure | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | transcription | Cardiopulmonary clarance for minor surgical  procedure (e.g. excision/biopsy) | Cardiopulmonary clearance for minor surgical | box split per line; 'clarance' corrected |
| Batch 4 | 17.0 | line box (from 5.0) | — | procedure “procedure (e.g. excision / biopsy)” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | transcription | - May proced with planned procedure / - Continue maintenance meds (Amlodipine 5mg OD) / - BP monitoring / - Follow-up in 1 month or as needed. | May proced with planned procedure. | box split per line; the bullet dashes are not boxed |
| Batch 4 | 18.0 | line box (from 6.0) | — | remarks “Continue maintenance meds (Amlodipine 5mg OD)” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 4 | 19.0 | line box (from 6.0) | — | remarks “BP monitoring.” | line 3 of box 6.0 (multi-line box split into one box per line) |
| Batch 4 | 20.0 | line box (from 6.0) | — | remarks “Follow-up in 1 month or as needed.” | line 4 of box 6.0 (multi-line box split into one box per line) |
| Batch 4 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 9.0 | transcription | [logo] |  | logo boxes carry no transcription |
| Batch 4 | 10.0 | transcription | RIVERMED CARDIOPULMONARY CLINIC | RIVERMED CARDIOPULMONARY CLINIC (FICTIONAL) | transcription dropped '(FICTIONAL)' |
| Batch 4 | 14.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 14.0 | label_name | remarks | diagnosis | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 14.0 | transcription | (+)HTN OD x5.yrs on  Amlodipine smg / (-) DM, (-) asthma, (-) PTB | (+) HTN x 5 yrs, on Amlodipine 5mg OD | box split per line; OCR slips corrected ('OD x5.yrs', 'smg') |
| Batch 4 | 21.0 | line box (from 14.0) | — | diagnosis “(-) DM, (-) asthma, (-) PTB” | line 2 of box 14.0 (multi-line box split into one box per line) |
| Batch 4 | 22.0 | added box | — | address / FORM_SECTION @ 373, 210, 424, 38 “Riverside Ave., Brgy. San Isidro, Quezon City, Philippines” | printed clinic address in the header was not annotated |
| Batch 4 | 23.0 | added box | — | contact_no / FORM_SECTION @ 496, 237, 176, 28 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 4 | 24.0 | added box | — | document_title / FORM_SECTION @ 353, 328, 343, 36 “(Cardiopulmonary Clearance)” | printed document subtitle was not annotated |
| Batch 4 | 25.0 | added box | — | document_number / HANDWRITTEN_ENTRY @ 802, 370, 139, 45 “CP-02654” | handwritten reference number (Ref. No.) was not annotated (document_number) |
| Batch 4 | 26.0 | added box | — | occupation / HANDWRITTEN_ENTRY @ 321, 569, 94, 27 “Driver” | handwritten occupation was not annotated |
| Batch 4 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 239, 738, 218, 39 “138/86 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 598, 731, 97, 31 “78 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 849, 726, 123, 31 “18 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 30.0 | added box | — | designation / FORM_SECTION @ 736, 1242, 193, 24 “Attending Physician” | printed signatory title was not annotated |
| Name split | 2.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Marco D. Sarte | Marco | transcription limited to this name component |
| Name split | 31.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 452, 507, 23, 26 “D.” | name component split from patient_name box 2.0 |
| Name split | 32.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 499, 500, 70, 30 “Sarte” | name component split from patient_name box 2.0 |

### med_f_036.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | transcription | ClearVision Eye Care Clinic | ClearVision Eye Care Clinic (FICTIONAL) | transcription dropped '(FICTIONAL)' |
| Batch 4 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 10.0 | transcription | PtR- 7719064 | PTR-7719064 | transcription read 'PtR- 7719064' |
| Batch 4 | 13.0 | added box | — | logo / LOGO @ 83, 143, 147, 79 “” | the clinic logo in the header was not annotated |
| Batch 4 | 14.0 | added box | — | address / FORM_SECTION @ 299, 174, 577, 37 “Unit 3A, Maple Center Bldg., Brgy. San Isidro, Sample City” | printed clinic address in the header was not annotated |
| Batch 4 | 15.0 | added box | — | contact_no / FORM_SECTION @ 446, 204, 238, 27 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 4 | 16.0 | added box | — | designation / FORM_SECTION @ 659, 1233, 221, 33 “Attending Physician” | printed signatory title was not annotated |
| Batch 4 | 17.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 253, 1305, 123, 41 “03/14/25” | handwritten issue date ('Date Issued:') was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Paz, Marites R. | Dela Paz, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 505, 423, 100, 40 “Marites” | name component split from patient_name box 3.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 622, 426, 40, 33 “R.” | name component split from patient_name box 3.0 |
| Duplicate removal | 9.0 | removed box | hospital_stamp STAMP_OR_SEAL [740.0,1274.0,196.0,82.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_037.png

`relative_path` repaired; 15 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 2.0 | transcription | BrightSight Eye Care Clinic am | BrightSight Eye Care Clinic (FICTIONAL) | transcription read 'BrightSight Eye Care Clinic am' |
| Batch 4 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | transcription | Brqy. Halimbawa, Sample City | Brgy. Halimbawa, Sample City | 'Brqy' corrected to 'Brgy' |
| Batch 4 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | transcription | HPN St. II, controlled; DM II; s/p cataract OD, cataract OU (for surgery) | HPN St. II, controlled; DM II | box split per line; this is line 1 |
| Batch 4 | 15.0 | line box (from 5.0) | — | findings_or_diagnosis “s/p cataract OD, cataract OU (for surgery)” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | transcription | May go ahead w/ planned cataract surgery. Maintain current meds for HPN and DM II. For pre-op clearance and cardiac evaluation as needed. | May go ahead w/ planned cataract surgery | box split per line; this is line 1 |
| Batch 4 | 16.0 | line box (from 6.0) | — | remarks “Maintain current meds for HPN and DM II.” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 4 | 17.0 | line box (from 6.0) | — | remarks “For pre-op clearance and cardiac evaluation as needed.” | line 3 of box 6.0 (multi-line box split into one box per line) |
| Batch 4 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 10.0 | transcription | Ptr- 7719064 | PTR-7719064 | transcription read 'Ptr- 7719064' |
| Batch 4 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 13.0 | transcription | Dela1 Paz, Marites R. | Dela Paz, Marites R. | 'Dela1' corrected to 'Dela' |
| Batch 4 | 18.0 | added box | — | logo / LOGO @ 88, 143, 159, 84 “” | the clinic logo in the header was not annotated |
| Batch 4 | 19.0 | added box | — | address / FORM_SECTION @ 306, 175, 557, 39 “Unit 2B, Riverside Arcade, Brgy. Sampaguita, Sample City” | printed clinic address in the header was not annotated |
| Batch 4 | 20.0 | added box | — | contact_no / FORM_SECTION @ 445, 204, 240, 32 “Tel. No.: (02) 8654-7791” | printed clinic contact line in the header was not annotated |
| Batch 4 | 21.0 | added box | — | designation / FORM_SECTION @ 660, 1222, 224, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 13.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 13.0 | transcription | Dela Paz, Marites R. | Dela Paz, | transcription limited to this name component |
| Name split | 22.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 512, 419, 107, 37 “Marites” | name component split from patient_name box 13.0 |
| Name split | 23.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 631, 422, 41, 33 “R.” | name component split from patient_name box 13.0 |
| Duplicate removal | 1.0 | removed box | patient_name FORM_SECTION [91.0,0.0,331.0,56.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |
| Duplicate removal | 9.0 | removed box | hospital_stamp STAMP_OR_SEAL [750.0,1271.0,206.0,76.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_038.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | transcription | BrightSight Eye Clinic | BrightSight Eye Clinic (FICTIONAL) | transcription dropped '(FICTIONAL)' |
| Batch 4 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | transcription | May proceed w/ planned surgery. Continue maintenance meds. Monitor BP and FBS. | May proceed w/ planned surgery | box split per line; the bullet dashes are not boxed |
| Batch 4 | 13.0 | line box (from 5.0) | — | remarks “Continue maintenance meds.” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 4 | 14.0 | line box (from 5.0) | — | remarks “Monitor BP and FBS.” | line 3 of box 5.0 (multi-line box split into one box per line) |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | transcription | Dr. Rimon S. Villanueva , M . D. | Dr. Ramon S. Villanueva, M.D. | transcription read 'Dr. Rimon S. Villanueva , M . D.' |
| Batch 4 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | transcription | SYN_ 684927 | SYN-684927 | transcription read 'SYN_ 684927' |
| Batch 4 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 8.0 | transcription | PTR 9125483 | PTR-9125483 | transcription read 'PTR 9125483' |
| Batch 4 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 10.0 | transcription | Brgy. Maligaya, City Sample | Brgy. Maligaya, Sample City | transcription had the words out of order ('City Sample') |
| Batch 4 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 15.0 | added box | — | logo / LOGO @ 58, 153, 164, 84 “” | the clinic logo in the header was not annotated |
| Batch 4 | 16.0 | added box | — | doctor_name / FORM_SECTION @ 275, 232, 416, 34 “Dr. Ramon S. Villanueva, M.D.” | printed letterhead doctor name was not annotated |
| Batch 4 | 17.0 | added box | — | designation / FORM_SECTION @ 267, 267, 434, 31 “Ophthalmology - Cataract & Refractive Surgery” | printed letterhead specialty was not annotated |
| Batch 4 | 18.0 | added box | — | address / FORM_SECTION @ 72, 340, 336, 25 “Unit 2, Rivera Bldg., Brgy. Sampaguita,” | printed main-clinic address was not annotated; line 1 of 2 |
| Batch 4 | 19.0 | added box | — | address / FORM_SECTION @ 72, 363, 232, 25 “Sample City, Metro Manila” | printed main-clinic address was not annotated; line 2 of 2 |
| Batch 4 | 20.0 | added box | — | contact_no / FORM_SECTION @ 72, 386, 218, 24 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 4 | 21.0 | added box | — | remarks / FORM_SECTION @ 204, 412, 258, 21 “Mon - Sat, 8:00 AM – 5:00 PM” | printed clinic schedule was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 22.0 | added box | — | address / FORM_SECTION @ 519, 339, 333, 25 “Unit 4, San Isidro Commercial Complex,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 4 | 23.0 | added box | — | address / FORM_SECTION @ 520, 363, 245, 23 “Brgy. Mabuhay, Example City” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 4 | 24.0 | added box | — | contact_no / FORM_SECTION @ 519, 385, 211, 25 “Tel. No.: (02) 8890-2211” | printed clinic contact line in the header was not annotated |
| Batch 4 | 25.0 | added box | — | remarks / FORM_SECTION @ 648, 408, 247, 24 “Mon - Fri, 9:00 AM – 4:00 PM” | printed clinic schedule was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 4 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 232, 603, 613, 54 “This is to certify that the above-” | handwritten certification line was not annotated (remarks, as in med_f_011/031); line 1 of 3 |
| Batch 4 | 27.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 227, 647, 566, 52 “named patient was seen and” | handwritten certification line was not annotated (remarks, as in med_f_011/031); line 2 of 3 |
| Batch 4 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 220, 686, 432, 54 “evaluated at our clinic.” | handwritten certification line was not annotated (remarks, as in med_f_011/031); line 3 of 3 |
| Batch 4 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 241, 785, 318, 57 “Cataract, OD > OS” | handwritten assessment line was not annotated (findings_or_diagnosis); line 1 of 2 |
| Batch 4 | 30.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 247, 832, 499, 51 “HPN St. II (controlled), DM II” | handwritten assessment line was not annotated (findings_or_diagnosis); line 2 of 2 |
| Batch 4 | 31.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 205, 884, 557, 64 “s/p medical evaluation, pt is” | handwritten clearance statement was not annotated; line 1 of 3 |
| Batch 4 | 32.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 210, 931, 631, 63 “cleared to undergo cataract surgery” | handwritten clearance statement was not annotated; line 2 of 3 |
| Batch 4 | 33.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 212, 987, 317, 52 “(phaco/IOL) OD.” | handwritten clearance statement was not annotated; line 3 of 3 |
| Batch 4 | 34.0 | added box | — | designation / FORM_SECTION @ 576, 1427, 162, 25 “Ophthalmologist” | printed specialty under the doctor name was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Cruz, Ernesto M. | Dela Cruz, | transcription limited to this name component |
| Name split | 35.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 397, 470, 106, 36 “Ernesto” | name component split from patient_name box 3.0 |
| Name split | 36.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 517, 472, 45, 32 “M.” | name component split from patient_name box 3.0 |

### med_f_039.png

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | transcription | BrightSight Eye & Surgical Center amnl | BrightSight Eye & Surgical Center (FICTIONAL) | transcription read 'BrightSight Eye & Surgical Center amnl' |
| Batch 4 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | transcription | HPN St. II, controlled; DM II, good control. Fit for elective ophthalmic procedure. Cataract Extraction w/ IOL (OD) | HPN St. II, controlled; DM II, good control | box split per line; this is line 1 |
| Batch 4 | 14.0 | line box (from 7.0) | — | findings_or_diagnosis “Fit for elective ophthalmic procedure.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 4 | 15.0 | line box (from 7.0) | — | procedure “Cataract Extraction w/ IOL (OD)” | line 3 of box 7.0 (multi-line box split into one box per line); the third line is the handwritten 'Procedure:' field (procedure) |
| Batch 4 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 8.0 | transcription | May go ahead w/ planned cataract surgery. Continue current meds. Monitor BP and FBS. | May go ahead w/ planned cataract surgery. | box split per line; this is line 1 |
| Batch 4 | 16.0 | line box (from 8.0) | — | remarks “Continue current meds. Monitor BP and FBS.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 4 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 10.0 | transcription | SYN - 643917 | SYN-643917 | transcription read 'SYN - 643917' |
| Batch 4 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 11.0 | transcription | PTR-7753 | PTR-775302 | transcription read 'PTR-7753'; the image reads 'PTR-775302' |
| Batch 4 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 17.0 | added box | — | logo / LOGO @ 123, 128, 129, 84 “” | the clinic logo in the header was not annotated |
| Batch 4 | 18.0 | added box | — | address / FORM_SECTION @ 355, 162, 448, 35 “Unit 2B, Rivera Bldg., Brgy. Maligaya, Sample City” | printed clinic address in the header was not annotated |
| Batch 4 | 19.0 | added box | — | contact_no / FORM_SECTION @ 441, 191, 238, 26 “Tel. No.: (02) 8456 - 2987” | printed clinic contact line in the header was not annotated |
| Batch 4 | 20.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 268, 532, 410, 39 “Cataract Extraction w/ IOL (OD)” | handwritten procedure in the patient block was not annotated |
| Batch 4 | 21.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 222, 668, 696, 40 “HPN St. II, DM II, s/p appendectomy (2018),” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 1 of 2 |
| Batch 4 | 22.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 221, 711, 286, 31 “no known cardiac dz” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a); line 2 of 2 |
| Batch 4 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 220, 793, 91, 38 “140/85” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 531, 796, 41, 31 “82” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 789, 803, 31, 29 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 4 | 26.0 | added box | — | designation / FORM_SECTION @ 696, 1314, 196, 29 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Dela Cruz, Renato L. | Dela Cruz, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 461, 457, 98, 32 “Renato” | name component split from patient_name box 4.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 572, 457, 32, 32 “L.” | name component split from patient_name box 4.0 |

### med_f_040.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 4 | 1.0 | transcription | BrightSight Care Center | BrightSight Eye Care Center (FICTIONAL) | transcription read 'BrightSight Care Center' |
| Batch 4 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 4.0 | transcription | May go ahead w/ planned cataract surgery (OS). Continue meds for HPN & DM. F/u after procedure. | May go ahead w/ planned cataract | box split per line; this is line 1 |
| Batch 4 | 13.0 | line box (from 4.0) | — | remarks “surgery (OS). Continue meds for HPN & DM.” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 4 | 14.0 | line box (from 4.0) | — | remarks “F/u after procedure.” | line 3 of box 4.0 (multi-line box split into one box per line) |
| Batch 4 | 5.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 4 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 6.0 | transcription | SYN - 418726 | SYN-418726 | transcription read 'SYN - 418726' |
| Batch 4 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 7.0 | transcription | PtR- 366197 | PTR-366197 | transcription read 'PtR- 366197' |
| Batch 4 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 4 | 11.0 | transcription | HPN St II, controlled; Dm II / Cataract, OU (senile) S/P OD | HPN St. II; controlled; DM II | box split per line; small OCR slips corrected |
| Batch 4 | 15.0 | line box (from 11.0) | — | diagnosis “Cataract, OU (senile) s/p OD” | line 2 of box 11.0 (multi-line box split into one box per line) |
| Batch 4 | 16.0 | added box | — | logo / LOGO @ 98, 260, 126, 74 “” | the clinic logo in the header was not annotated |
| Batch 4 | 17.0 | added box | — | address / FORM_SECTION @ 262, 298, 568, 26 “2/F Rivera Building, Brgy. Sampaguita, Sample City, Philippines” | printed clinic address in the header was not annotated |
| Batch 4 | 18.0 | added box | — | contact_no / FORM_SECTION @ 418, 321, 229, 26 “Tel. No.: (02) 8654-3278” | printed clinic contact line in the header was not annotated |
| Batch 4 | 19.0 | added box | — | designation / FORM_SECTION @ 587, 1345, 213, 28 “Attending Physician” | printed signatory title was not annotated |
| Batch 4 | 20.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 218, 1427, 145, 44 “03/14/25” | handwritten issue date ('Date Issued:') was not annotated |
| Name split | 2.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Santos, Renante L. | Santos, | transcription limited to this name component |
| Name split | 21.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 489, 535, 110, 36 “Renante” | name component split from patient_name box 2.0 |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 610, 537, 44, 33 “L.” | name component split from patient_name box 2.0 |

### med_f_041.png

`relative_path` repaired; 14 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | &Wellness Clinic VisionCare Eye | VisionCare Eye & Wellness Clinic (FICTIONAL) | transcription had the words out of order ('&Wellness Clinic VisionCare Eye') |
| Batch 5 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | transcription | Brqy Halimbawa, Sample city | Brgy. Halimbawa, Sample City | 'Brqy' corrected to 'Brgy.' and 'city' to 'City' |
| Batch 5 | 6.0 | transcription | Dr. Ramon S Dela Cruz, M.D. | Dr. Ramon S. Dela Cruz, M.D. | missing period after 'S' |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | transcription | SYN 482731 | SYN-482731 | missing hyphen |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | transcription | PTR-  7719064 | PTR-7719064 | extra spaces removed |
| Batch 5 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the title is handwritten in pen, not a printed form section |
| Batch 5 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 12.0 | transcription | PT is fit for planned cataract surgery, OD, IOL implantation. with DM II and HPN St II, currently controlled w/ meds, May proceed w/ surgery. | Pt. is fit for planned cataract | box split per line; this is line 1 |
| Batch 5 | 14.0 | line box (from 12.0) | — | remarks “surgery, OD, w/ IOL implantation.” | line 2 of box 12.0 (multi-line box split into one box per line) |
| Batch 5 | 15.0 | line box (from 12.0) | — | remarks “with DM II and HPN St. II,” | line 3 of box 12.0 (multi-line box split into one box per line) |
| Batch 5 | 16.0 | line box (from 12.0) | — | remarks “currently controlled w/ meds.” | line 4 of box 12.0 (multi-line box split into one box per line) |
| Batch 5 | 17.0 | line box (from 12.0) | — | remarks “May proceed w/ surgery.” | line 5 of box 12.0 (multi-line box split into one box per line) |
| Batch 5 | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 18.0 | added box | — | logo / LOGO @ 58, 301, 144, 86 “” | the clinic logo in the header was not annotated |
| Batch 5 | 19.0 | added box | — | doctor_name / FORM_SECTION @ 237, 321, 555, 60 “Dr. Ramon S. Dela Cruz, M.D. (FICTIONAL)” | printed letterhead doctor name was not annotated |
| Batch 5 | 20.0 | added box | — | designation / FORM_SECTION @ 256, 355, 509, 58 “Ophthalmology - Cataract & Anterior Segment” | printed letterhead specialty was not annotated |
| Batch 5 | 21.0 | added box | — | address / FORM_SECTION @ 79, 454, 322, 33 “Unit 2, Lirio Bldg., Brgy. Sampaguita,” | printed main-clinic address was not annotated; line 1 of 2 |
| Batch 5 | 22.0 | added box | — | address / FORM_SECTION @ 79, 482, 235, 27 “Sample City, Metro Manila” | printed main-clinic address was not annotated; line 2 of 2 |
| Batch 5 | 23.0 | added box | — | remarks / FORM_SECTION @ 186, 503, 236, 32 “Mon - Sat \| 9:00 AM - 5:00 PM” | printed clinic schedule was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 24.0 | added box | — | contact_no / FORM_SECTION @ 80, 533, 214, 28 “Tel. No.: (02) 8812-7765” | printed clinic contact line in the header was not annotated |
| Batch 5 | 25.0 | added box | — | address / FORM_SECTION @ 495, 435, 307, 39 “2F, Narra Arcade, Brgy. San Isidro,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 5 | 26.0 | added box | — | address / FORM_SECTION @ 495, 465, 231, 34 “Sample City, Metro Manila” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 5 | 27.0 | added box | — | remarks / FORM_SECTION @ 586, 484, 255, 38 “Tue - Fri \| 1:00 PM - 6:00 PM” | printed clinic schedule was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 28.0 | added box | — | contact_no / FORM_SECTION @ 496, 518, 214, 29 “Tel. No.: (02) 8812-7789” | printed clinic contact line in the header was not annotated |
| Batch 5 | 29.0 | added box | — | designation / FORM_SECTION @ 570, 1406, 151, 26 “Ophthalmology” | printed specialty under the doctor name was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Paz, Marites R. | Dela Paz, | transcription limited to this name component |
| Name split | 30.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 379, 598, 114, 42 “Marites” | name component split from patient_name box 3.0 |
| Name split | 31.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 503, 596, 31, 36 “R.” | name component split from patient_name box 3.0 |

### med_f_042.png

`relative_path` repaired; 11 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | BrighiSight Weliness Clinic | BrightSight Eye & Wellness Clinic (FICTIONAL) | transcription read 'BrighiSight Weliness Clinic' |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | transcription | Brgy. | Brgy. Halimbawa, Sample City | transcription held only 'Brgy.'; the box now covers the whole address |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 8.0 | box_type | STAMP_OR_SEAL | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | label_name | hospital_stamp | ptr_no | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | transcription | PTR- 7719064 | PTR-7719064 | extra space removed |
| Batch 5 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 11.0 | added box | — | logo / LOGO @ 93, 220, 127, 80 “” | the clinic logo in the header was not annotated |
| Batch 5 | 12.0 | added box | — | address / FORM_SECTION @ 266, 266, 548, 28 “Unit 5, Riverside Arcade Bldg., Brgy. San Rafael, Sample City” | printed clinic address in the header was not annotated |
| Batch 5 | 13.0 | added box | — | contact_no / FORM_SECTION @ 394, 292, 228, 24 “Tel. No.: (02) 8451-7790” | printed clinic contact line in the header was not annotated |
| Batch 5 | 14.0 | added box | — | document_title / FORM_SECTION @ 268, 363, 449, 31 “MEDICAL CERTIFICATE” | printed document title was not annotated |
| Batch 5 | 15.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 195, 456, 146, 41 “03/14/25” | handwritten date was not annotated |
| Batch 5 | 16.0 | added box | — | age / HANDWRITTEN_ENTRY @ 703, 505, 49, 34 “56” | handwritten age was not annotated |
| Batch 5 | 17.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 860, 500, 31, 36 “F” | handwritten sex was not annotated |
| Batch 5 | 18.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 222, 704, 719, 42 “HPN St. II, DM II; s/p cholecystectomy (2018)” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a) |
| Batch 5 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 170, 802, 96, 39 “130/80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 499, 806, 34, 31 “78” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 771, 802, 34, 28 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 22.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 262, 961, 565, 40 “Planned cataract extraction w/ IOL” | handwritten procedure was not annotated; line 1 of 2 |
| Batch 5 | 23.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 273, 1003, 87, 37 “(OD)” | handwritten procedure was not annotated; line 2 of 2 |
| Batch 5 | 24.0 | added box | — | designation / FORM_SECTION @ 598, 1386, 197, 32 “Attending Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Paz, Marites R. | Dela Paz, | transcription limited to this name component |
| Name split | 25.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 424, 506, 109, 36 “Marites” | name component split from patient_name box 3.0 |
| Name split | 26.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 556, 510, 36, 31 “R.” | name component split from patient_name box 3.0 |

### med_f_043.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | BrightVision Eye & &Wellness Clinic | BrightVision Eye & Wellness Clinic (FICTIONAL) | transcription read 'BrightVision Eye & &Wellness Clinic' and lacked '(FICTIONAL)'; the box now covers the whole line |
| Batch 5 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | transcription | May go ahead w/ planned cataract surgery. | May go ahead w/ planned | box split per line; this is line 1 |
| Batch 5 | 13.0 | line box (from 4.0) | — | remarks “cataract surgery.” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 5 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 14.0 | added box | — | address / FORM_SECTION @ 318, 215, 457, 37 “Unit 3, Rivera Commercial Bldg., Sampaguita St.,” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 5 | 15.0 | added box | — | address / FORM_SECTION @ 403, 243, 283, 30 “Brgy. Halimbawa, Sample City” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 5 | 16.0 | added box | — | contact_no / FORM_SECTION @ 413, 267, 254, 26 “Contact No.: 0917-123-4567” | printed clinic contact line in the header was not annotated |
| Batch 5 | 17.0 | added box | — | designation / FORM_SECTION @ 652, 1136, 230, 31 “Attending Physician” | printed signatory title was not annotated |
| Name split | 2.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Dela Paz, Marites R. | Dela Paz, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 586, 487, 104, 36 “Marites” | name component split from patient_name box 2.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 690, 486, 74, 38 “R.” | name component split from patient_name box 2.0 |

### med_f_044.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | ClearVision Eye Care Center | ClearVision Eye Care Center (FICTIONAL) | '(FICTIONAL)' was missing; the box now covers the whole line |
| Batch 5 | 2.0 | transcription | SYN-731604 | License No.: SYN-731604 | the whole printed letterhead licence line is transcribed, as in med_f_031 |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | transcription | Brgy. Sample, Quezon city | Brgy. Sample, Quezon City | 'city' corrected to 'City' |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 9.0 | transcription | DX: HPN; S/P cataract eval cleared for planned cataract surgey w/ precautions. | Dx: HPN; controlled; s/p cataract eval | box split per line; transcription missed 'controlled' and misspelled 'surgery' |
| Batch 5 | 13.0 | line box (from 9.0) | — | remarks “Cleared for planned cataract” | line 2 of box 9.0 (multi-line box split into one box per line); the clearance sentence is not a diagnosis; it is labelled remarks, as clearance statements elsewhere in med_f |
| Batch 5 | 14.0 | line box (from 9.0) | — | remarks “surgery w/ precautions.” | line 3 of box 9.0 (multi-line box split into one box per line); the clearance sentence is not a diagnosis; it is labelled remarks, as clearance statements elsewhere in med_f |
| Batch 5 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 15.0 | added box | — | doctor_name / FORM_SECTION @ 314, 298, 329, 30 “Dr. Rafael Cortez, M.D.” | printed letterhead doctor name was not annotated |
| Batch 5 | 16.0 | added box | — | designation / FORM_SECTION @ 384, 332, 194, 31 “Ophthalmology” | printed letterhead specialty was not annotated |
| Batch 5 | 17.0 | added box | — | address / FORM_SECTION @ 60, 408, 209, 21 “Unit 3A, Rivera Bldg.,” | printed main-clinic address was not annotated; line 1 of 3 |
| Batch 5 | 18.0 | added box | — | address / FORM_SECTION @ 61, 432, 223, 22 “Commonwealth Ave.,” | printed main-clinic address was not annotated; line 2 of 3 |
| Batch 5 | 19.0 | added box | — | address / FORM_SECTION @ 62, 456, 278, 22 “Brgy. Sample, Quezon City” | printed main-clinic address was not annotated; line 3 of 3 |
| Batch 5 | 20.0 | added box | — | remarks / FORM_SECTION @ 60, 485, 206, 23 “Schedule: Mon â€“ Fri” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 21.0 | added box | — | remarks / FORM_SECTION @ 64, 514, 377, 21 “8:00 AM â€“ 12:00 NN \| 1:00 PM â€“ 5:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 22.0 | added box | — | address / FORM_SECTION @ 562, 420, 216, 29 “2/F San Lucas Arcade,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 5 | 23.0 | added box | — | address / FORM_SECTION @ 564, 437, 310, 37 “Brgy. Halimbawa, Caloocan City” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 5 | 24.0 | added box | — | remarks / FORM_SECTION @ 566, 476, 191, 21 “Schedule: Tue â€“ Sat” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 25.0 | added box | — | remarks / FORM_SECTION @ 567, 488, 341, 35 “9:00 AM â€“ 12:00 NN \| 2:00 PM â€“ 6:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Santos, Joel M. | Santos, | transcription limited to this name component |
| Name split | 26.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 402, 571, 78, 42 “Joel” | name component split from patient_name box 3.0 |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 505, 570, 48, 36 “M.” | name component split from patient_name box 3.0 |

### med_f_045.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | BrightSight Care | BrightSight Eye Care Clinic (FICTIONAL) | transcription read 'BrightSight Care'; the box now covers the full clinic name line |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | transcription | May proceed W/ planned procedure | May proceed w/ planned | box split per line; lowercase 'w/' and trailing period matched to image |
| Batch 5 | 13.0 | line box (from 8.0) | — | remarks “procedure.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 5 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 11.0 | transcription | Cardiopulmonary clearance for  cataract Surgery | Cardiopulmonary clearance for cataract | box split per line; this is line 1 |
| Batch 5 | 14.0 | line box (from 11.0) | — | procedure “surgery” | line 2 of box 11.0 (multi-line box split into one box per line) |
| Batch 5 | 15.0 | added box | — | address / FORM_SECTION @ 179, 226, 258, 21 “Clinic A: 123 Sampaguita St.,” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 5 | 16.0 | added box | — | address / FORM_SECTION @ 179, 248, 192, 25 “Brgy. Del Pilar, Manila” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 5 | 17.0 | added box | — | contact_no / FORM_SECTION @ 178, 273, 213, 23 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 5 | 18.0 | added box | — | address / FORM_SECTION @ 631, 215, 205, 25 “Clinic B: 45 Rizal Ave.,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 5 | 19.0 | added box | — | address / FORM_SECTION @ 632, 240, 221, 26 “Brgy. Mabini, Quezon City” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 5 | 20.0 | added box | — | contact_no / FORM_SECTION @ 631, 264, 208, 25 “Tel. No.: (02) 8234-6789” | printed clinic contact line in the header was not annotated |
| Batch 5 | 21.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 285, 637, 214, 44 “HPN, DM II” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a) |
| Batch 5 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 186, 744, 113, 44 “130/80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 518, 734, 52, 37 “82” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 802, 727, 40, 39 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 312, 796, 379, 54 “HPN controlled; DM II” | handwritten clinical assessment was not annotated |
| Batch 5 | 26.0 | added box | — | designation / FORM_SECTION @ 672, 1218, 170, 22 “Attending Physician” | printed signatory title was not annotated |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Reyes, Ana L. | Reyes, | transcription limited to this name component |
| Name split | 27.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 401, 523, 63, 36 “Ana” | name component split from patient_name box 5.0 |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 495, 518, 37, 43 “L.” | name component split from patient_name box 5.0 |

### med_f_046.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | ClearVision Eye Care Clinic | ClearVision Eye Care Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | transcription | Bgy. Pagsubok, Sample City | Brgy. Pagsubok, Sample City | 'Bgy.' corrected to 'Brgy.' |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | transcription | May go ahead w/ planned cataract surgery. | May go ahead w/ planned cataract | box split per line; this is line 1 |
| Batch 5 | 13.0 | line box (from 6.0) | — | remarks “surgery.” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | transcription | SYN- 164827 | SYN-164827 | extra space removed |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | transcription | 558 2937 | 5582937 | extra space removed |
| Batch 5 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 14.0 | added box | — | address / FORM_SECTION @ 288, 225, 486, 32 “Unit 3, Riverwalk Building, Brgy. Maligaya, Sample City” | printed clinic address in the header was not annotated |
| Batch 5 | 15.0 | added box | — | contact_no / FORM_SECTION @ 403, 252, 233, 32 “Tel. No.: (02) 8445-0192” | printed clinic contact line in the header was not annotated |
| Batch 5 | 16.0 | added box | — | designation / FORM_SECTION @ 557, 1175, 249, 38 “Attending Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Garcia, Lorna P. | Garcia, | transcription limited to this name component |
| Name split | 17.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 526, 482, 92, 43 “Lorna” | name component split from patient_name box 3.0 |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 645, 480, 33, 41 “P.” | name component split from patient_name box 3.0 |

### med_f_047.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | ClearVision Eye Care Center | ClearVision Eye Care Center (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 5 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 5.0 | transcription | Brgy. Halimbawa, Sample city | Brgy. Halimbawa, Sample City | 'city' corrected to 'City' |
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | transcription | Dr. Rafael M. Santos | Dr. Rafael M. Santos (FICTIONAL), MD | '(FICTIONAL), MD' was missing |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the handwritten sentence is a clearance recommendation, not a procedure entry; relabelled remarks as in med_f_038/044 |
| Batch 5 | 9.0 | label_name | procedure | remarks | the handwritten sentence is a clearance recommendation, not a procedure entry; relabelled remarks as in med_f_038/044 |
| Batch 5 | 9.0 | transcription | Cleared fo planned Cotaract surgery EN /m monitering VALID DO | Cleared for planned cataract | box split per line and garbled OCR ('Cotaract surgery EN /m monitering VALID DO') corrected to the text on the image |
| Batch 5 | 13.0 | line box (from 9.0) | — | remarks “surgery, may proceed w/” | line 2 of box 9.0 (multi-line box split into one box per line) |
| Batch 5 | 14.0 | line box (from 9.0) | — | remarks “monitoring.” | line 3 of box 9.0 (multi-line box split into one box per line) |
| Batch 5 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the handwritten lines state the clinical findings and diagnoses, not remarks |
| Batch 5 | 10.0 | label_name | remarks | findings_or_diagnosis | the handwritten lines state the clinical findings and diagnoses, not remarks |
| Batch 5 | 10.0 | transcription | HPN St. II, controlled; ou cataract | HPN St. II, controlled; | box split per line; uppercase 'OU' and period restored |
| Batch 5 | 15.0 | line box (from 10.0) | — | findings_or_diagnosis “OU cataract.” | line 2 of box 10.0 (multi-line box split into one box per line) |
| Batch 5 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 16.0 | added box | — | address / FORM_SECTION @ 310, 174, 470, 23 “Unit 3, Medica Plaza, Sample Ave., Sample City” | printed clinic address in the header was not annotated |
| Batch 5 | 17.0 | added box | — | contact_no / FORM_SECTION @ 254, 203, 581, 23 “Tel. No.: (02) 8XXX-XXXX \| Email: clearvision.eye@fictional.ph” | printed clinic contact line in the header was not annotated |
| Batch 5 | 18.0 | added box | — | designation / FORM_SECTION @ 462, 290, 177, 27 “Ophthalmology” | printed specialty under the doctor name was not annotated |
| Batch 5 | 19.0 | added box | — | address / FORM_SECTION @ 139, 365, 410, 23 “Unit 3, Medica Plaza, Sample Ave., Sample City” | printed main-clinic address was not annotated |
| Batch 5 | 20.0 | added box | — | remarks / FORM_SECTION @ 147, 434, 262, 22 “Mon – Fri : 9:00 AM – 12:00 NN” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 21.0 | added box | — | remarks / FORM_SECTION @ 244, 455, 165, 22 “2:00 PM – 5:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 22.0 | added box | — | address / FORM_SECTION @ 591, 369, 340, 21 “2/F Cityview Bldg., Brgy. Halimbawa,” | printed branch-clinic address was not annotated; line 1 of 2 |
| Batch 5 | 23.0 | added box | — | address / FORM_SECTION @ 600, 391, 107, 23 “Sample City” | printed branch-clinic address was not annotated; line 2 of 2 |
| Batch 5 | 24.0 | added box | — | remarks / FORM_SECTION @ 611, 447, 255, 22 “Tue – Sat : 9:00 AM – 12:00 NN” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 5 | 25.0 | added box | — | remarks / FORM_SECTION @ 702, 468, 163, 22 “1:00 PM – 4:00 PM” | printed clinic schedule line was not annotated (remarks, as clinic hours in med_a_017) |
| Name split | 2.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Navarro, Emilio R. | Navarro, | transcription limited to this name component |
| Name split | 26.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 496, 532, 100, 39 “Emilio” | name component split from patient_name box 2.0 |
| Name split | 27.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 614, 529, 42, 40 “R.” | name component split from patient_name box 2.0 |

### med_f_048.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | container box spanned Assessment, Procedure and Recommendations; split per line with each field's class |
| Batch 5 | 5.0 | transcription | DM II, HPN controlled; s/p OU cataract eval. Cataract surgery (OU). Low cardiopulmonary risk for planned | DM II, HPN controlled; s/p OU cataract eval | box split into 4 lines; truncated last line restored from the image |
| Batch 5 | 13.0 | line box (from 5.0) | — | procedure “Cataract surgery (OU)” | line 2 of box 5.0 (multi-line box split into one box per line); line 2 is the Procedure entry (procedure) and lines 3-4 are the Recommendations entries (remarks) |
| Batch 5 | 14.0 | line box (from 5.0) | — | remarks “Low cardiopulmonary risk for planned” | line 3 of box 5.0 (multi-line box split into one box per line); line 2 is the Procedure entry (procedure) and lines 3-4 are the Recommendations entries (remarks) |
| Batch 5 | 15.0 | line box (from 5.0) | — | remarks “cataract surgery. May proceed w/ procedure.” | line 4 of box 5.0 (multi-line box split into one box per line); line 2 is the Procedure entry (procedure) and lines 3-4 are the Recommendations entries (remarks) |
| Batch 5 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 7.0 | transcription | Brightvision Eye and Wellness Clinic | BrightVision Eye and Wellness Clinic (FICTIONAL) | capital 'V' and '(FICTIONAL)' restored |
| Batch 5 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 16.0 | added box | — | address / FORM_SECTION @ 292, 217, 427, 26 “Unit 2B, San Pablo Arcade, Brgy. Mabini, Cebu City” | printed clinic address in the header was not annotated |
| Batch 5 | 17.0 | added box | — | contact_no / FORM_SECTION @ 412, 245, 200, 23 “Tel. No. (032) 555-7701” | printed clinic contact line in the header was not annotated |
| Batch 5 | 18.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 194, 653, 179, 31 “DM II, HPN” | handwritten past medical history (PMHx) was not annotated (diagnosis, as PMHx lines in med_a) |
| Batch 5 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 199, 774, 107, 43 “128/78” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 514, 772, 40, 34 “76” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 780, 768, 26, 30 “17” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 5 | 22.0 | added box | — | designation / FORM_SECTION @ 643, 1289, 204, 29 “Attending Physician” | printed signatory title was not annotated |
| Name split | 1.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 1.0 | transcription | Mendoza, Carla S. | Mendoza, | transcription limited to this name component |
| Name split | 23.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 419, 493, 90, 36 “Carla” | name component split from patient_name box 1.0 |
| Name split | 24.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 524, 492, 27, 33 “S.” | name component split from patient_name box 1.0 |

### med_f_049.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | transcription | ClearVision Eye Care Clinic | ClearVision Eye Care Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | transcription | 1. Cataract, OD (mature); 2. Cataract, OS (immature); 3. DM II, controlled; 4. HPN, controlled | 1. Cataract, OD (mature) | 4-line numbered assessment list split into one box per line |
| Batch 5 | 12.0 | line box (from 7.0) | — | findings_or_diagnosis “2. Cataract, OS (immature)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 5 | 13.0 | line box (from 7.0) | — | findings_or_diagnosis “3. DM II, controlled” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 5 | 14.0 | line box (from 7.0) | — | findings_or_diagnosis “4. HPN, controlled” | line 4 of box 7.0 (multi-line box split into one box per line) |
| Batch 5 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 15.0 | added box | — | logo / LOGO @ 88, 84, 136, 70 “” | the clinic logo in the header was not annotated |
| Batch 5 | 16.0 | added box | — | address / FORM_SECTION @ 304, 117, 463, 25 “Unit 3B, Greenfield Bldg., Brgy. Sampaguita, Northbay City” | printed clinic address in the header was not annotated |
| Batch 5 | 17.0 | added box | — | contact_no / FORM_SECTION @ 269, 139, 536, 27 “Contact No.: (02) 8800-4456 \| Email: clearvision.fictional@gmail.com” | printed clinic contact line in the header was not annotated |
| Batch 5 | 18.0 | added box | — | address / HANDWRITTEN_ENTRY @ 208, 315, 321, 33 “Brgy. Maharlika, Eastvale City” | handwritten patient address was not annotated |
| Batch 5 | 19.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 754, 313, 189, 32 “0917-436-9921” | handwritten patient contact number was not annotated |
| Batch 5 | 20.0 | added box | — | clinic_no / HANDWRITTEN_ENTRY @ 753, 350, 197, 26 “CVEC-025482” | handwritten patient number ('Patient No.:') was not annotated (clinic_no, as in med_a) |
| Batch 5 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 119, 423, 668, 44 “Blurring of vision. OU, worse OD, for 6 months.” | handwritten chief complaint was not annotated |
| Batch 5 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 125, 496, 731, 31 “Pt. reports gradual decrease in vision, OD > OS, with” | handwritten history of present illness was not annotated; line 1 of 3 |
| Batch 5 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 130, 527, 686, 29 “difficulty in reading and glare, especially at night.” | handwritten history of present illness was not annotated; line 2 of 3 |
| Batch 5 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 125, 555, 332, 32 “No eye pain. No trauma.” | handwritten history of present illness was not annotated; line 3 of 3 |
| Batch 5 | 25.0 | added box | — | diagnosis / FORM_SECTION @ 232, 618, 74, 32 “[X] HTN” | ticked medical history item was not annotated |
| Batch 5 | 26.0 | added box | — | diagnosis / FORM_SECTION @ 368, 618, 64, 30 “[X] DM” | ticked medical history item was not annotated |
| Batch 5 | 27.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 671, 648, 83, 28 “[X] None” | ticked ocular history item was not annotated |
| Batch 5 | 28.0 | added box | — | medication_name / HANDWRITTEN_ENTRY @ 219, 679, 513, 35 “Amlodipine 5mg OD, Metformin 500mg BID” | handwritten current medications line was not annotated |
| Batch 5 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 225, 714, 57, 31 “None” | handwritten allergies entry was not annotated |
| Batch 5 | 30.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 486, 828, 118, 31 “CF @ 3m” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 31.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 799, 825, 86, 33 “20/60” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 32.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 505, 860, 90, 34 “20/200” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 33.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 799, 860, 87, 33 “20/40” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 34.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 533, 900, 27, 24 “16” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 35.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 826, 899, 36, 26 “15” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 36.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 474, 930, 149, 30 “Clear, 2+ NS” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 37.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 770, 930, 156, 29 “Clear, 1+ NS” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 38.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 460, 959, 178, 34 “ASO, view fair” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 39.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 759, 962, 194, 29 “ASO, view good” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 40.0 | added box | — | remarks / FORM_SECTION @ 86, 1187, 324, 30 “[X] Cataract extraction with IOL, OD” | ticked plan/recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 5 | 41.0 | added box | — | remarks / FORM_SECTION @ 85, 1279, 248, 26 “[X] Pre-operative clearance” | ticked plan/recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 5 | 42.0 | added box | — | designation / FORM_SECTION @ 712, 1329, 128, 25 “Clinic Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Reyes, Danilo M. | Reyes, | transcription limited to this name component |
| Name split | 43.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 308, 279, 88, 33 “Danilo” | name component split from patient_name box 3.0 |
| Name split | 44.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 411, 282, 38, 27 “M.” | name component split from patient_name box 3.0 |

### med_f_050.png

`relative_path` repaired; 9 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 5 | 1.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 5 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 7.0 | transcription | SYN- 9482t1 | SYN-948271 | transcription read 'SYN- 9482t1' |
| Batch 5 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 5 | 8.0 | transcription | 198473 | 1198473 | leading '1' was missing in '198473' |
| Batch 5 | 9.0 | added box | — | logo / LOGO @ 102, 94, 114, 58 “” | the clinic logo in the header was not annotated |
| Batch 5 | 10.0 | added box | — | hospital_name / FORM_SECTION @ 227, 94, 581, 33 “HORIZON EYE CARE CLINIC (FICTIONAL)” | printed clinic name in the header was not annotated |
| Batch 5 | 11.0 | added box | — | address / FORM_SECTION @ 270, 127, 462, 25 “Unit 3B, San Miguel Arcade, Brgy. Mabuhay, Eastbay City” | printed clinic address in the header was not annotated |
| Batch 5 | 12.0 | added box | — | contact_no / FORM_SECTION @ 238, 151, 520, 27 “Tel. No.: (02) 8876-3312 \| Email: horizon.eyecare@fictional.ph” | printed clinic contact line in the header was not annotated |
| Batch 5 | 13.0 | added box | — | document_title / FORM_SECTION @ 302, 215, 416, 30 “EYE PATIENT RECORD” | printed document title was not annotated |
| Batch 5 | 14.0 | added box | — | document_number / HANDWRITTEN_ENTRY @ 816, 256, 134, 32 “HEC-25-0347” | handwritten record number ('Record No.:') was not annotated |
| Batch 5 | 15.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 160, 355, 126, 33 “Dela Cruz, Reynald M.” | handwritten patient name was not annotated |
| Batch 5 | 16.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 751, 389, 165, 29 “0917-456-8821” | handwritten patient contact number was not annotated |
| Batch 5 | 17.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 263, 487, 131, 33 “03/18/2025” | handwritten consultation date was not annotated |
| Batch 5 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 591, 484, 352, 40 “Blurring of vision, OU (OS > OD)” | handwritten chief complaint was not annotated |
| Batch 5 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 172, 529, 124, 27 “~ 6 months” | handwritten symptom duration was not annotated |
| Batch 5 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 462, 649, 69, 32 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 748, 645, 76, 32 “20/100” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 463, 678, 70, 33 “20/40” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 751, 675, 72, 32 “20/50” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 484, 711, 27, 23 “14” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 772, 708, 29, 22 “15” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 429, 737, 124, 30 “Clear, +NS” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 726, 735, 125, 28 “Clear, +NS” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 464, 768, 51, 25 “WNL” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 764, 766, 59, 26 “WNL” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 5 | 30.0 | added box | — | remarks / FORM_SECTION @ 96, 965, 367, 35 “[X] For Cataract Extraction w/ IOL (OS)” | ticked management/recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 5 | 31.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 570, 982, 286, 32 “Fit for cataract surgery.” | handwritten management note was not annotated; line 1 of 3 |
| Batch 5 | 32.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 568, 1017, 234, 34 “Control HPN / DM II.” | handwritten management note was not annotated; line 2 of 3 |
| Batch 5 | 33.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 571, 1053, 299, 29 “Pre-op clearance advised.” | handwritten management note was not annotated; line 3 of 3 |
| Batch 5 | 34.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 148, 1196, 158, 36 “03/18/2025” | handwritten bottom issue date ('Date:') was not annotated |
| Batch 5 | 35.0 | added box | — | doctor_signature / SIGNATURE @ 710, 1152, 135, 90 “[signature]” | the doctor's signature was not annotated |
| Batch 5 | 36.0 | added box | — | doctor_name / STAMP_OR_SEAL @ 631, 1229, 285, 32 “DR. A. SANTOS (FICTIONAL)” | stamped physician name was not annotated |
| Batch 5 | 37.0 | added box | — | designation / FORM_SECTION @ 715, 1267, 133, 24 “Ophthalmologist” | printed specialty under the doctor name was not annotated |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 15.0 | transcription | Dela Cruz, Reynald M. | Dela Cruz, | transcription limited to this name component |
| Name split | 38.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 294, 356, 87, 32 “Reynald” | name component split from patient_name box 15.0 |
| Name split | 39.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 392, 357, 34, 26 “M.” | name component split from patient_name box 15.0 |

### med_f_051.png

`relative_path` repaired; 15 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | ClearView Ophthalmology | ClearView Ophthalmology Clinic (FICTIONAL) | transcription read 'ClearView Ophthalmology'; expanded to the full clinic name line |
| Batch 6 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 3.0 | transcription | Bilateral Senile Cataract, NSC Grade II-III; DM Type II, controlled | Bilateral Senile Cataract, NSC Grade II-III | box split per line; this is line 1 |
| Batch 6 | 15.0 | line box (from 3.0) | — | findings_or_diagnosis “DM Type II, controlled” | line 2 of box 3.0 (multi-line box split into one box per line) |
| Batch 6 | 4.0 | transcription | Cataract Extraction with IOL (Phaco / Medical Management | [X] Cataract Extraction with IOL (Phaco / ECCE) | box restricted to the ticked plan item; unticked 'Medical Management' left unboxed |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | label_name | marital_status | address | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | Brgy, Malaya, Northbay City | Brgy. Malaya, Northbay City | 'Brgy,' corrected to 'Brgy.' |
| Batch 6 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 12.0 | label_name | diagnosis | marital_status | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 13.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 13.0 | label_name | diagnosis | findings_or_diagnosis | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 13.0 | transcription | Patient noted progressive blurring of vision, worse at night. ON eye pain, redness, discharge. no no | Patient noted progressive blurring of vision, worse at night. | 2-line HPI split per line and garbled 'ON ... no no' corrected to image text |
| Batch 6 | 16.0 | line box (from 13.0) | — | findings_or_diagnosis “No eye pain, no redness, no discharge.” | line 2 of box 13.0 (multi-line box split into one box per line) |
| Batch 6 | 17.0 | added box | — | logo / LOGO @ 104, 104, 124, 84 “” | the clinic logo in the header was not annotated |
| Batch 6 | 18.0 | added box | — | address / FORM_SECTION @ 240, 145, 520, 24 “Unit 3B, Rivermark Building, Rizal Ave., Brgy. San Isidro, Maple City” | printed clinic address in the header was not annotated |
| Batch 6 | 19.0 | added box | — | contact_no / FORM_SECTION @ 242, 167, 494, 25 “Tel. No.: (02) 8845-7710 \| Email: clearview.eye@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 6 | 20.0 | added box | — | document_title / FORM_SECTION @ 294, 226, 414, 28 “PATIENT CONSULTATION RECORD” | printed document title was not annotated |
| Batch 6 | 21.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 747, 324, 166, 29 “0917-632-5941” | handwritten patient contact number was not annotated |
| Batch 6 | 22.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 211, 363, 127, 33 “03/18/2025” | handwritten consultation date ('Date of Visit:') was not annotated |
| Batch 6 | 23.0 | added box | — | clinic_no / HANDWRITTEN_ENTRY @ 520, 365, 105, 21 “CV-000832” | handwritten patient ID ('Patient ID:') was not annotated (clinic_no, as in med_a) |
| Batch 6 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 260, 414, 378, 37 “Blurring of vision OU x 6 months” | handwritten chief complaint was not annotated |
| Batch 6 | 25.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 415, 597, 94, 34 “[X] Cataract” | ticked ocular history item was not annotated |
| Batch 6 | 26.0 | added box | — | diagnosis / FORM_SECTION @ 289, 639, 59, 29 “[X] DM” | ticked systemic history item was not annotated |
| Batch 6 | 27.0 | added box | — | diagnosis / FORM_SECTION @ 415, 635, 67, 34 “[X] HTN” | ticked systemic history item was not annotated |
| Batch 6 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 453, 748, 91, 36 “20/200” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 735, 745, 92, 35 “20/200” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 30.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 459, 788, 78, 34 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 31.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 740, 784, 82, 35 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 32.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 478, 830, 28, 25 “14” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 33.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 769, 830, 30, 22 “15” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 34.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 415, 868, 191, 25 “NSC Grade II-III” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 35.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 718, 865, 197, 27 “NSC Grade II-III” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 36.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 396, 902, 251, 32 “fair view, no gross lesion” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 37.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 693, 901, 243, 35 “fair view, no gross lesion” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 38.0 | added box | — | remarks / FORM_SECTION @ 604, 1070, 146, 31 “[X] Fit for surgery” | ticked pre-operative clearance item was not annotated |
| Batch 6 | 39.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 673, 1136, 279, 28 “Cleared for cataract surgery” | handwritten pre-operative clearance remark was not annotated; line 1 of 2 |
| Batch 6 | 40.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 668, 1171, 133, 28 “w/ IOL, OU.” | handwritten pre-operative clearance remark was not annotated; line 2 of 2 |
| Batch 6 | 41.0 | added box | — | designation / FORM_SECTION @ 383, 1325, 142, 21 “Attending Physician” | printed signatory title was not annotated |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 9.0 | transcription | Luna, Ricardo M. | Luna, | transcription limited to this name component |
| Name split | 42.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 282, 287, 87, 31 “Ricardo” | name component split from patient_name box 9.0 |
| Name split | 43.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 386, 288, 35, 27 “M.” | name component split from patient_name box 9.0 |

### med_f_052.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | RIVERBEND EYE CLINIC | RIVERBEND EYE CLINIC (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 6 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | transcription | Senile cataract, OU (OD > OS); DM II, controlled; HPN | 1. Senile cataract, OU (OD > OS) | 3-line numbered diagnosis list split into one box per line |
| Batch 6 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “2. DM II, controlled” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 13.0 | line box (from 6.0) | — | findings_or_diagnosis “3. HPN” | line 3 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 7.0 | transcription | For cataract | [X] For cataract extraction w/ IOL, OD (initial) | transcription held only 'For cataract'; expanded to the full ticked recommendation line |
| Batch 6 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 9.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covers the doctor's signature, not a clinic stamp |
| Batch 6 | 9.0 | label_name | hospital_stamp | doctor_signature | the box covers the doctor's signature, not a clinic stamp |
| Batch 6 | 9.0 | transcription |  | [signature] | empty transcription filled with '[signature]' |
| Batch 6 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 10.0 | transcription | SYN 328491 | SYN-728491 | image reads 'SYN-728491', not 'SYN 328491' |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | 179033 | 1179033 | leading '1' was missing in '179033' |
| Batch 6 | 14.0 | added box | — | logo / LOGO @ 128, 115, 148, 63 “” | the clinic logo in the header was not annotated |
| Batch 6 | 15.0 | added box | — | address / FORM_SECTION @ 287, 164, 394, 19 “Unit 3B, Riverside Arcade, Brgy. San Isidro, Rivertown City” | printed clinic address in the header was not annotated |
| Batch 6 | 16.0 | added box | — | contact_no / FORM_SECTION @ 247, 182, 500, 21 “Contact No.: (0917) 555-3182 \| Email: riverbendeye@fictionalclinic.ph” | printed clinic contact line in the header was not annotated |
| Batch 6 | 17.0 | added box | — | clinic_no / HANDWRITTEN_ENTRY @ 880, 106, 128, 34 “RBEC-2503187” | handwritten patient number ('Patient No.:') was not annotated (clinic_no, as in med_a) |
| Batch 6 | 18.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 168, 326, 58, 27 “Cruz, Lorna M.” | handwritten patient name was not annotated |
| Batch 6 | 19.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 731, 326, 24, 26 “F” | handwritten patient sex was not annotated |
| Batch 6 | 20.0 | added box | — | marital_status / HANDWRITTEN_ENTRY @ 908, 317, 81, 31 “Married” | handwritten civil status was not annotated |
| Batch 6 | 21.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 786, 357, 146, 27 “0998-742-1106” | handwritten patient contact number was not annotated |
| Batch 6 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 125, 433, 644, 41 “Blurring of vision, both eyes (OD > OS) for ~ 6 months.” | handwritten chief complaint was not annotated |
| Batch 6 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 123, 517, 798, 35 “Gradual and progressive blurring of vision. (+) difficulty w/ night vision.” | handwritten history of present illness was not annotated; line 1 of 2 |
| Batch 6 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 109, 551, 409, 29 “(-) eye pain, (-) redness, (-) trauma.” | handwritten history of present illness was not annotated; line 2 of 2 |
| Batch 6 | 25.0 | added box | — | diagnosis / FORM_SECTION @ 106, 631, 127, 32 “[X] Hypertension” | ticked past medical history item was not annotated |
| Batch 6 | 26.0 | added box | — | diagnosis / FORM_SECTION @ 264, 634, 205, 23 “[X] Diabetes Mellitus (DM II)” | ticked past medical history item was not annotated |
| Batch 6 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 477, 743, 59, 30 “6/60” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 806, 744, 66, 31 “6/36” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 478, 774, 59, 32 “6/18” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 30.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 802, 775, 64, 31 “6/12” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 31.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 485, 811, 31, 30 “14” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 32.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 817, 816, 33, 21 “15” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 33.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 373, 841, 251, 32 “NS cataract, grade II” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 34.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 711, 844, 284, 32 “NS cataract, grade I-II” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 35.0 | added box | — | remarks / FORM_SECTION @ 103, 1137, 448, 23 “[X] Continue maintenance meds (Amlodipine, Metformin)” | ticked recommendation line was not annotated |
| Batch 6 | 36.0 | added box | — | doctor_name / FORM_SECTION @ 392, 1306, 109, 26 “Dr. (Fictional)” | printed doctor placeholder name under signature was not annotated |
| Name split | 18.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 18.0 | transcription | Cruz, Lorna M. | Cruz, | transcription limited to this name component |
| Name split | 37.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 234, 326, 60, 25 “Lorna” | name component split from patient_name box 18.0 |
| Name split | 38.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 299, 325, 30, 24 “M.” | name component split from patient_name box 18.0 |

### med_f_053.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | BAYVIEW EYE CARE | BAYVIEW EYE CARE CLINIC (FICTIONAL) | transcription read 'BAYVIEW EYE CARE'; expanded to the full clinic name line |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 8.0 | transcription | Cataract Extraction with IOL Implantation (OD/OS); Medical Treatment; Further Evaluation / Clearance; Others: | [X] Cataract Extraction with IOL Implantation (OD/OS) | box restricted to the ticked plan item; unticked options left unboxed |
| Batch 6 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 10.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covered the signatory block; refit to the doctor's signature |
| Batch 6 | 10.0 | label_name | hospital_stamp | doctor_signature | the box covered the signatory block; refit to the doctor's signature |
| Batch 6 | 10.0 | transcription |  | [signature] | empty transcription filled with '[signature]' |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 12.0 | transcription | 489057 | 1189057 | leading '11' was misread as '4' in '489057' |
| Batch 6 | 13.0 | added box | — | logo / LOGO @ 62, 58, 130, 77 “” | the clinic logo in the header was not annotated |
| Batch 6 | 14.0 | added box | — | address / FORM_SECTION @ 279, 91, 402, 25 “2/F Coral Plaza, Brgy. San Isidro, Eastvale City” | printed clinic address in the header was not annotated |
| Batch 6 | 15.0 | added box | — | contact_no / FORM_SECTION @ 222, 119, 566, 22 “Tel. No.: (02) 8850-2291 \| Email: bayvieweyecare@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 6 | 16.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 201, 270, 111, 36 “Bautista, Lorna M.” | handwritten patient name was not annotated |
| Batch 6 | 17.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 673, 352, 193, 30 “0917-620-4873” | handwritten patient contact number was not annotated |
| Batch 6 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 130, 421, 393, 46 “Blurring of vision, OU x 6 mos.” | handwritten chief complaint was not annotated |
| Batch 6 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 116, 514, 833, 27 “Gradual blurring of vision, both eyes, worse in bright light. (+) glare,” | handwritten history of present illness was not annotated; line 1 of 2 |
| Batch 6 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 105, 545, 705, 25 “(+) difficutly in reading fine prints. No eye pain, no redness.” | handwritten history of present illness was not annotated (literal spelling 'difficutly'); line 2 of 2 |
| Batch 6 | 21.0 | added box | — | diagnosis / FORM_SECTION @ 95, 623, 147, 34 “[X] Hypertension” | ticked past medical history item was not annotated |
| Batch 6 | 22.0 | added box | — | diagnosis / FORM_SECTION @ 275, 625, 177, 32 “[X] Diabetes Melitus” | ticked past medical history item was not annotated (literal spelling 'Melitus') |
| Batch 6 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 502, 746, 79, 33 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 815, 746, 93, 33 “20/100” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 535, 781, 30, 27 “14” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 844, 784, 33, 23 “15” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 465, 811, 163, 31 “NSC, Grade II” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 767, 812, 165, 31 “NSC, Grade II” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 471, 842, 144, 27 “Unremarkable” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 30.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 787, 843, 142, 26 “Unremarkable” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 31.0 | added box | — | designation / FORM_SECTION @ 117, 1154, 297, 30 “Attending Physician (Fictional)” | printed signatory title was not annotated |
| Batch 6 | 32.0 | added box | — | doctor_name / FORM_SECTION @ 135, 1226, 313, 26 “Dr. R. Villanueva (FICTIONAL), MD” | printed doctor name was not annotated |
| Batch 6 | 33.0 | added box | — | designation / FORM_SECTION @ 210, 1256, 118, 21 “Ophthalmology” | printed specialty under the doctor name was not annotated |
| Name split | 16.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 16.0 | transcription | Bautista, Lorna M. | Bautista, | transcription limited to this name component |
| Name split | 34.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 328, 268, 66, 30 “Lorna” | name component split from patient_name box 16.0 |
| Name split | 35.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 404, 268, 37, 30 “M.” | name component split from patient_name box 16.0 |

### med_f_054.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | Lakeside | Lakeside Eye Care Clinic (FICTIONAL) | transcription read 'Lakeside'; expanded to the full clinic name line |
| Batch 6 | 2.0 | transcription | MEDICAL CERTIFICATE PGAL J14/2025 | MEDICAL CERTIFICATE | box restricted to the printed title; handwritten issue date moved to its own date_issue box |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | transcription | Senile Cataract, OU; HPN, controlled; DM II | Senile Cataract, OU | box split per line; this is line 1 |
| Batch 6 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “HPN, controlled; DM II” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | transcription | Fit for cataract extraction with IOL, OU. Maintain current medications. For pre-operative laboratory work-up. | 1) Fit for cataract extraction with IOL, OU. | 3-line numbered recommendation list split into one box per line, keeping item numbers |
| Batch 6 | 13.0 | line box (from 7.0) | — | remarks “2) Maintain current medications.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 6 | 14.0 | line box (from 7.0) | — | remarks “3) For pre-operative laboratory work-up.” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 6 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | 189434 | 1189134 | leading '1' was missing and '1' misread as '4' in '189434' |
| Batch 6 | 15.0 | added box | — | logo / LOGO @ 136, 80, 136, 75 “” | the clinic logo in the header was not annotated |
| Batch 6 | 16.0 | added box | — | address / FORM_SECTION @ 360, 130, 463, 23 “Unit 3, Aragon Bldg., Brgy. Riverside, Sampaloc City” | printed clinic address in the header was not annotated |
| Batch 6 | 17.0 | added box | — | contact_no / FORM_SECTION @ 335, 154, 533, 25 “Tel. No.: (02) 8934-7721 \| Email: lakesideeyeclinic@fictional.ph” | printed clinic contact line in the header was not annotated |
| Batch 6 | 18.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 835, 286, 167, 41 “03/14/2025” | handwritten issue date ('Date:') split from box 2 |
| Batch 6 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 344, 606, 217, 25 “blurring of vision, OU” | handwritten chief complaint was not annotated |
| Batch 6 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 343, 635, 200, 27 “gradual, for months” | handwritten history of present illness was not annotated |
| Batch 6 | 21.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 343, 671, 142, 27 “HPN, DM II” | handwritten past medical history was not annotated |
| Batch 6 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 343, 697, 133, 28 “none known” | handwritten allergies entry was not annotated |
| Batch 6 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 843, 633, 77, 33 “20/200” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 943, 631, 79, 33 “20/200” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 846, 663, 65, 33 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 944, 662, 73, 33 “20/100” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 874, 702, 29, 22 “15” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 969, 701, 27, 24 “16” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 29.0 | added box | — | doctor_signature / SIGNATURE @ 616, 1152, 212, 94 “[signature]” | the doctor's signature was not annotated |
| Batch 6 | 30.0 | added box | — | designation / FORM_SECTION @ 619, 1218, 259, 27 “ATTENDING PHYSICIAN” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Reyes, Benigno T. | Reyes, | transcription limited to this name component |
| Name split | 31.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 470, 401, 122, 40 “Benigno” | name component split from patient_name box 3.0 |
| Name split | 32.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 596, 398, 64, 43 “T.” | name component split from patient_name box 3.0 |
| Duplicate removal | 10.0 | removed box | hospital_stamp STAMP_OR_SEAL [703.0,1260.0,169.0,72.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_055.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | BrightSight Eye Care Clinic | BrightSight Eye Care Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 8.0 | transcription | Cleared for surgery; Cleared with precautions; Not cleared, for further evaluation: | [X] Cleared for surgery | box restricted to the ticked clearance option; unticked options left unboxed |
| Batch 6 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 9.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covers the doctor's signature, not a clinic stamp |
| Batch 6 | 9.0 | label_name | hospital_stamp | doctor_signature | the box covers the doctor's signature, not a clinic stamp |
| Batch 6 | 9.0 | transcription |  | [signature] | empty transcription filled with '[signature]' |
| Batch 6 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 10.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | SYN 847326 | SYN-847326 | hyphen added to match image |
| Batch 6 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 12.0 | transcription | SYN- 92845 | SYN-928415 | missing '1' and space fixed in 'SYN- 92845' |
| Batch 6 | 13.0 | added box | — | logo / LOGO @ 146, 56, 116, 62 “” | the clinic logo in the header was not annotated |
| Batch 6 | 14.0 | added box | — | address / FORM_SECTION @ 318, 98, 527, 22 “2/F Delgado Commercial Bldg., Brgy. Maligaya, San Isidro City” | printed clinic address in the header was not annotated |
| Batch 6 | 15.0 | added box | — | contact_no / FORM_SECTION @ 309, 119, 550, 21 “Tel. No.: (02) 8891-4472 \| Email: brightsight.eyecare@fictional.ph” | printed clinic contact line in the header was not annotated |
| Batch 6 | 16.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 773, 260, 37, 32 “M” | handwritten patient sex was not annotated |
| Batch 6 | 17.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 241, 340, 321, 40 “Cataract Surgery (OD)” | purpose of the certificate was not annotated |
| Batch 6 | 18.0 | added box | — | diagnosis / FORM_SECTION @ 146, 549, 209, 26 “[X] Hypertension (HPN)” | ticked past medical history item was not annotated |
| Batch 6 | 19.0 | added box | — | diagnosis / FORM_SECTION @ 146, 574, 231, 26 “[X] Diabetes Mellitus (DM)” | ticked past medical history item was not annotated |
| Batch 6 | 20.0 | added box | — | diagnosis / HANDWRITTEN_ENTRY @ 687, 509, 298, 38 “s/p Appendectomy (2018)” | handwritten surgical history was not annotated (diagnosis, as surgical history in med_a) |
| Batch 6 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 704, 559, 59, 28 “None” | handwritten allergies entry was not annotated |
| Batch 6 | 22.0 | added box | — | medication_name / HANDWRITTEN_ENTRY @ 748, 599, 246, 34 “Amlodipine 5mg OD,” | handwritten current medications line was not annotated; line 1 of 2 |
| Batch 6 | 23.0 | added box | — | medication_name / HANDWRITTEN_ENTRY @ 747, 630, 256, 33 “Metformin 500mg BID.” | handwritten current medications line was not annotated; line 2 of 2 |
| Batch 6 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 166, 747, 87, 37 “130/80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 427, 746, 42, 30 “78” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 653, 749, 33, 26 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 885, 747, 59, 29 “36.6” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 215, 1074, 643, 44 “May proceed with planned cataract surgery (OD).” | handwritten clearance remark was not annotated |
| Batch 6 | 29.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 277, 1169, 129, 34 “03/20/25” | handwritten evaluation date ('Date of Evaluation:') was not annotated |
| Batch 6 | 30.0 | added box | — | designation / FORM_SECTION @ 730, 1237, 188, 26 “Attending Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Cruz, Rogelio T. | Dela Cruz, | transcription limited to this name component |
| Name split | 31.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 374, 257, 93, 39 “Rogelio” | name component split from patient_name box 3.0 |
| Name split | 32.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 479, 257, 36, 32 “T.” | name component split from patient_name box 3.0 |

### med_f_056.png

`relative_path` repaired; 11 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | BrightVision Eye Clinic | BrightVision Eye Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | transcription | Bilateral Cataract (OU); HPN, controlled; DM II | Bilateral Cataract (OU) | box split per line; this is line 1 |
| Batch 6 | 11.0 | line box (from 5.0) | — | findings_or_diagnosis “HPN, controlled; DM II” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | transcription | May proceed with planned cataract surgery (OD 1st | May proceed with planned cataract surgery (OD 1st). | box split into lines 1-2 of recommendations (bullet dashes excluded) |
| Batch 6 | 12.0 | line box (from 6.0) | — | remarks “Continue maintenance meds (Amlodipine, Metformin).” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 9.0 | transcription | Syn 842761 | SYN-842761 | 'Syn 842761' normalized to 'SYN-842761' |
| Batch 6 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 10.0 | transcription | Sy 9234053 | SYN-9274053 | image reads 'SYN-9274053', not 'Sy 9234053' |
| Batch 6 | 13.0 | added box | — | logo / LOGO @ 152, 82, 124, 60 “” | the clinic logo in the header was not annotated |
| Batch 6 | 14.0 | added box | — | address / FORM_SECTION @ 204, 148, 647, 32 “Unit 3, Delos Reyes Bldg., M. Roxas St., Brgy. Sampaguita, San Mateo City” | printed clinic address in the header was not annotated |
| Batch 6 | 15.0 | added box | — | contact_no / FORM_SECTION @ 236, 171, 585, 33 “Tel. No.: (02) 8123-4567 \| Email: brightvision.eyeclinic@fictional.ph” | printed clinic contact line in the header was not annotated |
| Batch 6 | 16.0 | added box | — | address / HANDWRITTEN_ENTRY @ 202, 439, 371, 34 “Brgy. Malaya, San Mateo City” | handwritten patient address was not annotated |
| Batch 6 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 511, 592, 56, 32 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 650, 590, 67, 33 “20/100” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 509, 623, 59, 33 “20/60” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 650, 622, 58, 32 “20/80” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 517, 657, 23, 25 “16” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 659, 657, 27, 25 “17” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 488, 685, 112, 23 “NSC (OU)” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 488, 711, 145, 23 “Unremarkable” | handwritten ocular examination finding was not annotated (findings_or_diagnosis) |
| Batch 6 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 140, 1012, 561, 40 “Strict BP and BS control pre- and post-op.” | handwritten recommendation line 3 was not annotated |
| Batch 6 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 144, 1051, 298, 32 “Follow-up as scheduled.” | handwritten recommendation line 4 was not annotated |
| Batch 6 | 27.0 | added box | — | doctor_signature / SIGNATURE @ 718, 1210, 177, 82 “[signature]” | the doctor's signature was not annotated |
| Batch 6 | 28.0 | added box | — | designation / FORM_SECTION @ 712, 1268, 188, 28 “Attending Physician” | printed signatory title was not annotated |
| Batch 6 | 29.0 | added box | — | designation / FORM_SECTION @ 736, 1295, 139, 27 “Ophthalmology” | printed specialty under the doctor name was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Cruz, Rogelio M. | Dela Cruz, | transcription limited to this name component |
| Name split | 30.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 424, 398, 74, 33 “Rogelio” | name component split from patient_name box 3.0 |
| Name split | 31.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 504, 398, 27, 32 “M.” | name component split from patient_name box 3.0 |

### med_f_057.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | ClearSight Eye Care Center | ClearSight Eye Care Center (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 6 | 2.0 | transcription | SURGICAL CLEARANCE | MEDICAL CERTIFICATE / SURGICAL CLEARANCE | transcription held only 'SURGICAL CLEARANCE'; expanded to the full title line |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | transcription | Cataract, OU (NS II-III); HPN St. II, controlled; DM II, controlled | Cataract, OU (NS II-III); HPN St. II, controlled; | box split per line; this is line 1 |
| Batch 6 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “DM II, controlled” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | transcription | May go ahead w/ planned cataract surgery (phacoemulsification w/ IOL) under local anesthesia. Maintain current medications. | May go ahead w/ planned cataract surgery | box split per line; this is line 1 |
| Batch 6 | 13.0 | line box (from 7.0) | — | remarks “(phacoemulsification w/ IOL) under local anesthesia.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 6 | 14.0 | line box (from 7.0) | — | remarks “Maintain current medications.” | line 3 of box 7.0 (multi-line box split into one box per line) |
| Batch 6 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 8.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covered the signatory area; refit to the doctor's signature |
| Batch 6 | 8.0 | label_name | hospital_stamp | doctor_signature | the box covered the signatory area; refit to the doctor's signature |
| Batch 6 | 8.0 | transcription |  | [signature] | empty transcription filled with '[signature]' |
| Batch 6 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 10.0 | transcription | SYN 842671 | SYN-842671 | hyphen added to match image |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | Ptr 5593401 | PTR-5593401 | 'Ptr 5593401' normalized to 'PTR-5593401' |
| Batch 6 | 15.0 | added box | — | logo / LOGO @ 108, 108, 128, 70 “” | the clinic logo in the header was not annotated |
| Batch 6 | 16.0 | added box | — | address / FORM_SECTION @ 286, 170, 518, 25 “2nd Floor, Riverwalk Bldg., Brgy. San Isidro, San Rafael City” | printed clinic address in the header was not annotated |
| Batch 6 | 17.0 | added box | — | contact_no / FORM_SECTION @ 270, 195, 551, 23 “Tel. No.: (02) 8123-4456 \| Email: clearsight.eye@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 6 | 18.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 792, 332, 140, 38 “03/14/25” | handwritten issue date ('Date:') was not annotated |
| Batch 6 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 85, 712, 93, 42 “130/80” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 314, 708, 43, 36 “78” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 463, 713, 32, 29 “18” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 655, 711, 64, 30 “36.6” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 838, 714, 40, 33 “98” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 6 | 24.0 | added box | — | designation / FORM_SECTION @ 689, 1292, 154, 23 “Medical Officer” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Dela Cruz, Marites R. | Dela Cruz, | transcription limited to this name component |
| Name split | 25.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 537, 451, 104, 32 “Marites” | name component split from patient_name box 3.0 |
| Name split | 26.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 652, 452, 35, 32 “R.” | name component split from patient_name box 3.0 |

### med_f_058.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | transcription | Cataract, OD > OS; HPN, controlled | Cataract, OD > OS | box split per line; this is line 1 |
| Batch 6 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “HPN, controlled” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | transcription | Cleared for cataract extraction w/ IOL under local anesthesia. | Cleared for cataract extraction w/ IOL | box split per line; this is line 1 |
| Batch 6 | 13.0 | line box (from 7.0) | — | remarks “under local anesthesia.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 6 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 9.0 | transcription | S YN-427618 | SYN-427618 | extra space removed |
| Batch 6 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | SYN- | SYN-903452 | transcription held only 'SYN-'; completed to 'SYN-903452' |
| Batch 6 | 14.0 | added box | — | logo / LOGO @ 148, 74, 150, 68 “” | the clinic logo in the header was not annotated |
| Batch 6 | 15.0 | added box | — | hospital_name / FORM_SECTION @ 317, 33, 624, 50 “BrightView Eye Care Clinic (FICTIONAL)” | printed clinic name in the header was not annotated |
| Batch 6 | 16.0 | added box | — | address / FORM_SECTION @ 317, 83, 498, 25 “Unit 3, Rivera Commercial Bldg., Marcos Highway,” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 6 | 17.0 | added box | — | address / FORM_SECTION @ 318, 111, 284, 25 “Brgy. San Rafael, Antipolo City” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 6 | 18.0 | added box | — | contact_no / FORM_SECTION @ 317, 134, 616, 29 “Tel. No.: (02) 8XX-4732 \| Email: brightvieweyecare@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 6 | 19.0 | added box | — | doctor_signature / SIGNATURE @ 548, 1176, 284, 52 “[signature]” | the doctor's signature was not annotated |
| Batch 6 | 20.0 | added box | — | designation / FORM_SECTION @ 610, 1235, 219, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Manalo, Renato V. | Manalo, | transcription limited to this name component |
| Name split | 21.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 554, 411, 107, 40 “Renato” | name component split from patient_name box 3.0 |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 686, 410, 31, 38 “V.” | name component split from patient_name box 3.0 |
| Duplicate removal | 10.0 | removed box | hospital_stamp STAMP_OR_SEAL [655.0,1267.0,197.0,68.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_059.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | Eye Care Clinic | BrightSight Eye Care Clinic (FICTIONAL) | transcription read 'Eye Care Clinic'; expanded to the full clinic name line |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | transcription | Cataract, | Cataract, OU (Grade II); HPN, controlled | transcription held only 'Cataract,'; expanded to the full diagnosis line |
| Batch 6 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 8.0 | transcription | Fit for cataract surgery, OU. Continue maintenance meds (Amlodipine 5mg OD). | Fit for cataract surgery, OU. | box split per line; this is line 1 |
| Batch 6 | 13.0 | line box (from 8.0) | — | remarks “Continue maintenance meds (Amlodipine 5mg OD).” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 6 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 10.0 | transcription | SYN 73482/ | SYN-734821 | 'SYN 73482/' corrected to 'SYN-734821' |
| Batch 6 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 12.0 | transcription | SYN 0256741 | SYN-0256741 | hyphen added to match image |
| Batch 6 | 14.0 | added box | — | logo / LOGO @ 110, 82, 122, 68 “” | the clinic logo in the header was not annotated |
| Batch 6 | 15.0 | added box | — | address / FORM_SECTION @ 306, 138, 505, 27 “2nd Floor, San Miguel Plaza, Rizal St., Sampaloc, Sample City” | printed clinic address in the header was not annotated |
| Batch 6 | 16.0 | added box | — | contact_no / FORM_SECTION @ 456, 170, 199, 26 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 6 | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 260, 1022, 626, 35 “No contraindication at the time of examination.” | handwritten 'Remarks:' line was not annotated |
| Batch 6 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 650, 1125, 285, 99 “[signature]” | the doctor's signature was not annotated |
| Batch 6 | 19.0 | added box | — | designation / FORM_SECTION @ 684, 1214, 237, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 5.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 5.0 | transcription | Dela Cruz, Marlon S. | Dela Cruz, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 604, 478, 99, 34 “Marlon” | name component split from patient_name box 5.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 715, 478, 24, 31 “S.” | name component split from patient_name box 5.0 |
| Duplicate removal | 11.0 | removed box | hospital_stamp STAMP_OR_SEAL [777.0,1258.0,166.0,61.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_060.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 6 | 1.0 | transcription | ClearSight Eye Clinic | ClearSight Eye Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 6 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 5.0 | transcription | Brgy | Brgy. Mambugan, Antipolo City | transcription held only 'Brgy'; expanded to the full address |
| Batch 6 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 6.0 | transcription | Senile cataract, OU; DM II, controlled | Senile cataract, OU | box split per line; this is line 1 |
| Batch 6 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “DM II, controlled” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 6 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 7.0 | transcription | May go ahead w/ planned cataract extraction w/ IOL, OD. | May go ahead w/ planned cataract extraction | box split per line; this is line 1 |
| Batch 6 | 13.0 | line box (from 7.0) | — | remarks “w/ IOL, OD.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 6 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 6 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 6 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 10.0 | transcription | SYN - 836742 | SYN-836742 | extra spaces removed |
| Batch 6 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 6 | 11.0 | transcription | SyN- 481903 | SYN-481903 | 'SyN- 481903' normalized to 'SYN-481903' |
| Batch 6 | 14.0 | added box | — | logo / LOGO @ 136, 104, 148, 70 “” | the clinic logo in the header was not annotated |
| Batch 6 | 15.0 | added box | — | address / FORM_SECTION @ 303, 132, 652, 26 “2F Reyes Commercial Center, Marcos Highway, Brgy. Dela Paz, Antipolo City” | printed clinic address in the header was not annotated |
| Batch 6 | 16.0 | added box | — | contact_no / FORM_SECTION @ 303, 157, 571, 28 “Tel. No.: (02) 8657-2043 \| Email: clearsight.eyeclinic@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 6 | 17.0 | added box | — | age / HANDWRITTEN_ENTRY @ 819, 430, 36, 32 “61” | handwritten patient age was not annotated |
| Batch 6 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 544, 1164, 266, 80 “[signature]” | the doctor's signature was not annotated |
| Batch 6 | 19.0 | added box | — | designation / FORM_SECTION @ 568, 1248, 220, 29 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Reyes, Ernesto M. | Reyes, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 519, 424, 113, 34 “Ernesto” | name component split from patient_name box 4.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 653, 428, 42, 30 “M.” | name component split from patient_name box 4.0 |
| Duplicate removal | 9.0 | removed box | hospital_stamp STAMP_OR_SEAL [617.0,1238.0,229.0,121.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_061.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | ClearSight Eye Vision Clinic | ClearSight Eye & Vision Clinic (FICTIONAL) | '&' and '(FICTIONAL)' were missing |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | Cataract, OU; DM II, HPN St. II (controlled) | Cataract, OU | box split per line; this is line 1 |
| Batch 7 | 13.0 | line box (from 7.0) | — | findings_or_diagnosis “DM II, HPN St. II (controlled)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | May go ahead w/ planned cataract surgery (phaco + IOL), OD. | May go ahead w/ planned | box split per line; this is line 1 |
| Batch 7 | 14.0 | line box (from 8.0) | — | remarks “cataract surgery (phaco + IOL), OD.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 7 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 11.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 12.0 | transcription | SYN- 994220 | SYN-994220 | extra space removed |
| Batch 7 | 15.0 | added box | — | logo / LOGO @ 102, 92, 188, 88 “” | the clinic logo in the header was not annotated |
| Batch 7 | 16.0 | added box | — | address / FORM_SECTION @ 306, 137, 553, 33 “2F LGC Building, Ortigas Ext., Brgy. Maybunga, Pasig City” | printed clinic address in the header was not annotated |
| Batch 7 | 17.0 | added box | — | contact_no / FORM_SECTION @ 308, 165, 603, 35 “Tel. No.: (02) 8XX-5612 \| Email: clearsightclinic@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 7 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 572, 1184, 196, 76 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 19.0 | added box | — | designation / FORM_SECTION @ 593, 1261, 222, 31 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Santos, Lilibeth M. | Santos, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 545, 420, 114, 42 “Lilibeth” | name component split from patient_name box 4.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 683, 422, 45, 33 “M.” | name component split from patient_name box 4.0 |
| Duplicate removal | 11.0 | removed box | hospital_stamp STAMP_OR_SEAL [642.0,1299.0,197.0,66.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_062.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | NOT A VAUC TE Eastvale Vision Center | Eastvale Vision Center (FICTIONAL) | garbled watermark prefix removed and '(FICTIONAL)' added |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | Cataract, OU (OS > OD); DM II, controlled | Cataract, OU (OS > OD) | box split per line; this is line 1 |
| Batch 7 | 13.0 | line box (from 7.0) | — | findings_or_diagnosis “DM II, controlled” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | May undergo cataract extraction w/ IOL, OS once medically cleared for surgery. | May undergo cataract extraction w/ IOL, OS | box split per line; this is line 1 |
| Batch 7 | 14.0 | line box (from 8.0) | — | remarks “once medically cleared for surgery.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 7 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 11.0 | transcription | SYN-65942/ | SYN-659421 | trailing '/' corrected to '1' |
| Batch 7 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 12.0 | transcription | SYN-8 | SYN-884730 | truncated 'SYN-8' completed to 'SYN-884730' |
| Batch 7 | 15.0 | added box | — | logo / LOGO @ 132, 96, 140, 70 “” | the clinic logo in the header was not annotated |
| Batch 7 | 16.0 | added box | — | address / FORM_SECTION @ 290, 149, 391, 23 “2/F Delrosario Bldg., M. Santos Ave.,” | printed clinic address in the header was not annotated; line 1 of 2 |
| Batch 7 | 17.0 | added box | — | address / FORM_SECTION @ 291, 178, 327, 23 “Brgy. San Isidro, Marikina City” | printed clinic address in the header was not annotated; line 2 of 2 |
| Batch 7 | 18.0 | added box | — | contact_no / FORM_SECTION @ 295, 207, 248, 23 “Tel. No.: (02) 8XX-9214” | printed clinic contact line in the header was not annotated |
| Batch 7 | 19.0 | added box | — | doctor_signature / SIGNATURE @ 548, 1152, 238, 84 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 20.0 | added box | — | designation / FORM_SECTION @ 617, 1231, 211, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Santiago, Celso M. | Santiago, | transcription limited to this name component |
| Name split | 21.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 588, 512, 75, 35 “Celso” | name component split from patient_name box 4.0 |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 683, 516, 43, 30 “M.” | name component split from patient_name box 4.0 |
| Duplicate removal | 10.0 | removed box | hospital_stamp STAMP_OR_SEAL [656.0,1233.0,208.0,106.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_063.png

`relative_path` repaired; 11 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | Sunrise Vision Center | Sunrise Vision Center (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | transcription | Mature cataract, OU; DM II, controlled | Mature cataract, OU | box split per line; this is line 1 |
| Batch 7 | 11.0 | line box (from 5.0) | — | findings_or_diagnosis “DM II, controlled” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | transcription | May go ahead w/ planned cataract surgery, OD. | May go ahead w/ planned cataract | box split per line; this is line 1 |
| Batch 7 | 12.0 | line box (from 6.0) | — | remarks “surgery, OD.” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 7 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 7.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | SYN-59 | SYN-593271 | truncated 'SYN-59' completed to 'SYN-593271' |
| Batch 7 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 10.0 | transcription | SYN 412867 | SYN-412867 | hyphen added to match image |
| Batch 7 | 13.0 | added box | — | logo / LOGO @ 136, 100, 202, 95 “” | the clinic logo in the header was not annotated |
| Batch 7 | 14.0 | added box | — | address / FORM_SECTION @ 368, 141, 496, 32 “Unit 2, Dela Costa Bldg., E. Rodriguez Ave., Quezon City” | printed clinic address in the header was not annotated |
| Batch 7 | 15.0 | added box | — | contact_no / FORM_SECTION @ 368, 176, 205, 26 “Tel. No.: (02) 8XX-5632” | printed clinic contact line in the header was not annotated |
| Batch 7 | 16.0 | added box | — | remarks / FORM_SECTION @ 599, 163, 353, 35 “Schedule: Mon – Sat, 8:00 AM – 5:00 PM” | printed clinic schedule was not annotated (remarks, as clinic hours in med_a_017) |
| Batch 7 | 17.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 773, 313, 198, 41 “03/18/2025” | handwritten issue date ('Date:') was not annotated |
| Batch 7 | 18.0 | added box | — | age / HANDWRITTEN_ENTRY @ 786, 445, 46, 36 “62” | handwritten patient age was not annotated |
| Batch 7 | 19.0 | added box | — | doctor_signature / SIGNATURE @ 510, 1158, 238, 74 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 20.0 | added box | — | designation / FORM_SECTION @ 586, 1247, 223, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Santos, Vilma C. | Santos, | transcription limited to this name component |
| Name split | 21.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 546, 443, 83, 38 “Vilma” | name component split from patient_name box 3.0 |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 646, 442, 37, 36 “C.” | name component split from patient_name box 3.0 |
| Duplicate removal | 9.0 | removed box | hospital_stamp STAMP_OR_SEAL [622.0,1284.0,222.0,70.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_064.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | ClearSight Vision Center | ClearSight Vision Center (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | Senile cataract, OU; HPN, controlled; DM II, on meds | Senile cataract, OU | box split per line; this is line 1 |
| Batch 7 | 13.0 | line box (from 7.0) | — | findings_or_diagnosis “HPN, controlled; DM II, on meds” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | May go ahead with planned cataract surgery, OD then OS. | May go ahead with planned cataract | box split per line; this is line 1 |
| Batch 7 | 14.0 | line box (from 8.0) | — | remarks “surgery, OD then OS.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 7 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 11.0 | transcription | SYN-518724 0 | SYN-518724 | spurious trailing '0' removed |
| Batch 7 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 12.0 | transcription | SYN-7753/0 | SYN-775310 | '/' corrected to '1' in 'SYN-775310' |
| Batch 7 | 15.0 | added box | — | logo / LOGO @ 136, 105, 148, 73 “” | the clinic logo in the header was not annotated |
| Batch 7 | 16.0 | added box | — | address / FORM_SECTION @ 310, 145, 541, 23 “2F Delos Reyes Bldg., Sumulong Ave., Antipolo City” | printed clinic address in the header was not annotated |
| Batch 7 | 17.0 | added box | — | contact_no / FORM_SECTION @ 310, 174, 640, 23 “Tel. No.: (02) 8XX-5694 \| Email: clearsightvision@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 7 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 566, 1162, 282, 70 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 19.0 | added box | — | designation / FORM_SECTION @ 603, 1238, 224, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Dela Cruz, Anita M. | Dela Cruz, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 583, 440, 93, 34 “Anita” | name component split from patient_name box 4.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 697, 440, 47, 34 “M.” | name component split from patient_name box 4.0 |
| Duplicate removal | 10.0 | removed box | hospital_stamp STAMP_OR_SEAL [650.0,1229.0,251.0,119.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_065.png

`relative_path` repaired; 12 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | ClearSight Eye Center | ClearSight Eye Center (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | transcription | Senile Cataract, OU; DM II, controlled | Senile Cataract, OU | box split per line; this is line 1 |
| Batch 7 | 12.0 | line box (from 6.0) | — | findings_or_diagnosis “DM II, controlled” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | Fit for cataract surgery, OD. Continue present medications. | Fit for cataract surgery, OD | box split per line; this is line 1 |
| Batch 7 | 13.0 | line box (from 7.0) | — | remarks “Continue present medications.” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 7 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 10.0 | transcription | SYN- 856274 | SYN-856274 | extra space removed |
| Batch 7 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 14.0 | added box | — | logo / LOGO @ 132, 146, 172, 102 “” | the clinic logo in the header was not annotated |
| Batch 7 | 15.0 | added box | — | address / FORM_SECTION @ 324, 192, 455, 25 “2F Santos Bldg., M. L. Quezon Ave., Marikina City” | printed clinic address in the header was not annotated |
| Batch 7 | 16.0 | added box | — | contact_no / FORM_SECTION @ 325, 220, 598, 25 “Tel. No. (02) 8XX-9156 \| Email: clearsighteyecenter@fictional.com” | printed clinic contact line in the header was not annotated |
| Batch 7 | 17.0 | added box | — | age / HANDWRITTEN_ENTRY @ 782, 489, 33, 29 “61” | handwritten patient age was not annotated |
| Batch 7 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 562, 1148, 300, 96 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 19.0 | added box | — | designation / FORM_SECTION @ 657, 1238, 224, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Santiago, Elmer P. | Santiago, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 551, 489, 86, 39 “Elmer” | name component split from patient_name box 4.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 659, 489, 31, 36 “P.” | name component split from patient_name box 4.0 |
| Duplicate removal | 9.0 | removed box | hospital_stamp STAMP_OR_SEAL [703.0,1239.0,268.0,103.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_066.png

`relative_path` repaired; 9 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | Care Clinic | ClearSight Eye Care Clinic (FICTIONAL) | transcription held only 'Care Clinic'; expanded to the full clinic name line |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 5.0 | box_type | STAMP_OR_SEAL | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | label_name | hospital_stamp | remarks | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | transcription |  | Medically cleared for cataract surgery (OD) | empty transcription filled with the 2 handwritten recommendation lines |
| Batch 7 | 9.0 | line box (from 5.0) | — | remarks “with routine perioperative monitoring.” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 7 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 6.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | SYN - 74293/ | SYN-742931 | 'SYN - 74293/' corrected to 'SYN-742931' |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | 56377/2 | 5637712 | '56377/2' corrected to '5637712' |
| Batch 7 | 10.0 | added box | — | logo / LOGO @ 154, 126, 132, 112 “” | the clinic logo in the header was not annotated |
| Batch 7 | 11.0 | added box | — | address / FORM_SECTION @ 383, 200, 511, 38 “2F Rivera Bldg., Brgy. San Isidro, Caloocan City” | printed clinic address in the header was not annotated |
| Batch 7 | 12.0 | added box | — | contact_no / FORM_SECTION @ 508, 232, 264, 34 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 7 | 13.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 411, 492, 161, 43 “Dela Cruz, Rodrigo M.” | handwritten patient name was not annotated |
| Batch 7 | 14.0 | added box | — | address / HANDWRITTEN_ENTRY @ 265, 549, 462, 46 “Brgy. Malanday, Valenzuela City.” | handwritten patient address was not annotated |
| Batch 7 | 15.0 | added box | — | doctor_signature / SIGNATURE @ 625, 1132, 170, 76 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 16.0 | added box | — | designation / FORM_SECTION @ 662, 1191, 182, 25 “Attending Physician” | printed signatory title was not annotated |
| Name split | 13.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 13.0 | transcription | Dela Cruz, Rodrigo M. | Dela Cruz, | transcription limited to this name component |
| Name split | 17.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 585, 494, 111, 42 “Rodrigo” | name component split from patient_name box 13.0 |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 702, 500, 42, 30 “M.” | name component split from patient_name box 13.0 |

### med_f_067.png

`relative_path` repaired; 8 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | ClearVision | ClearVision Eye Care Clinic (FICTIONAL) | transcription read 'ClearVision'; expanded to the full clinic name line |
| Batch 7 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 4.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 6.0 | box_type | STAMP_OR_SEAL | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | label_name | hospital_stamp | license_no | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | transcription |  | SYN-847203 | empty transcription filled with 'SYN-847203' |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | 2025 _ 0194421 | 2025-0194421 | underscore/spaces corrected to hyphen in '2025-0194421' |
| Batch 7 | 8.0 | added box | — | logo / LOGO @ 154, 196, 132, 76 “” | the clinic logo in the header was not annotated |
| Batch 7 | 9.0 | added box | — | address / FORM_SECTION @ 341, 219, 498, 38 “Unit 4, Solano Bldg., Brgy. Sampaguita, Valenzuela City” | printed clinic address in the header was not annotated |
| Batch 7 | 10.0 | added box | — | contact_no / FORM_SECTION @ 473, 247, 228, 29 “Tel. No.: (02) 8112-5590” | printed clinic contact line in the header was not annotated |
| Batch 7 | 11.0 | added box | — | document_title / FORM_SECTION @ 346, 331, 409, 47 “MEDICAL CERTIFICATE” | printed document title was not annotated |
| Batch 7 | 12.0 | added box | — | age / HANDWRITTEN_ENTRY @ 818, 463, 54, 35 “62” | handwritten patient age was not annotated |
| Batch 7 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 158, 683, 424, 49 “Cataract, OU (OD > OS)” | handwritten diagnosis line 1 was not annotated |
| Batch 7 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 151, 732, 267, 49 “HPN, controlled” | handwritten diagnosis line 2 was not annotated |
| Batch 7 | 15.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 149, 852, 619, 58 “May go ahead w/ planned cataract” | handwritten recommendation line 1 was not annotated |
| Batch 7 | 16.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 157, 912, 281, 49 “surgery (OD).” | handwritten recommendation line 2 was not annotated |
| Batch 7 | 17.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 705, 1053, 221, 34 “surgical clearance” | purpose of the certificate was not annotated |
| Batch 7 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 292, 1152, 228, 72 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 19.0 | added box | — | designation / FORM_SECTION @ 314, 1204, 190, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 2.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Santos, Renato M. | Santos, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 530, 465, 130, 46 “Renato” | name component split from patient_name box 2.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 659, 463, 56, 46 “M.” | name component split from patient_name box 2.0 |

### med_f_068.png

`relative_path` repaired; 10 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | Ophthalmology Eye Surgery Vision Care | ClearSight Eye Care Clinic (FICTIONAL) | box moved from the specialty tagline up to the printed clinic name line |
| Batch 7 | 2.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | transcription | Cataract, OU (senile, grade II); HPN St. I, controlled. | Cataract, OU (senile, grade II) | box split per line; this is line 1 |
| Batch 7 | 10.0 | line box (from 4.0) | — | findings_or_diagnosis “HPN St. I, controlled.” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | transcription | May go ahead w/ planned cataract surgery (OD), pending pre-op clearance. | May go ahead w/ planned cataract | box split per line; this is line 1 |
| Batch 7 | 11.0 | line box (from 5.0) | — | remarks “surgery (OD), pending pre-op clearance.” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 7 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 6.0 | box_type | STAMP_OR_SEAL | SIGNATURE | the box covers the doctor's signature, not a clinic stamp |
| Batch 7 | 6.0 | label_name | hospital_stamp | doctor_signature | the box covers the doctor's signature, not a clinic stamp |
| Batch 7 | 6.0 | transcription |  | [signature] | empty transcription filled with '[signature]' |
| Batch 7 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 7.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | SYN - 841203 | SYN-847203 | image reads 'SYN-847203', not 'SYN - 841203' |
| Batch 7 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 12.0 | added box | — | address / FORM_SECTION @ 224, 181, 604, 26 “Unit 3B, Molino Town Center, Brgy. San Isidro, Sample City, PH” | printed clinic address in the header was not annotated |
| Batch 7 | 13.0 | added box | — | contact_no / FORM_SECTION @ 413, 215, 233, 23 “Tel. No.: (02) 8888-1234” | printed clinic contact line in the header was not annotated |
| Batch 7 | 14.0 | added box | — | document_title / FORM_SECTION @ 317, 318, 439, 38 “MEDICAL CERTIFICATE” | printed document title was not annotated |
| Batch 7 | 15.0 | added box | — | address / HANDWRITTEN_ENTRY @ 253, 537, 489, 49 “Brgy. San Roque, Sample City” | handwritten patient address was not annotated |
| Batch 7 | 16.0 | added box | — | designation / FORM_SECTION @ 650, 1146, 213, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 2.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 2.0 | transcription | Dela Cruz, Roberto M. | Dela Cruz, | transcription limited to this name component |
| Name split | 17.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 571, 491, 125, 41 “Roberto” | name component split from patient_name box 2.0 |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 710, 494, 46, 36 “M.” | name component split from patient_name box 2.0 |

### med_f_069.png

`relative_path` repaired; 11 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | ClearView Eye Care Clinic | ClearView Eye Care Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | transcription | Cataract OU (Grade II); HPN, controlled | Cataract OU (Grade II) | box split per line; this is line 1 |
| Batch 7 | 11.0 | line box (from 6.0) | — | findings_or_diagnosis “HPN, controlled” | line 2 of box 6.0 (multi-line box split into one box per line) |
| Batch 7 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 7.0 | box_type | STAMP_OR_SEAL | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | label_name | hospital_stamp | remarks | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription |  | May proceed w/ planned cataract surgery | empty transcription filled with the 2 handwritten recommendation lines |
| Batch 7 | 12.0 | line box (from 7.0) | — | remarks “(phacoemulsification w/ IOL)” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 7 | 8.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 8.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 9.0 | transcription | SYN - 482761 | SYN-482761 | extra spaces removed |
| Batch 7 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 13.0 | added box | — | address / FORM_SECTION @ 328, 196, 422, 25 “#45 Sampaguita St., Brgy. Maligaya, Quezon City” | printed clinic address in the header was not annotated |
| Batch 7 | 14.0 | added box | — | contact_no / FORM_SECTION @ 425, 220, 219, 28 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 7 | 15.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 380, 465, 133, 34 “Bautista, Lorna M.” | handwritten patient name was not annotated |
| Batch 7 | 16.0 | added box | — | doctor_signature / SIGNATURE @ 642, 1096, 186, 102 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 17.0 | added box | — | designation / FORM_SECTION @ 646, 1183, 215, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 15.0 | transcription | Bautista, Lorna M. | Bautista, | transcription limited to this name component |
| Name split | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 535, 466, 80, 33 “Lorna” | name component split from patient_name box 15.0 |
| Name split | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 630, 467, 41, 30 “M.” | name component split from patient_name box 15.0 |

### med_f_070.png

`relative_path` repaired; 13 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | BrightSight Eye Care Clinic | BrightSight Eye Care Clinic (FICTIONAL) | '(FICTIONAL)' was missing |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 7.0 | transcription | Senile Cataract, OU; HPN, controlled | Senile Cataract, OU | box split per line; this is line 1 |
| Batch 7 | 13.0 | line box (from 7.0) | — | findings_or_diagnosis “HPN, controlled” | line 2 of box 7.0 (multi-line box split into one box per line) |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | May proceed w/ planned cataract surgery OD, then OS. | May proceed w/ planned cataract surgery | box split per line; this is line 1 |
| Batch 7 | 14.0 | line box (from 8.0) | — | remarks “OD, then OS.” | line 2 of box 8.0 (multi-line box split into one box per line) |
| Batch 7 | 9.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 9.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 10.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 11.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 12.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 12.0 | transcription | SYN 774205 | SYN-774205 | hyphen added to match image |
| Batch 7 | 15.0 | added box | — | address / FORM_SECTION @ 209, 245, 610, 25 “Unit 3, Riverside Bldg., Brgy. San Isidro, Sample City, Philippines” | printed clinic address in the header was not annotated |
| Batch 7 | 16.0 | added box | — | contact_no / FORM_SECTION @ 397, 273, 232, 23 “Tel. No.: (02) 8765-4321” | printed clinic contact line in the header was not annotated |
| Batch 7 | 17.0 | added box | — | doctor_signature / SIGNATURE @ 604, 1176, 154, 62 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 18.0 | added box | — | designation / FORM_SECTION @ 617, 1247, 212, 27 “Attending Physician” | printed signatory title was not annotated |
| Name split | 4.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 4.0 | transcription | Santos, Roberto M. | Santos, | transcription limited to this name component |
| Name split | 19.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 513, 579, 109, 37 “Roberto” | name component split from patient_name box 4.0 |
| Name split | 20.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 641, 579, 47, 37 “M.” | name component split from patient_name box 4.0 |
| Duplicate removal | 10.0 | removed box | hospital_stamp STAMP_OR_SEAL [677.0,1267.0,155.0,62.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_071.png

`relative_path` repaired; 11 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 7 | 1.0 | transcription | Eye Care Clinic | BrightView Eye Care Clinic (FICTIONAL) | transcription read 'Eye Care Clinic'; expanded to the full clinic name line |
| Batch 7 | 2.0 | transcription | CERTIFICATE | MEDICAL CERTIFICATE | transcription held only 'CERTIFICATE'; expanded to the full title line |
| Batch 7 | 3.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 4.0 | transcription | Senile cataract, OD > OS; HPN, St. I, controlled | Senile cataract, OD > OS | box split per line; this is line 1 |
| Batch 7 | 11.0 | line box (from 4.0) | — | findings_or_diagnosis “HPN, St. I, controlled” | line 2 of box 4.0 (multi-line box split into one box per line) |
| Batch 7 | 5.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 5.0 | transcription | May go ahead w/ planned cataract surgery OD. Continue maintenance meds for HPN. | May go ahead w/ planned cataract surgery | box split per line; this is line 1 |
| Batch 7 | 12.0 | line box (from 5.0) | — | remarks “OD. Continue maintenance meds for HPN.” | line 2 of box 5.0 (multi-line box split into one box per line) |
| Batch 7 | 6.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 6.0 | transcription |  | [stamp] | empty transcription filled with '[stamp]' |
| Batch 7 | 7.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Batch 7 | 8.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 8.0 | transcription | SYN_ 639274 | SYN-639274 | 'SYN_ 639274' corrected to 'SYN-639274' |
| Batch 7 | 9.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 9.0 | transcription | SYn 482915 | SYN-482915 | 'SYn 482915' normalized to 'SYN-482915' |
| Batch 7 | 10.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | the value is written in a handwriting-style pen entry, not a printed form section |
| Batch 7 | 13.0 | added box | — | address / FORM_SECTION @ 243, 254, 552, 23 “2/F Rivera Building, Sta. Lucia Ave., Brgy. San Isidro, Sample City” | printed clinic address in the header was not annotated |
| Batch 7 | 14.0 | added box | — | contact_no / FORM_SECTION @ 399, 279, 238, 23 “Tel. No.: (02) 8123-4567” | printed clinic contact line in the header was not annotated |
| Batch 7 | 15.0 | added box | — | document_number / FORM_SECTION @ 857, 331, 90, 25 “025-1178” | printed certificate number (MC No.) was not annotated (document_number, as in med_a_001) |
| Batch 7 | 16.0 | added box | — | age / HANDWRITTEN_ENTRY @ 712, 540, 56, 38 “62” | handwritten patient age was not annotated |
| Batch 7 | 17.0 | added box | — | address / HANDWRITTEN_ENTRY @ 123, 582, 420, 41 “Brgy. Maligaya, Tanza, Cavite” | handwritten patient address was not annotated |
| Batch 7 | 18.0 | added box | — | doctor_signature / SIGNATURE @ 632, 1076, 280, 98 “[signature]” | the doctor's signature was not annotated |
| Batch 7 | 19.0 | added box | — | designation / FORM_SECTION @ 699, 1153, 190, 29 “Attending Physician” | printed signatory title was not annotated |
| Name split | 3.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 3.0 | transcription | Reyes, Lilibeth P. | Reyes, | transcription limited to this name component |
| Name split | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 457, 537, 105, 38 “Lilibeth” | name component split from patient_name box 3.0 |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 585, 537, 29, 35 “P.” | name component split from patient_name box 3.0 |
| Duplicate removal | 7.0 | removed box | hospital_stamp STAMP_OR_SEAL [703.0,1158.0,254.0,108.0] '' | — | empty duplicate box (no text, nothing under it); deletion approved by the user |

### med_f_072.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 132, 70, 124, 92 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 311, 73, 218, 34 “Rivermere” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 3.0 | added box | — | hospital_name / FORM_SECTION @ 310, 112, 268, 49 “Family Clinic” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 4.0 | added box | — | address / FORM_SECTION @ 749, 57, 185, 20 “Unit 4, Lakeside Plaza” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 5.0 | added box | — | address / FORM_SECTION @ 749, 77, 195, 25 “Maplewood City, 4001” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 749, 106, 137, 24 “(02) 8894-2760” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | contact_no / FORM_SECTION @ 750, 131, 223, 26 “info@rivermereclinic.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 8.0 | added box | — | contact_no / FORM_SECTION @ 750, 158, 223, 24 “www.rivermereclinic.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 9.0 | added box | — | document_title / FORM_SECTION @ 304, 243, 487, 39 “Medical Certificate” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 8 | 10.0 | added box | — | document_title / FORM_SECTION @ 339, 302, 412, 22 “GENERAL HEALTH ASSESSMENT” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 8 | 11.0 | added box | — | document_number / FORM_SECTION @ 272, 361, 145, 20 “RFC-MC-10457” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 787, 354, 189, 28 “Mar 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 242, 501, 300, 33 “Lorenzo M. Valdez” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 14.0 | added box | — | age / HANDWRITTEN_ENTRY @ 860, 501, 48, 30 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | address / HANDWRITTEN_ENTRY @ 232, 543, 610, 32 “Unit 7B, Pinecrest Residences, Maplewood City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 111, 699, 103, 40 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 346, 701, 43, 31 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 509, 701, 38, 30 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 675, 702, 71, 28 “36.8” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 880, 701, 43, 30 “97” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 133, 810, 495, 31 “Acute upper respiratory infection” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 137, 846, 342, 32 “(viral, uncomplicated).” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 151, 941, 370, 32 “Rest and adequate hydration.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 8 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 151, 968, 771, 37 “Continue symptomatic treatment (e.g., paracetamol as needed).” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 8 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 151, 1004, 582, 33 “Refrain from strenuous activities for 3–5 days.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 8 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 152, 1035, 668, 34 “Follow up at the clinic if symptoms persist or worsen.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 8 | 27.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 142, 1128, 344, 167 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 28.0 | added box | — | doctor_signature / SIGNATURE @ 692, 1120, 232, 102 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 29.0 | added box | — | designation / FORM_SECTION @ 710, 1204, 198, 27 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 30.0 | added box | — | doctor_name / FORM_SECTION @ 654, 1237, 262, 25 “Dr. Mateo R. Santos, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 31.0 | added box | — | license_no / FORM_SECTION @ 797, 1267, 119, 20 “RFC-773210” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 32.0 | added box | — | ptr_no / FORM_SECTION @ 797, 1296, 110, 20 “RFC-660298” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 13.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 13.0 | transcription | Lorenzo M. Valdez | Lorenzo | transcription limited to this name component |
| Name split | 33.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 372, 505, 53, 28 “M.” | name component split from patient_name box 13.0 |
| Name split | 34.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 435, 501, 109, 31 “Valdez” | name component split from patient_name box 13.0 |

### med_f_073.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 88, 70, 140, 88 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 272, 70, 388, 32 “Rivermere Health Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 305, 134, 367, 19 “Unit 4, Lakeside Business Park, Northvale 4107” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 4.0 | added box | — | contact_no / FORM_SECTION @ 303, 153, 112, 25 “(02) 7654-8890” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 492, 154, 176, 23 “info@rivermerehealth.co” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 750, 151, 178, 24 “www.rivermerehealth.co” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | document_title / FORM_SECTION @ 191, 225, 704, 35 “PRE-EMPLOYMENT MEDICAL CLEARANCE” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 8 | 8.0 | added box | — | document_title / FORM_SECTION @ 361, 267, 366, 20 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 8 | 9.0 | added box | — | document_number / FORM_SECTION @ 243, 318, 204, 19 “RMH-PEMC-2025-0319” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 773, 306, 227, 33 “March 14, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 11.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 285, 401, 275, 26 “Jonathan M. Reyes” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | age / HANDWRITTEN_ENTRY @ 856, 396, 44, 30 “27” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | address / HANDWRITTEN_ENTRY @ 290, 435, 591, 25 “Lot 12, Mapleview St., Greenfield, Northvale” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 14.0 | added box | — | occupation / HANDWRITTEN_ENTRY @ 323, 469, 281, 27 “Logistics Coordinator” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 413, 586, 157, 32 “118/76 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 456, 616, 98, 33 “72 bpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 455, 645, 171, 32 “16 breaths/min” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 430, 677, 99, 25 “36.7 °C” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 457, 707, 77, 24 “98 %” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 433, 733, 141, 31 “23.4 kg/m²” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 701, 593, 276, 29 “[X] General Physical Examination” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 702, 626, 171, 26 “[X] Vision Screening” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 703, 658, 185, 26 “[X] Hearing Screening” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 24.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 702, 686, 228, 29 “[X] Fit for Work Assessment” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 127, 817, 728, 42 “Healthy adult; no significant abnormal findings.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 139, 927, 752, 24 “Medically cleared for employment for the position” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 8 | 27.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 137, 956, 693, 26 “applied for. No work restrictions at this time.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 8 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 140, 992, 662, 23 “Maintain a healthy lifestyle and report any” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 8 | 29.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 143, 1021, 527, 27 “new medical concerns to the clinic.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 8 | 30.0 | added box | — | remarks / FORM_SECTION @ 109, 1102, 218, 32 “[X] Fit for Employment” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 31.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 150, 1180, 332, 150 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 32.0 | added box | — | doctor_signature / SIGNATURE @ 642, 1118, 320, 66 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 33.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 761, 1182, 245, 30 “Dr. Elise M. Navarro” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 34.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 754, 1220, 148, 24 “MD-784322” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 11.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 11.0 | transcription | Jonathan M. Reyes | Jonathan | transcription limited to this name component |
| Name split | 35.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 418, 401, 42, 26 “M.” | name component split from patient_name box 11.0 |
| Name split | 36.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 476, 401, 85, 26 “Reyes” | name component split from patient_name box 11.0 |

### med_f_074.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 132, 68, 106, 76 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 259, 74, 442, 37 “Riverdale Health Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 159, 166, 283, 18 “3rd Floor, Maplewood Medical Plaza” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 4.0 | added box | — | address / FORM_SECTION @ 159, 184, 330, 20 “245 Lakeview Avenue, Rivermere City 4108” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 564, 169, 121, 21 “(02) 7654-9800” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 758, 167, 236, 23 “info@riverdalehealthclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | document_title / FORM_SECTION @ 227, 261, 632, 38 “FIT-TO-WORK CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 8 | 8.0 | added box | — | document_title / FORM_SECTION @ 274, 303, 530, 20 “MEDICAL CLEARANCE FOR EMPLOYMENT” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 8 | 9.0 | added box | — | document_number / FORM_SECTION @ 250, 361, 183, 22 “RHC-FW-2025-0387” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 799, 354, 188, 29 “Mar. 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 11.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 268, 445, 377, 40 “Lorenzo M. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | age / HANDWRITTEN_ENTRY @ 893, 454, 47, 28 “29” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | address / HANDWRITTEN_ENTRY @ 271, 494, 562, 26 “Blk. 7, Pinecrest St., Lakeside Village,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 14.0 | added box | — | address / HANDWRITTEN_ENTRY @ 285, 528, 235, 25 “Rivermere City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 15.0 | added box | — | occupation / HANDWRITTEN_ENTRY @ 335, 564, 426, 39 “Office Administrative Staff” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 344, 686, 154, 36 “118/76 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 609, 686, 94, 35 “72 bpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 799, 688, 177, 28 “16 breaths/min” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 358, 748, 104, 23 “36.5 °C” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 624, 746, 64, 29 “98 %” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 830, 744, 145, 29 “22.6 kg/m²” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 350, 790, 215, 29 “[X] Within Normal Limits” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 397, 847, 559, 28 “Generally healthy; no medical condition” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 398, 883, 372, 26 “that limits work capacity.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 453, 954, 528, 27 “Fit to work for the position applied for.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 8 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 449, 983, 514, 29 “May perform duties without restriction.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 8 | 27.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 449, 1016, 560, 26 “Maintain a healthy lifestyle and return for” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 8 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 449, 1049, 347, 25 “routine check-up annually.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 8 | 29.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 154, 1142, 312, 154 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 30.0 | added box | — | doctor_signature / SIGNATURE @ 670, 1115, 218, 79 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 31.0 | added box | — | doctor_name / FORM_SECTION @ 649, 1185, 284, 24 “Dr. Julian C. Navarro, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 32.0 | added box | — | designation / FORM_SECTION @ 664, 1208, 259, 26 “Occupational Health Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 33.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 758, 1236, 128, 25 “FN-112784” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 11.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 11.0 | transcription | Lorenzo M. Villanueva | Lorenzo | transcription limited to this name component |
| Name split | 34.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 406, 451, 47, 29 “M.” | name component split from patient_name box 11.0 |
| Name split | 35.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 478, 445, 168, 37 “Villanueva” | name component split from patient_name box 11.0 |

### med_f_075.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 118, 52, 122, 92 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 261, 61, 204, 33 “Rivermere” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 3.0 | added box | — | hospital_name / FORM_SECTION @ 244, 97, 297, 45 “Medical Group” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 4.0 | added box | — | address / FORM_SECTION @ 723, 46, 196, 17 “Suite 304, Lakeside Towers” | initial line-level annotation of unannotated fake medical certificate; line 1 of 3 |
| Batch 8 | 5.0 | added box | — | address / FORM_SECTION @ 724, 64, 165, 17 “1450 Maple Grove Ave.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 3 |
| Batch 8 | 6.0 | added box | — | address / FORM_SECTION @ 725, 81, 200, 17 “Northfield, Crestview 41028” | initial line-level annotation of unannotated fake medical certificate; line 3 of 3 |
| Batch 8 | 7.0 | added box | — | contact_no / FORM_SECTION @ 724, 107, 116, 22 “(555) 287-9043” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 8.0 | added box | — | contact_no / FORM_SECTION @ 725, 130, 194, 25 “info@rivermerehealth.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 9.0 | added box | — | contact_no / FORM_SECTION @ 725, 157, 193, 21 “www.rivermerehealth.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | document_title / FORM_SECTION @ 248, 235, 609, 31 “SURGICAL CLEARANCE CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 8 | 11.0 | added box | — | document_title / FORM_SECTION @ 317, 272, 451, 21 “Preoperative Medical Evaluation & Clearance” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 8 | 12.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 241, 340, 299, 25 “Eleanor Mae Cantrell” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | age / HANDWRITTEN_ENTRY @ 752, 337, 39, 28 “46” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 14.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 894, 334, 100, 32 “Female” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | address / HANDWRITTEN_ENTRY @ 244, 371, 649, 24 “742 Oakridge Lane, Brookhaven, Lakeview 42713” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 247, 403, 192, 25 “(555) 639-1187” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | procedure / HANDWRITTEN_ENTRY @ 306, 482, 430, 24 “Laparoscopic gallbladder removal” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 298, 514, 262, 25 “Dr. Nolan R. Mercer” | initial line-level annotation of unannotated fake medical certificate; planned surgeon |
| Batch 8 | 19.0 | added box | — | hospital_name / HANDWRITTEN_ENTRY @ 297, 546, 379, 27 “Brookhaven Surgical Center” | initial line-level annotation of unannotated fake medical certificate; planned surgical facility |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 102, 627, 233, 26 “[X] History and Physical Exam” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 102, 660, 264, 22 “[X] Review of Current Medications” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 102, 684, 251, 24 “[X] Pertinent Labs (as indicated)” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | findings_or_diagnosis / FORM_SECTION @ 102, 710, 177, 25 “[X] ECG (as indicated)” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 602, 655, 83, 34 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 898, 660, 37, 26 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 623, 691, 31, 27 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 893, 694, 58, 23 “36.8” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 619, 724, 35, 28 “98” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 29.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 871, 727, 59, 25 “24.6” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 30.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 128, 818, 649, 27 “Symptomatic cholelithiasis (gallstones), stable;” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 31.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 139, 853, 599, 26 “medically fit for planned surgical procedure.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 32.0 | added box | — | remarks / FORM_SECTION @ 96, 942, 295, 24 “[X] Cleared for the planned surgery.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 33.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 127, 1051, 798, 24 “Continue current medications. Follow preoperative instructions” | initial line-level annotation of unannotated fake medical certificate; line 1 of 3 |
| Batch 8 | 34.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 117, 1083, 789, 23 “from the surgical team (e.g., fasting, medication adjustments).” | initial line-level annotation of unannotated fake medical certificate; line 2 of 3 |
| Batch 8 | 35.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 123, 1114, 753, 23 “Return for any new or worsening symptoms prior to surgery.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 3 |
| Batch 8 | 36.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 144, 1184, 304, 142 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 37.0 | added box | — | doctor_signature / SIGNATURE @ 596, 1164, 348, 60 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 38.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 716, 1226, 273, 35 “Daniel K. Avery, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 39.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 724, 1261, 155, 24 “FMC-739502” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 40.0 | added box | — | designation / HANDWRITTEN_ENTRY @ 713, 1288, 220, 30 “General Medicine” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 41.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 712, 1319, 187, 34 “Apr. 10, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 12.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 12.0 | transcription | Eleanor Mae Cantrell | Eleanor Mae | transcription limited to this name component |
| Name split | 42.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 425, 340, 117, 25 “Cantrell” | name component split from patient_name box 12.0 |

### med_f_076.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 108, 96, 140, 66 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 269, 95, 447, 31 “VisionPoint Eye Institute” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 297, 159, 420, 18 “Unit 5A, Maple Grove Medical Plaza, 1287 Lakeview Avenue,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 4.0 | added box | — | address / FORM_SECTION @ 297, 178, 139, 20 “Pinecrest City, 4108” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 287, 200, 600, 24 “(02) 7791-3388 \| info@visionpointeye.org \| www.visionpointeye.org” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | document_title / FORM_SECTION @ 188, 261, 713, 30 “OPHTHALMOLOGY MEDICAL CLEARANCE” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 8 | 7.0 | added box | — | document_title / FORM_SECTION @ 295, 301, 490, 19 “EYE HEALTH ASSESSMENT CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 8 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 275, 386, 324, 43 “Emiliano S. Guzman” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 890, 391, 43, 29 “46” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 288, 432, 586, 25 “74 Magnolia Street, Brighthill Subdivision,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 11.0 | added box | — | address / HANDWRITTEN_ENTRY @ 278, 461, 206, 27 “Rivermere City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 289, 493, 76, 27 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 751, 492, 198, 30 “Apr. 22, 2025” | initial line-level annotation of unannotated fake medical certificate; consultation/examination date (sole date on certificate) |
| Batch 8 | 14.0 | added box | — | purpose / FORM_SECTION @ 300, 538, 194, 23 “[X] General Medical Clearance” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 280, 661, 79, 30 “20/20” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 280, 691, 84, 29 “20/25” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 553, 663, 90, 25 “-1.00 D” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 553, 692, 92, 24 “-1.25 D” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 837, 662, 100, 31 “15 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 835, 692, 101, 29 “16 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 268, 726, 697, 33 “Anterior and posterior segments are within normal limits.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 139, 828, 476, 42 “Mild myopia, both eyes (stable).” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 121, 965, 468, 23 “1. Cleared for the stated purpose.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 8 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 115, 995, 786, 24 “2. Continue use of current eyeglasses for distance vision.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 8 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 111, 1026, 790, 24 “3. Routine ophthalmic follow-up in 12 months, or earlier” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 8 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 161, 1061, 398, 23 “if with new visual symptoms.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 8 | 27.0 | added box | — | remarks / FORM_SECTION @ 93, 1196, 237, 23 “[X] MEDICALLY CLEARED” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 28.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 398, 1128, 280, 158 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 29.0 | added box | — | doctor_signature / SIGNATURE @ 778, 1128, 187, 74 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 30.0 | added box | — | designation / FORM_SECTION @ 768, 1190, 216, 23 “Attending Ophthalmologist” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 31.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 818, 1216, 209, 33 “Dr. Leandro T. Reyes” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 32.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 832, 1248, 125, 21 “OPH-76230” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Emiliano S. Guzman | Emiliano | transcription limited to this name component |
| Name split | 33.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 419, 389, 38, 37 “S.” | name component split from patient_name box 8.0 |
| Name split | 34.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 470, 390, 130, 39 “Guzman” | name component split from patient_name box 8.0 |

### med_f_077.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 122, 62, 120, 120 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 293, 66, 658, 34 “Rivermere Internal Medicine Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 297, 129, 632, 26 “Unit 3A, Lakeview Medical Plaza, 218 Mapleside Ave., Brookhaven City 4102” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 4.0 | added box | — | contact_no / FORM_SECTION @ 311, 158, 132, 21 “(02) 7764-9001” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 506, 156, 214, 24 “contact@rivermereimc.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 777, 156, 189, 21 “www.rivermereimc.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | document_title / FORM_SECTION @ 311, 233, 465, 36 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 8 | 8.0 | added box | — | document_title / FORM_SECTION @ 368, 272, 340, 28 “(INTERNAL MEDICINE)” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 8 | 9.0 | added box | — | document_number / FORM_SECTION @ 243, 326, 140, 19 “IMC-2025-0367” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 788, 310, 199, 35 “March 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 11.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 277, 404, 385, 25 “Lorenzo Miguel S. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | age / HANDWRITTEN_ENTRY @ 279, 438, 99, 23 “42 years” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 413, 437, 72, 23 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 14.0 | added box | — | address / HANDWRITTEN_ENTRY @ 276, 469, 644, 25 “Blk. 7 Lot 12, Sunridge Village, Hillcrest, Bayland City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | purpose / FORM_SECTION @ 95, 554, 192, 35 “[X] Medical Clearance” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 312, 671, 311, 23 “Intermittent cough and colds” | initial line-level annotation of unannotated fake medical certificate; chief complaint line 1 of 2 |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 303, 701, 127, 23 “for 4 days.” | initial line-level annotation of unannotated fake medical certificate; chief complaint line 2 of 2 |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 307, 731, 232, 23 “Alert, not in distress.” | initial line-level annotation of unannotated fake medical certificate; pertinent findings line 1 of 2 |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 302, 761, 285, 23 “Lungs clear, no wheezing.” | initial line-level annotation of unannotated fake medical certificate; pertinent findings line 2 of 2 |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 853, 664, 145, 25 “118/76 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 862, 689, 83, 27 “76 bpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 861, 716, 85, 23 “18 cpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 854, 740, 81, 19 “36.8 °C” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 859, 760, 147, 23 “98 % (room air)” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 133, 841, 765, 39 “Acute Upper Respiratory Infection (viral, uncomplicated).” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 143, 951, 368, 23 “Rest and adequate hydration.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 5 (bullet dot excluded) |
| Batch 8 | 27.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 139, 978, 658, 25 “Symptomatic treatment (cough suppressant as needed).” | initial line-level annotation of unannotated fake medical certificate; line 2 of 5 |
| Batch 8 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 143, 1008, 494, 24 “Avoid strenuous activities for 2–3 days.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 5 |
| Batch 8 | 29.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 144, 1037, 586, 24 “Follow up if symptoms persist beyond 5–7 days” | initial line-level annotation of unannotated fake medical certificate; line 4 of 5 |
| Batch 8 | 30.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 140, 1066, 407, 24 “or if with worsening of condition.” | initial line-level annotation of unannotated fake medical certificate; line 5 of 5 |
| Batch 8 | 31.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 166, 1135, 354, 165 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 32.0 | added box | — | doctor_signature / SIGNATURE @ 612, 1096, 270, 139 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 33.0 | added box | — | designation / FORM_SECTION @ 709, 1184, 172, 23 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 34.0 | added box | — | doctor_name / FORM_SECTION @ 671, 1213, 252, 27 “Dr. Julian R. Cortez, MD” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 35.0 | added box | — | designation / FORM_SECTION @ 761, 1241, 71, 19 “Internist” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 36.0 | added box | — | license_no / FORM_SECTION @ 805, 1265, 97, 20 “IM-128734” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 37.0 | added box | — | ptr_no / FORM_SECTION @ 789, 1289, 117, 23 “2025-771902” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 11.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 11.0 | transcription | Lorenzo Miguel S. Villanueva | Lorenzo Miguel | transcription limited to this name component |
| Name split | 38.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 480, 404, 31, 25 “S.” | name component split from patient_name box 11.0 |
| Name split | 39.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 525, 404, 139, 24 “Villanueva” | name component split from patient_name box 11.0 |

### med_f_078.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 132, 52, 110, 92 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 265, 75, 432, 43 “Rivermere Health Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 756, 48, 177, 17 “Unit 3B, Lakeside Plaza” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 4.0 | added box | — | address / FORM_SECTION @ 756, 66, 214, 17 “Maple Grove, Riverton 4107” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 756, 90, 122, 20 “(049) 765-3281” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 755, 112, 203, 25 “care@rivermereclinic.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | contact_no / FORM_SECTION @ 756, 138, 199, 22 “www.rivermereclinic.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 8.0 | added box | — | document_title / FORM_SECTION @ 193, 209, 702, 31 “OUTPATIENT CONSULTATION CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 9.0 | added box | — | document_number / HANDWRITTEN_ENTRY @ 830, 260, 181, 29 “OPC-7842-25” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 273, 339, 374, 29 “Martin Gabriel C. Reyes” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 11.0 | added box | — | date_of_birth / HANDWRITTEN_ENTRY @ 277, 373, 197, 23 “May 21, 1987” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | age / HANDWRITTEN_ENTRY @ 796, 372, 41, 25 “37” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | address / HANDWRITTEN_ENTRY @ 284, 406, 552, 23 “118 Horizon Ave., Pinecrest District,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 14.0 | added box | — | address / HANDWRITTEN_ENTRY @ 287, 436, 180, 25 “Eastvale City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 15.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 292, 466, 206, 23 “0917-465-2039” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | purpose / FORM_SECTION @ 133, 575, 243, 28 “[X] Consultation (Outpatient)” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 741, 548, 201, 32 “Apr. 10, 2025” | initial line-level annotation of unannotated fake medical certificate; consultation date (sole date on certificate) |
| Batch 8 | 18.0 | added box | — | designation / HANDWRITTEN_ENTRY @ 757, 580, 221, 30 “General Medicine” | initial line-level annotation of unannotated fake medical certificate; consulting department |
| Batch 8 | 19.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 743, 618, 258, 34 “Dr. Eliana V. Torres” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 101, 736, 88, 37 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 337, 742, 38, 28 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 496, 741, 34, 28 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 687, 740, 63, 28 “36.8” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 874, 740, 39, 27 “99” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 310, 835, 573, 33 “Cough and nasal congestion for 3 days.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 26.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 303, 871, 639, 24 “Mild throat irritation, nasal congestion, and” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 27.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 305, 901, 275, 25 “clear breath sounds.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 28.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 337, 938, 630, 34 “Acute upper respiratory infection (viral), mild.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 29.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 104, 1037, 517, 23 “1. Rest and increase oral fluid intake.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 8 | 30.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 99, 1070, 909, 24 “2. Take prescribed symptomatic medications for cough and congestion.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 8 | 31.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 98, 1098, 743, 22 “3. Monitor symptoms; return for follow-up in 5–7 days” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 8 | 32.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 146, 1126, 720, 21 “or sooner if with persistent fever or worsening condition.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 8 | 33.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 140, 1188, 270, 128 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 34.0 | added box | — | doctor_signature / SIGNATURE @ 622, 1175, 310, 73 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 35.0 | added box | — | doctor_name / FORM_SECTION @ 694, 1257, 194, 25 “Eliana V. Torres, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 36.0 | added box | — | license_no / FORM_SECTION @ 787, 1284, 118, 19 “FMD-982415” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Martin Gabriel C. Reyes | Martin Gabriel | transcription limited to this name component |
| Name split | 37.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 516, 341, 42, 26 “C.” | name component split from patient_name box 10.0 |
| Name split | 38.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 560, 341, 89, 27 “Reyes” | name component split from patient_name box 10.0 |

### med_f_079.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 148, 54, 150, 138 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 360, 61, 559, 37 “Rivermere Family Health Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 376, 124, 428, 24 “Unit 4, Lakeside Business Park, Mapleview City 4103” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 4.0 | added box | — | contact_no / FORM_SECTION @ 376, 146, 141, 26 “(048) 557-9012” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 569, 147, 270, 23 “info@rivermerefamilyhealth.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 376, 172, 268, 23 “www.rivermerefamilyhealth.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | document_title / FORM_SECTION @ 143, 253, 808, 37 “FAMILY MEDICINE CLEARANCE CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 8.0 | added box | — | document_number / FORM_SECTION @ 240, 328, 156, 24 “FM-2025-07864” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 9.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 798, 315, 214, 39 “Mar. 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 191, 419, 306, 41 “Alonzo M. Navarro” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 11.0 | added box | — | age / HANDWRITTEN_ENTRY @ 723, 423, 42, 31 “42” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 915, 421, 82, 35 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | address / HANDWRITTEN_ENTRY @ 199, 468, 724, 37 “Lot 12, Pinecrest St., Brookdale, Lakeshire City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 14.0 | added box | — | purpose / FORM_SECTION @ 96, 584, 163, 29 “[X] Fit for Work” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 338, 765, 102, 39 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 515, 770, 39, 28 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 652, 769, 35, 28 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 772, 768, 75, 31 “36.7” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 936, 767, 40, 31 “99” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 311, 824, 710, 38 “Alert, well-appearing, in no acute distress. Cardiopulmonary,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 8 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 307, 860, 739, 32 “abdominal, and neurologic examinations are within normal limits.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 8 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 330, 912, 658, 38 “General medical evaluation – no active illness noted.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 329, 970, 582, 31 “Cleared for work duties with no restrictions.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 8 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 329, 1006, 652, 33 “Maintain a healthy lifestyle, regular exercise, and” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 8 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 327, 1039, 690, 33 “adequate rest. Return for routine check-up in 6 months” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 8 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 327, 1071, 396, 33 “or sooner if with new symptoms.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 8 | 27.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 112, 1142, 368, 164 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 28.0 | added box | — | doctor_signature / SIGNATURE @ 602, 1104, 353, 108 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 29.0 | added box | — | designation / FORM_SECTION @ 709, 1202, 177, 24 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 30.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 718, 1229, 279, 33 “Dr. Leonel R. Bautista” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 31.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 720, 1270, 153, 25 “FM-132890” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 32.0 | added box | — | designation / HANDWRITTEN_ENTRY @ 707, 1300, 216, 33 “Family Medicine” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Alonzo M. Navarro | Alonzo | transcription limited to this name component |
| Name split | 33.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 311, 420, 49, 35 “M.” | name component split from patient_name box 10.0 |
| Name split | 34.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 369, 421, 130, 36 “Navarro” | name component split from patient_name box 10.0 |

### med_f_080.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 8 | 1.0 | added box | — | logo / LOGO @ 105, 68, 143, 94 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 269, 88, 417, 34 “Rivermere Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 3.0 | added box | — | address / FORM_SECTION @ 343, 164, 414, 23 “Unit 5, Lakeview Plaza, Maple Avenue, Brookfield City 4109” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 4.0 | added box | — | contact_no / FORM_SECTION @ 250, 188, 125, 26 “(045) 678-9012” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 5.0 | added box | — | contact_no / FORM_SECTION @ 451, 191, 177, 21 “info@rivermerehealth.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 6.0 | added box | — | contact_no / FORM_SECTION @ 702, 190, 174, 20 “www.rivermerehealth.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 7.0 | added box | — | document_title / FORM_SECTION @ 232, 277, 623, 38 “MEDICAL LEAVE CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 8.0 | added box | — | document_number / FORM_SECTION @ 236, 352, 162, 20 “RMC-MLC-009271” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 9.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 816, 344, 176, 32 “Mar. 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 243, 436, 330, 39 “Anderson P. Villareal” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 11.0 | added box | — | age / HANDWRITTEN_ENTRY @ 840, 446, 76, 26 “34 yrs” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 927, 441, 75, 29 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 13.0 | added box | — | address / HANDWRITTEN_ENTRY @ 233, 483, 747, 36 “Lot 12, Gardenia St., Pinecrest Heights, Brookfield City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 14.0 | added box | — | purpose / FORM_SECTION @ 704, 593, 148, 29 “[X] Medical Leave” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 111, 705, 95, 37 “122/78” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 344, 706, 39, 29 “76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 524, 707, 35, 28 “18” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 713, 707, 63, 28 “37.1” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 906, 708, 34, 26 “98” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 121, 793, 623, 44 “Acute viral upper respiratory infection” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 21.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 815, 896, 187, 37 “4 (four) days” | initial line-level annotation of unannotated fake medical certificate; recommended medical leave duration |
| Batch 8 | 22.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 153, 988, 641, 34 “Rest at home and avoid strenuous activities.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 3 (bullet dash excluded) |
| Batch 8 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 150, 1029, 630, 31 “Maintain adequate hydration, take prescribed” | initial line-level annotation of unannotated fake medical certificate; line 2 of 3 |
| Batch 8 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 145, 1060, 818, 31 “medications, and return for re-evaluation if symptoms persist.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 3 |
| Batch 8 | 25.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 162, 1142, 312, 168 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 26.0 | added box | — | doctor_signature / SIGNATURE @ 654, 1132, 290, 90 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 27.0 | added box | — | doctor_name / FORM_SECTION @ 652, 1219, 276, 28 “Dr. Elias M. Cortez, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 28.0 | added box | — | designation / FORM_SECTION @ 705, 1245, 177, 26 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 29.0 | added box | — | license_no / FORM_SECTION @ 782, 1272, 115, 20 “MLC-118573” | initial line-level annotation of unannotated fake medical certificate |
| Batch 8 | 30.0 | added box | — | ptr_no / FORM_SECTION @ 782, 1297, 120, 20 “PTR-7784092” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Anderson P. Villareal | Anderson | transcription limited to this name component |
| Name split | 31.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 389, 442, 32, 31 “P.” | name component split from patient_name box 10.0 |
| Name split | 32.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 435, 436, 139, 36 “Villareal” | name component split from patient_name box 10.0 |

### med_f_081.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 166, 52, 140, 106 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 364, 54, 511, 36 “Rivermere General Hospital” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 391, 123, 360, 20 “456 Lakeshore Avenue, Brookfield Heights 4027” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 391, 151, 111, 19 “(02) 7764-9200” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | contact_no / FORM_SECTION @ 557, 148, 191, 25 “info@rivermerehospital.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 791, 148, 200, 24 “www.rivermerehospital.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | document_title / FORM_SECTION @ 294, 222, 500, 39 “HOSPITAL CLEARANCE SLIP” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 9 | 8.0 | added box | — | document_title / FORM_SECTION @ 203, 276, 677, 20 “MEDICAL ASSESSMENT & RETURN-TO-ACTIVITY CLEARANCE” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 9 | 9.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 240, 355, 414, 25 “Alaric Jules M. Navarro” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 217, 391, 686, 27 “Blk. 7, Orchard St., Pineview Subd., Marigold City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | age / HANDWRITTEN_ENTRY @ 157, 428, 47, 26 “29” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 438, 428, 84, 27 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 766, 429, 214, 29 “Apr. 16, 2025” | initial line-level annotation of unannotated fake medical certificate; consultation date (sole date on slip) |
| Batch 9 | 14.0 | added box | — | purpose / FORM_SECTION @ 442, 534, 196, 25 “[X] Return to Work/School” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 111, 649, 86, 35 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 323, 650, 40, 31 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 498, 652, 29, 26 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 677, 654, 63, 25 “36.8” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 877, 650, 42, 32 “99” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 302, 716, 609, 25 “Awake, alert, and oriented. Not in acute distress.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 109, 753, 875, 26 “Cardio-respiratory exam unremarkable. No significant abnormality noted.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 235, 799, 618, 27 “Acute upper respiratory infection (resolving),” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 103, 835, 226, 29 “non-complicated.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 151, 908, 711, 25 “Cleared to return to regular activities (work/school)” | initial line-level annotation of unannotated fake medical certificate; line 1 of 5 |
| Batch 9 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 150, 938, 289, 23 “starting Apr. 21, 2025.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 5 |
| Batch 9 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 159, 967, 737, 24 “Continue prescribed medications as directed for 3 more days.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 5 |
| Batch 9 | 27.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 157, 993, 705, 24 “Maintain adequate rest, hydration, and a balanced diet.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 5 |
| Batch 9 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 167, 1024, 620, 23 “Seek follow-up consult if symptoms recur or worsen.” | initial line-level annotation of unannotated fake medical certificate; line 5 of 5 |
| Batch 9 | 29.0 | added box | — | remarks / FORM_SECTION @ 345, 1079, 194, 36 “[X] MEDICALLY CLEARED” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 30.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 160, 1162, 332, 150 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 31.0 | added box | — | doctor_signature / SIGNATURE @ 694, 1148, 222, 87 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 32.0 | added box | — | designation / FORM_SECTION @ 708, 1221, 189, 27 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 33.0 | added box | — | doctor_name / FORM_SECTION @ 664, 1253, 290, 25 “Dr. Edison C. Valmonte, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 34.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 778, 1285, 125, 22 “FM-784320” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 35.0 | added box | — | designation / FORM_SECTION @ 767, 1312, 167, 23 “General Medicine” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 9.0 | transcription | Alaric Jules M. Navarro | Alaric Jules | transcription limited to this name component |
| Name split | 36.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 449, 355, 52, 25 “M.” | name component split from patient_name box 9.0 |
| Name split | 37.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 513, 355, 142, 25 “Navarro” | name component split from patient_name box 9.0 |

### med_f_082.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 154, 68, 164, 76 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 358, 65, 435, 38 “VistaView Eye Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 366, 147, 526, 22 “Unit 304, Meridian Medical Plaza, Riverside Ave., Larkfield City 4102” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 365, 172, 132, 24 “(045) 765-2034” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | contact_no / FORM_SECTION @ 580, 174, 228, 20 “info@vistavieweyeclinic.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | document_title / FORM_SECTION @ 244, 268, 598, 41 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; main title |
| Batch 9 | 7.0 | added box | — | document_title / FORM_SECTION @ 386, 327, 307, 24 “OPHTHALMOLOGY” | initial line-level annotation of unannotated fake medical certificate; subtitle |
| Batch 9 | 8.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 791, 369, 218, 33 “Apr 22, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 288, 457, 325, 38 “Benedict L. Ramos” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | age / HANDWRITTEN_ENTRY @ 889, 459, 52, 34 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | address / HANDWRITTEN_ENTRY @ 282, 511, 667, 40 “Block 7, Maple St., Greenridge, Larkfield City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 219, 703, 104, 37 “20/20” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 218, 748, 103, 37 “20/20” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 544, 703, 390, 26 “IOP: OD 14 mmHg, OS 15 mmHg” | initial line-level annotation of unannotated fake medical certificate; line 1 of 3 |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 541, 735, 293, 24 “Anterior segment: clear” | initial line-level annotation of unannotated fake medical certificate; line 2 of 3 |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 545, 762, 291, 26 “Fundus: unremarkable” | initial line-level annotation of unannotated fake medical certificate; line 3 of 3 |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 283, 843, 543, 42 “Refractive error (myopia), both eyes.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 138, 970, 825, 28 “Continue prescribed eyeglasses (single-vision) for daily use.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 (bullet dot excluded) |
| Batch 9 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 139, 1003, 494, 30 “Routine eye check-up in 12 months.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 9 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 142, 1044, 824, 27 “Return earlier if with blurring of vision, eye pain, or other” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 9 | 21.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 137, 1079, 288, 29 “persistent symptoms.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 9 | 22.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 114, 1164, 368, 148 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 23.0 | added box | — | doctor_signature / SIGNATURE @ 645, 1152, 283, 56 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 24.0 | added box | — | doctor_name / FORM_SECTION @ 656, 1212, 266, 26 “Maria C. Villanueva, MD” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 25.0 | added box | — | designation / FORM_SECTION @ 715, 1240, 146, 24 “Ophthalmologist” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 26.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 745, 1264, 171, 30 “OPH-118520” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 27.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 735, 1299, 183, 29 “PTR-7724061” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 9.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 9.0 | transcription | Benedict L. Ramos | Benedict | transcription limited to this name component |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 439, 459, 43, 34 “L.” | name component split from patient_name box 9.0 |
| Name split | 29.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 494, 457, 121, 36 “Ramos” | name component split from patient_name box 9.0 |

### med_f_083.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 156, 64, 176, 118 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 398, 75, 474, 36 “Riverside Family Care Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 396, 147, 528, 25 “Unit 4B, Meadowview Center, Lakecrest Avenue, Brindleton City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 397, 172, 482, 25 “Tel. (02) 7654-8890 \| Email: info@riversidefamilycare.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | document_title / FORM_SECTION @ 244, 257, 609, 45 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 220, 342, 235, 35 “March 17, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | document_number / FORM_SECTION @ 861, 338, 139, 19 “RFC-2025-0147” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 189, 455, 343, 37 “Lorenzo M. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 724, 460, 50, 33 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 888, 457, 87, 36 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | address / HANDWRITTEN_ENTRY @ 200, 507, 766, 42 “Blk. 6, Lot 18 Maple Street, Greenridge, Brindleton City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | purpose / FORM_SECTION @ 294, 664, 157, 27 “[X] General Check-up” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 265, 783, 85, 37 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 496, 786, 36, 28 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 688, 784, 70, 30 “36.5” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 894, 783, 36, 30 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 248, 843, 581, 36 “Acute upper respiratory infection (mild).” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 153, 972, 371, 23 “Rest at home for 2–3 days.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 (bullet dash excluded) |
| Batch 9 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 154, 997, 351, 23 “Increase oral fluid intake.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 9 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 154, 1025, 511, 23 “Take prescribed medications as directed.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 9 | 21.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 154, 1055, 673, 24 “Return for follow-up if symptoms persist or worsen.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 9 | 22.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 112, 1135, 352, 165 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 23.0 | added box | — | doctor_signature / SIGNATURE @ 640, 1132, 274, 86 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 24.0 | added box | — | doctor_name / FORM_SECTION @ 650, 1210, 288, 25 “Dr. Adrian P. Montejo, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 25.0 | added box | — | designation / FORM_SECTION @ 726, 1235, 139, 24 “Family Medicine” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 26.0 | added box | — | license_no / FORM_SECTION @ 807, 1263, 105, 21 “FM-126489” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 27.0 | added box | — | ptr_no / FORM_SECTION @ 787, 1290, 124, 21 “PTR-8871025” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Lorenzo M. Villanueva | Lorenzo | transcription limited to this name component |
| Name split | 28.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 319, 457, 45, 34 “M.” | name component split from patient_name box 8.0 |
| Name split | 29.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 381, 455, 153, 36 “Villanueva” | name component split from patient_name box 8.0 |

### med_f_084.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 132, 48, 94, 88 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 245, 53, 243, 36 “Rivermount” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 3.0 | added box | — | hospital_name / FORM_SECTION @ 245, 92, 258, 42 “Family Clinic” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 4.0 | added box | — | address / FORM_SECTION @ 708, 38, 206, 19 “Unit 4, Lakeside Plaza,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 5.0 | added box | — | address / FORM_SECTION @ 708, 59, 255, 24 “Brgy. Monteluna, Verde City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 708, 92, 145, 22 “(02) 7790-2218” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | contact_no / FORM_SECTION @ 709, 121, 234, 24 “info@rivermountclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | document_title / FORM_SECTION @ 132, 220, 819, 41 “PRE-EMPLOYMENT MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 319, 344, 391, 30 “Garcia, Miguel Andres P.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | age / HANDWRITTEN_ENTRY @ 314, 379, 125, 31 “26 years” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 317, 414, 77, 25 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | address / HANDWRITTEN_ENTRY @ 316, 451, 649, 29 “Lot 12, Sunflower St., Brgy. Del Prado, Verde City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 463, 516, 443, 39 “Pre-employment (Office Staff)” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 470, 669, 185, 34 “118 / 76 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 491, 701, 121, 35 “72 bpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 491, 734, 116, 32 “16 cpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 495, 767, 110, 26 “36.7 °C” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 517, 800, 78, 28 “99 %” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 275, 871, 740, 28 “Clinically healthy; no active medical condition” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 258, 905, 585, 32 “detected at the time of examination.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 21.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 263, 991, 697, 29 “Medically fit for employment for general” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 22.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 254, 1025, 208, 35 “office duties.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 23.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 148, 1138, 332, 124 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 24.0 | added box | — | doctor_signature / SIGNATURE @ 642, 1124, 376, 66 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 25.0 | added box | — | doctor_name / FORM_SECTION @ 688, 1198, 263, 22 “Dr. Daniella V. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 26.0 | added box | — | designation / FORM_SECTION @ 775, 1224, 86, 26 “Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 27.0 | added box | — | license_no / FORM_SECTION @ 822, 1256, 122, 20 “FMC-100782” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 28.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 296, 1293, 208, 30 “Mar. 12, 2025” | initial line-level annotation of unannotated fake medical certificate; sole date on certificate ('Date of Examination :') |
| Name split | 9.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 9.0 | transcription | Garcia, Miguel Andres P. | Garcia, | transcription limited to this name component |
| Name split | 29.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 429, 344, 237, 29 “Miguel Andres” | name component split from patient_name box 9.0 |
| Name split | 30.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 675, 344, 36, 28 “P.” | name component split from patient_name box 9.0 |

### med_f_085.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 178, 108, 140, 138 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 379, 113, 546, 36 “Rivermere Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 400, 191, 446, 21 “Unit 3A, Lakeshore Plaza, Maplewood City 4105” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 399, 222, 122, 23 “(02) 7794-1028” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | contact_no / FORM_SECTION @ 577, 221, 173, 23 “info@rivermereclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 801, 221, 184, 23 “www.rivermereclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | document_title / FORM_SECTION @ 262, 317, 564, 45 “SURGICAL CLEARANCE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 276, 416, 373, 37 “Marco Jimenez Santos” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 778, 419, 53, 32 “45” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 910, 414, 98, 35 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | address / HANDWRITTEN_ENTRY @ 212, 465, 630, 34 “Blk. 7, Greenfield Subd., Maplewood City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 321, 511, 226, 33 “Mar. 18, 2025” | initial line-level annotation of unannotated fake medical certificate; sole form date ('Examination Date:') |
| Batch 9 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 240, 721, 106, 40 “124/78” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 453, 721, 41, 33 “76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 602, 722, 34, 29 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 742, 720, 74, 34 “36.7” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 907, 721, 40, 32 “98” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 355, 821, 457, 31 “Symptomatic cholelithiasis;” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 356, 861, 371, 31 “hypertension, controlled” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 370, 943, 537, 25 “1. Cleared for elective laparoscopic” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 9 | 21.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 412, 973, 476, 27 “cholecystectomy under anesthesia.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 9 | 22.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 365, 1010, 621, 25 “2. Continue current maintenance medications” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 9 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 404, 1042, 528, 25 “and follow pre-operative instructions.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 9 | 24.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 118, 1132, 342, 166 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 25.0 | added box | — | doctor_signature / SIGNATURE @ 580, 1132, 402, 64 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 26.0 | added box | — | designation / FORM_SECTION @ 659, 1195, 198, 26 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 27.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 717, 1228, 168, 30 “MD-117584” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 28.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 708, 1265, 193, 30 “PTR-4463201” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Marco Jimenez Santos | Marco | transcription limited to this name component |
| Name split | 29.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 393, 417, 127, 35 “Jimenez” | name component split from patient_name box 8.0 |
| Name split | 30.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 531, 417, 119, 32 “Santos” | name component split from patient_name box 8.0 |

### med_f_086.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 164, 62, 134, 116 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 365, 62, 565, 43 “Lakeside Family Health Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 392, 138, 515, 26 “Unit 4, Maple Grove Center, Riverside Ave., Lakeview District” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 403, 170, 116, 23 “(02) 8654-3310” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | contact_no / FORM_SECTION @ 574, 168, 173, 23 “info@lakesideclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 798, 169, 170, 22 “www.lakesideclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | document_title / FORM_SECTION @ 109, 258, 883, 32 “MEDICAL CERTIFICATE / CONSULTATION CLEARANCE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | document_number / HANDWRITTEN_ENTRY @ 268, 326, 183, 22 “LFC-2025-03187” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 828, 321, 178, 28 “Mar. 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 266, 427, 365, 28 “Santos, Lianne Marie P.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | age / HANDWRITTEN_ENTRY @ 818, 430, 39, 23 “27” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 958, 426, 31, 29 “F” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | address / HANDWRITTEN_ENTRY @ 264, 471, 672, 32 “Blk. 12 Lot 6, Hillcrest Subd., San Isidro, Lakeview” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 100, 777, 86, 34 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 330, 782, 35, 22 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 505, 778, 32, 27 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 706, 777, 58, 26 “37.0” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 901, 778, 36, 24 “99” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 331, 850, 599, 26 “Acute upper respiratory tract infection” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 338, 882, 188, 25 “(viral, mild)” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 21.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 370, 943, 422, 23 “Rest and adequate oral fluids.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 5 (bullet dot excluded) |
| Batch 9 | 22.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 369, 970, 588, 25 “Take symptomatic medications as prescribed” | initial line-level annotation of unannotated fake medical certificate; line 2 of 5 |
| Batch 9 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 370, 1001, 479, 23 “(analgesic/antipyretic, decongestant).” | initial line-level annotation of unannotated fake medical certificate; line 3 of 5 |
| Batch 9 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 367, 1030, 507, 23 “Avoid strenuous activities for 2–3 days.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 5 |
| Batch 9 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 365, 1060, 643, 24 “Return for follow-up if symptoms persist or worsen.” | initial line-level annotation of unannotated fake medical certificate; line 5 of 5 |
| Batch 9 | 26.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 108, 1158, 320, 162 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 27.0 | added box | — | doctor_signature / SIGNATURE @ 626, 1120, 284, 120 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 28.0 | added box | — | doctor_name / FORM_SECTION @ 621, 1221, 333, 29 “Dr. Miguel R. Alcantara, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 29.0 | added box | — | designation / FORM_SECTION @ 714, 1250, 144, 22 “Medical Officer” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 30.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 779, 1276, 91, 22 “0149287” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 31.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 781, 1307, 106, 24 “7825530” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 10.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Santos, Lianne Marie P. | Santos, | transcription limited to this name component |
| Name split | 32.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 380, 427, 211, 28 “Lianne Marie” | name component split from patient_name box 10.0 |
| Name split | 33.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 602, 427, 29, 27 “P.” | name component split from patient_name box 10.0 |

### med_f_087.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 104, 52, 122, 118 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 239, 76, 420, 48 “Rivermed Family Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 762, 39, 236, 21 “Unit 4B, Maple Crest Building” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 4.0 | added box | — | address / FORM_SECTION @ 762, 60, 263, 24 “Westville District, Lakegrove City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 5.0 | added box | — | contact_no / FORM_SECTION @ 763, 87, 133, 24 “(02) 8891-7720” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 766, 111, 228, 25 “rivermedclinic@fictional.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | contact_no / FORM_SECTION @ 766, 137, 195, 24 “www.rivermedclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | document_title / FORM_SECTION @ 157, 239, 779, 50 “FIT-TO-WORK MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 773, 305, 214, 37 “April 8, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 171, 483, 386, 39 “Rafael M. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | age / HANDWRITTEN_ENTRY @ 736, 483, 51, 34 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 910, 479, 97, 36 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 106, 617, 788, 28 “No present complaint. Denies fever, cough,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 118, 656, 452, 28 “or other acute symptoms.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 115, 752, 721, 42 “Medically fit; no active illness noted.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 112, 870, 257, 29 “None required.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 (bullet dot excluded) |
| Batch 9 | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 117, 908, 771, 26 “Maintain a healthy lifestyle (balanced diet,” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 9 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 122, 949, 551, 25 “regular exercise, adequate rest).” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 9 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 114, 989, 649, 28 “Fit to return to work effective today.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 9 | 20.0 | added box | — | remarks / FORM_SECTION @ 230, 1067, 158, 29 “[X] FIT TO WORK” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 21.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 146, 1158, 352, 150 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 22.0 | added box | — | doctor_signature / SIGNATURE @ 598, 1112, 411, 122 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 23.0 | added box | — | doctor_name / FORM_SECTION @ 665, 1250, 280, 31 “Joaquin S. Campos, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 24.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 747, 1286, 145, 26 “MD-778421” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 25.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 743, 1320, 154, 27 “PTR-335908” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Rafael M. Villanueva | Rafael | transcription limited to this name component |
| Name split | 26.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 301, 487, 50, 32 “M.” | name component split from patient_name box 10.0 |
| Name split | 27.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 376, 483, 182, 37 “Villanueva” | name component split from patient_name box 10.0 |

### med_f_088.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 136, 88, 216, 114 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 435, 88, 438, 38 “San Isidro Town Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 436, 152, 373, 22 “Poblacion Sur, San Isidro, Nueva Esperanza” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 436, 175, 212, 24 “Tel. No.: (044) 765-2089” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | document_title / FORM_SECTION @ 265, 243, 563, 47 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 6.0 | added box | — | document_title / FORM_SECTION @ 326, 292, 417, 25 “OUTPATIENT CLEARANCE” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 791, 338, 198, 32 “Mar 14, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 352, 428, 385, 39 “Marites D. Dela Cruz” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 830, 430, 45, 29 “58” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 239, 473, 410, 40 “Brgy. Mabini, San Isidro” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 115, 679, 114, 39 “128/78” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 359, 681, 40, 31 “76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 534, 681, 39, 29 “18” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 702, 679, 84, 31 “36.5” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 909, 678, 44, 33 “98” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 111, 788, 866, 43 “Cataract, bilateral (NS III), with decreased visual acuity.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 146, 947, 854, 25 “Cleared for elective cataract surgery (phacoemulsification” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 (unticked checkbox excluded) |
| Batch 9 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 152, 985, 505, 25 “with IOL) under local anesthesia.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 9 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 146, 1025, 693, 25 “Continue maintenance medications as prescribed.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 9 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 146, 1067, 867, 25 “Follow pre-operative instructions and return for scheduled surgery.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 9 | 21.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 110, 1166, 344, 154 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 22.0 | added box | — | doctor_signature / SIGNATURE @ 626, 1140, 336, 82 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 23.0 | added box | — | designation / FORM_SECTION @ 704, 1209, 191, 27 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 24.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 744, 1242, 176, 30 “MD-184520” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 25.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 745, 1284, 181, 29 “PTR-772019” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Marites D. Dela Cruz | Marites | transcription limited to this name component |
| Name split | 26.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 486, 431, 43, 34 “D.” | name component split from patient_name box 8.0 |
| Name split | 27.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 540, 430, 184, 37 “Dela Cruz” | name component split from patient_name box 8.0 |

### med_f_089.png

2 geometry refits (4-point polygons).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 116, 74, 118, 118 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 284, 74, 653, 43 “Maple Grove Medical Clinic (Fictional)” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 3.0 | added box | — | address / FORM_SECTION @ 328, 146, 577, 22 “Unit 4, Lakeside Commercial Center, Brgy. Pinehill, Velora City 4103” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 4.0 | added box | — | contact_no / FORM_SECTION @ 313, 171, 124, 23 “(046) 555-9183” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 5.0 | added box | — | contact_no / FORM_SECTION @ 501, 172, 188, 21 “info@maplegrovemc.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 749, 171, 197, 24 “www.maplegrovemc.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | document_title / FORM_SECTION @ 167, 252, 742, 30 “PATIENT MEDICAL FITNESS CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | document_number / FORM_SECTION @ 814, 297, 172, 23 “MGMC-2025-0774” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 806, 327, 201, 32 “Mar 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 247, 423, 344, 29 “Adrian Matteo S. Rivas” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | age / HANDWRITTEN_ENTRY @ 262, 463, 133, 34 “27 years” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 570, 459, 97, 32 “Male” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | marital_status / HANDWRITTEN_ENTRY @ 874, 462, 94, 31 “Single” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | address / HANDWRITTEN_ENTRY @ 244, 503, 665, 30 “Lot 12, Acacia St., Brgy. Lakeshore, Velora City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | contact_no / HANDWRITTEN_ENTRY @ 257, 540, 207, 27 “0917-328-6641” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 705, 640, 328, 29 “Pre-employment evaluation” | initial line-level annotation of unannotated fake medical certificate; Chief Complaint |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 336, 680, 77, 31 “118/76” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 574, 683, 29, 24 “72” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 753, 683, 39, 24 “16” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 933, 681, 55, 26 “36.7” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 112, 781, 568, 35 “Medically fit; no active illness noted.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 22.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 108, 881, 649, 26 “Physical examination is within normal limits.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 106, 917, 705, 25 “Patient is asymptomatic at the time of evaluation.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 24.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 352, 1017, 354, 31 “Adrian Matteo S. Rivas” | initial line-level annotation of unannotated fake medical certificate; repeated patient name in V. Clearance |
| Batch 9 | 25.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 140, 1180, 322, 146 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 26.0 | added box | — | doctor_signature / SIGNATURE @ 680, 1168, 202, 80 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 27.0 | added box | — | doctor_name / FORM_SECTION @ 642, 1249, 276, 26 “Dr. Felicia M. Santos, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 28.0 | added box | — | designation / FORM_SECTION @ 709, 1275, 143, 26 “Family Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 29.0 | added box | — | license_no / FORM_SECTION @ 787, 1302, 104, 19 “FM-129840” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 30.0 | added box | — | ptr_no / FORM_SECTION @ 767, 1326, 123, 19 “PTR-8851723” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Adrian Matteo S. Rivas | Adrian Matteo | transcription limited to this name component |
| Name split | 31.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 472, 424, 29, 28 “S.” | name component split from patient_name box 10.0 |
| Name split | 32.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 516, 423, 77, 29 “Rivas” | name component split from patient_name box 10.0 |
| Name split | 24.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 24.0 | transcription | Adrian Matteo S. Rivas | Adrian Matteo | transcription limited to this name component |
| Name split | 33.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 587, 1017, 29, 28 “S.” | name component split from patient_name box 24.0 |
| Name split | 34.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 632, 1017, 75, 29 “Rivas” | name component split from patient_name box 24.0 |

### med_f_090.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 9 | 1.0 | added box | — | logo / LOGO @ 98, 74, 148, 112 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 269, 85, 233, 33 “Rivermede” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 3.0 | added box | — | hospital_name / FORM_SECTION @ 267, 131, 314, 39 “Medical Center” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 4.0 | added box | — | address / FORM_SECTION @ 756, 67, 189, 21 “Unit 4, Lakeshore Plz.,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 5.0 | added box | — | address / FORM_SECTION @ 756, 90, 266, 21 “Brgy. Northvale, Rivermede City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 6.0 | added box | — | contact_no / FORM_SECTION @ 756, 122, 135, 21 “(02) 8891-7720” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 7.0 | added box | — | contact_no / FORM_SECTION @ 755, 147, 245, 24 “inquiry@rivermedemed.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 8.0 | added box | — | contact_no / FORM_SECTION @ 756, 176, 220, 25 “www.rivermedemed.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 9.0 | added box | — | document_title / FORM_SECTION @ 255, 266, 582, 45 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 10.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 234, 355, 360, 36 “Santiago, Clarisse D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 11.0 | added box | — | document_number / FORM_SECTION @ 853, 365, 165, 23 “RMC-2025-01987” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 12.0 | added box | — | age / HANDWRITTEN_ENTRY @ 158, 407, 140, 37 “46 years” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 13.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 491, 403, 117, 32 “Female” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 14.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 828, 411, 197, 32 “March 17, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 15.0 | added box | — | address / HANDWRITTEN_ENTRY @ 187, 453, 454, 27 “112 Maplegrove St., Brgy. Pinehill,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 9 | 16.0 | added box | — | address / HANDWRITTEN_ENTRY @ 190, 483, 208, 30 “Rivermede City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 9 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 248, 783, 151, 33 “118/76 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 449, 778, 97, 38 “72 bpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 587, 782, 159, 29 “16 breaths/min” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 789, 783, 96, 24 “37.0 °C” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 940, 781, 73, 27 “97 %” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 259, 861, 616, 36 “Chronic rhinitis, acute exacerbation.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 23.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 351, 969, 514, 27 “1) Rest and adequate hydration.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 |
| Batch 9 | 24.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 347, 1006, 529, 25 “2) Continue prescribed medications.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 9 | 25.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 344, 1046, 663, 28 “3) Follow-up in 7 days or earlier if symptoms” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 9 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 394, 1083, 116, 21 “worsen.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 9 | 27.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 168, 1160, 326, 172 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 28.0 | added box | — | doctor_signature / SIGNATURE @ 638, 1162, 314, 70 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 29.0 | added box | — | license_no / FORM_SECTION @ 780, 1242, 131, 21 “MD-117609” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 30.0 | added box | — | designation / FORM_SECTION @ 685, 1268, 211, 25 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 9 | 31.0 | added box | — | hospital_name / FORM_SECTION @ 654, 1294, 283, 26 “Rivermede Medical Center” | initial line-level annotation of unannotated fake medical certificate; signatory clinic affiliation |
| Name split | 10.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 10.0 | transcription | Santiago, Clarisse D. | Santiago, | transcription limited to this name component |
| Name split | 32.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 411, 355, 129, 34 “Clarisse” | name component split from patient_name box 10.0 |
| Name split | 33.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 547, 354, 49, 33 “D.” | name component split from patient_name box 10.0 |

### med_f_091.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 194, 50, 112, 106 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 375, 53, 507, 38 “Rivermere Family Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 288, 133, 566, 25 “Unit 4B, Maple Grove Medical Plaza, 1288 Lakeshore Ave., Pinecrest City 4021” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 360, 157, 142, 21 “Tel. (02) 7945-2210” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 536, 153, 232, 25 “Email: care@rivermereclinic.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 255, 237, 571, 35 “PHYSICAL EXAMINATION CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 808, 350, 191, 43 “April 08, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 309, 345, 332, 38 “Santiago, Liane Mariz T.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 319, 386, 104, 32 “26 years” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | sex / HANDWRITTEN_ENTRY @ 470, 382, 81, 30 “Female” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | address / HANDWRITTEN_ENTRY @ 319, 418, 355, 30 “Blk. 7 Lot 12, Sunrise Homes,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 10 | 12.0 | added box | — | address / HANDWRITTEN_ENTRY @ 325, 445, 167, 34 “Pinecrest City” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 427, 606, 170, 34 “112/72 mmHg” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 446, 637, 99, 35 “76 bpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 443, 669, 93, 28 “16 cpm” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 439, 697, 106, 25 “36.5 °C” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 466, 724, 70, 25 “99 %” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 374, 752, 294, 30 “Awake, alert, not in distress.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 19.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 727, 604, 245, 35 “Within normal range” | initial line-level annotation of unannotated fake medical certificate; reference/remarks column |
| Batch 10 | 20.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 751, 637, 95, 33 “Regular” | initial line-level annotation of unannotated fake medical certificate; reference/remarks column |
| Batch 10 | 21.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 753, 668, 92, 24 “Normal” | initial line-level annotation of unannotated fake medical certificate; reference/remarks column |
| Batch 10 | 22.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 753, 693, 102, 30 “Afebrile” | initial line-level annotation of unannotated fake medical certificate; reference/remarks column |
| Batch 10 | 23.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 748, 722, 155, 26 “On room air” | initial line-level annotation of unannotated fake medical certificate; reference/remarks column |
| Batch 10 | 24.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 754, 752, 162, 26 “Unremarkable” | initial line-level annotation of unannotated fake medical certificate; reference/remarks column |
| Batch 10 | 25.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 138, 847, 469, 45 “Medically fit for work clearance.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 26.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 143, 965, 503, 33 “May proceed with employment requirements.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 3 (bullet dot excluded) |
| Batch 10 | 27.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 144, 996, 805, 36 “Maintain a balanced diet, regular physical activity, and adequate rest.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 3 |
| Batch 10 | 28.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 142, 1029, 370, 39 “Return for follow-up as needed.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 3 |
| Batch 10 | 29.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 136, 1113, 226, 225 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 30.0 | added box | — | doctor_signature / SIGNATURE @ 635, 1113, 220, 83 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 31.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 673, 1198, 331, 35 “Dr. Miguel R. Alvarado, M.D.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 32.0 | added box | — | license_no / HANDWRITTEN_ENTRY @ 666, 1237, 161, 26 “LIC-128906” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 33.0 | added box | — | ptr_no / HANDWRITTEN_ENTRY @ 666, 1273, 162, 25 “PTR-774311” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | surname | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Santiago, Liane Mariz T. | Santiago, | transcription limited to this name component |
| Name split | 34.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 435, 346, 170, 37 “Liane Mariz” | name component split from patient_name box 8.0 |
| Name split | 35.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 612, 347, 31, 36 “T.” | name component split from patient_name box 8.0 |

### med_f_092.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 124, 44, 155, 149 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 344, 49, 523, 41 “Riverside Wellness Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 397, 136, 512, 23 “1st Street, Maple Drive, Brgy. Riverside, San Lorenzo City” | initial line-level annotation of unannotated fake medical certificate (pin icon excluded) |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 395, 167, 134, 27 “(02) 8854-7790” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 607, 170, 285, 22 “riversidewellness@fictional.clinic” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 203, 251, 677, 45 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 791, 323, 241, 36 “March 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 350, 436, 399, 35 “Jessa Marie D. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 844, 440, 45, 29 “32” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 184, 483, 780, 34 “Blk. 5, Lot 12, Sunrise St., Brgy. Mabini, San Lorenzo City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 91, 672, 853, 45 “Alert, oriented, and in stable condition. Vital signs” | initial line-level annotation of unannotated fake medical certificate; clinical findings line 1 of 2 |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 88, 721, 336, 34 “within normal limits.” | initial line-level annotation of unannotated fake medical certificate; clinical findings line 2 of 2 |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 91, 834, 764, 47 “Acute upper respiratory tract infection (mild)” | initial line-level annotation of unannotated fake medical certificate; diagnosis |
| Batch 10 | 14.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 133, 953, 314, 37 “Rest for 2-3 days.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 (dash excluded) |
| Batch 10 | 15.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 134, 995, 345, 34 “Increase fluid intake.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 10 | 16.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 140, 1036, 614, 32 “Take prescribed medication as directed.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 10 | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 137, 1080, 666, 39 “Return for follow-up if symptoms persist.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 10 | 18.0 | added box | — | hospital_stamp / STAMP_OR_SEAL @ 113, 1217, 373, 98 “[stamp]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 19.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 640, 1198, 378, 53 “Dr. Alvin M. Santos” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 20.0 | added box | — | designation / FORM_SECTION @ 710, 1267, 211, 27 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Jessa Marie D. Villanueva | Jessa Marie | transcription limited to this name component |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 536, 436, 39, 35 “D.” | name component split from patient_name box 8.0 |
| Name split | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 590, 436, 160, 34 “Villanueva” | name component split from patient_name box 8.0 |

### med_f_093.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 107, 39, 136, 144 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 295, 33, 509, 35 “Riverside Family Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 329, 104, 373, 24 “Unit 4B, Riverside Bldg., San Isidro, Quezon City” | initial line-level annotation of unannotated fake medical certificate (pin icon excluded) |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 329, 132, 130, 26 “(02) 8564-2190” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 526, 136, 237, 21 “riversideclinic@fictional.com” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 277, 216, 548, 38 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 820, 281, 220, 39 “March 20, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 345, 379, 426, 35 “Isabelle Marie D. Santos” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 863, 381, 47, 32 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 223, 427, 542, 41 “Brgy. Batasan Hills, Quezon City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 207, 523, 213, 36 “medically fit” | initial line-level annotation of unannotated fake medical certificate; fitness finding after 'found to be' |
| Batch 10 | 12.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 562, 522, 226, 41 “resume work.” | initial line-level annotation of unannotated fake medical certificate; purpose of the clearance after 'to' |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 95, 669, 195, 36 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 385, 665, 121, 42 “72 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 623, 671, 108, 26 “36.7 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 897, 670, 80, 29 “99 %” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 92, 772, 714, 35 “Alert, not in distress, with stable vital signs.” | initial line-level annotation of unannotated fake medical certificate; clinical findings |
| Batch 10 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 93, 896, 647, 44 “Acute upper respiratory infection, mild.” | initial line-level annotation of unannotated fake medical certificate; diagnosis |
| Batch 10 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 125, 1031, 671, 38 “Rest for 2-3 days, adequate fluids, and” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 10 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 128, 1070, 346, 31 “prescribed medication.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 10 | 21.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 627, 1169, 385, 46 “Dr. Adrian M. Velasco” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 22.0 | added box | — | designation / FORM_SECTION @ 719, 1232, 185, 26 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 23.0 | added box | — | hospital_name / FORM_SECTION @ 676, 1260, 271, 20 “Riverside Family Medical Clinic” | initial line-level annotation of unannotated fake medical certificate; signatory clinic affiliation |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Isabelle Marie D. Santos | Isabelle Marie | transcription limited to this name component |
| Name split | 24.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 600, 379, 47, 35 “D.” | name component split from patient_name box 8.0 |
| Name split | 25.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 655, 379, 117, 35 “Santos” | name component split from patient_name box 8.0 |

### med_f_094.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 105, 15, 122, 116 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 250, 16, 469, 35 “Rivermere Health Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 248, 96, 558, 24 “Unit 3, Lakeview Building, Brgy. San Isidro, Rivermere City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 247, 123, 233, 24 “Tel. No.: (02) 8456-2210” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 507, 120, 335, 28 “Email: rivermereclinic@fictional.ph” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 291, 204, 616, 43 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 870, 270, 255, 50 “April 10, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 380, 374, 431, 55 “Alvaro D. Mendoza” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 909, 391, 53, 29 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 244, 433, 565, 46 “Brgy. Del Pilar, Rivermere City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 96, 659, 194, 42 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 369, 657, 127, 46 “72 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 576, 661, 120, 40 “18 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 765, 661, 129, 34 “36.7 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 996, 662, 90, 31 “98 %” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 147, 787, 782, 47 “Acute upper respiratory tract infection” | initial line-level annotation of unannotated fake medical certificate; diagnosis |
| Batch 10 | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 142, 925, 597, 48 “Rest for at least three (3) days.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 (item number excluded) |
| Batch 10 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 150, 982, 784, 38 “Take the prescribed medications as directed.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 10 | 19.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 723, 1107, 394, 51 “Dr. Julian P. Cortez” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 20.0 | added box | — | designation / FORM_SECTION @ 795, 1168, 229, 32 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Alvaro D. Mendoza | Alvaro | transcription limited to this name component |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 543, 378, 54, 43 “D.” | name component split from patient_name box 8.0 |
| Name split | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 612, 379, 201, 50 “Mendoza” | name component split from patient_name box 8.0 |

### med_f_095.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 45, 23, 164, 146 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 289, 28, 534, 33 “RIVERMONT MEDICAL CLINIC” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 323, 100, 581, 27 “Unit 3, Pinecrest Building, Riverside Ave., San Isidro, Quezon City” | initial line-level annotation of unannotated fake medical certificate (pin icon excluded) |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 323, 130, 145, 28 “(02) 8456-7789” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 553, 133, 264, 23 “rivermontclinic@fictmail.com” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 247, 229, 625, 50 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 800, 313, 233, 38 “March 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 352, 405, 368, 36 “Alonzo M. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 845, 411, 43, 29 “36” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 195, 452, 726, 34 “Blk. 7 Lot 12 Maple St., Sto. Niño, Marikina City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 165, 668, 177, 40 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 551, 669, 106, 39 “74 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 888, 671, 98, 37 “18 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 190, 719, 114, 31 “36.7 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 560, 719, 80, 31 “98 %” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 890, 712, 84, 42 “69 kg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 230, 820, 639, 45 “Acute upper respiratory infection (URI)” | initial line-level annotation of unannotated fake medical certificate; diagnosis |
| Batch 10 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 76, 929, 439, 39 “[X] Adequate rest for 3 days.” | initial line-level annotation of unannotated fake medical certificate; ticked recommendation line 1 of 3 |
| Batch 10 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 76, 969, 375, 42 “[X] Increase fluid intake.” | initial line-level annotation of unannotated fake medical certificate; ticked recommendation line 2 of 3 |
| Batch 10 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 76, 1006, 461, 48 “[X] Take prescribed medications.” | initial line-level annotation of unannotated fake medical certificate; ticked recommendation line 3 of 3 |
| Batch 10 | 21.0 | added box | — | purpose / HANDWRITTEN_ENTRY @ 702, 1118, 265, 37 “work requirement” | purpose of the certificate was not annotated |
| Batch 10 | 22.0 | added box | — | doctor_signature / SIGNATURE @ 745, 1212, 285, 78 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 23.0 | added box | — | designation / FORM_SECTION @ 764, 1292, 209, 27 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Alonzo M. Villanueva | Alonzo | transcription limited to this name component |
| Name split | 24.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 482, 408, 44, 32 “M.” | name component split from patient_name box 8.0 |
| Name split | 25.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 548, 405, 174, 35 “Villanueva” | name component split from patient_name box 8.0 |

### med_f_096.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 97, 57, 150, 152 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 269, 67, 533, 41 “Riverside Wellness Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 325, 158, 451, 23 “Unit 3, Arcadia Center, Riverside Ave., Quezon City” | initial line-level annotation of unannotated fake medical certificate (pin icon excluded) |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 326, 187, 138, 24 “(02) 8564-7710” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 536, 188, 239, 23 “info@riversidewellness.ph” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 220, 258, 592, 42 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 729, 325, 240, 40 “March 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 338, 433, 376, 36 “Andres M. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 809, 435, 57, 34 “35” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 200, 479, 614, 43 “Blk. 4 Lot 12, Maple St., Holy Spirit, QC” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 75, 728, 171, 48 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 310, 737, 94, 32 “72 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 491, 736, 96, 34 “16 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 656, 735, 113, 34 “36.5 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 860, 732, 85, 40 “99 %” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 72, 878, 804, 50 “Acute upper respiratory tract infection (mild).” | initial line-level annotation of unannotated fake medical certificate; clinical impression / diagnosis |
| Batch 10 | 17.0 | added box | — | remarks / FORM_SECTION @ 57, 1049, 285, 43 “[X] Rest for 2 day(s)” | ticked recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 10 | 18.0 | added box | — | remarks / FORM_SECTION @ 58, 1110, 312, 33 “[X] Increase oral fluid intake” | ticked recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 10 | 19.0 | added box | — | remarks / FORM_SECTION @ 57, 1158, 462, 37 “[X] Take prescribed medication as directed” | ticked recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 10 | 20.0 | added box | — | doctor_signature / SIGNATURE @ 664, 1266, 198, 72 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 21.0 | added box | — | designation / FORM_SECTION @ 657, 1341, 215, 25 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 22.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 644, 1377, 294, 41 “Dr. Lillian P. Reyes” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Andres M. Villanueva | Andres | transcription limited to this name component |
| Name split | 23.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 466, 433, 46, 36 “M.” | name component split from patient_name box 8.0 |
| Name split | 24.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 527, 433, 189, 36 “Villanueva” | name component split from patient_name box 8.0 |

### med_f_097.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 61, 45, 180, 146 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 303, 48, 546, 44 “Riverside Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 333, 139, 385, 21 “123 Maharlika Ave., San Isidro, Quezon Province” | initial line-level annotation of unannotated fake medical certificate (pin icon excluded) |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 331, 165, 131, 25 “(02) 8123-7700” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 518, 166, 297, 22 “riversidemedicalclinic@fictional.com” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 194, 239, 638, 43 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 746, 307, 242, 39 “March 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 345, 427, 340, 49 “Alfredo M. Santos” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 899, 434, 55, 36 “45” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 118, 483, 601, 43 “Brgy. Maligaya, San Rafael, Quezon” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 295, 675, 558, 43 “Persistent cough and mild fever.” | initial line-level annotation of unannotated fake medical certificate; chief complaint |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 373, 729, 440, 46 “Cough for three (3) days,” | initial line-level annotation of unannotated fake medical certificate; history of present illness line 1 of 2 |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 66, 780, 761, 32 “with occasional sore throat and body malaise.” | initial line-level annotation of unannotated fake medical certificate; history of present illness line 2 of 2 |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 95, 928, 177, 41 “120/80 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 352, 929, 125, 40 “82 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 592, 932, 125, 36 “20 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 822, 930, 122, 35 “37.8 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 18.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 323, 1047, 633, 47 “Acute Upper Respiratory Infection (probable).” | initial line-level annotation of unannotated fake medical certificate; impression / diagnosis |
| Batch 10 | 19.0 | added box | — | remarks / FORM_SECTION @ 91, 1178, 345, 34 “[X] Medical rest for 3 day(s).” | ticked recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 10 | 20.0 | added box | — | remarks / FORM_SECTION @ 91, 1220, 280, 29 “[X] Increase oral fluid intake.” | ticked recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 10 | 21.0 | added box | — | remarks / FORM_SECTION @ 91, 1255, 436, 29 “[X] Take prescribed medications as directed.” | ticked recommendation line was not annotated (remarks, as in med_f_014) |
| Batch 10 | 22.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 592, 1369, 400, 54 “Dr. Marco D. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 23.0 | added box | — | designation / FORM_SECTION @ 673, 1434, 206, 31 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Alfredo M. Santos | Alfredo | transcription limited to this name component |
| Name split | 24.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 497, 430, 51, 38 “M.” | name component split from patient_name box 8.0 |
| Name split | 25.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 570, 429, 117, 40 “Santos” | name component split from patient_name box 8.0 |

### med_f_098.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 81, 27, 182, 152 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 298, 34, 579, 40 “Riverside Family Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 306, 109, 564, 29 “Unit 4, Lakeview Building, Brgy. Montevista, San Rafael City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 362, 141, 140, 24 “(02) 8654-7781” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 572, 140, 275, 24 “riversideclinic@fictional.com” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 213, 216, 662, 49 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 771, 289, 231, 43 “March 14, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 347, 409, 410, 43 “Angela M. Villanueva” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 865, 417, 58, 32 “35” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 207, 460, 556, 49 “Brgy. Pinecrest, San Rafael City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 71, 689, 202, 48 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 314, 687, 120, 48 “72 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 516, 690, 111, 44 “18 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 708, 691, 123, 30 “36.5 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 922, 688, 81, 39 “99 %” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 93, 802, 811, 52 “Acute upper respiratory tract infection (mild),” | initial line-level annotation of unannotated fake medical certificate; diagnosis line 1 of 2 |
| Batch 10 | 17.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 111, 855, 279, 37 “non-complicated.” | initial line-level annotation of unannotated fake medical certificate; diagnosis line 2 of 2 |
| Batch 10 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 86, 986, 778, 47 “Rest for three (3) days, increase fluid intake,” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 10 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 77, 1035, 769, 39 “and take prescribed medications as directed.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 10 | 20.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 632, 1272, 389, 54 “Dr. Marco D. Reyes” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 21.0 | added box | — | designation / FORM_SECTION @ 719, 1334, 219, 30 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Angela M. Villanueva | Angela | transcription limited to this name component |
| Name split | 22.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 493, 414, 51, 35 “M.” | name component split from patient_name box 8.0 |
| Name split | 23.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 565, 409, 193, 40 “Villanueva” | name component split from patient_name box 8.0 |

### med_f_099.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 79, 44, 170, 147 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 311, 41, 552, 44 “Rivermere Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 347, 129, 484, 28 “Unit 204, Northview Center, San Isidro, Quezon City” | initial line-level annotation of unannotated fake medical certificate (pin icon excluded) |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 347, 164, 146, 26 “(02) 8712-3345” | initial line-level annotation of unannotated fake medical certificate (phone icon excluded) |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 587, 161, 293, 32 “rivermereclinic@fictional.com” | initial line-level annotation of unannotated fake medical certificate (envelope icon excluded) |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 325, 241, 593, 46 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 852, 322, 251, 39 “March 18, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 376, 435, 392, 42 “Alvin D. Mendoza.” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 909, 435, 63, 38 “34” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 335, 659, 207, 46 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 901, 658, 116, 43 “76 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 335, 709, 132, 45 “18 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 897, 709, 141, 35 “36.7 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 118, 836, 814, 46 “Acute upper respiratory tract infection” | initial line-level annotation of unannotated fake medical certificate; diagnosis |
| Batch 10 | 15.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 121, 960, 911, 53 “Rest for 3 days, increase fluid intake, and” | initial line-level annotation of unannotated fake medical certificate; line 1 of 2 |
| Batch 10 | 16.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 110, 1013, 773, 38 “take prescribed medication as directed.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 2 |
| Batch 10 | 17.0 | added box | — | doctor_signature / SIGNATURE @ 822, 1106, 226, 84 “[signature]” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 18.0 | added box | — | designation / FORM_SECTION @ 806, 1190, 239, 29 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 19.0 | added box | — | hospital_name / FORM_SECTION @ 787, 1221, 278, 25 “Rivermere Medical Clinic” | initial line-level annotation of unannotated fake medical certificate; signatory clinic affiliation |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Alvin D. Mendoza. | Alvin | transcription limited to this name component |
| Name split | 20.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 506, 435, 58, 42 “D.” | name component split from patient_name box 8.0 |
| Name split | 21.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 591, 435, 179, 42 “Mendoza.” | name component split from patient_name box 8.0 |

### med_f_100.png

1 geometry refit (4-point polygon).

| Step | Box | Change | Before | After | Reason |
|---|---|---|---|---|---|
| Batch 10 | 1.0 | added box | — | logo / LOGO @ 61, 43, 180, 158 “” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 2.0 | added box | — | hospital_name / FORM_SECTION @ 271, 46, 530, 42 “Rivermede Medical Clinic” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 3.0 | added box | — | address / FORM_SECTION @ 272, 132, 496, 28 “Unit 3, Mapleview Building, San Isidro, Quezon City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 4.0 | added box | — | contact_no / FORM_SECTION @ 271, 159, 231, 27 “Tel. No.: (02) 8975-4421” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 5.0 | added box | — | contact_no / FORM_SECTION @ 525, 160, 356, 24 “Email: rivermedeclinic@fictional.com” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 6.0 | added box | — | document_title / FORM_SECTION @ 264, 248, 573, 41 “MEDICAL CERTIFICATE” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 7.0 | added box | — | date_issue / HANDWRITTEN_ENTRY @ 813, 310, 236, 42 “April 2, 2025” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 8.0 | added box | — | patient_name / HANDWRITTEN_ENTRY @ 348, 430, 396, 42 “Lorenzo F. Dela Vega” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 9.0 | added box | — | age / HANDWRITTEN_ENTRY @ 854, 431, 63, 37 “35” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 10.0 | added box | — | address / HANDWRITTEN_ENTRY @ 213, 484, 541, 38 “Bgy. Del Pilar, Marikina City” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 11.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 74, 717, 194, 42 “118/76 mmHg” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 12.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 335, 721, 116, 35 “76 bpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 13.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 510, 720, 113, 39 “18 cpm” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 14.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 702, 720, 124, 34 “36.5 °C” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 15.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 922, 721, 90, 36 “99 %” | vital sign value was not annotated (findings_or_diagnosis, as vitals in med_a) |
| Batch 10 | 16.0 | added box | — | findings_or_diagnosis / HANDWRITTEN_ENTRY @ 96, 844, 835, 46 “Acute upper respiratory tract infection (mild)” | initial line-level annotation of unannotated fake medical certificate; diagnosis |
| Batch 10 | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 138, 970, 287, 41 “Rest for 3 days.” | initial line-level annotation of unannotated fake medical certificate; line 1 of 4 (dash excluded) |
| Batch 10 | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 138, 1010, 435, 42 “Increase oral fluid intake.” | initial line-level annotation of unannotated fake medical certificate; line 2 of 4 |
| Batch 10 | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 143, 1061, 672, 36 “Take prescribed medications as directed.” | initial line-level annotation of unannotated fake medical certificate; line 3 of 4 |
| Batch 10 | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 141, 1110, 680, 42 “Return for follow-up if symptoms persist.” | initial line-level annotation of unannotated fake medical certificate; line 4 of 4 |
| Batch 10 | 21.0 | added box | — | doctor_name / HANDWRITTEN_ENTRY @ 663, 1238, 369, 51 “Dr. Miguel R. Santos” | initial line-level annotation of unannotated fake medical certificate |
| Batch 10 | 22.0 | added box | — | designation / FORM_SECTION @ 732, 1298, 211, 27 “Attending Physician” | initial line-level annotation of unannotated fake medical certificate |
| Name split | 8.0 | label_name | patient_name | first_name | patient_name split into name components (surname / first_name / middle) as in med_a |
| Name split | 8.0 | transcription | Lorenzo F. Dela Vega | Lorenzo | transcription limited to this name component |
| Name split | 23.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 502, 430, 47, 39 “F.” | name component split from patient_name box 8.0 |
| Name split | 24.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 563, 430, 183, 41 “Dela Vega” | name component split from patient_name box 8.0 |

### med_a (commit 880fa55)

24 `med_a` boxes that were still axis-aligned rectangles are stored as axis-aligned 4-point polygons with the same position, so every Medical Certificate box uses one geometry format.
