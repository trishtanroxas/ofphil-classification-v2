# Fix Report: Authentic Certificate of Indigency Annotations

**Scope:** `ind_a_001`–`ind_a_100` (`data/raw/supporting document/physical/authentic/certificate_of_indigency/`).  
**Branch:** `fix/authentic-indigency-annotations`  
**Files changed:** `text_detection_annotations.csv`, `ocr_transcription_annotations.csv`, `image_quality_authenticity_annotations.csv` (only `ind_a_` rows; verified with `git diff`).  
No image was deleted. No other document type or class was touched.

## Commits

| Commit | Fix type |
|---|---|
| 12528cb | Remap classes that are not in the class list |
| aacfa3f | Correct box types; add LOGO and THUMBMARK box types |
| a7e4fa2 | Split `patient_name` into first_name / middle_name or middle_initial / surname |
| 3a15f74 | Repair categories, paths and malformed boxes |
| 04d552e | Correct mislabeled and misplaced boxes (visual review) |
| a0d6e0d | Add missing annotations (see `ADDED_ANNOTATIONS.md`) |
| 71950c9 | Clamp one out-of-bounds box (ind_a_100 box 7) |

## Before and after

| Check | Before | After |
|---|---:|---:|
| Boxes | 1844 | 2588 |
| Images with boxes | 100 | 100 |
| Boxes with a label not in the class list | 234 | 6 |
| Boxes with a box type not in the type list | 192 | 0 |
| Rows with a wrong document_category | 626 | 0 |
| Rows with a stale image path | 184 | 0 |
| Zero-area boxes | – | 0 |
| Out-of-bounds boxes | – | 0 |
| Exact duplicate boxes | – | 0 |
| Detection rows without a transcription row (and the reverse) | – | 0 |
| Label mismatch between detection and transcription rows | – | 0 |

The 6 remaining invalid labels are the `patient_signature` boxes listed under NEEDS_REVIEW.

## Box counts per class

| Class | Before | After | Change | In class list |
|---|---:|---:|---:|---|
| signatory_name | 209 | 474 | +265 | yes |
| designation | 0 | 378 | +378 | yes |
| address | 182 | 188 | +6 | yes |
| barangay_seal | 117 | 149 | +32 | yes |
| surname | 100 | 144 | +44 | yes |
| issuing_authority | 144 | 143 | -1 | yes |
| logo | 0 | 141 | +141 | yes |
| barangay_signature | 138 | 137 | -1 | yes |
| first_name | 91 | 134 | +43 | yes |
| date_issue | 107 | 119 | +12 | yes |
| purpose | 124 | 119 | -5 | yes |
| document_title | 78 | 107 | +29 | yes |
| middle_initial | 31 | 79 | +48 | yes |
| source_of_income | 60 | 64 | +4 | yes |
| middle_name | 63 | 52 | -11 | yes |
| age | 36 | 36 | +0 | yes |
| document_number | 14 | 27 | +13 | yes |
| remarks | 18 | 23 | +5 | yes |
| marital_status | 13 | 14 | +1 | yes |
| sex | 9 | 9 | +0 | yes |
| date_of_birth | 9 | 8 | -1 | yes |
| patient_signature | 6 | 6 | +0 | **no** |
| picture | 3 | 6 | +3 | yes |
| license_no | 3 | 5 | +2 | yes |
| place_of_birth | 4 | 5 | +1 | yes |
| diagnosis | 4 | 4 | +0 | yes |
| thumbmark | 2 | 4 | +2 | yes |
| family_member_name | 1 | 3 | +2 | yes |
| recipient | 1 | 3 | +2 | yes |
| housing_condition | 2 | 2 | +0 | yes |
| relationship | 1 | 2 | +1 | yes |
| total_family_income | 3 | 2 | -1 | yes |
| patient_name | 42 | 1 | -41 | yes |
| barangay_stamp | 1 | 0 | -1 | **no** |
| document_logo | 27 | 0 | -27 | **no** |
| family_member_1_name | 2 | 0 | -2 | **no** |
| family_member_1_rel | 1 | 0 | -1 | **no** |
| official_seal | 41 | 0 | -41 | **no** |
| signatory_sign | 1 | 0 | -1 | yes |
| signatory_title | 156 | 0 | -156 | **no** |

## Box counts per box type

| Box type | Before | After |
|---|---:|---:|
| FORM_SECTION | 1400 | 1989 |
| HANDWRITTEN_ENTRY | 95 | 151 |
| STAMP_OR_SEAL | 0 | 150 |
| SIGNATURE | 146 | 143 |
| LOGO | 30 | 141 |
| CHECKMARK_OR_CHECKBOX | 7 | 8 |
| THUMBMARK | 2 | 4 |
| TABLE_CELL | 4 | 2 |
| STAMP | 2 | 0 |
| SEAL | 158 | 0 |

## Class remap table

| Old label | New label | Boxes | Reason |
|---|---|---:|---|
| signatory_title | designation | 156 | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| official_seal | barangay_seal | 41 | alias: the official seal on a barangay indigency certificate is the barangay seal |
| document_logo | logo | 27 | alias: 'logo' is the official class (approved) |
| family_member_1_name | family_member_name | 2 | alias of the official class 'family_member_name' |
| family_member_1_rel | relationship | 1 | alias of the official class 'relationship' |
| barangay_stamp | barangay_seal | 1 | alias of the official class 'barangay_seal' |

### Box type remap

| Old type | New type | Boxes |
|---|---|---:|
| SEAL | STAMP_OR_SEAL | 158 |
| STAMP | STAMP_OR_SEAL | 2 |

### patient_name split

| Result | Boxes |
|---|---:|
| first_name | 31 |
| surname | 9 |

Added component boxes from splits: 57. One patient_name box (ind_a_049 box 1) was left unsplit and is listed under NEEDS_REVIEW.

## NEEDS_REVIEW

11 image-level items and 31 box-level items. None of these were changed beyond what is stated.

### Image level (document may not belong in this category)

| File | Reason |
|---|---|
| ind_a_005.jpeg | document is titled 'BARANGAY CLEARANCE' (purpose: 'Indigency for medical assistance'), not a Certificate of Indigency; confirm it belongs in this category |
| ind_a_006.jpeg | document is titled 'BARANGAY CLEARANCE' (purpose: 'Indigency for medical assistance'), not a Certificate of Indigency; confirm it belongs in this category |
| ind_a_011.jpg | document is a City Assessment Department 'no property' CERTIFICATION (City of San Juan), not a barangay Certificate of Indigency |
| ind_a_012.jpg | document is a BPLO 'no business permit' CERTIFICATION (City of San Juan), not a barangay Certificate of Indigency |
| ind_a_017.jpeg | document is an MSWDO CERTIFICATION from the Municipality of San Antonio, Quezon, not a barangay Certificate of Indigency |
| ind_a_054.jpg | document is titled BARANGAY CLEARANCE (purpose 'Indigency for medical assistance'), not a Certificate of Indigency |
| ind_a_058.jpeg | document is a City Assessment Department 'no property' CERTIFICATION (City of San Juan), not a barangay Certificate of Indigency (scan of the same document as ind_a_011) |
| ind_a_059.jpeg | document is a BPLO 'no business permit' CERTIFICATION (City of San Juan), not a barangay Certificate of Indigency (scan of the same document as ind_a_012) |
| ind_a_064.jpg | document is an MSWDO CERTIFICATION from the Municipality of San Antonio, Quezon, not a barangay Certificate of Indigency (scan of the same document as ind_a_017) |
| ind_a_068.jpeg | the scan cuts off the sticky note's first name and covers most of the barangay seal; only the seal's lower arc is visible, so neither was added |
| ind_a_096.jpg | document is a certificate from the Municipal Social Welfare and Development Office of Balete, Batangas, not a barangay Certificate of Indigency (same issue as ind_a_017, ind_a_064) |

### Box level

| File | Box ID | Reason |
|---|---|---|
| ind_a_002.jpeg | 17.0 | labelled barangay_seal but the box only covers the signature and printed name; no seal is visible (a faint dry seal cannot be ruled out) |
| ind_a_007.jpeg | 9.0 | labelled middle_name but 'G.' in 'pamilya ni G. Patulandong' is the honorific 'Ginoong' (Mr.), not a middle name; no class exists for a title |
| ind_a_008.jpeg | 6.0 | labelled middle_name but 'G.' in 'pamilya ni G. Patulandong' is the honorific 'Ginoong' (Mr.), not a middle name; no class exists for a title |
| ind_a_009.jpg | 16.0 | label 'patient_signature' (applicant's signature) is not in the class list; 'signature' is only used for ID-card holders, so the correct class cannot be determined |
| ind_a_009.jpg | 2.0 | barangay_seal box over 'Not valid w/out OFFICIAL SEAL' note; no seal impression is visible inside the box |
| ind_a_010.jpg | 1.0 | barangay_seal box over the printed 'NOT VALID WITHOUT SEAL' text; no seal impression is visible |
| ind_a_012.jpg | 10.0 | barangay_seal box spans the whole 'Noted by' block and footer; no seal impression is visible in it |
| ind_a_021.jpeg | 13.0 | label 'patient_signature' (applicant's signature) is not in the class list; 'signature' is only used for ID-card holders, so the correct class cannot be determined |
| ind_a_030.jpg | 11.0 | barangay_seal box over the 'Precinct no. / Not valid w/out OFFICIAL SEAL' block; no seal impression is visible |
| ind_a_030.jpg | 13.0 | label 'patient_signature' (applicant's signature) is not in the class list; 'signature' is only used for ID-card holders, so the correct class cannot be determined |
| ind_a_036.jpg | 14.0 | label 'patient_signature' (applicant's signature) is not in the class list; 'signature' is only used for ID-card holders, so the correct class cannot be determined |
| ind_a_040.jpg | 15.0 | barangay_seal box over the 'Responsableng Paglilingkod' slogan; no seal impression is visible |
| ind_a_045.jpg | 15.0 | label 'patient_signature' (applicant's signature) is not in the class list; 'signature' is only used for ID-card holders, so the correct class cannot be determined |
| ind_a_048.jpg | 17.0 | label 'patient_signature' (applicant's signature) is not in the class list; 'signature' is only used for ID-card holders, so the correct class cannot be determined |
| ind_a_049.jpg | 1.0 | patient_name 'GAUDENCIO JR.T. MAGPANTAY': the suffix 'JR.' sits between the given name and the middle initial, so it cannot be assigned to first_name or surname without guessing; left as patient_name |
| ind_a_054.jpg | 8.0 | labeled date_issue but holds the CTC 'ISSUED AT' place 'VALENZUELA CITY'; no class for a CTC place of issue |
| ind_a_055.jpg | 8.0 | 'G.' before 'Patulandong' is most likely the honorific Ginoong (Mr.), not a middle initial |
| ind_a_057.jpeg | 17.0 | barangay_seal box over the printed 'NOT VALID WITHOUT SEAL' text; no seal impression is visible |
| ind_a_059.jpeg | 10.0 | barangay_seal box spans the whole 'Noted by' block and footer; no seal impression is visible in it |
| ind_a_069.jpg | 15.0 | barangay_seal box over the 'NOT VALID WITHOUT DRY SEAL' note; no seal impression is visible |
| ind_a_077.jpg | 11.0 | barangay_seal box covers the Purpose/Precinct text block; no seal impression is visible in the scan, cannot confirm a dry seal is there |
| ind_a_084.jpg | 7.0 | suffix 'JR.' after the surname is not annotated; the class list has no suffix class (same issue as ind_a_049 b1) |
| ind_a_087.jpg | 11.0 | barangay_seal box below the signature shows no visible seal impression in the scan; cannot confirm a dry seal |
| ind_a_088.jpg | 12.0 | box is labeled source_of_income with type STAMP_OR_SEAL and sits over the 'Responsableng Paglilingkod' footer; no seal impression is visible, so the correct label cannot be confirmed |
| ind_a_089.jpg | 12.0 | barangay_seal box covers the 'void without barangay seal' note; no seal impression is visible in the scan |
| ind_a_091.jpg | 1.0 | suffix 'JR.' after the surname 'VARGAS' is not annotated; the class list has no suffix class (same issue as ind_a_049 b1) |
| ind_a_091.jpg | 16.0 | barangay_seal box covers the 'Note' block; at most a very faint impression is visible, so the seal cannot be confirmed |
| ind_a_095.jpg | 13.0 | barangay_seal box below the signature shows no visible seal impression in the scan |
| ind_a_096.jpg | 2.0 | first_name box includes the suffix 'JR.'; the class list has no suffix class (same issue as ind_a_049 b1) |
| ind_a_099.jpg | 1.0 | date_issue box ('29-JAN-26') lies over the sidebar below 'Traffic & Parking Management' where no date is printed; the box appears stray but its origin cannot be confirmed |
| ind_a_099.jpg | 11.0 | barangay_seal box covers the printed background watermark of the barangay seal; no separate seal impression is visible |

## Every change by file

Mechanical row fixes (`document_category` and `relative_path`) are given as counts per file. Every other change is listed individually. Box IDs refer to `box_id` in both CSVs.

### ind_a_001.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 11.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 12.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 15.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 4.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1758, 1222, 604, 101 | 1758, 1222, 322, 101 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | ALBERTO O. DIZON | ALBERTO | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | middle_initial / FORM_SECTION @ 2082, 1222, 83, 101 “O.” | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | surname / FORM_SECTION @ 2167, 1222, 195, 101 “DIZON” | patient_name split into name components (requested) |
| Name split | 16.0 | label_name | patient_name | first_name | patient_name split into name components (requested); sticky note reads 'M.' (body text reads 'O.'); transcribed as written |
| Name split | 16.0 | bbox [x,y,w,h] | 343, 188, 423, 61 | 343, 188, 307, 61 | patient_name split into name components (requested); sticky note reads 'M.' (body text reads 'O.'); transcribed as written |
| Name split | 16.0 | transcription | ALBERTO M. | ALBERTO | patient_name split into name components (requested); sticky note reads 'M.' (body text reads 'O.'); transcribed as written |
| Name split | 20.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 670, 188, 96, 61 “M.” | patient_name split into name components (requested); sticky note reads 'M.' (body text reads 'O.'); transcribed as written |
| Name split | 17.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Visual correction | 11.0 | label_name | barangay_seal | logo | City of Manila seal ('Lungsod ng Maynila'), not the barangay's seal; the barangay emblem is box 10 |
| Visual correction | 11.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_002.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 28.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 29.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 30.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 31.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 33.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 34.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 35.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 36.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 37.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 38.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 39.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 39.0 | bbox [x,y,w,h] | 192, 119, 545, 111 | 192, 119, 463, 111 | patient_name split into name components (requested) |
| Name split | 39.0 | transcription | MA. ANTONETTE M. | MA. ANTONETTE | patient_name split into name components (requested) |
| Name split | 41.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 660, 119, 77, 111 “M.” | patient_name split into name components (requested) |
| Name split | 40.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Visual correction | 14.0 | label_name | barangay_seal | logo | municipal seal of 'CAINTA, RIZAL', not the barangay's seal |
| Visual correction | 14.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 1.0 | label_name | middle_name | first_name | text 'MA. ANTONETTE' is the given name, not a middle name |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | text 'M.' is an initial, not a full middle name |
| Visual correction | 9.0 | box_type | TABLE_CELL | FORM_SECTION | family member name is running text in a sentence, not a table cell |

### ind_a_003.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 11.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 15.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1196, 1467, 318, 57 | 1196, 1467, 154, 57 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | ARACELI B. CRUZ | ARACELI | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | middle_initial / FORM_SECTION @ 1350, 1467, 40, 57 “B.” | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | surname / FORM_SECTION @ 1390, 1467, 124, 57 “CRUZ” | patient_name split into name components (requested) |
| Visual correction | 11.0 | label_name | barangay_seal | logo | 'City of Mandaluyong' city seal, not the barangay's seal; the barangay emblem is box 10 |
| Visual correction | 11.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_004.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 14.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 7.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 7.0 | bbox [x,y,w,h] | 870, 1427, 274, 70 | 870, 1427, 100, 70 | patient_name split into name components (requested) |
| Name split | 7.0 | transcription | ARIEL V. BOQUILA | ARIEL | patient_name split into name components (requested) |
| Name split | 26.0 | added box | — | middle_initial / FORM_SECTION @ 970, 1427, 30, 70 “V.” | patient_name split into name components (requested) |
| Name split | 27.0 | added box | — | surname / FORM_SECTION @ 1000, 1427, 144, 70 “BOQUILA” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 1362, 1674, 305, 70 | 1362, 1674, 106, 70 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | ARIEL V. BOQUILA | ARIEL | patient_name split into name components (requested) |
| Name split | 28.0 | added box | — | middle_initial / FORM_SECTION @ 1468, 1674, 34, 70 “V.” | patient_name split into name components (requested) |
| Name split | 29.0 | added box | — | surname / FORM_SECTION @ 1502, 1674, 165, 70 “BOQUILA” | patient_name split into name components (requested) |

### ind_a_005.jpeg

Mechanical: relative_path corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 10.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 13.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 432, 1339, 883, 87 | 432, 1339, 304, 87 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | SANTIAGO, BERNARD LINDAYAG | SANTIAGO, | patient_name split into name components (requested) |
| Name split | 15.0 | added box | — | first_name / FORM_SECTION @ 738, 1339, 262, 87 “BERNARD” | patient_name split into name components (requested) |
| Name split | 16.0 | added box | — | middle_name / FORM_SECTION @ 1003, 1339, 312, 87 “LINDAYAG” | patient_name split into name components (requested) |
| Visual correction | 4.0 | label_name | address | place_of_birth | value is printed after 'POB:' (place of birth), not the address; same field is place_of_birth on ind_a_006 |

### ind_a_006.jpeg

Mechanical: relative_path corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 11.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | surname | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 875, 1550, 953, 83 | 875, 1550, 320, 83 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | SANTIAGO, BERNARD LINDAYAG | SANTIAGO, | patient_name split into name components (requested) |
| Name split | 15.0 | added box | — | first_name / FORM_SECTION @ 1205, 1550, 300, 83 “BERNARD” | patient_name split into name components (requested) |
| Name split | 16.0 | added box | — | middle_name / FORM_SECTION @ 1512, 1550, 316, 83 “LINDAYAG” | patient_name split into name components (requested) |

### ind_a_007.jpeg

Mechanical: relative_path corrected on 76 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 18.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 33.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 34.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 35.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 36.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 37.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 38.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 1.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 19.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 15.0 | removed box | barangay_seal STAMP_OR_SEAL [2249.0,2797.0,713.0,633.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | text 'M.' is an initial, not a full middle name |

### ind_a_008.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 27.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 29.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 31.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 33.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 35.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 1.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 35.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 37.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 39.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 39.0 | bbox [x,y,w,h] | 235, 393, 524, 111 | 235, 393, 370, 111 | patient_name split into name components (requested) |
| Name split | 39.0 | transcription | BERNARDO M. | BERNARDO | patient_name split into name components (requested) |
| Name split | 41.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 625, 393, 134, 111 “M.” | patient_name split into name components (requested) |
| Name split | 40.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Repair | 15.0 | removed box | barangay_seal STAMP_OR_SEAL [2186.0,3112.0,719.0,632.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 4.0 | label_name | middle_name | middle_initial | text 'M.' is an initial, not a full middle name |
| Visual correction | 35.0 | label_name | barangay_seal | logo | 'Lungsod ng Pasay' city seal, not the barangay's seal; the barangay emblem is box 37 |
| Visual correction | 35.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 40.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | 'PATULANDONG' on the sticky note is handwritten |

### ind_a_009.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 18.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 19.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 23.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 24.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 25.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 26.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 27.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 28.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 29.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 30.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 31.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 33.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 46.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 47.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 2.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 19.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 17.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | patient_name split into name components (requested); handwritten name under the specimen signature |
| Name split | 17.0 | label_name | patient_name | first_name | patient_name split into name components (requested); handwritten name under the specimen signature |
| Name split | 17.0 | bbox [x,y,w,h] | 623, 1836, 443, 69 | 623, 1836, 207, 69 | patient_name split into name components (requested); handwritten name under the specimen signature |
| Name split | 17.0 | transcription | DANILO VERDEJO | DANILO | patient_name split into name components (requested); handwritten name under the specimen signature |
| Name split | 49.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 832, 1836, 234, 69 “VERDEJO” | patient_name split into name components (requested); handwritten name under the specimen signature |
| Repair | 12.0 | removed box | barangay_signature SIGNATURE [1588.0,1989.0,267.0,117.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Repair | 14.0 | removed box | barangay_seal STAMP_OR_SEAL [613.0,2797.0,487.0,495.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Repair | 34.0 | removed box | signatory_name FORM_SECTION [1418.0,2035.0,445.0,51.0] 'Hon. JESSICA M. GALOY' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 19.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal, not the barangay's seal |
| Visual correction | 19.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 4.0 | label_name | middle_name | middle_initial | 'Q.' is a single initial |

### ind_a_010.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 22.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 23.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 36.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 38.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 40.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 1.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 19.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 23.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 24.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | 19.0 | removed box | barangay_seal STAMP_OR_SEAL [1164.0,2664.0,526.0,361.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 23.0 | label_name | barangay_seal | logo | 'Tagaytay City Official Seal', not the barangay's seal; the barangay emblem is box 24 |
| Visual correction | 23.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 10.0 | label_name | issuing_authority | date_issue | box holds the issuance date '14TH day JULY', not an issuing authority |
| Visual correction | 10.0 | transcription | 14th dayt JULY 2025 | 14TH day JULY | transcription typo 'dayt'; '2025' lies outside the box |
| Visual correction | 37.0 | label_name | signatory_sign | designation | box holds the printed title 'BARANGAY CAPTAIN', not a signature |
| Visual correction | 37.0 | box_type | SIGNATURE | FORM_SECTION | follows relabel to designation |
| Visual correction | 39.0 | removed box | date_issue FORM_SECTION [846.0,2879.0,191.0,55.0] '07-14-2025' | — | duplicate of box 17 (same date '07-14-2025', same position) |

### ind_a_011.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 13.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 14.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 8.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 13.0 | label_name | barangay_seal | logo | San Juan city seal; the document is issued by a city office, not a barangay |
| Visual correction | 13.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 14.0 | label_name | barangay_seal | logo | 'Makabagong San Juan' emblem, not a seal impression |
| Visual correction | 14.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_012.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 15.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 18.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 18.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 12.0 | label_name | barangay_seal | logo | San Juan city seal in the letterhead |
| Visual correction | 12.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 18.0 | label_name | barangay_seal | logo | BPLO office emblem in the footer, not a seal impression |
| Visual correction | 18.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 17.0 | label_name | signatory_name | designation | 'Asst. Department Head' is a position title |
| Visual correction | 5.0 | transcription | Assistance purpose onl;y | Assistance purpose only. | transcription typo 'onl;y' |

### ind_a_013.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 15.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 19.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 21.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 22.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 20.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 21.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 22.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 912, 1278, 557, 67 | 912, 1278, 238, 67 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | ERLINDA A. BALUYOT | ERLINDA | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | middle_initial / FORM_SECTION @ 1160, 1278, 75, 67 “A.” | patient_name split into name components (requested) |
| Name split | 25.0 | added box | — | surname / FORM_SECTION @ 1238, 1278, 231, 67 “BALUYOT” | patient_name split into name components (requested) |
| Visual correction | 22.0 | label_name | barangay_seal | logo | San Juan city seal in the letterhead; the barangay emblem is box 20 |
| Visual correction | 22.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 21.0 | label_name | barangay_seal | logo | 'Makabagong San Juan' emblem, not a seal |
| Visual correction | 21.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 7.0 | transcription | 21st DAY PF MAY 2026 | 21st DAY OF MAY 2026 | transcription typo 'PF' |

### ind_a_014.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 11.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 12.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 13.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 19.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 22.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 23.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 24.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 25.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 27.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 28.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 29.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 31.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 34.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 35.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 36.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 38.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 39.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 41.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 42.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 44.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 45.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 47.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 49.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 1.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 2.0 | label_name | patient_name | first_name | patient_name split into name components (requested); transcription corrected from 'FRANSICA' to 'FRANCISCA' as written on the image |
| Name split | 2.0 | bbox [x,y,w,h] | 1405, 1147, 716, 98 | 1405, 1147, 330, 98 | patient_name split into name components (requested); transcription corrected from 'FRANSICA' to 'FRANCISCA' as written on the image |
| Name split | 2.0 | transcription | FRANSICA F. FALCON | FRANCISCA | patient_name split into name components (requested); transcription corrected from 'FRANSICA' to 'FRANCISCA' as written on the image |
| Name split | 56.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1745, 1147, 95, 98 “F.” | patient_name split into name components (requested); transcription corrected from 'FRANSICA' to 'FRANCISCA' as written on the image |
| Name split | 57.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1842, 1147, 279, 98 “FALCON” | patient_name split into name components (requested); transcription corrected from 'FRANSICA' to 'FRANCISCA' as written on the image |
| Repair | 10.0 | removed box | barangay_seal STAMP_OR_SEAL [1856.0,2315.0,562.0,573.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 11.0 | label_name | barangay_seal | logo | San Juan city seal; the barangay emblem is box 14 |
| Visual correction | 11.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 13.0 | label_name | barangay_seal | logo | 'Makabagong San Juan' emblem, not a seal |
| Visual correction | 13.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 17.0 | transcription | RICARDO M. TUBO | RICARDO M. TUBOG | transcription dropped the final 'G' (same name as box 30) |
| Visual correction | 31.0 | transcription | Committee 0n Senior Citizen' s Affairs | Committee on Senior Citizen' s Affairs | transcription typo '0n' (zero) |

### ind_a_015.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 15.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 16.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 22.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 24.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 26.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 28.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 30.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 34.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 36.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 38.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 3.0 | label_name | patient_name | first_name | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 3.0 | bbox [x,y,w,h] | 881, 1516, 647, 47 | 990, 1516, 170, 47 | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 3.0 | transcription | MR. EDGAR S. EVANGELISTA | EDGAR | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 40.0 | added box | — | middle_initial / FORM_SECTION @ 1165, 1516, 50, 47 “S.” | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 41.0 | added box | — | surname / FORM_SECTION @ 1225, 1516, 303, 47 “EVANGELISTA” | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 39.0 | label_name | patient_name | first_name | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 39.0 | bbox [x,y,w,h] | 850, 1730, 587, 47 | 930, 1730, 158, 47 | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 39.0 | transcription | MR. EDGAR S. EVANGELISTA | EDGAR | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 42.0 | added box | — | middle_initial / FORM_SECTION @ 1090, 1730, 45, 47 “S.” | patient_name split into name components (requested); title 'MR.' excluded |
| Name split | 43.0 | added box | — | surname / FORM_SECTION @ 1138, 1730, 299, 47 “EVANGELISTA” | patient_name split into name components (requested); title 'MR.' excluded |
| Visual correction | 15.0 | label_name | barangay_seal | logo | 'Lungsod ng Marikina' city seal; the barangay emblem (Barangay Malanday) is box 14 |
| Visual correction | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 13.0 | transcription | CERTIFICATE OF INDIGENCY | CERTIFICATE OF INDIGENT | the printed title reads 'INDIGENT', not 'INDIGENCY' |

### ind_a_016.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 13.0 | label_name | barangay_stamp | barangay_seal | alias of the official class 'barangay_seal' |
| Remap classes | 14.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 2.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 2.0 | bbox [x,y,w,h] | 952, 1256, 378, 50 | 952, 1256, 186, 50 | patient_name split into name components (requested) |
| Name split | 2.0 | transcription | Froilan J. Baga | Froilan | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | middle_initial / FORM_SECTION @ 1140, 1256, 48, 50 “J.” | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | surname / FORM_SECTION @ 1190, 1256, 140, 50 “Baga” | patient_name split into name components (requested) |
| Name split | 17.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 17.0 | bbox [x,y,w,h] | 1092, 1475, 407, 62 | 1092, 1475, 193, 62 | patient_name split into name components (requested) |
| Name split | 17.0 | transcription | Froilan J. Baga | Froilan | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | middle_initial / FORM_SECTION @ 1290, 1475, 60, 62 “J.” | patient_name split into name components (requested) |
| Name split | 21.0 | added box | — | surname / FORM_SECTION @ 1355, 1475, 144, 62 “Baga” | patient_name split into name components (requested) |
| Repair | 10.0 | removed box | barangay_signature SIGNATURE [856.0,2582.0,1048.0,329.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 13.0 | label_name | barangay_seal | logo | 'Lungsod ng Pasig' city seal; the barangay emblem (San Joaquin) is box 12 |
| Visual correction | 13.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 14.0 | label_name | logo | document_title | box holds the printed title 'CERTIFICATE OF INDIGENCY', not a logo |
| Visual correction | 14.0 | box_type | LOGO | FORM_SECTION | follows relabel to document_title |

### ind_a_017.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 13.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 15.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 17.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 1.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 2.0 | label_name | patient_name | first_name | patient_name split into name components (requested); middle name confirmed by 'Jocelyn C. Cuenca' on ind_a_018 |
| Name split | 2.0 | bbox [x,y,w,h] | 1085, 1233, 685, 80 | 1085, 1233, 235, 80 | patient_name split into name components (requested); middle name confirmed by 'Jocelyn C. Cuenca' on ind_a_018 |
| Name split | 2.0 | transcription | JOCELYN CUENCA CUENCA | JOCELYN | patient_name split into name components (requested); middle name confirmed by 'Jocelyn C. Cuenca' on ind_a_018 |
| Name split | 21.0 | added box | — | middle_name / FORM_SECTION @ 1323, 1233, 220, 80 “CUENCA” | patient_name split into name components (requested); middle name confirmed by 'Jocelyn C. Cuenca' on ind_a_018 |
| Name split | 22.0 | added box | — | surname / FORM_SECTION @ 1545, 1233, 225, 80 “CUENCA” | patient_name split into name components (requested); middle name confirmed by 'Jocelyn C. Cuenca' on ind_a_018 |
| Repair | 10.0 | removed box | barangay_seal STAMP_OR_SEAL [636.0,2065.0,544.0,582.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 16.0 | label_name | barangay_seal | logo | municipal seal in the MSWDO letterhead, not a seal impression |
| Visual correction | 16.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 17.0 | label_name | barangay_seal | logo | office emblem in the MSWDO letterhead, not a seal impression |
| Visual correction | 17.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 7.0 | transcription | Municipal Socail Welfare and Development Office | Municipal Social Welfare and Development Office | transcription typo 'Socail' |

### ind_a_018.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 13.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 40.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 41.0 | label_name | patient_name | first_name | patient_name split into name components (requested); title 'Mrs.' excluded |
| Name split | 41.0 | bbox [x,y,w,h] | 1330, 1611, 465, 55 | 1435, 1611, 185, 55 | patient_name split into name components (requested); title 'Mrs.' excluded |
| Name split | 41.0 | transcription | Mrs. Jocelyn C. Cuenca | Jocelyn | patient_name split into name components (requested); title 'Mrs.' excluded |
| Name split | 42.0 | added box | — | middle_initial / FORM_SECTION @ 1621, 1611, 29, 55 “C.” | patient_name split into name components (requested); title 'Mrs.' excluded |
| Name split | 43.0 | added box | — | surname / FORM_SECTION @ 1652, 1611, 143, 55 “Cuenca” | patient_name split into name components (requested); title 'Mrs.' excluded |
| Name split | 41.0 | bbox [x,y,w,h] | 1435, 1611, 185, 55 | 1435, 1611, 170, 55 | patient_name split into name components (requested); position refined after visual check |
| Name split | 42.0 | bbox [x,y,w,h] | 1621, 1611, 29, 55 | 1606, 1611, 39, 55 | patient_name split into name components (requested); position refined after visual check |
| Name split | 43.0 | bbox [x,y,w,h] | 1652, 1611, 143, 55 | 1650, 1611, 145, 55 | patient_name split into name components (requested); position refined after visual check |
| Visual correction | 12.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 12.0 | transcription | ANGELITO D. ARIAS Barangav Chair | ANGELITO D. ARIAS | transcription corrected to the printed name |
| Visual correction | 14.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 17.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 19.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 19.0 | transcription | MICHAEL 0.DE GUZMAN | MICHAEL O. DE GUZMAN | transcription corrected to the printed name |
| Visual correction | 21.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 21.0 | transcription | LIBRADA M: DE ALDAY | LIBRADA M. DE ALDAY | transcription corrected to the printed name |
| Visual correction | 23.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 25.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 25.0 | transcription | IRENE E CASTILLO | IRENE E. CASTILLO | transcription corrected to the printed name |
| Visual correction | 28.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 28.0 | transcription | MICHAEL M: DE CASTRO | MICHAEL M. DE CASTRO | transcription corrected to the printed name |
| Visual correction | 31.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 31.0 | transcription | JAN ALEXIA R HERNANDEZ | JAN ALEXIA R. HERNANDEZ | transcription corrected to the printed name |
| Visual correction | 33.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 35.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 37.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 37.0 | transcription | ANGELITQD_ ARIAS | ANGELITO D. ARIAS | transcription corrected to the printed name |
| Visual correction | 39.0 | label_name | document_title | signatory_name | official's printed name, mislabeled as document_title |
| Visual correction | 39.0 | transcription | 5 | ADAN D. MITRA | transcription corrected to the printed name |
| Visual correction | 15.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 16.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 18.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 20.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 22.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 24.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 26.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 27.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 29.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 30.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 32.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 34.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 36.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 38.0 | label_name | document_title | designation | official's printed position/committee, mislabeled as document_title |
| Visual correction | 38.0 | transcription | Barangay Chairmall | Barangay Chairman | transcription typo 'Chairmall' |
| Visual correction | 9.0 | label_name | barangay_seal | logo | 'San Antonio, Quezon' municipal seal; the barangay emblem (Barangay Pury) is box 10 |
| Visual correction | 9.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_019.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 13.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | patient_name split into name components (requested); name is handwritten |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested); name is handwritten |
| Name split | 1.0 | bbox [x,y,w,h] | 1382, 1600, 545, 91 | 1382, 1600, 123, 91 | patient_name split into name components (requested); name is handwritten |
| Name split | 1.0 | transcription | JOEL L. LIGAYA | JOEL | patient_name split into name components (requested); name is handwritten |
| Name split | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1510, 1600, 58, 91 “L.” | patient_name split into name components (requested); name is handwritten |
| Name split | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1570, 1600, 357, 91 “LIGAYA” | patient_name split into name components (requested); name is handwritten |
| Name split | 19.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 19.0 | bbox [x,y,w,h] | 299, 283, 622, 168 | 300, 283, 240, 168 | patient_name split into name components (requested) |
| Name split | 19.0 | transcription | JOEL L. LIGAYA | JOEL | patient_name split into name components (requested) |
| Name split | 23.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 545, 283, 80, 168 “L.” | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 628, 283, 293, 168 “LIGAYA” | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1382, 1600, 123, 91 | 1382, 1600, 138, 91 | patient_name split into name components (requested); position refined after visual check |
| Name split | 21.0 | bbox [x,y,w,h] | 1510, 1600, 58, 91 | 1540, 1600, 57, 91 | patient_name split into name components (requested); position refined after visual check |
| Name split | 22.0 | bbox [x,y,w,h] | 1570, 1600, 357, 91 | 1598, 1600, 329, 91 | patient_name split into name components (requested); position refined after visual check |
| Name split | 19.0 | bbox [x,y,w,h] | 300, 283, 240, 168 | 300, 283, 228, 168 | patient_name split into name components (requested); position refined after visual check |
| Name split | 23.0 | bbox [x,y,w,h] | 545, 283, 80, 168 | 530, 283, 82, 168 | patient_name split into name components (requested); position refined after visual check |
| Name split | 24.0 | bbox [x,y,w,h] | 628, 283, 293, 168 | 614, 283, 307, 168 | patient_name split into name components (requested); position refined after visual check |
| Name split | 1.0 | bbox [x,y,w,h] | 1382, 1600, 138, 91 | 1382, 1600, 143, 91 | patient_name split into name components (requested); position refined after visual check |
| Name split | 21.0 | bbox [x,y,w,h] | 1540, 1600, 57, 91 | 1560, 1600, 62, 91 | patient_name split into name components (requested); position refined after visual check |
| Name split | 22.0 | bbox [x,y,w,h] | 1598, 1600, 329, 91 | 1625, 1600, 302, 91 | patient_name split into name components (requested); position refined after visual check |
| Visual correction | 13.0 | label_name | barangay_seal | logo | 'Mamburao, Occidental Mindoro' municipal seal; the barangay emblem (Barangay Cuatro) is box 12 |
| Visual correction | 13.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 25.0 | added box | — | address / HANDWRITTEN_ENTRY @ 1360, 1688, 520, 62 “VILLAROSA ST.” | handwritten street on the 'resident of' line was not annotated |

### ind_a_020.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 9.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 12.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 14.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 22.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 24.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 26.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 28.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 30.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 34.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 8.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 1.0 | bbox [x,y,w,h] | 820, 1453, 502, 96 | 820, 1453, 218, 96 | patient name split: box now covers 'JULIUS' only |
| Visual correction | 1.0 | transcription | JULIUS R. PUNO | JULIUS | patient name split into components |
| Visual correction | 35.0 | added box | — | middle_initial / FORM_SECTION @ 1038, 1453, 62, 96 “R.” | patient name split into components |
| Visual correction | 36.0 | added box | — | surname / FORM_SECTION @ 1102, 1453, 220, 96 “PUNO” | patient name split into components |
| Addition | 37.0 | added box | — | date_issue / FORM_SECTION @ 1972, 1081, 249, 55 “03 Dec, 2024” | printed issue date beside 'Date' was not annotated |
| Addition | 38.0 | added box | — | picture / FORM_SECTION @ 1742, 1168, 248, 258 | ID photo of the applicant was not annotated |

### ind_a_021.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 15.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 21.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 23.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 1.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 18.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 2.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 2.0 | bbox [x,y,w,h] | 1419, 1222, 822, 91 | 1419, 1222, 312, 91 | patient_name split into name components (requested) |
| Name split | 2.0 | transcription | LIBERTAD BALGOS JIMENEZ | LIBERTAD | patient_name split into name components (requested) |
| Name split | 24.0 | added box | — | middle_name / FORM_SECTION @ 1733, 1222, 230, 91 “BALGOS” | patient_name split into name components (requested) |
| Name split | 25.0 | added box | — | surname / FORM_SECTION @ 1965, 1222, 276, 91 “JIMENEZ” | patient_name split into name components (requested) |
| Name split | 19.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 19.0 | bbox [x,y,w,h] | 12, 346, 642, 104 | 12, 346, 358, 104 | patient_name split into name components (requested) |
| Name split | 19.0 | transcription | LIBERTAD BALGOS | LIBERTAD | patient_name split into name components (requested) |
| Name split | 26.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 375, 346, 279, 104 “BALGOS” | patient_name split into name components (requested) |
| Name split | 20.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Repair | 11.0 | removed box | barangay_seal STAMP_OR_SEAL [1763.0,2195.0,660.0,645.0] '' | — | duplicate: same class and near-identical coordinates (IoU >= 0.95) as a lower-numbered box in the same image |
| Visual correction | 16.0 | transcription | Brgy: Matandang BalarL | Brgy. Matandang Balara | transcription typos 'Brgy:' and 'BalarL' |
| Addition | 27.0 | added box | — | logo / LOGO @ 2130, 3040, 360, 380 | circular portrait emblem in the footer was not annotated (the matching 'AF' header emblem is box 21) |

### ind_a_022.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 17.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 19.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 30.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 31.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 33.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 35.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 28.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 30.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1499, 1098, 926, 126 | 1499, 1098, 293, 126 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | MANUEL LENTE LAMBONAO | MANUEL | patient_name split into name components (requested) |
| Name split | 36.0 | added box | — | middle_name / FORM_SECTION @ 1794, 1098, 234, 126 “LENTE” | patient_name split into name components (requested) |
| Name split | 37.0 | added box | — | surname / FORM_SECTION @ 2030, 1098, 395, 126 “LAMBONAO,” | patient_name split into name components (requested) |
| Name split | 27.0 | label_name | patient_name | first_name | patient_name split into name components (requested); two-line note |
| Name split | 27.0 | bbox [x,y,w,h] | 217, 314, 610, 228 | 255, 322, 215, 70 | patient_name split into name components (requested); two-line note |
| Name split | 27.0 | transcription | MANUEL LENTE LAMBONAO | MANUEL | patient_name split into name components (requested); two-line note |
| Name split | 38.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 478, 322, 185, 70 “LENTE” | patient_name split into name components (requested); two-line note |
| Name split | 39.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 340, 384, 358, 72 “LAMBONAO” | patient_name split into name components (requested); two-line note |
| Name split | 27.0 | bbox [x,y,w,h] | 255, 322, 215, 70 | 255, 345, 230, 100 | patient_name split into name components (requested); position refined after visual check |
| Name split | 38.0 | bbox [x,y,w,h] | 478, 322, 185, 70 | 560, 330, 215, 100 | patient_name split into name components (requested); position refined after visual check |
| Name split | 39.0 | bbox [x,y,w,h] | 340, 384, 358, 72 | 340, 415, 360, 90 | patient_name split into name components (requested); position refined after visual check |
| Name split | 27.0 | bbox [x,y,w,h] | 255, 345, 230, 100 | 250, 355, 255, 85 | patient_name split into name components (requested); position refined after visual check |
| Name split | 38.0 | bbox [x,y,w,h] | 560, 330, 215, 100 | 535, 338, 210, 85 | patient_name split into name components (requested); position refined after visual check |
| Name split | 39.0 | bbox [x,y,w,h] | 340, 415, 360, 90 | 330, 410, 340, 88 | patient_name split into name components (requested); position refined after visual check |
| Name split | 27.0 | bbox [x,y,w,h] | 250, 355, 255, 85 | 252, 348, 272, 80 | patient_name split into name components (requested); position refined after visual check |
| Name split | 38.0 | bbox [x,y,w,h] | 535, 338, 210, 85 | 535, 330, 225, 70 | patient_name split into name components (requested); position refined after visual check |
| Name split | 39.0 | bbox [x,y,w,h] | 330, 410, 340, 88 | 330, 398, 360, 110 | patient_name split into name components (requested); position refined after visual check |
| Visual correction | 30.0 | label_name | barangay_seal | logo | 'Makasaysayang Lungsod ng Caloocan' city seal; the barangay emblem (Barangay 168) is box 28 |
| Visual correction | 30.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 10.0 | transcription | Barangay,Barangay 168, Zone 15, Distrct, Deparo, Caloocan City. | Barangay, Barangay 168, Zone 15, District 1, Deparo, Caloocan City. | transcription typo 'Distrct' and truncated |

### ind_a_023.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 15.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 26.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 28.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 8.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested); box covers 'MARIANNE JOY P. LAORENO' (transcription was incomplete); two-word first name confirmed by the sticky note |
| Name split | 1.0 | bbox [x,y,w,h] | 938, 1491, 731, 47 | 938, 1491, 374, 47 | patient_name split into name components (requested); box covers 'MARIANNE JOY P. LAORENO' (transcription was incomplete); two-word first name confirmed by the sticky note |
| Name split | 29.0 | added box | — | middle_initial / FORM_SECTION @ 1315, 1491, 70, 47 “P.” | patient_name split into name components (requested); box covers 'MARIANNE JOY P. LAORENO' (transcription was incomplete); two-word first name confirmed by the sticky note |
| Name split | 30.0 | added box | — | surname / FORM_SECTION @ 1390, 1491, 279, 47 “LAORENO” | patient_name split into name components (requested); box covers 'MARIANNE JOY P. LAORENO' (transcription was incomplete); two-word first name confirmed by the sticky note |
| Name split | 10.0 | label_name | patient_name | first_name | patient_name split into name components (requested); box contains a single name component |
| Name split | 11.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Visual correction | 12.0 | label_name | barangay_seal | logo | 'City of Mandaluyong' city seal; the barangay emblem (Addition Hills) is box 9 |
| Visual correction | 12.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 31.0 | added box | — | date_issue / FORM_SECTION @ 1290, 3120, 1080, 130 “24th day of JANUARY 2025” | typed issue date on the 'Given this' line was not annotated |

### ind_a_024.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 22.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 24.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 26.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 27.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 27.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 28.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 27.0 | label_name | barangay_seal | logo | 'Lungsod Quezon' city seal; the barangay emblem (Krus Na Ligas) is box 28 |
| Visual correction | 27.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 33.0 | added box | — | date_issue / FORM_SECTION @ 1080, 2470, 470, 65 “7th day of August 2025” | printed issue date was not annotated |

### ind_a_025.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 24.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 26.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 27.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 31.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 27.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 28.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 27.0 | label_name | barangay_seal | logo | 'Lungsod Quezon' city seal; the barangay emblem (Krus Na Ligas) is box 28 |
| Visual correction | 27.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 5.0 | transcription | SOCIAL WORKER REQUIRMENT. | SOCIAL WORKER REQUIREMENT. | transcription typo 'REQUIRMENT' |
| Visual correction | 8.0 | transcription | FOR INDIGENCY/SOCIAL WORKER REQUIRMENT | FOR INDIGENCY/SOCIAL WORKER REQUIREMENT | transcription typo 'REQUIRMENT' |
| Visual correction | 4.0 | transcription | No. 6B Tiburcio Extension, Brangay Krus Na Ligas, Quezon City | No. 6B Tiburcio Extension, Barangay Krus Na Ligas, Quezon City | transcription typo 'Brangay' |
| Addition | 32.0 | added box | — | date_issue / FORM_SECTION @ 1020, 2390, 500, 70 “19th day of January 2026” | printed issue date was not annotated |

### ind_a_026.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 15.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 21.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 13.0 | label_name | patient_name | first_name | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate |
| Name split | 13.0 | bbox [x,y,w,h] | 356, 411, 515, 75 | 356, 411, 204, 75 | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate |
| Name split | 13.0 | transcription | NORE ANTENIERO | NORE | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate |
| Name split | 22.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 565, 411, 306, 75 “ANTENIERO” | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate |
| Name split | 14.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Name split | 22.0 | bbox [x,y,w,h] | 565, 411, 306, 75 | 565, 411, 335, 75 | patient_name split into name components (requested); position refined after visual check |
| Visual correction | 15.0 | label_name | barangay_seal | logo | 'City of Las Pinas' city seal; the barangay emblem (Talon Dos) is box 12 |
| Visual correction | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 14.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | 'ELENTORIO' on the sticky note is handwritten |
| Visual correction | 9.0 | transcription | Punong Barnagay Talon Dos, | Punong Barangay Talon Dos, | transcription typo 'Barnagay' |
| Visual correction | 8.0 | transcription | FINANCIAL/MEDICAL ASSSISTANCE | FINANCIAL/MEDICAL ASSISTANCE | transcription typo 'ASSSISTANCE' |
| Addition | 23.0 | added box | — | date_issue / FORM_SECTION @ 905, 2225, 555, 75 “07th day of March 2025” | printed issue date was not annotated |

### ind_a_027.jpeg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 16.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 21.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 30.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 32.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 34.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 36.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 38.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 14.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate; name is handwritten |
| Name split | 14.0 | label_name | patient_name | first_name | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate; name is handwritten |
| Name split | 14.0 | bbox [x,y,w,h] | 198, 328, 362, 80 | 198, 328, 152, 80 | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate; name is handwritten |
| Name split | 14.0 | transcription | ROGEL PIOL | ROGEL | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate; name is handwritten |
| Name split | 42.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 352, 328, 208, 80 “PIOL” | patient_name split into name components (requested); order confirmed by first_name/middle_name/surname boxes on the same certificate; name is handwritten |
| Name split | 15.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | patient_name split into name components (requested); name is handwritten |
| Name split | 15.0 | label_name | patient_name | surname | patient_name split into name components (requested); box contains a single name component |
| Name split | 14.0 | bbox [x,y,w,h] | 198, 328, 152, 80 | 198, 328, 170, 80 | patient_name split into name components (requested); position refined after visual check |
| Name split | 42.0 | bbox [x,y,w,h] | 352, 328, 208, 80 | 380, 328, 180, 80 | patient_name split into name components (requested); position refined after visual check |
| Repair | 13.0 | removed box | patient_name HANDWRITTEN_ENTRY [520.0,312.0,10.0,7.0] '' | — | zero-area box (10x7 px) on a pen stroke with no text; not a name |
| Visual correction | 16.0 | label_name | barangay_seal | logo | 'Lungsod Quezon' city seal; the barangay emblem (San Jose) is box 17 |
| Visual correction | 16.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 8.0 | transcription | Quezon Cuty | Quezon City. | transcription typo 'Cuty' |
| Visual correction | 39.0 | transcription | #14 Tendido Streel.,San Jose | #14 Tendido Street.,San Jose | transcription typo 'Streel.' |
| Addition | 43.0 | added box | — | document_number / FORM_SECTION @ 1984, 1108, 625, 70 “BSJIC NO. 0199 A S- 2025” | printed certificate number was not annotated |

### ind_a_028.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 17.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'A.' is a single initial |
| Visual correction | 8.0 | label_name | middle_name | middle_initial | 'A.' is a single initial |
| Addition | 18.0 | added box | — | date_issue / FORM_SECTION @ 715, 1985, 815, 75 “16th day of JUNE, 2026” | issue date on the 'Given this' line was not annotated |

### ind_a_029.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 10.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 12.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 8.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 10.0 | label_name | barangay_seal | logo | 'Lungsod Quezon' city seal; the barangay emblem (Tandang Sora) is box 9 |
| Visual correction | 10.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 994, 725, 767, 73 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 134, 658, 422, 51 “HON. MARLOU C. ULANDAY” | Punong Barangay name in the sidebar was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 227, 703, 238, 51 “Punong Barangay” | position under the sidebar name was not annotated |

### ind_a_030.jpg

Mechanical: relative_path corrected on 40 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 15.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 16.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 3.0 | label_name | middle_name | middle_initial | 'V.' is a single initial |
| Visual correction | 16.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal, not the barangay's seal |
| Visual correction | 16.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_031.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 12.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 14.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1184, 2110, 511, 72 | 1184, 2110, 216, 72 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | Juanito L. Badillo | Juanito | patient_name split into name components (requested) |
| Name split | 16.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1402, 2110, 66, 72 “L.” | patient_name split into name components (requested) |
| Name split | 17.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1470, 2110, 225, 72 “Badillo” | patient_name split into name components (requested) |
| Name split | 15.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 15.0 | bbox [x,y,w,h] | 1104, 1515, 511, 72 | 1104, 1515, 206, 72 | patient_name split into name components (requested) |
| Name split | 15.0 | transcription | Juanito L. Badillo | Juanito | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1315, 1515, 85, 72 “L.” | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1405, 1515, 210, 72 “Badillo” | patient_name split into name components (requested) |
| Visual correction | 3.0 | transcription | Brgy. Palsara, Balete,Batangas. | Brgy. Palsara, Balete, | box covers only the first line; 'Batangas.' is box 4 |

### ind_a_032.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 10.0 | transcription | barngay san juan, cainta rizal | Barangay San Juan, Cainta, Rizal. | transcription typo 'barngay' and wrong case |
| Visual correction | 4.0 | transcription | No. 4513 Galaxy St., Barangay San juan, Cainta, Rizal | No. 4513 Galaxy St., Barangay San Juan, Cainta, Rizal. | transcription case 'San juan' |
| Visual correction | 13.0 | bbox [x,y,w,h] | 1543, 1725, 355, 92 | 1543, 1725, 185, 92 | patient name split: box now covers 'ALVIN' only |
| Visual correction | 13.0 | transcription | ALVIN PICO | ALVIN | patient name split into components |
| Visual correction | 19.0 | added box | — | middle_name / FORM_SECTION @ 1735, 1725, 163, 92 “PICO” | patient name split into components |

### ind_a_033.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 17.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 22.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 17.0 | label_name | barangay_seal | logo | 'City of Pasay' city seal; the barangay emblem (Barangay 182) is box 16 |
| Visual correction | 17.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 23.0 | added box | — | document_number / FORM_SECTION @ 1602, 775, 567, 55 “Control No. 182-19-25-1307” | printed control number was not annotated |

### ind_a_034.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 13.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 13.0 | label_name | barangay_seal | logo | 'Pamahalaang Bayan ng Binangonan' municipal seal; the barangay emblem (Pilapila) is box 12 |
| Visual correction | 13.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'P.' is a single initial |

### ind_a_035.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 13.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 14.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 15.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 14.0 | label_name | barangay_seal | logo | 'Municipality of Balete' seal in the MSWDO letterhead, not a barangay seal |
| Visual correction | 14.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'P.' is a single initial |
| Visual correction | 3.0 | transcription | ATEINZA | ATIENZA | transcription typo 'ATEINZA' |

### ind_a_036.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 15.0 | label_name | picture | barangay_seal | 'Barangay Cupang, Antipolo City' emblem; 'picture' is for the applicant's photo |
| Visual correction | 15.0 | box_type | LOGO | STAMP_OR_SEAL | follows relabel to barangay_seal |
| Visual correction | 15.0 | transcription | 0 <rana AIJ ) QuDS | (empty) | OCR noise in a non-text box |
| Visual correction | 16.0 | label_name | picture | logo | 'City of Antipolo' city seal, not an applicant photo |
| Visual correction | 16.0 | transcription | 0 QLppbY? ENTTP 6 1 9 | (empty) | OCR noise in a non-text box |
| Visual correction | 17.0 | label_name | picture | document_title | box holds the printed title 'CERTIFICATE OF INDIGENCY' |
| Visual correction | 17.0 | box_type | LOGO | FORM_SECTION | follows relabel to document_title |
| Visual correction | 3.0 | label_name | middle_name | middle_initial | 'B.' is a single initial |
| Visual correction | 9.0 | transcription | 2nd of JULY 2026 | 2nd day of JULY 2026 | transcription dropped 'day' |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 1020, 2360, 830, 65 “HON. PETER ARNOLD S. PAPEL JR.” | printed signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 1187, 2421, 369, 71 “Punong Barangay” | signatory position was not annotated |

### ind_a_037.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 13.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 14.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 15.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 3.0 | label_name | middle_name | middle_initial | the box holds the initial 'L.' |
| Visual correction | 3.0 | transcription | julian | L. | transcription 'julian' does not match the printed 'L.' |
| Visual correction | 15.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal; the barangay emblem (Pasadena) is box 16 |
| Visual correction | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_038.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 14.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 15.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 16.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 3.0 | label_name | middle_name | middle_initial | 'L.' is a single initial |
| Visual correction | 4.0 | transcription | 60 years of age | 50 years of age, | transcription '60' does not match the printed '50' |
| Visual correction | 15.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal; the barangay emblem (Pasadena) is box 17 |
| Visual correction | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_039.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 7.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 8.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 12.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 14.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 6.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 17.0 | label_name | patient_name | first_name | patient_name split into name components (requested); suffix 'JR.' kept with the surname |
| Name split | 17.0 | bbox [x,y,w,h] | 997, 1425, 724, 78 | 997, 1425, 151, 78 | patient_name split into name components (requested); suffix 'JR.' kept with the surname |
| Name split | 17.0 | transcription | JULIAN T. BONAGUA JR. | JULIAN | patient_name split into name components (requested); suffix 'JR.' kept with the surname |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1150, 1425, 57, 78 “T.” | patient_name split into name components (requested); suffix 'JR.' kept with the surname |
| Name split | 19.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1209, 1425, 512, 78 “BONAGUA JR.” | patient_name split into name components (requested); suffix 'JR.' kept with the surname |
| Name split | 17.0 | bbox [x,y,w,h] | 997, 1425, 151, 78 | 997, 1425, 218, 78 | patient_name split into name components (requested); position refined after visual check |
| Name split | 18.0 | bbox [x,y,w,h] | 1150, 1425, 57, 78 | 1218, 1425, 64, 78 | patient_name split into name components (requested); position refined after visual check |
| Name split | 19.0 | bbox [x,y,w,h] | 1209, 1425, 512, 78 | 1284, 1425, 437, 78 | patient_name split into name components (requested); position refined after visual check |
| Visual correction | 9.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | the title is printed, not handwritten |
| Visual correction | 10.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | the title is printed, not handwritten |
| Visual correction | 10.0 | transcription | INNDGENCY | INDIGENCY | transcription typo 'INNDGENCY' |
| Visual correction | 12.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal; the barangay emblem (Batis) is box 11 |
| Visual correction | 12.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_040.jpg

Mechanical: relative_path corrected on 40 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 17.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 17.0 | label_name | barangay_seal | logo | 'Lungsod Quezon' city seal; the barangay emblem (San Bartolome) is box 16 |
| Visual correction | 17.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_041.jpg

Mechanical: relative_path corrected on 34 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 14.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 17.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 14.0 | label_name | barangay_seal | logo | 'Lungsod ng Imus' city seal; the barangay emblem (Alapan II-A) is box 13 |
| Visual correction | 14.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_042.jpg

Mechanical: relative_path corrected on 34 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 15.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 17.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 15.0 | label_name | barangay_seal | logo | 'City of Taguig' city seal; the barangay emblem (North Signal Village) is box 13 |
| Visual correction | 15.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'N.' is a single initial |
| Visual correction | 7.0 | label_name | middle_name | middle_initial | 'N.' is a single initial |
| Visual correction | 4.0 | transcription | 7th street, north signal village, taguig city | 7th Street, North Signal Village, Taguig City, | transcription case did not match the printed text |
| Addition | 18.0 | added box | — | document_number / FORM_SECTION @ 816, 1248, 471, 53 “Control No. 25-10-31525” | printed control number was not annotated |

### ind_a_043.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'C.' is a single initial |
| Visual correction | 7.0 | label_name | middle_name | middle_initial | 'C.' is a single initial |

### ind_a_044.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 18.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 18.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 18.0 | label_name | barangay_seal | logo | 'Lungsod ng San Jose del Monte' city seal; the barangay emblem (Muzon South) is box 17 |
| Visual correction | 18.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 7.0 | removed box | purpose FORM_SECTION [1129.0,1443.0,686.0,11.0] '' | — | empty 11-px-tall sliver on the blank line above box 8; holds no text |
| Visual correction | 5.0 | transcription | B6 L8 P1 P200 | B6 L8 S8 P1 P2000 | transcription dropped 'S8' and a digit of 'P2000' |
| Visual correction | 10.0 | transcription | barangay chairmain, barangay muzon south, city of ssan jose del monte, bulacan | Barangay Chairman, Barangay Muzon South, City of San Jose del Monte, Bulacan. | transcription typos 'chairmain', 'ssan' and wrong case |
| Visual correction | 13.0 | transcription | brgy. Muzon south | Brgy. Muzon South | transcription case |

### ind_a_045.jpg

Mechanical: relative_path corrected on 42 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 21.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 20.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 21.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 21.0 | label_name | barangay_seal | logo | 'City of Antipolo' city seal; the barangay emblem (Cupang) is box 20 |
| Visual correction | 21.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_046.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 14.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Name split | 1.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 1.0 | bbox [x,y,w,h] | 1139, 2054, 493, 76 | 1139, 2054, 151, 76 | patient_name split into name components (requested) |
| Name split | 1.0 | transcription | CELSO M. KATIGBAK | CELSO | patient_name split into name components (requested) |
| Name split | 18.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1292, 2054, 80, 76 “M.” | patient_name split into name components (requested) |
| Name split | 19.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1375, 2054, 257, 76 “KATIGBAK” | patient_name split into name components (requested) |
| Name split | 17.0 | label_name | patient_name | first_name | patient_name split into name components (requested) |
| Name split | 17.0 | bbox [x,y,w,h] | 887, 1474, 626, 76 | 887, 1474, 213, 76 | patient_name split into name components (requested) |
| Name split | 17.0 | transcription | CELSO M. KATIGBAK | CELSO | patient_name split into name components (requested) |
| Name split | 20.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 1130, 1474, 115, 76 “M.” | patient_name split into name components (requested) |
| Name split | 21.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 1255, 1474, 258, 76 “KATIGBAK” | patient_name split into name components (requested) |

### ind_a_047.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 10.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 12.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 13.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 16.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 9.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 12.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal; the barangay emblem (Pedro Cruz) is box 11 |
| Visual correction | 12.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Visual correction | 3.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | 'NO. 1 J. BASA ST.' is typed, not handwritten |
| Addition | 19.0 | added box | — | date_issue / FORM_SECTION @ 905, 1859, 560, 55 “4TH day of FEBRUARY 2026” | printed issue date was not annotated |

### ind_a_048.jpg

Mechanical: relative_path corrected on 46 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 21.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 21.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 22.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 21.0 | label_name | barangay_seal | logo | 'Lungsod Quezon' city seal; the barangay emblem (Quirino 2C) is box 22 |
| Visual correction | 21.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 24.0 | added box | — | picture / FORM_SECTION @ 307, 1760, 384, 400 | applicant photo was not annotated |
| Addition | 25.0 | added box | — | document_number / FORM_SECTION @ 1341, 2320, 495, 47 “Reference/Control No.: 2026-08” | printed control number was not annotated |

### ind_a_049.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 10.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Remap classes | 11.0 | label_name | document_logo | logo | alias: 'logo' is the official class (approved) |
| Remap classes | 14.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 10.0 | label_name | barangay_seal | logo | 'Municipality of Balete' seal in the MSWDO letterhead, not a barangay seal |
| Visual correction | 10.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |

### ind_a_050.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 18.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 20.0 | label_name | signatory_title | designation | alias: official's title (e.g. 'Punong Barangay', 'Brgy Kagawad'); 'designation' is the official class |
| Remap classes | 23.0 | label_name | official_seal | barangay_seal | alias: the official seal on a barangay indigency certificate is the barangay seal |
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 22.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Box types | 23.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Visual correction | 23.0 | label_name | barangay_seal | logo | 'Dakilang Lungsod ng San Juan' city seal; the barangay emblem (Salapan) is box 22 |
| Visual correction | 23.0 | box_type | STAMP_OR_SEAL | LOGO | follows relabel to logo |
| Addition | 24.0 | added box | — | address / FORM_SECTION @ 469, 1694, 1145, 51 “BARANGAY SALAPAN, SAN JUAN CITY, METRO MANILA” | second address line was not annotated |

### ind_a_051.jpg

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 5.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 8.0 | label_name | middle_name | middle_initial | 'O.' is a single initial |
| Visual correction | 3.0 | transcription | 1065 Cristobal St., Sampaloc, Manila. | 1065 Cristobal St., Sampaloc, | box covers only the first line; 'Manila.' is box 4 |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 221, 217, 380, 36 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 528, 848, 262, 28 “HON. ROLANDO T. PEREZ” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 527, 884, 219, 26 “PUNONG BARANGAY” | signatory position was not annotated |
| Addition | 15.0 | added box | — | logo / LOGO @ 388, 5, 72, 67 | City of Manila seal at the top of the letterhead was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 192, 91, 76, 67 | barangay emblem in the letterhead was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 573, 91, 69, 62 | Bagong Pilipinas logo in the letterhead was not annotated |
| Addition | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 35, 22, 88, 37 “ALBERTO” | handwritten name on the sticky note was not annotated |
| Addition | 19.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 124, 22, 22, 37 “M.” | handwritten name on the sticky note was not annotated (the sticky reads 'M.', the printed text reads 'O.') |
| Addition | 20.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 94, 58, 80, 32 “DIZON” | handwritten name on the sticky note was not annotated |

### ind_a_052.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 9.0 | label_name | family_member_1_name | family_member_name | alias of the official class 'family_member_name' |
| Remap classes | 10.0 | label_name | family_member_1_rel | relationship | alias of the official class 'relationship' |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 1.0 | label_name | middle_name | first_name | 'MA. ANTONETTE' is the given name |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'M.' is a single initial |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 366, 225, 299, 38 “BARANGAY CERTIFICATE OF” | printed title (line 1) was not annotated |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 453, 253, 123, 30 “INDIGENCY” | printed title (line 2) was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 434, 756, 254, 26 “ARCH'T. RICARDO S. LICUP, JR.” | printed signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 478, 779, 165, 22 “PUNONG BARANGAY” | signatory position was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 38, 212, 226, 28 “ARCH. RICARDO S. LICUP JR.” | Punong Barangay name in the sidebar was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 94, 233, 115, 19 “BARANGAY CAPTAIN” | position under the sidebar name was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 610, 85, 112, 73 | 'ONE CAINTA' logo in the letterhead was not annotated |
| Addition | 19.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 65, 95, 102, 58 | barangay emblem (partly under the sticky note) was not annotated |
| Addition | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 31, 35, 135, 30 “MA. ANTONETTE” | handwritten name on the sticky note was not annotated |
| Addition | 21.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 168, 35, 22, 30 “M.” | handwritten name on the sticky note was not annotated |
| Addition | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 65, 63, 94, 32 “CASTILLO” | handwritten name on the sticky note was not annotated |

### ind_a_053.jpg

Mechanical: document_category corrected on 26 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 1.0 | label_name | middle_name | middle_initial | 'B.' is a single initial |
| Visual correction | 7.0 | transcription | Barangay barangka Drive | Barangay Barangka Drive | transcription case 'barangka' |
| Visual correction | 10.0 | transcription | BArangay ID No: 2026612551 | Barangay ID No: 2026612551 | transcription case 'BArangay' |
| Addition | 14.0 | added box | — | document_title / FORM_SECTION @ 2006, 2152, 2800, 212 “CERTIFICATION OF INDIGENCY” | printed title was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 4220, 6470, 1420, 180 “Darwin A. Fernandez” | printed signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 4400, 6650, 1080, 140 “Barangay Chairman” | signatory position was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 2004, 6220, 970, 173 “HON. JAMES T. HUGO” | second signatory name (stamped) was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 2030, 6390, 920, 110 “BARANGAY KAGAWAD” | second signatory position was not annotated |
| Addition | 19.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 1209, 760, 740, 760 | Barangay Barangka Drive emblem in the letterhead was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 4838, 815, 746, 788 | 'City of Mandaluyong' city seal in the letterhead was not annotated |

### ind_a_054.jpg

Mechanical: document_category corrected on 20 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 3.0 | transcription | LIDAYANG | LINDAYAG | transcription 'LIDAYANG' does not match the printed 'LINDAYAG' |
| Visual correction | 5.0 | transcription | MAY 20, 1958 | MAY 20, 1985 | transcription '1958' does not match the printed '1985' |
| Visual correction | 7.0 | transcription | INDEIGENCY FOR MEDICAL ASSISTANCE | INDIGENCY FOR MEDICAL ASSISTANCE | transcription typo 'INDEIGENCY' |
| Addition | 11.0 | added box | — | document_title / FORM_SECTION @ 780, 465, 865, 85 “BARANGAY CLEARANCE” | printed title was not annotated |
| Addition | 12.0 | added box | — | document_number / FORM_SECTION @ 1830, 610, 400, 55 “Clearance No. 6560” | printed clearance number was not annotated |
| Addition | 13.0 | added box | — | date_issue / FORM_SECTION @ 1830, 665, 400, 55 “Date: April 24, 2025” | printed issue date was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 1095, 2785, 485, 60 “HON. JOSE T. CABRAL” | printed signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 1150, 2855, 390, 60 “Punong Barangay” | signatory position was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 355, 185, 420, 415 | 'Pamahalaang Barangay ng Lingunan' emblem was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 1680, 325, 540, 125 | 'Tuloy Progreso / Bagong Lingunan' logo was not annotated |

### ind_a_055.jpg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 1.0 | label_name | middle_name | middle_initial | 'M.' is a single initial |
| Visual correction | 9.0 | label_name | total_family_income | source_of_income | 'kabilang sa isang mahirap na pamilya' (belongs to a poor family) is the indigency statement, not a family income figure |
| Visual correction | 9.0 | transcription | kabilang sa isang mahira[ na pamilya | kabilang sa isang mahirap na pamilya | transcription typo 'mahira[' |
| Visual correction | 10.0 | transcription | ika-25 ng sept, 2025 | ika- 11 ng Marso, 2025 | transcription 'ika-25 ng sept, 2025' does not match the printed date |
| Visual correction | 3.0 | transcription | MANSION, BRGY.81 ZONE 10 PASAY CITY. | MANSION, BRGY.81 PASAY CITY, | transcription did not match the printed text |
| Visual correction | 4.0 | transcription | MEDICAL ASSISTANCE. | FINANCIAL/MEDICAL ASSISTANCE. | transcription dropped 'FINANCIAL/' |
| Visual correction | 15.0 | transcription | bilang: 2025-00105 | Bilang: 2025-00105 | transcription case |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 1059, 890, 1104, 82 “SERTIPIKASYON NG KAHIRAPAN” | printed title was not annotated |
| Addition | 17.0 | added box | — | date_issue / FORM_SECTION @ 1830, 1082, 409, 58 “Petsa Marso 11, 2025” | printed date at the top was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 1608, 2633, 633, 56 “KGG. CHERRY P. PINEDA” | printed signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 1759, 2704, 363, 51 “Punong Barangay” | signatory position was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 358, 1151, 483, 52 “Kgg. CHERRY P. PINEDA” | Punong Barangay name in the sidebar was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 441, 1205, 316, 53 “Punong Barangay” | position under the sidebar name was not annotated |
| Addition | 22.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 316, 253, 347, 367 | Barangay 81 emblem (partly under the sticky note) was not annotated |
| Addition | 23.0 | added box | — | logo / LOGO @ 1873, 253, 335, 334 | 'Lungsod ng Pasay' city seal was not annotated |
| Addition | 24.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 222, 145, 290, 65 “BERNARDO” | handwritten name on the sticky note was not annotated |
| Addition | 25.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 520, 145, 75, 65 “M.” | handwritten name on the sticky note was not annotated |
| Addition | 26.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 240, 205, 370, 70 “PATULANDONG” | handwritten name on the sticky note was not annotated |

### ind_a_056.jpeg

Mechanical: document_category corrected on 26 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Repair | 11.0 | removed box | purpose FORM_SECTION [1154.0,9287.0,599.0,5.0] 'Medical Assistance' | — | degenerate box: 5 px tall and entirely outside the 6604x8640 image (y=9287) |
| Repair | 12.0 | removed box | barangay_seal STAMP_OR_SEAL [992.0,10555.0,788.0,5.0] '' | — | degenerate box: 5 px tall and entirely outside the 6604x8640 image (y=10555) |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'Q.' is a single initial |
| Visual correction | 8.0 | transcription | 18th day of june 2025 | 18th day of June 2025, | transcription case 'june' |
| Addition | 14.0 | added box | — | document_title / FORM_SECTION @ 2167, 1225, 3507, 334 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 4206, 5160, 1712, 161 “Hon. MEDARDO E. CABUBAS JR.” | printed signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 4469, 5325, 1166, 169 “Barangay Chairperson” | signatory position was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 4200, 4400, 1300, 150 “Hon. JESSICA M. GALOY” | second signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 4440, 4555, 1030, 140 “Barangay Kagawad” | second signatory position was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 447, 2599, 782, 315 “MEDARDO E. CABUBAS JR.” | Punong Barangay name in the sidebar (two lines) was not annotated |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 447, 2929, 801, 126 “Punong Barangay” | position under the sidebar name was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 580, 480, 1500, 600 | 'Innovative Community' logo was not annotated |
| Addition | 22.0 | added box | — | logo / LOGO @ 5169, 173, 809, 760 | 'Dakilang Lungsod ng San Juan' city seal was not annotated |

### ind_a_057.jpeg

Mechanical: document_category corrected on 36 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 17.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 8.0 | label_name | issuing_authority | date_issue | box holds the issuance date '14TH day JULY 2025', not an issuing authority |
| Visual correction | 8.0 | transcription | 14th dayt JULY 2025 | 14TH day JULY 2025 | transcription typo 'dayt' |
| Visual correction | 16.0 | label_name | purpose | source_of_income | 'included among the INDIGENT FAMILY' is the indigency statement, not a purpose |
| Addition | 19.0 | added box | — | document_title / FORM_SECTION @ 2061, 2093, 2926, 286 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 3300, 5560, 1360, 140 “HON. ESTER S. MARASIGAN” | printed signatory name was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 3463, 5682, 1131, 197 “BARANGAY CAPTAIN” | signatory position was not annotated |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 848, 2505, 1162, 130 “HON. ESTER S. MARASIGAN” | Punong Barangay name in the sidebar was not annotated |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 1013, 2619, 844, 98 “PUNONG BARANGAY” | position under the sidebar name was not annotated |
| Addition | 24.0 | added box | — | logo / LOGO @ 1555, 1071, 691, 553 | Bagong Pilipinas logo was not annotated |
| Addition | 25.0 | added box | — | logo / LOGO @ 967, 1106, 450, 380 | small emblem at the left of the letterhead was not annotated |
| Addition | 26.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 4976, 864, 829, 864 | Barangay Mendez Crossing West emblem was not annotated |

### ind_a_058.jpeg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 8.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 1920, 1904, 2839, 354 “CERTIFICATION” | printed title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 3840, 5240, 1650, 160 “MARIAN D. OLAVIDEZ” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 4280, 5420, 590, 140 “LAOO III” | signatory position was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 870, 6270, 1590, 170 “ROMMEL T. AGUILAR” | second signatory name was not annotated |
| Addition | 16.0 | added box | — | document_number / FORM_SECTION @ 1515, 6440, 1041, 216 “RTA-2505-177” | printed control number was not annotated |
| Addition | 17.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 4420, 560, 2100, 200 “PROOF NA NANINIRAHAN” | handwritten sticky-note remark was not annotated |
| Addition | 18.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 4690, 770, 1000, 200 “LANG SIYA” | handwritten sticky-note remark was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 2433, 173, 553, 518 | Bagong Pilipinas logo was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 2985, 138, 623, 588 | San Juan city seal was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 3624, 138, 592, 553 | 'Makabagong San Juan' emblem was not annotated |

### ind_a_059.jpeg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'A.' is a single initial |
| Visual correction | 5.0 | transcription | Assistance purpose onl;y | Assistance purpose only. | transcription typo 'onl;y' |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 2222, 2466, 2160, 196 “CERTIFICATION” | printed title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 3630, 5650, 2140, 150 “ANGELA MICHELLE D. PUNZALAN” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 4170, 5804, 1194, 189 “Licensing Officer II” | signatory position was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 790, 6830, 1160, 150 “RHIA O. MANGILA” | second signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 790, 6990, 1430, 155 “Asst. Department Head” | second signatory position was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 2958, 311, 705, 622 | San Juan city seal was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 691, 7498, 449, 519 | BPLO office emblem was not annotated |
| Addition | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 3905, 933, 1002, 207 “SUPPORTIVE” | handwritten sticky-note remark was not annotated |

### ind_a_060.jpeg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 2.0 | label_name | middle_name | middle_initial | 'A.' is a single initial |
| Visual correction | 8.0 | transcription | 21 st DAY PF MAY 2026 | 21st DAY OF MAY 2026 | transcription typo 'PF' |
| Visual correction | 5.0 | bbox [x,y,w,h] | 3091, 2684, 883, 125 | 3190, 2200, 810, 120 | box sat on blank space below the text; moved onto the printed 'LOW INCOME' |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 1583, 1222, 2993, 215 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 3495, 5140, 1410, 135 “HON. ALVIN G. ALONZO” | printed signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 3830, 5275, 880, 130 “Punong Barangay” | signatory position was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 1015, 5150, 1300, 140 “KAG. LEO C. JIMENEZ” | second signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 1195, 5280, 830, 140 “Officer of the Day” | second signatory position was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 1150, 3880, 1090, 130 “Ma. Cristina R. Aquino” | certifying officer name was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 1247, 4004, 876, 139 “Barangay Secretary” | certifying officer position was not annotated |
| Addition | 22.0 | added box | — | logo / LOGO @ 866, 335, 610, 458 | Bagong Pilipinas logo was not annotated |
| Addition | 23.0 | added box | — | logo / LOGO @ 1634, 274, 561, 488 | San Juan city seal was not annotated |
| Addition | 24.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 3841, 274, 610, 488 | Barangay Balong Bato emblem was not annotated |
| Addition | 25.0 | added box | — | logo / LOGO @ 4524, 305, 586, 427 | 'Makabagong San Juan' emblem was not annotated |

### ind_a_061.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 965, 712, 1220, 72 “BARANGAY RESIDENCY AND” | printed title (line 1) was not annotated |
| Addition | 14.0 | added box | — | document_title / FORM_SECTION @ 1325, 805, 495, 72 “INDIGENCY” | printed title (line 2) was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 1550, 2425, 555, 70 “DINO C. GENESTON” | printed signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 1635, 2495, 375, 65 “Punong Barangay” | signatory position was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 970, 2905, 495, 65 “RICARDO M. TUBOG” | second signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 1090, 2965, 230, 62 “KAGAWAD” | second signatory position was not annotated |
| Addition | 19.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 335, 866, 615, 433 “ZKA 4/23 Sa ngayon, nasa friend's house siya. kindly see my assessment for your reference. thank you” | handwritten sticky-note remark was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 112, 196, 237, 237 | Bagong Pilipinas logo was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 391, 154, 237, 237 | 'Makabagong San Juan' emblem was not annotated |
| Addition | 22.0 | added box | — | logo / LOGO @ 1754, 126, 263, 287 | San Juan city seal was not annotated |
| Addition | 23.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 2053, 154, 265, 251 | Barangay Batis emblem was not annotated |

### ind_a_062.jpg

Mechanical: document_category corrected on 32 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 4.0 | transcription | #11 Catherine St. Sta. Teresita Vill., Malanday, Marikina Cuty. | #11 Catherine | box covers only '#11 Catherine'; the rest of the address is box 5 |
| Visual correction | 9.0 | label_name | purpose | source_of_income | 'belongs to indigent families' is the indigency statement, not a purpose |
| Visual correction | 10.0 | label_name | purpose | source_of_income | 'belongs to indigent families' is the indigency statement, not a purpose |
| Addition | 17.0 | added box | — | document_title / FORM_SECTION @ 443, 505, 513, 36 “CERTIFICATE OF INDIGENT” | printed title was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 225, 1345, 355, 42 “MARK JAMES P. ALFONSO” | printed signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 225, 1383, 250, 38 “Punong Barangay” | signatory position was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 556, 1600, 276, 26 “MARK JAMES P. ALFONSO” | Punong Barangay name in the footer was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 631, 1625, 125, 24 “Punong Barangay” | position under the footer name was not annotated |
| Addition | 22.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 68, 60, 212, 205 | Barangay Malanday emblem was not annotated |
| Addition | 23.0 | added box | — | logo / LOGO @ 1091, 87, 142, 133 | 'Lungsod ng Marikina' city seal was not annotated |
| Addition | 24.0 | added box | — | logo / LOGO @ 1250, 102, 100, 111 | Bagong Pilipinas logo was not annotated |

### ind_a_063.jpeg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 922, 1959, 3653, 244 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 2600, 7160, 2380, 150 “FRANZ JULIUS "ERAP" B. SANCHEZ” | printed signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 3240, 7315, 1110, 145 “Punong Barangay” | signatory position was not annotated |
| Addition | 19.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 170, 340, 595, 600 | Barangay San Joaquin emblem was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 4686, 359, 601, 678 | 'Lungsod ng Pasig' city seal was not annotated |

### ind_a_064.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 3.0 | transcription | (empty) | 49 years old | transcription was empty |
| Visual correction | 4.0 | transcription | (empty) | Barangay Pury, | transcription was empty |
| Visual correction | 7.0 | transcription | (empty) | 21st day of March 2025. | transcription was empty |
| Visual correction | 12.0 | transcription | (empty) | CUENCA | transcription was empty |
| Visual correction | 12.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | 'CUENCA' is printed, not handwritten |
| Visual correction | 8.0 | transcription | Municipal Socail Welfare and Development Office | Municipal Social Welfare and Development Office | transcription typo 'Socail' |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 742, 667, 1074, 147 “CERTIFICATION” | printed title was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 420, 1935, 610, 65 “GENEVEVE G. GOSALES” | printed signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 420, 1990, 190, 55 “MSWDO” | signatory position was not annotated |
| Addition | 16.0 | added box | — | license_no / FORM_SECTION @ 420, 2040, 640, 65 “License No. 0032957.10/16/2025” | signatory license number was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 801, 242, 204, 179 | Bagong Pilipinas logo was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 1138, 217, 212, 217 | municipal seal in the MSWDO letterhead was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 1485, 191, 209, 217 | office emblem in the MSWDO letterhead was not annotated |
| Addition | 20.0 | added box | — | remarks / HANDWRITTEN_ENTRY @ 2013, 465, 440, 265 “MSWDO certificate of Indigency” | handwritten remark was not annotated |

### ind_a_065.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 1232, 876, 698, 69 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 1765, 2410, 395, 58 “ANGELITO D. ARIAS” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 1770, 2465, 365, 55 “Barangay Chairman” | signatory position was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 1775, 2060, 320, 55 “ADAN D. MITRA” | preparing officer name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 1775, 2112, 365, 55 “Barangay Secretary” | preparing officer position was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 885, 329, 290, 303 | 'San Antonio, Quezon' municipal seal was not annotated |
| Addition | 18.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 1959, 329, 291, 290 | Barangay Pury emblem was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 281, 607, 372, 58 “ANGELITO D. ARIAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 277, 653, 373, 58 “Barangay Chairman” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 175, 922, 375, 53 “AMPARO M. GARCIA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 22.0 | added box | — | designation / FORM_SECTION @ 178, 996, 364, 43 “Committee on Health” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 178, 1062, 333, 44 “VAWC Desk Officer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 180, 1200, 466, 43 “KIM PATRICK D. ATIENZA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 25.0 | added box | — | designation / FORM_SECTION @ 178, 1265, 445, 52 “Committee on Agriculture” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 180, 1401, 449, 43 “MICHAEL O. DE GUZMAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 178, 1470, 494, 38 “Committee on Peace & Order” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 178, 1600, 418, 44 “LIBRADA M. DE ALDAY” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 29.0 | added box | — | designation / FORM_SECTION @ 178, 1671, 433, 44 “Solid Waste Management” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 178, 1799, 362, 48 “GRACE C. MENDOZA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 31.0 | added box | — | designation / FORM_SECTION @ 178, 1870, 474, 40 “Comm. on Good Governance” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 175, 2002, 347, 46 “IRENE E. CASTILLO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 33.0 | added box | — | designation / FORM_SECTION @ 176, 2069, 506, 52 “Committee on Appropriations” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 34.0 | added box | — | designation / FORM_SECTION @ 178, 2137, 413, 43 “Committee on Education” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 175, 2275, 432, 43 “MICHAEL M. DE CASTRO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 175, 2344, 468, 43 “Committee on Public Works” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 37.0 | added box | — | designation / FORM_SECTION @ 172, 2413, 497, 43 “Committee on Senior Citizens” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 38.0 | added box | — | signatory_name / FORM_SECTION @ 165, 2525, 497, 51 “JAN ALEXIA R. HERNANDEZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 39.0 | added box | — | designation / FORM_SECTION @ 169, 2572, 501, 52 “Committee on Youth & Sports” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 40.0 | added box | — | signatory_name / FORM_SECTION @ 307, 2711, 284, 43 “ADAN D. MITRA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 41.0 | added box | — | designation / FORM_SECTION @ 280, 2754, 336, 56 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 42.0 | added box | — | signatory_name / FORM_SECTION @ 199, 2888, 494, 52 “NONA PAMELA G. ALILIRAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |
| Addition | 43.0 | added box | — | designation / FORM_SECTION @ 274, 2935, 342, 55 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_018) |

### ind_a_066.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 5.0 | transcription | JILUKROSA ST. | VILLAROSA ST. | transcription 'JILUKROSA' (same handwritten street as ind_a_019) |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 144, 254, 377, 41 “BARANGAY INDIGENCY” | printed title was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 320, 606, 215, 22 “MA. ASUNCION C. HALAGAO III” | printed signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 377, 623, 95, 18 “Punong Barangay” | signatory position was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 320, 677, 218, 21 “MIGUEL FRANCISCOIS C. VILLAROSA” | second signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 383, 693, 85, 17 “Kagawad on Duty” | second signatory position was not annotated |
| Addition | 20.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 276, 73, 58, 57 | Barangay Cuatro emblem was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 334, 76, 59, 55 | 'Mamburao' municipal seal was not annotated |
| Addition | 22.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 34, 30, 37, 24 “JOEL” | handwritten name at the top was not annotated |
| Addition | 23.0 | added box | — | middle_initial / HANDWRITTEN_ENTRY @ 83, 30, 15, 24 “L.” | handwritten name at the top was not annotated |
| Addition | 24.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 105, 30, 60, 24 “LIGAYA” | handwritten name at the top was not annotated |

### ind_a_067.jpeg

Mechanical: document_category corrected on 18 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 10.0 | added box | — | document_title / FORM_SECTION @ 966, 914, 620, 81 “CERTIFICATION” | printed title was not annotated |
| Addition | 11.0 | added box | — | date_issue / FORM_SECTION @ 1813, 810, 209, 47 “03 Dec, 2024” | printed issue date was not annotated |
| Addition | 12.0 | added box | — | document_number / FORM_SECTION @ 575, 839, 203, 56 “202_0 1286” | printed series number was not annotated (transcribed as in ind_a_020) |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 1315, 2005, 815, 55 “CHRISTOPHER MARIUS SJ. CORTEZ” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 1545, 2052, 300, 45 “Punong Barangay” | signatory position was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 925, 2262, 740, 52 “CHRISTOPHER MARIUS SJ. CORTEZ” | Punong Barangay name in the footer was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 1152, 2314, 295, 48 “Punong Barangay” | position under the footer name was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 568, 2421, 487, 45 “KRISTOFFER ALLAN R. ABAYA” | council-list entry in the footer was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 1139, 2410, 415, 48 “ANNA MARIE L. BAUTISTA” | council-list entry in the footer was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 752, 2524, 404, 48 “LOUIE JAY B. TANGTANG” | council-list entry in the footer was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 1319, 2506, 414, 54 “BASILIO M. ELDANBUENA” | council-list entry in the footer was not annotated |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 1598, 2605, 433, 45 “JANET R. GARCIA-ALIPALO” | council-list entry in the footer was not annotated |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 578, 2633, 384, 40 “BEA MONIQUE L. PEREZ” | council-list entry in the footer was not annotated |
| Addition | 23.0 | added box | — | picture / FORM_SECTION @ 1624, 908, 197, 192 | applicant ID photo was not annotated |
| Addition | 24.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 409, 473, 261, 256 | Barangay Sun Valley emblem was not annotated |
| Addition | 25.0 | added box | — | logo / LOGO @ 696, 486, 225, 205 | Bagong Pilipinas logo was not annotated |

### ind_a_068.jpeg

Mechanical: document_category corrected on 26 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 6.0 | transcription | INDIGENT familkies in this Barangay | INDIGENT families in this Barangay | transcription typo 'familkies' |
| Addition | 14.0 | added box | — | document_title / FORM_SECTION @ 643, 546, 1248, 124 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 1425, 2195, 725, 80 “ALLAN P. FRANZA, MPA” | printed signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 1540, 2285, 455, 80 “Punong Barangay” | signatory position was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 1022, 2773, 586, 86 “Crisanto "Along" Franza” | second signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 1058, 2843, 514, 85 “Barangay Chief of Staff” | second signatory position was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 2022, 83, 298, 303 | 'AF Action Forward' emblem was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 1879, 2686, 344, 358 | circular portrait emblem in the footer was not annotated |
| Addition | 21.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 240, 69, 234, 69 “BALGOS” | handwritten name on the sticky note was not annotated |
| Addition | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 0, 134, 338, 118 “JIMENEZ” | handwritten name on the sticky note was not annotated |

### ind_a_069.jpg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 12.0 | transcription | Barangay,Barangay 168, Zone 15, Distrct, Deparo, Caloocan City. | Barangay, Barangay 168, Zone 15, District 1, Deparo, Caloocan City. | transcription typo 'Distrct' and truncated |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 308, 152, 328, 32 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 237, 694, 176, 18 “HON. CRISANTA S. DEL ROSARIO” | printed signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 237, 709, 110, 15 “PUNONG BARANGAY” | signatory position was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 501, 599, 120, 16 “JOSEPHINE A. MARTIN” | second signatory name was not annotated |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 501, 613, 132, 16 “BARANGAY SECRETARY” | second signatory position was not annotated |
| Addition | 21.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 56, 72, 149, 90 | Barangay 168 emblem (partly under the handwritten name) was not annotated |
| Addition | 22.0 | added box | — | logo / LOGO @ 575, 40, 61, 61 | 'Lungsod ng Caloocan' city seal was not annotated |
| Addition | 23.0 | added box | — | logo / LOGO @ 654, 43, 50, 58 | Bagong Pilipinas logo (cut at the page edge) was not annotated |
| Addition | 24.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 45, 32, 70, 24 “MANUEL” | handwritten name at the top was not annotated |
| Addition | 25.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 126, 26, 58, 24 “LENTE” | handwritten name at the top was not annotated |
| Addition | 26.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 68, 54, 94, 21 “LAMBONAO” | handwritten name at the top was not annotated |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 61, 203, 162, 16 “HON. CRISANTA S. DEL ROSARIO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 28.0 | added box | — | designation / FORM_SECTION @ 61, 217, 104, 14 “PUNONG BARANGAY” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 61, 287, 156, 16 “KGD. TRISTAN JOHN A. CASTILLO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 59, 325, 126, 15 “KGD. PHILIP DG DOMINGO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 59, 363, 158, 16 “KGD. CHRISTOPHER M. PACHECO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 59, 403, 152, 14 “KGD. GLORIA ASARAL ARELLANO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 59, 439, 140, 16 “KGD. JULIUS D.R. ROQUE JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 34.0 | added box | — | signatory_name / FORM_SECTION @ 59, 476, 144, 17 “KGD. FERNANDO A. DAYA JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 57, 515, 120, 16 “KGD. CECILIA L. MATIAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 36.0 | added box | — | signatory_name / FORM_SECTION @ 57, 553, 140, 16 “PRECIOUS XENA L. BOLICHE” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 37.0 | added box | — | designation / FORM_SECTION @ 79, 567, 90, 14 “SK-CHAIRPERSON” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 38.0 | added box | — | signatory_name / FORM_SECTION @ 57, 601, 110, 14 “JOSEPHINE A. MARTIN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 39.0 | added box | — | designation / FORM_SECTION @ 57, 613, 116, 14 “BARANGAY SECRETARY” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 40.0 | added box | — | signatory_name / FORM_SECTION @ 55, 639, 110, 15 “FRANCIA D.R. ANDES” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |
| Addition | 41.0 | added box | — | designation / FORM_SECTION @ 55, 651, 120, 15 “BARANGAY TREASURER” | council-list entry in the sidebar was not annotated (labeled as in ind_a_022) |

### ind_a_070.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 5.0 | transcription | Addition Hilld, City of Mandaluyong | Addition Hills, City of Mandaluyong | transcription typo 'Hilld' |
| Visual correction | 7.0 | transcription | MEDICAL ASSSISTANCE | MEDICAL ASSISTANCE | transcription typo 'ASSSISTANCE' |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 220, 265, 463, 39 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 476, 832, 190, 20 “HON. CARLITO T. CERNAL” | printed signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 508, 850, 108, 18 “Punong Barangay” | signatory position was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 160, 38, 98, 100 | Barangay Addition Hills emblem (partly under the sticky note) was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 539, 34, 100, 96 | 'City of Mandaluyong' city seal was not annotated |
| Addition | 18.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 41, 46, 120, 23 “MARIANNE JOY” | handwritten name on the sticky note was not annotated |
| Addition | 19.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 42, 70, 61, 22 “PANZO” | handwritten name on the sticky note was not annotated |

### ind_a_071.jpeg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 2768, 1441, 2341, 173 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 4120, 6190, 1710, 140 “RENIEL JOHN C. PERDIDO” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 4543, 6326, 959, 157 “Punong Barangay” | signatory position was not annotated |
| Addition | 15.0 | added box | — | logo / LOGO @ 346, 104, 1464, 967 | 'Lungsod Quezon' city seal was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 4941, 35, 1140, 1071 | Barangay Krus Na Ligas emblem was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 380, 1849, 1289, 173 “HON. RENIEL JOHN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 380, 2034, 1261, 173 “'RENZ' C. PERDIDO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 553, 2218, 927, 154 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 302, 3098, 1445, 141 “HON. IRENE S. DELA CRUZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 300, 3397, 1435, 141 “HON. ANGELO B. AGPAOA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 451, 3695, 1155, 141 “HON. PATRIA J. UCHI” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 390, 3994, 1271, 141 “HON. FELIX G. CUEVAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 325, 4280, 1395, 149 “HON. JESSIE A. VIRTUCIO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 349, 4583, 1351, 141 “HON. ARLENE M. DAYAG” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 184, 4881, 1673, 141 “HON. WILFREDO R. FULGENCIO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 538, 5176, 970, 145 “SK CHAIRMAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 355, 5325, 1390, 302 “HON. MICHAEL ANGELO L. DIMAAYO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 420, 5867, 1186, 145 “JONATHAN C. SOMBRERO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 30.0 | added box | — | designation / FORM_SECTION @ 502, 6004, 1017, 161 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 541, 6409, 927, 125 “JOE-MARIE S. JALLA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |
| Addition | 32.0 | added box | — | designation / FORM_SECTION @ 494, 6546, 1010, 153 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_024) |

### ind_a_072.jpeg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 10.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 4.0 | transcription | No. 6B Tiburcio Extension, Brangay Krus Na Ligas, Quezon City | No. 6B Tiburcio Extension, Barangay Krus Na Ligas, Quezon City | transcription typo 'Brangay' |
| Visual correction | 5.0 | transcription | SOCIAL WORKER REQUIRMENT. | SOCIAL WORKER REQUIREMENT. | transcription typo 'REQUIRMENT' |
| Visual correction | 9.0 | transcription | FOR INDIGENCY/SOCIAL WORKER REQUIRMENT | FOR INDIGENCY/ SOCIAL WORKER REQUIREMENT | transcription typo 'REQUIRMENT' |
| Visual correction | 6.0 | transcription | 19th day of the January 2026 | 19th day of January 2026 | transcription inserted a stray 'the' |
| Visual correction | 11.0 | label_name | address | issuing_authority | 'Quezon City.' completes the place of issue after 'Barangay Krus Na Ligas,' (box 7), as in ind_a_071 box 8 |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 2808, 1449, 2372, 172 “CERTIFICATE OF INDIGENCY” | printed title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 4190, 6355, 1700, 135 “RENIEL JOHN C. PERDIDO” | printed signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 4614, 6487, 958, 154 “Punong Barangay” | signatory position was not annotated |
| Addition | 15.0 | added box | — | logo / LOGO @ 339, 104, 1486, 967 | 'Lungsod Quezon' city seal was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 4969, 35, 1140, 1071 | Barangay Krus Na Ligas emblem was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 384, 1837, 1312, 189 “HON. RENIEL JOHN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 416, 2026, 1257, 188 “'RENZ' C. PERDIDO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 569, 2218, 950, 173 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 310, 3106, 1476, 149 “HON. IRENE S. DELA CRUZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 318, 3404, 1453, 150 “HON. ANGELO B. AGPAOA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 470, 3711, 1175, 149 “HON. PATRIA J. UCHI” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 400, 4009, 1288, 142 “HON. FELIX G. CUEVAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 341, 4296, 1418, 153 “HON. JESSIE A. VIRTUCIO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 365, 4606, 1374, 142 “HON. ARLENE M. DAYAG” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 192, 4897, 1712, 149 “HON. WILFREDO R. FULGENCIO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 561, 5199, 990, 146 “SK CHAIRMAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 380, 5348, 1414, 299 “HON. MICHAEL ANGELO L. DIMAAYO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 447, 5906, 1202, 126 “JONATHAN C. SOMBRERO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 30.0 | added box | — | designation / FORM_SECTION @ 534, 6028, 1025, 169 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 569, 6428, 950, 142 “JOE-MARIE S. JALLA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |
| Addition | 32.0 | added box | — | designation / FORM_SECTION @ 526, 6574, 1033, 157 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_025) |

### ind_a_073.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 8.0 | transcription | FINANCIAL/MEDICAL ASSSISTANCE | FINANCIAL/MEDICAL ASSISTANCE | transcription typo 'ASSSISTANCE' |
| Visual correction | 10.0 | transcription | Punong Barnagay Talon Dos, | Punong Barangay Talon Dos, | transcription typo 'Barnagay' |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 232, 210, 272, 30 “BARANGAY CERTIFICATE” | printed title was not annotated |
| Addition | 14.0 | added box | — | recipient / FORM_SECTION @ 83, 289, 364, 16 “OPHTALMOLOGICAL FOUNDATION OF THE PHILIPPINES, INC.” | addressee was not annotated (labeled as in ind_a_026) |
| Addition | 15.0 | added box | — | address / FORM_SECTION @ 83, 309, 138, 14 “35 F. Blumentrit Street” | addressee's address was not annotated |
| Addition | 16.0 | added box | — | address / FORM_SECTION @ 83, 327, 128, 16 “San Juan City, Manila” | addressee's address was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 395, 652, 238, 20 “HON. ARNOLD "KAP JOJO" F. REYES” | printed signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 447, 672, 120, 18 “Punong Barangay” | signatory position was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 578, 37, 98, 98 | 'City of Las Pinas' city seal was not annotated |
| Addition | 20.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 66, 70, 135, 65 | Barangay Talon Dos emblem (partly under the sticky note) was not annotated |
| Addition | 21.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 45, 29, 45, 20 “NORE” | handwritten name on the sticky note was not annotated |
| Addition | 22.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 98, 29, 95, 20 “ANTENIERO” | handwritten name on the sticky note was not annotated |
| Addition | 23.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 70, 51, 77, 19 “ELENTORIO” | handwritten name on the sticky note was not annotated |

### ind_a_074.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 8.0 | transcription | Quezon Cuty | Quezon City. | transcription typo 'Cuty' |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 819, 734, 598, 69 “CERTIFICATE OF” | printed title (line 1) was not annotated |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 909, 815, 416, 70 “INDIGENCY” | printed title (line 2) was not annotated |
| Addition | 14.0 | added box | — | document_number / FORM_SECTION @ 1210, 653, 397, 39 “BSJIC NO. 0199 A S- 2025” | printed certificate number was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 1020, 1950, 532, 42 “MARIO "JUN" ALCANTARA” | printed signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 1180, 1999, 266, 49 “Punong Barangay” | signatory position was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 145, 220, 300, 155 | Bagong Pilipinas logo was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 705, 40, 365, 290 | 'Lungsod Quezon' city seal was not annotated |
| Addition | 19.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 1275, 75, 320, 335 | Barangay San Jose emblem was not annotated |
| Addition | 20.0 | added box | — | first_name / HANDWRITTEN_ENTRY @ 65, 95, 125, 50 “ROGEL” | handwritten name at the top was not annotated |
| Addition | 21.0 | added box | — | middle_name / HANDWRITTEN_ENTRY @ 209, 77, 108, 63 “PIOL” | handwritten name at the top was not annotated |
| Addition | 22.0 | added box | — | surname / HANDWRITTEN_ENTRY @ 137, 145, 182, 53 “ANTONIO” | handwritten name at the top was not annotated |
| Addition | 23.0 | added box | — | address / FORM_SECTION @ 121, 1678, 405, 42 “#14 Tendido Street.,San Jose” | office address in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | address / FORM_SECTION @ 123, 1715, 342, 41 “Quezon City, 1st District” | office address in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | address / FORM_SECTION @ 125, 1752, 363, 45 “Metro Manila, Philippines” | office address in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 111, 661, 450, 39 “MARIO D.R ALCANTARA JR” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 182, 699, 261, 50 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 111, 860, 348, 39 “MANUEL R. GALANG” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 113, 901, 295, 37 “ACE MARGAREJO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 113, 940, 340, 37 “WILFREDO URBANO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 111, 981, 370, 37 “JUANITO DE GUZMAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 113, 1020, 299, 36 “JOVER MANUZON” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 113, 1057, 306, 37 “CARLITO CABUSO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | signatory_name / FORM_SECTION @ 113, 1097, 360, 37 “MERCEDITA BLYSMA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 115, 1175, 395, 37 “RENZ RAIMEL ZAMORA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 175, 1210, 233, 53 “Sk. Chairperson” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | signatory_name / FORM_SECTION @ 115, 1292, 338, 37 “NIKKO S. MERCADO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | designation / FORM_SECTION @ 174, 1330, 283, 46 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | signatory_name / FORM_SECTION @ 119, 1408, 332, 37 “JAIME F. ESGUERRA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | designation / FORM_SECTION @ 118, 1448, 282, 43 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | signatory_name / FORM_SECTION @ 123, 1524, 325, 38 “AARON DELA CRUZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 42.0 | added box | — | designation / FORM_SECTION @ 154, 1564, 254, 37 “Executive Officer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_075.jpg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 164, 327, 1045, 70 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 245, 1440, 850, 60 “HON. JOHN FELIX N. FERNAN” | signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 485, 1510, 370, 58 “Punong Barangay” | signatory designation was not annotated |

### ind_a_076.jpg

Mechanical: document_category corrected on 16 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 8.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 9.0 | added box | — | document_title / FORM_SECTION @ 587, 375, 491, 55 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 10.0 | added box | — | signatory_name / FORM_SECTION @ 42, 331, 270, 29 “HON. MARLOU C. ULANDAY” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 11.0 | added box | — | designation / FORM_SECTION @ 99, 356, 151, 32 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 12.0 | added box | — | signatory_name / FORM_SECTION @ 718, 1208, 290, 38 “MARLOU C. ULANDAY” | signatory name was not annotated |
| Addition | 13.0 | added box | — | designation / FORM_SECTION @ 718, 1243, 235, 35 “Punong Barangay” | signatory designation was not annotated |
| Addition | 14.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 50, 5, 212, 200 | Barangay Tandang Sora emblem was not annotated |
| Addition | 15.0 | added box | — | logo / LOGO @ 1026, 24, 279, 203 | 'Lungsod Quezon' city seal was not annotated |

### ind_a_077.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 273, 413, 835, 57 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 796, 1328, 395, 42 “Hon. MEDARDO E. CABUBAS JR.” | signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 873, 1363, 274, 48 “Barangay Chairperson” | signatory designation was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 805, 1145, 374, 41 “Hon. PATRICK D. PEÑARANDA” | second signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 873, 1182, 234, 39 “Barangay Kagawad” | second signatory designation was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 50, 95, 105, 155 | 'Innovative Community' logo was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 1093, 58, 205, 185 | 'Dakilang Lungsod ng San Juan' city seal was not annotated |

### ind_a_078.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 14.0 | transcription | of January, 2026 | of February, 2026 | handwritten month reads 'February', box text said 'January' |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 291, 537, 671, 57 “INDIGENCY CERTIFICATE” | document title was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 820, 1440, 328, 32 “HON. MACARIO P. SUAREZ” | signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 852, 1473, 225, 36 “Barangay Captain” | signatory designation was not annotated |
| Addition | 18.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 70, 222, 205, 170 | Brgy. Palsara official seal was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 965, 215, 205, 175 | Bagong Pilipinas logo was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 42, 734, 276, 26 “HON. MACARIO P. SUAREZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 81, 763, 189, 30 “Barangay Captain” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 54, 824, 316, 26 “HON. WILSON R. CATUBAG JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 75, 854, 237, 28 “Committee on Finance” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 56, 914, 274, 26 “HON. ORLANDO V. OROLA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | designation / FORM_SECTION @ 52, 946, 302, 24 “Committee on Clean & Green” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 58, 1004, 266, 26 “HON. GREGORIO C. ORZO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 54, 1034, 288, 26 “Committee on Public Works” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 60, 1094, 280, 26 “HON. MARIO V. ESCALONA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | designation / FORM_SECTION @ 60, 1120, 270, 58 “Committee on Agriculture & Commerce” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 62, 1212, 320, 26 “HON. POLICARPIO B. CASAPAO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | designation / FORM_SECTION @ 63, 1241, 325, 25 “Committee on Peace and Order” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 66, 1298, 316, 28 “HON. CRISTOPHER O. DE SILVA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | designation / FORM_SECTION @ 78, 1328, 254, 26 “Committee on Education” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | signatory_name / FORM_SECTION @ 58, 1386, 346, 26 “HON. JOHN KENNETH B. LUMBERA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | designation / FORM_SECTION @ 80, 1416, 220, 26 “Committee on Health” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | signatory_name / FORM_SECTION @ 70, 1474, 258, 24 “HON. JERICK L. LUMBERA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | designation / FORM_SECTION @ 102, 1502, 134, 26 “SK Chairman” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | signatory_name / FORM_SECTION @ 74, 1560, 272, 24 “MRS. IMELDA B. LUMBERA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | designation / FORM_SECTION @ 115, 1587, 161, 33 “Brgy. Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | signatory_name / FORM_SECTION @ 76, 1646, 250, 26 “MRS. JACKELINE L. ORZO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | designation / FORM_SECTION @ 121, 1673, 163, 34 “Brgy. Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_079.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 14.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 432, 466, 524, 48 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 16.0 | added box | — | date_issue / FORM_SECTION @ 1065, 355, 186, 36 “30 April 2026” | printed date at the top of the letter was not annotated |
| Addition | 17.0 | added box | — | recipient / FORM_SECTION @ 216, 616, 539, 43 “Ophthalmological Foundation of the Phils;” | addressee was not annotated (labeled as in ind_a_026) |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 769, 1370, 410, 41 “HON. ROMMEL Z. SARABUSAB” | signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 850, 1404, 252, 49 “Punong Barangay” | signatory designation was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 118, 145, 140, 105 | Bagong Pilipinas logo was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 268, 118, 160, 190 | City of Dasmariñas seal was not annotated |
| Addition | 22.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 1025, 126, 168, 160 | Barangay Langkaan I emblem was not annotated |

### ind_a_080.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 10.0 | transcription | barngay san juan, cainta rizal | Barangay San Juan, Cainta, Rizal | box text was misspelled ('barngay san juan'); corrected to the printed text |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 783, 872, 1066, 121 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 1708, 2258, 545, 69 “NORMITA N. FELIX” | signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 1754, 2321, 436, 66 “Punong Barangay” | signatory designation was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 562, 345, 282, 312 | Barangay San Juan emblem was not annotated |

### ind_a_081.jpg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 15.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 959, 862, 1305, 206 “Certificate of Indigency” | document title was not annotated |
| Addition | 17.0 | added box | — | document_number / FORM_SECTION @ 1888, 528, 663, 58 “Control No. 182-19-25-1307” | control number was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 1606, 2712, 900, 72 “HON. ROSEMARIE C. EDNALAGUIM” | signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 1883, 2786, 371, 56 “Punong Barangay” | signatory designation was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 990, 3110, 596, 57 “HEAVEN GRACE B. DELFIN” | attesting signatory name was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 990, 3172, 408, 60 “Barangay Secretary” | attesting signatory designation was not annotated |
| Addition | 22.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 262, 108, 309, 320 | Barangay 182 Zone 19 emblem was not annotated |
| Addition | 23.0 | added box | — | logo / LOGO @ 2163, 108, 308, 320 | City of Pasay seal was not annotated |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 217, 774, 552, 299 “ROSEMARIE "Inday" EDNALAGUIM” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | designation / FORM_SECTION @ 243, 1066, 496, 79 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 217, 1442, 538, 52 “CONSUELO C. AMOROSO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 288, 1559, 408, 52 “RUBY S. CANONOY” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 283, 1672, 417, 52 “MELECIO P. MACULI” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 277, 1787, 424, 62 “JAIME A. CANALES” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 280, 1904, 413, 54 “RICOR N. BUARON” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 256, 2022, 463, 52 “MARICHU M. MAGNO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 283, 2137, 405, 59 “NOEL P. BRUSOLA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 283, 2251, 402, 58 “RACHEL R. MACULI” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | designation / FORM_SECTION @ 346, 2308, 273, 52 “SK Chairman” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 183, 2556, 593, 61 “HEAVEN GRACE B. DELFIN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 312, 2611, 325, 66 “Brgy. Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | signatory_name / FORM_SECTION @ 286, 2727, 383, 59 “EMMA O. RAMOS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | designation / FORM_SECTION @ 300, 2790, 333, 45 “Brgy. Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_082.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 913, 817, 1442, 117 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 13.0 | added box | — | picture / FORM_SECTION @ 291, 791, 311, 297 | Punong Barangay photo was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 1712, 2566, 570, 62 “HON. JOHANN C. NIDO” | signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 1785, 2639, 451, 72 “Punong Barangay” | signatory designation was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 158, 226, 359, 382 | Barangay Pilapila emblem was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 2165, 226, 353, 330 | Municipality of Binangonan seal was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 2160, 550, 375, 125 | 'Mahal Kong Binangonan' logo was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 224, 1127, 453, 51 “HON. JOHANN C. NIDO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 287, 1163, 324, 61 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 186, 1457, 523, 45 “HON. NEMENCIO M. LERONA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | designation / FORM_SECTION @ 176, 1496, 546, 75 “Committee on Agriculture & Fisheries and Public Works & Highways” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 200, 1624, 535, 48 “HON. MANOLITA G. CERTEZA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | designation / FORM_SECTION @ 300, 1668, 330, 38 “Committee on Education” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 256, 1753, 421, 80 “HON. JOHANNER BERN FRANCIS T. NIDO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | designation / FORM_SECTION @ 224, 1823, 479, 73 “Committee on Youth, Cultural Affairs, and Gender & Development” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 247, 1945, 411, 45 “HON. REX C. CERTEZA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | designation / FORM_SECTION @ 179, 1981, 546, 53 “Committee on Health and Social Services” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 173, 2083, 552, 45 “HON. ALVIN S. STO. DOMINGO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | designation / FORM_SECTION @ 224, 2117, 453, 47 “Committee on Budget and Finance” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 183, 2210, 534, 47 “HON. EDGARDO C. OPINIANO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | designation / FORM_SECTION @ 187, 2250, 532, 40 “Committee on Solid Waste Management” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 163, 2337, 562, 51 “HON. NORBERTO C. DOBLADA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | designation / FORM_SECTION @ 240, 2376, 408, 38 “Committee on Peace and Order” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 163, 2475, 559, 48 “HON. JOHN ANDREI N. CASTRO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 337, 2515, 208, 42 “SK Chairperson” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | signatory_name / FORM_SECTION @ 234, 2716, 417, 42 “MR. ALVIN M. DE MESA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | designation / FORM_SECTION @ 309, 2750, 265, 46 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | signatory_name / FORM_SECTION @ 173, 2835, 546, 45 “MR. ANGELES C. BERNARDO JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | designation / FORM_SECTION @ 313, 2872, 274, 46 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | signatory_name / FORM_SECTION @ 215, 2963, 465, 45 “MR. FRED O. PARALEJAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 42.0 | added box | — | designation / FORM_SECTION @ 192, 2998, 511, 50 “Chief - Barangay Public Safety Officer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_083.jpg

Mechanical: document_category corrected on 26 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 8.0 | transcription | 2nd of JULY 2026 | 2nd day of JULY 2026 | box text omitted the word 'day' printed in the line |
| Addition | 14.0 | added box | — | document_title / FORM_SECTION @ 271, 448, 838, 76 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 648, 1394, 533, 45 “HON. PETER ARNOLD S. PAPEL JR.” | signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 768, 1434, 231, 40 “Punong Barangay” | signatory designation was not annotated |
| Addition | 17.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 51, 56, 210, 235 | Barangay Cupang emblem was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 1125, 40, 207, 230 | City of Antipolo seal was not annotated |

### ind_a_084.jpg

Mechanical: document_category corrected on 18 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 4.0 | label_name | first_name | barangay_signature | box covers the Punong Barangay's signature over the printed name, not a first name |
| Visual correction | 5.0 | label_name | middle_initial | first_name | box holds the handwritten first name 'JULIAN', not a middle initial |
| Visual correction | 5.0 | transcription | julian | JULIAN | name is written in capitals on the form |
| Visual correction | 6.0 | box_type | FORM_SECTION | HANDWRITTEN_ENTRY | middle initial is handwritten like the neighbouring name parts |
| Visual correction | 7.0 | transcription | BANAGUA | BONAGUA | handwritten surname reads 'Bonagua' in both the cursive and the capital line |
| Visual correction | 1.0 | label_name | issuing_authority | address | box holds the bearer's postal address on the 'NO. ___ ST.' line, not the issuing authority |
| Visual correction | 1.0 | transcription | brgy. batis, san juan city | Barangay Batis, San Juan City | box text corrected to the printed text |
| Visual correction | 2.0 | transcription | proof of residency, medical assistance | Proof of Residency, Medical Assistance, Belongs to one of the Indigent Families of the Barangay | all three purpose items are ticked; the third was missing from the text |
| Addition | 10.0 | added box | — | document_title / FORM_SECTION @ 941, 697, 1170, 139 “BARANGAY RESIDENCY AND INDIGENCY” | document title was not annotated |
| Addition | 11.0 | added box | — | signatory_name / FORM_SECTION @ 1488, 2353, 537, 53 “DINO C. GENESTON” | signatory name was not annotated |
| Addition | 12.0 | added box | — | designation / FORM_SECTION @ 1564, 2411, 379, 76 “Punong Barangay” | signatory designation was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 890, 2808, 465, 50 “RICARDO M. TUBOG” | 'Issued by' signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 989, 2866, 215, 40 “KAGAWAD” | 'Issued by' signatory designation was not annotated |
| Addition | 15.0 | added box | — | logo / LOGO @ 113, 145, 250, 276 | Bagong Pilipinas logo was not annotated |
| Addition | 16.0 | added box | — | logo / LOGO @ 376, 145, 237, 223 | 'Makabagong San Juan' logo was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 1691, 145, 263, 249 | City of San Juan seal was not annotated |
| Addition | 18.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 1980, 145, 255, 249 | Barangay Batis emblem was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 146, 832, 330, 40 “DINO C. GENESTON” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 140, 872, 641, 138 “Punong Barangay; Committee on Peace and Order/BADAC; Committee on Traffic and Parking Management” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 143, 1125, 302, 43 “JONEL V. FABROA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | designation / FORM_SECTION @ 147, 1165, 631, 48 “Committee on Appropriations, Ways and Means” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 146, 1252, 332, 38 “ROSALIE A. DE OCA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | designation / FORM_SECTION @ 146, 1292, 595, 170 “Committee on Health, Nutrition and Women Children's Welfare; Committee on Clean and Green Solid Waste Management” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 149, 1500, 403, 38 “MELINDA M. LAGUMEN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | designation / FORM_SECTION @ 149, 1538, 627, 130 “Committee on Education, Public Information & Cultural; Committee on Person With Disability Affairs” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 149, 1709, 347, 39 “RICARDO M. TUBOG” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | designation / FORM_SECTION @ 149, 1748, 580, 85 “Committee on Senior Citizen's Affairs; Committee on Livelihood/Entrepreneurship” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 147, 1872, 414, 42 “JUAN PAULO R. MARTIN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | designation / FORM_SECTION @ 144, 1915, 655, 136 “Committee on Barangay Disaster Risk Reduction Management, Red Cross 143 and Barangay Citizens Program” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 152, 2082, 287, 39 “ARIEL C. TORRES” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | designation / FORM_SECTION @ 149, 2123, 627, 87 “Committee on Infrastructure and Public Works; Committee on Housing and Land Utilization” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 149, 2250, 592, 38 “CAMILLE MIKAELA M. MALAPITAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | designation / FORM_SECTION @ 149, 2291, 427, 81 “Committee on Public Utility; Committee on Bids and Awards” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 149, 2420, 308, 36 “SHEREENA B. TAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 149, 2457, 609, 90 “SK Chairperson; Committee on Youth and Sports Development” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | signatory_name / FORM_SECTION @ 149, 2583, 330, 42 “RAMIL B. ASTRERO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | designation / FORM_SECTION @ 150, 2625, 284, 47 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | signatory_name / FORM_SECTION @ 147, 2710, 363, 45 “JERICA P. PAMPLONA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | designation / FORM_SECTION @ 149, 2753, 293, 49 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_085.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 10.0 | label_name | purpose | issuing_authority | box holds the continuation of the place of issue ('Hall, Dela Paz, Antipolo City'), not a purpose |
| Visual correction | 9.0 | transcription | BARANGAY DELE PAZ MAIN | Barangay Dela Paz Main | box text misspelled 'DELE'; corrected to the printed text |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 605, 824, 1575, 112 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 617, 2512, 1495, 122 “HON. JOHN FELIX N. FERNAN” | signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 1043, 2650, 637, 95 “Punong Barangay” | signatory designation was not annotated |

### ind_a_086.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 10.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | age is typed, not handwritten (same as ind_a_085 b4) |
| Visual correction | 4.0 | transcription | FALMAR APT,F. ASUNCION ST. | FELMAR APT. F. ASUNCION ST. | box text misspelled 'FALMAR'; corrected to the printed text |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 414, 598, 1965, 115 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 502, 2757, 1696, 142 “HON. JOHN FELIX N. FERNAN” | signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 988, 2907, 719, 99 “Punong Barangay” | signatory designation was not annotated |

### ind_a_087.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 641, 1200, 1107, 110 “BARANGAY INDIGENCY” | document title was not annotated |
| Addition | 14.0 | added box | — | signatory_name / FORM_SECTION @ 1212, 2421, 653, 83 “MARC ALBERT D. BARZAGA” | signatory name was not annotated |
| Addition | 15.0 | added box | — | designation / FORM_SECTION @ 1340, 2486, 345, 64 “Punong Barangay” | signatory designation was not annotated |
| Addition | 16.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 287, 478, 417, 399 | Barangay Alapan II-A emblem was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 1690, 466, 440, 440 | City of Imus seal was not annotated |

### ind_a_088.jpg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | STAMP | STAMP_OR_SEAL | alias: 'STAMP' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 13.0 | box_type | HANDWRITTEN_ENTRY | FORM_SECTION | text is typed, not handwritten (continuation of b6) |
| Visual correction | 13.0 | transcription | famiies within our barangay | families within our barangay | box text misspelled 'famiies'; corrected to the printed text |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 992, 623, 1305, 121 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 17.0 | added box | — | signatory_name / FORM_SECTION @ 1560, 2144, 550, 64 “RIZZA R. PASCUAL” | signatory name was not annotated |
| Addition | 18.0 | added box | — | designation / FORM_SECTION @ 1630, 2213, 416, 64 “Punong Barangay” | signatory designation was not annotated |
| Addition | 19.0 | added box | — | picture / FORM_SECTION @ 2060, 2120, 560, 850 | Punong Barangay photo was not annotated |
| Addition | 20.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 353, 97, 333, 306 | Barangay San Bartolome emblem was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 2011, 83, 355, 320 | 'Lungsod Quezon' city seal was not annotated |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 170, 530, 694, 85 “HON. RIZZA R. PASCUAL” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 293, 615, 442, 140 “Punong Barangay; Committee on Women & Family” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 233, 1031, 554, 59 “ROBERTO D. CAYANAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | designation / FORM_SECTION @ 533, 1088, 199, 41 “Public Works” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 151, 1197, 584, 50 “KAILO ENRIQUE B. BIGCAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 366, 1252, 366, 41 “Committee on Education” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 222, 1367, 514, 55 “LAMBERTO L. PASCUAL” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | designation / FORM_SECTION @ 388, 1429, 344, 85 “Committee on Health; Committee on Nutrition” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 181, 1563, 555, 57 “GABRIEL D.C. DELOS SANTOS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | designation / FORM_SECTION @ 168, 1628, 564, 135 “Committee on Appropriations; Committee on Clean & Green; Barangay Anti-Drug Abuse Committee” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 211, 1793, 519, 49 “JAMES PAUL R. GALVEZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | designation / FORM_SECTION @ 200, 1850, 533, 98 “Committee on Transportation; Committee on Bidding & Awards” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | signatory_name / FORM_SECTION @ 299, 2003, 426, 51 “CORAZON F. CUADRA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | designation / FORM_SECTION @ 356, 2060, 372, 41 “Committee on Livelihood” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | signatory_name / FORM_SECTION @ 302, 2199, 426, 50 “MARILEN O. CAPIRAL” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | designation / FORM_SECTION @ 282, 2260, 445, 57 “Committee on Urban Poor” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | signatory_name / FORM_SECTION @ 421, 2368, 304, 49 “JEANLY N. LIN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | designation / FORM_SECTION @ 283, 2413, 493, 136 “SK Chairperson; Committee on Youth & Sports Development” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | signatory_name / FORM_SECTION @ 140, 2585, 584, 57 “VEGA AVE MARIA D. CHAVES” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | designation / FORM_SECTION @ 414, 2641, 305, 49 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 42.0 | added box | — | signatory_name / FORM_SECTION @ 295, 2761, 421, 50 “GEMMA T. IBARRA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 43.0 | added box | — | designation / FORM_SECTION @ 411, 2814, 308, 49 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_089.jpg

Mechanical: document_category corrected on 24 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 12.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Addition | 13.0 | added box | — | document_title / FORM_SECTION @ 1143, 1055, 935, 84 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 14.0 | added box | — | document_number / FORM_SECTION @ 819, 837, 531, 64 “Control No. 25-10-31525” | control number was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 1180, 2196, 747, 62 “HON. RICARDO T. JORDAN JR.” | signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 1347, 2250, 408, 78 “Punong Barangay” | signatory designation was not annotated |
| Addition | 17.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 100, 186, 343, 385 | North Signal Village emblem was not annotated |
| Addition | 18.0 | added box | — | logo / LOGO @ 2057, 186, 400, 385 | City of Taguig seal was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 32, 793, 620, 54 “KGG. RICARDO T. JORDAN JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 188, 845, 305, 54 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 77, 962, 538, 52 “KGG. JOSEPH D. QUIJANO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | designation / FORM_SECTION @ 261, 1011, 167, 54 “Kagawad” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 103, 1107, 491, 49 “KGG. JIMMY A. GOMEZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | designation / FORM_SECTION @ 259, 1152, 171, 59 “Kagawad” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 116, 1250, 462, 48 “KGG. JONAS T. BARCA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | designation / FORM_SECTION @ 264, 1297, 167, 53 “Kagawad” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 51, 1393, 598, 48 “KGG. YOLANDA C. VELASCO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | designation / FORM_SECTION @ 266, 1441, 165, 49 “Kagawad” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 61, 1535, 572, 46 “KGG. RONALD M. RAMIREZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | designation / FORM_SECTION @ 263, 1578, 170, 58 “Kagawad” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 110, 1675, 487, 46 “KGG. REGINA S. INGCO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | designation / FORM_SECTION @ 269, 1724, 166, 49 “Kagawad” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 45, 1815, 607, 48 “KGG. CHRISHA MAE C. MATA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | designation / FORM_SECTION @ 152, 1867, 395, 102 “Tagapangulo ng Sangguniang Kabataan” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 64, 2052, 575, 48 “ELIZABETH B. CALUNGSOD” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 121, 2097, 453, 59 “Ingat-Yaman ng Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | signatory_name / FORM_SECTION @ 42, 2193, 623, 50 “ROSE CHARLES B. FERNANDO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | designation / FORM_SECTION @ 168, 2242, 364, 52 “Kalihim ng Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | signatory_name / FORM_SECTION @ 90, 2338, 520, 51 “LOWELLA A. QUIAMBAO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | designation / FORM_SECTION @ 108, 2381, 484, 59 “Tagapangasiwa ng Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | signatory_name / FORM_SECTION @ 136, 2477, 432, 49 “ROLANDO ASTRERO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 42.0 | added box | — | designation / FORM_SECTION @ 183, 2524, 331, 104 “Punong Opisyal ng Barangay Tanod” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_090.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 5.0 | transcription | 200 Pasadena St. | Brgy. Pasadena, San Juan City | box covers the 'Brgy. Pasadena, San Juan City' line but held the street text of b11 |
| Visual correction | 7.0 | transcription | 8th day of july, 2025 | 8TH day of NOVEMBER, 2024 | box text did not match the printed date (8TH day of NOVEMBER, 2024) |
| Visual correction | 6.0 | box_type | FORM_SECTION | CHECKMARK_OR_CHECKBOX | purpose is given by ticked checkboxes (same as ind_a_084 b2, ind_a_085 b7) |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 183, 206, 525, 32 “CERTIFICATE of INDIGENCY” | document title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 510, 778, 110, 24 “JAIME O. VENAL” | signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 492, 797, 140, 19 “Barangay Chairperson” | signatory designation was not annotated |
| Addition | 15.0 | added box | — | logo / LOGO @ 44, 37, 74, 69 | 'Makabagong San Juan' logo was not annotated |
| Addition | 16.0 | added box | — | logo / LOGO @ 134, 33, 74, 73 | City of San Juan seal was not annotated |
| Addition | 17.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 554, 37, 75, 78 | Barangay Pasadena emblem was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 22, 203, 137, 21 “JAIME O. VENAL” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 42, 222, 101, 18 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 19, 303, 144, 20 “MARIA PIA D. ACOSTA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 28, 320, 128, 42 “Education; PWD & Senior Citizens; Ways & Means” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 22, 371, 140, 33 “ROGELIO S. LEGASPI JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 28, 405, 128, 28 “Appropriation; Health & Sanitation” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 46, 451, 86, 17 “ANITA T. LIM” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | designation / FORM_SECTION @ 52, 467, 76, 15 “Clean and Green” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 20, 492, 138, 19 “JOMAR J. CARDENAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 25, 510, 130, 16 “Disaster & Preparedness” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 17, 535, 146, 18 “BARBY B. CLAVECILLA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | designation / FORM_SECTION @ 45, 552, 94, 15 “Peace and Order” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 25, 579, 130, 16 “CHONA H. BALOLOT” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | designation / FORM_SECTION @ 18, 594, 145, 30 “GAD, Women's & Children, Livelihood” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 17, 635, 146, 33 “JOHN LLOYD C. DELA CRUZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | designation / FORM_SECTION @ 30, 666, 118, 41 “Public Works, ICT, Infrastructure, Cultural and Tourism” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | signatory_name / FORM_SECTION @ 45, 749, 88, 36 “AIKA MARI R. BAUTISTA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | designation / FORM_SECTION @ 40, 782, 108, 40 “SK Chairperson; Sports & Youth Development” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | signatory_name / FORM_SECTION @ 37, 847, 102, 18 “JOY C. SABBEN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | designation / FORM_SECTION @ 30, 863, 114, 18 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | signatory_name / FORM_SECTION @ 17, 905, 142, 16 “ROLANDO M. VILLARDO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | designation / FORM_SECTION @ 30, 919, 113, 17 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_091.jpg

Mechanical: document_category corrected on 32 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 4.0 | transcription | 43 ___ years old, | 43 | box covers only the filled-in age '43' |
| Visual correction | 5.0 | transcription | B6 L8 P1 P200 | B6 L8 S8 P1 P2000 | box text omitted 'S8' and misread 'P2000'; corrected to the printed text |
| Visual correction | 6.0 | transcription | BRGY MUZON SOUTH, CITY OF SAN JOSE DEL MONTE, BULACAN. | Brgy. Muzon South, City of San Jose del Monte, Bulacan, | box text corrected to the printed text |
| Visual correction | 11.0 | transcription | barangay chairmain, barangay muzon south, city of ssan jose del monte, bulacan | Barangay Chairman, Barangay Muzon South, City of San Jose del Monte, Bulacan. | box text misspelled 'chairmain' and 'ssan'; corrected to the printed text |
| Visual correction | 13.0 | transcription | 2026-04-07 | 2026-04-27 | box text said 2026-04-07; the printed CTC date is 2026-04-27 |
| Addition | 17.0 | added box | — | document_title / FORM_SECTION @ 406, 282, 612, 54 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 877, 1108, 300, 32 “HON. EDGAR E. CELIS” | signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 933, 1145, 170, 22 “Barangay Chairman” | signatory designation was not annotated |
| Addition | 20.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 59, 59, 171, 171 | Barangay Muzon South emblem was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 1066, 37, 170, 170 | City of San Jose del Monte seal was not annotated |

### ind_a_092.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 1.0 | transcription | MONTEMAR | SALIMBAGAT | name is printed surname-first ('SALIMBAGAT, LIBERTY GOSE'); box covers 'SALIMBAGAT', text said 'MONTEMAR' |
| Visual correction | 2.0 | transcription | SALIMBAGAT | LIBERTY | box covers 'LIBERTY', text said 'SALIMBAGAT' |
| Visual correction | 3.0 | label_name | middle_initial | middle_name | 'GOSE' is a full middle name, not an initial |
| Visual correction | 14.0 | transcription | BARANGAY BATASAN HILLL, | Barangay Batasan Hills, | box text misspelled 'HILLL'; corrected to the printed text |
| Visual correction | 9.0 | transcription | 18th day of febuary | 18th day of February | box text misspelled 'febuary'; corrected to the printed text |
| Visual correction | 12.0 | transcription | new barangay hall, barangay | New Barangay Hall, Barangay | box text corrected to the printed text |
| Visual correction | 13.0 | transcription | batansan hill, quezon city | Batasan Hills, Quezon City | box text misspelled 'batansan hill'; corrected to the printed text |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 347, 347, 525, 85 “BARANGAY INDIGENCY” | document title was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 104, 1076, 281, 32 “HON. JOJO M. ABAD” | signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 107, 1111, 209, 29 “Punong Barangay” | signatory designation was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 107, 1222, 252, 32 “HON. CEDI D. ABAD” | second signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 107, 1254, 229, 33 “Barangay Kagawad” | second signatory designation was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 128, 107, 250, 178 | 'Lungsod Quezon' city seal was not annotated |
| Addition | 21.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 912, 78, 178, 164 | Barangay Batasan Hills emblem was not annotated |

### ind_a_093.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 1.0 | label_name | middle_initial | middle_name | 'MASANGKAY' is printed above 'MIDDLE NAME' and is a full middle name, not an initial |
| Visual correction | 3.0 | label_name | surname | marital_status | box covers 'MARRIED' on the CIVIL STATUS line, not a surname |
| Visual correction | 3.0 | transcription | married | MARRIED | box text corrected to the printed text |
| Visual correction | 10.0 | label_name | date_of_birth | surname | box covers 'TOVILLO' above 'LAST NAME', not a date of birth |
| Visual correction | 10.0 | transcription | TAVILLO | TOVILLO | box text misspelled 'TAVILLO'; corrected to the printed text |
| Visual correction | 4.0 | transcription | #388 SIVELOSO STREET BARANGAY SALAPAN, SAN JUAN CITY, METRO MANILA | # 338 S.VELOSO STREET BARANGAY SALAPAN, SAN JUAN CITY, METRO MANILA | box text misread '338 S.VELOSO' as '388 SIVELOSO'; corrected to the printed text |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 118, 283, 991, 140 “BARANGAY CLEARANCE / INDIGENCY” | document title was not annotated |
| Addition | 16.0 | added box | — | document_number / FORM_SECTION @ 60, 345, 335, 45 “Control No. SLPN- 5” | control number was not annotated |
| Addition | 17.0 | added box | — | purpose / FORM_SECTION @ 585, 1070, 250, 25 “PROOF OF RESIDENCY” | second purpose line was not annotated (labeled as in ind_a_094 b11) |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 71, 1393, 280, 44 “SUSETA F. VARON” | 'Verified by' signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 87, 1437, 244, 40 “Barangay Secretary” | 'Verified by' signatory designation was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 755, 1418, 361, 36 “CHRISTOPHER D. TEJOSO” | signatory name was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 827, 1457, 221, 31 “Barangay Kagawad” | signatory designation was not annotated |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 796, 1596, 290, 35 “CHARLES D. TEJOSO” | 'Noted by' signatory name was not annotated |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 843, 1631, 193, 34 “Punong Barangay” | 'Noted by' signatory designation was not annotated |
| Addition | 24.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 209, 15, 147, 147 | Barangay Salapan emblem was not annotated |
| Addition | 25.0 | added box | — | logo / LOGO @ 889, 77, 139, 155 | City of San Juan seal was not annotated |

### ind_a_094.jpg

Mechanical: document_category corrected on 30 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 2.0 | transcription | ARSITEO | ARISTEO | box text misspelled 'ARSITEO'; corrected to the printed text |
| Visual correction | 12.0 | transcription | 29-JAN-26 | 29-Jun-26 | box text said '29-JAN-26'; printed date is 29-Jun-26 |
| Visual correction | 4.0 | transcription | #388 SIVELOSO STREET BARANGAY SALAPAN, SAN JUAN CITY, METRO MANILA | # 338 S.VELOSO STREET BARANGAY SALAPAN, SAN JUAN CITY, METRO MANILA | box text misread '338 S.VELOSO' as '388 SIVELOSO'; corrected to the printed text |
| Addition | 16.0 | added box | — | document_title / FORM_SECTION @ 160, 369, 963, 68 “BARANGAY CLEARANCE / INDIGENCY” | document title was not annotated |
| Addition | 17.0 | added box | — | document_number / FORM_SECTION @ 57, 440, 330, 35 “Control No.: SLPN- 5” | control number was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 143, 1436, 262, 46 “SUSETA F. VARON” | 'Verified by' signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 163, 1477, 222, 38 “Barangay Secretary” | 'Verified by' signatory designation was not annotated |
| Addition | 20.0 | added box | — | signatory_name / FORM_SECTION @ 784, 1428, 358, 32 “CHRISTOPHER D. TEJOSO” | signatory name was not annotated |
| Addition | 21.0 | added box | — | designation / FORM_SECTION @ 850, 1460, 230, 32 “Barangay Kagawad” | signatory designation was not annotated |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 822, 1587, 290, 40 “CHARLES D. TEJOSO” | 'Noted by' signatory name was not annotated |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 860, 1620, 209, 49 “Punong Barangay” | 'Noted by' signatory designation was not annotated |
| Addition | 24.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 242, 92, 142, 150 | Barangay Salapan emblem was not annotated |
| Addition | 25.0 | added box | — | logo / LOGO @ 903, 100, 135, 142 | City of San Juan seal was not annotated |

### ind_a_095.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 13.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 1.0 | label_name | middle_name | surname | name is 'ALDWIN N. MONTEMAR'; 'MONTEMAR' follows the middle initial and is the surname |
| Visual correction | 3.0 | transcription | ELDWIN | ALDWIN | box text misspelled 'ELDWIN'; corrected to the printed text |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 297, 424, 831, 77 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 680, 1357, 526, 37 “HON. PETER ARNOLD S. PAPEL JR.” | signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 801, 1394, 218, 30 “Punong Barangay” | signatory designation was not annotated |
| Addition | 18.0 | added box | — | thumbmark / THUMBMARK @ 584, 1050, 163, 126 | applicant's thumbmark was not annotated |
| Addition | 19.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 87, 50, 198, 202 | Barangay Cupang emblem was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 1145, 59, 198, 210 | City of Antipolo seal was not annotated |

### ind_a_096.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 2.0 | transcription | GUADENCIO JR. | GAUDENCIO JR. | box text misspelled 'GUADENCIO'; corrected to the printed text |
| Visual correction | 6.0 | transcription | BRGY. MALABANA, BALETE | Brgy. Malabanan, Balete | box text misspelled 'MALABANA'; corrected to the printed text |
| Visual correction | 9.0 | transcription | 7th dat of august, 2026 | 7th day of August ,2026 | box text misspelled 'dat'; corrected to the printed text |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 367, 503, 705, 73 “CERTIFICATE OF INDIGENCY” | document title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 113, 1366, 388, 43 “AILEEN J. ENRIQUEZ, RSW” | signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 112, 1405, 220, 28 “MGDH-MSWDO” | signatory designation was not annotated |
| Addition | 15.0 | added box | — | license_no / FORM_SECTION @ 286, 1438, 128, 30 “0011961” | signatory's license number was not annotated |
| Addition | 16.0 | added box | — | logo / LOGO @ 35, 75, 188, 200 | Municipality of Balete seal was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 1173, 133, 192, 150 | Bagong Pilipinas logo was not annotated |

### ind_a_097.jpg

Mechanical: document_category corrected on 28 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Remap classes | 4.0 | label_name | family_member_1_name | family_member_name | alias of the official class 'family_member_name' |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 6.0 | transcription | 35 CHICO ST., CENENNIAL 2, NAGPAYONG, | 35 Chico St., Centennial 2, Nagpayong, | box text misspelled 'CENENNIAL'; corrected to the printed text |
| Visual correction | 7.0 | transcription | BARANGAY PINAGBUHATAN, CITY OF PASIG | Barangay Pinagbuhatan, City of Pasig. | box text corrected to the printed text |
| Visual correction | 9.0 | transcription | capabiliteis to support his/her family | capabilities to support his/her family. | box text misspelled 'capabiliteis'; corrected to the printed text |
| Visual correction | 13.0 | transcription | captain, barangay pinagbuhatatan, city og pasig | Captain, Barangay Pinagbuhatan, City of Pasig. | box text misspelled 'pinagbuhatatan' and 'og'; corrected to the printed text |
| Visual correction | 4.0 | box_type | TABLE_CELL | FORM_SECTION | claimant name is a typed line in the body text, not a table cell |
| Addition | 15.0 | added box | — | document_title / FORM_SECTION @ 546, 398, 525, 80 “BARANGAY INDIGENCY” | document title was not annotated |
| Addition | 16.0 | added box | — | signatory_name / FORM_SECTION @ 496, 1471, 321, 37 “ROBIN RIN SALANDANAN” | signatory name was not annotated |
| Addition | 17.0 | added box | — | designation / FORM_SECTION @ 571, 1499, 173, 27 “Punong Barangay” | signatory designation was not annotated |
| Addition | 18.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 37, 81, 236, 200 | Barangay Pinagbuhatan emblem was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 64, 390, 268, 30 “ROBIN RIN SALANDANAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 121, 417, 157, 28 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 118, 518, 168, 24 “ZANDRO C. ASILO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 104, 564, 202, 26 “RODOLFO J. BUGNOT” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 118, 612, 178, 24 “ANTONIO A. BELLO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 124, 660, 170, 24 “ROSALIE J. UMALI” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 136, 706, 152, 24 “ARCIE V. LUCAS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 130, 752, 168, 24 “RAMIL C. LONTOC” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 138, 798, 156, 26 “JESS B. SANTOS” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 118, 844, 202, 26 “REBECCA C. INFANTE” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | designation / FORM_SECTION @ 193, 873, 56, 16 “Kalihim” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 128, 916, 190, 26 “MARILYN S. LONTOC” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | designation / FORM_SECTION @ 170, 942, 108, 24 “Ingat-Yaman” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_098.jpg

Mechanical: document_category corrected on 32 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 16.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 6.0 | transcription | BARNGAY PALSARA, | Barangay Palsara, | box text misspelled 'BARNGAY'; corrected to the printed text |
| Visual correction | 7.0 | transcription | BALETE, BATNAGAS | Balete, Batangas. | box text misspelled 'BATNAGAS'; corrected to the printed text |
| Visual correction | 11.0 | label_name | middle_name | middle_initial | box holds the initial 'M.', not a full middle name (same name as b3) |
| Visual correction | 13.0 | transcription | febuary,2026 | February, 2026 | box text misspelled 'febuary'; corrected spelling of the handwritten month |
| Addition | 17.0 | added box | — | document_title / FORM_SECTION @ 329, 531, 639, 75 “INDIGENCY CERTIFICATE” | document title was not annotated |
| Addition | 18.0 | added box | — | signatory_name / FORM_SECTION @ 866, 1431, 316, 29 “HON. MACARIO P. SUAREZ” | signatory name was not annotated |
| Addition | 19.0 | added box | — | designation / FORM_SECTION @ 896, 1462, 215, 36 “Barangay Captain” | signatory designation was not annotated |
| Addition | 20.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 107, 267, 208, 198 | Brgy. Palsara official seal was not annotated |
| Addition | 21.0 | added box | — | logo / LOGO @ 1024, 282, 198, 175 | Bagong Pilipinas logo was not annotated |
| Addition | 22.0 | added box | — | signatory_name / FORM_SECTION @ 74, 730, 288, 30 “HON. MACARIO P. SUAREZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | designation / FORM_SECTION @ 115, 761, 197, 33 “Barangay Captain” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | signatory_name / FORM_SECTION @ 90, 824, 324, 29 “HON. WILSON R. CATUBAG JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | designation / FORM_SECTION @ 111, 852, 245, 32 “Committee on Finance” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | signatory_name / FORM_SECTION @ 92, 916, 284, 28 “HON. ORLANDO V. OROLA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | designation / FORM_SECTION @ 88, 946, 313, 30 “Committee on Clean & Green” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | signatory_name / FORM_SECTION @ 96, 1006, 276, 26 “HON. GREGORIO C. ORZO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | designation / FORM_SECTION @ 92, 1036, 298, 26 “Committee on Public Works” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | signatory_name / FORM_SECTION @ 100, 1096, 288, 26 “HON. MARIO V. ESCALONA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | designation / FORM_SECTION @ 100, 1124, 278, 58 “Committee on Agriculture & Commerce” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | signatory_name / FORM_SECTION @ 104, 1214, 328, 26 “HON. POLICARPIO B. CASAPAO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | designation / FORM_SECTION @ 104, 1242, 332, 28 “Committee on Peace and Order” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | signatory_name / FORM_SECTION @ 106, 1300, 326, 30 “HON. CRISTOPHER O. DE SILVA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | designation / FORM_SECTION @ 120, 1330, 260, 28 “Committee on Education” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | signatory_name / FORM_SECTION @ 93, 1383, 364, 36 “HON. JOHN KENNETH B. LUMBERA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | designation / FORM_SECTION @ 123, 1418, 227, 28 “Committee on Health” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | signatory_name / FORM_SECTION @ 113, 1472, 267, 32 “HON. JERICK L. LUMBERA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | designation / FORM_SECTION @ 148, 1506, 138, 26 “SK Chairman” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | signatory_name / FORM_SECTION @ 116, 1556, 281, 36 “MRS. IMELDA B. LUMBERA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | designation / FORM_SECTION @ 163, 1592, 163, 29 “Brgy. Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 42.0 | added box | — | signatory_name / FORM_SECTION @ 122, 1644, 256, 32 “MRS. JACKELINE L. ORZO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 43.0 | added box | — | designation / FORM_SECTION @ 165, 1678, 165, 29 “Brgy. Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_099.jpg

Mechanical: document_category corrected on 22 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Box types | 11.0 | box_type | SEAL | STAMP_OR_SEAL | alias: 'SEAL' is not a listed box type; official type is STAMP_OR_SEAL |
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Visual correction | 6.0 | transcription | Proof of residency, medical assitance | Proof of residency, Medical Assistance | box text misspelled 'assitance'; corrected to the printed text |
| Visual correction | 7.0 | transcription | 4th day of febuary 2026 | 4TH day of FEBRUARY 2026 | box text misspelled 'febuary'; corrected to the printed text |
| Addition | 12.0 | added box | — | document_title / FORM_SECTION @ 384, 308, 935, 103 “BARANGAY RESIDENCY AND INDIGENCY” | document title was not annotated |
| Addition | 13.0 | added box | — | signatory_name / FORM_SECTION @ 1036, 1390, 258, 34 “FRANCIS P. OCAMPO” | signatory name was not annotated |
| Addition | 14.0 | added box | — | designation / FORM_SECTION @ 1106, 1419, 152, 33 “Punong Barangay” | signatory designation was not annotated |
| Addition | 15.0 | added box | — | signatory_name / FORM_SECTION @ 388, 1372, 272, 30 “ANTONINO E. ALAMO” | second signatory name was not annotated |
| Addition | 16.0 | added box | — | designation / FORM_SECTION @ 386, 1399, 168, 31 “Barangay Kagawad” | second signatory designation was not annotated |
| Addition | 17.0 | added box | — | logo / LOGO @ 121, 8, 144, 143 | 'Makabagong San Juan' logo was not annotated |
| Addition | 18.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 284, 8, 147, 151 | Barangay Pedro Cruz emblem was not annotated |
| Addition | 19.0 | added box | — | logo / LOGO @ 965, 38, 139, 144 | City of San Juan seal was not annotated |
| Addition | 20.0 | added box | — | logo / LOGO @ 1142, 68, 121, 121 | Bagong Pilipinas logo was not annotated |
| Addition | 21.0 | added box | — | signatory_name / FORM_SECTION @ 29, 355, 206, 36 “FRANCIS P. OCAMPO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 22.0 | added box | — | designation / FORM_SECTION @ 27, 380, 150, 30 “Punong Barangay” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 23.0 | added box | — | signatory_name / FORM_SECTION @ 28, 503, 167, 36 “MELFER C. LAAO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 24.0 | added box | — | designation / FORM_SECTION @ 26, 531, 295, 70 “Committee Chairman on Clean & Green and Solid Waste Mgt./Disaster MET Barangay Volunteer Citizen's Program” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 25.0 | added box | — | signatory_name / FORM_SECTION @ 28, 616, 190, 32 “SARAH A. NAVIDAD” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 26.0 | added box | — | designation / FORM_SECTION @ 25, 643, 295, 50 “Committee Chairman on Health & Nutrition, Women & Children's Welfare” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 27.0 | added box | — | signatory_name / FORM_SECTION @ 27, 707, 242, 37 “JOSEFINA M. GONZALVO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 28.0 | added box | — | designation / FORM_SECTION @ 25, 735, 265, 40 “Committee Chairman on Education Senior Citizen & PWD Affairs” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 29.0 | added box | — | signatory_name / FORM_SECTION @ 25, 799, 252, 36 “KEVIN ALLEN E. AGUILAN” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 30.0 | added box | — | designation / FORM_SECTION @ 24, 824, 295, 52 “Committee Chairman on Appropriation, Ways & Means & Sports” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 31.0 | added box | — | signatory_name / FORM_SECTION @ 24, 887, 209, 38 “ANTONINO E. ALAMO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 32.0 | added box | — | designation / FORM_SECTION @ 23, 919, 295, 60 “Committee Chairman on Peace & Order Brgy. Anti-drug Abuse Council (BADAC) Traffic & Parking Management” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 33.0 | added box | — | signatory_name / FORM_SECTION @ 24, 999, 211, 38 “ERWIN R. CERVAÑEZ” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 34.0 | added box | — | designation / FORM_SECTION @ 26, 1030, 270, 40 “Committee Chairman on Cultural & Public Information” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 35.0 | added box | — | signatory_name / FORM_SECTION @ 26, 1094, 228, 31 “DANIEL L. NAVIDAD JR.” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 36.0 | added box | — | designation / FORM_SECTION @ 27, 1121, 309, 45 “Committee Chairman on Entrepreneurship and Livelihood” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 37.0 | added box | — | signatory_name / FORM_SECTION @ 26, 1186, 252, 30 “ONE MIGUEL D. CASTILLO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 38.0 | added box | — | designation / FORM_SECTION @ 26, 1213, 190, 24 “Barangay SK Chairman” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 39.0 | added box | — | signatory_name / FORM_SECTION @ 26, 1256, 168, 32 “JOYLYN E. LAAO” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 40.0 | added box | — | designation / FORM_SECTION @ 26, 1284, 140, 24 “Barangay Secretary” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 41.0 | added box | — | signatory_name / FORM_SECTION @ 26, 1330, 310, 32 “ROMAN LORENCE A. STA MARIA” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |
| Addition | 42.0 | added box | — | designation / FORM_SECTION @ 26, 1356, 160, 24 “Barangay Treasurer” | council-list entry in the sidebar was not annotated (labeled as in ind_a_027) |

### ind_a_100.jpg

Mechanical: document_category corrected on 32 rows

| Step | Box | Field | Before | After | Reason |
|---|---|---|---|---|---|
| Repair | - | document_type (image label) | scan/certificate_of_indigency | physical/authentic/certificate_of_indigency | scan/ folder was merged into physical/authentic; matches the other 50 rows |
| Repair | 4.0 | bbox [x,y,w,h] | 1175, 462, 47, 50 | 1175, 462, 38, 50 | clamped: box exceeded the image width (1213 px) by 9 px |
| Repair | 12.0 | bbox [x,y,w,h] | 945, 813, 286, 41 | 945, 813, 268, 41 | clamped: box exceeded the image width (1213 px) by 18 px |
| Visual correction | 7.0 | transcription | No, 52 Durian st., quirino 2c, quezon city | No.53 Durian St., | box covers only 'No.53 Durian St.,'; text misread the number and repeated the next line |
| Visual correction | 12.0 | transcription | Punong barangay of | Punong Barangay of | box text corrected to the printed text |
| Visual correction | 13.0 | transcription | quirino 2, district III, Quezon City | Quirino 2C, District III, Quezon City. | box text omitted 'C'; corrected to the printed text |
| Visual correction | 16.0 | transcription | brgy. quirino 2c hall | Brgy. Quirino 2C Hall | box text corrected to the printed text |
| Addition | 17.0 | added box | — | document_title / FORM_SECTION @ 353, 245, 654, 92 “Certificate of Indigency” | document title was not annotated |
| Addition | 18.0 | added box | — | document_number / FORM_SECTION @ 780, 1322, 314, 26 “Reference/Control No.: 2026-08” | control number was not annotated |
| Addition | 19.0 | added box | — | signatory_name / FORM_SECTION @ 768, 1166, 382, 48 “SOLIEN R. ALVAREZ” | signatory name was not annotated |
| Addition | 20.0 | added box | — | designation / FORM_SECTION @ 837, 1218, 249, 45 “Punong Barangay” | signatory designation was not annotated |
| Addition | 21.0 | added box | — | picture / FORM_SECTION @ 125, 970, 240, 251 | applicant photo was not annotated |
| Addition | 22.0 | added box | — | thumbmark / THUMBMARK @ 406, 970, 235, 251 | applicant thumbmark was not annotated |
| Addition | 23.0 | added box | — | logo / LOGO @ 155, 8, 241, 172 | 'Lungsod Quezon' city seal was not annotated |
| Addition | 24.0 | added box | — | barangay_seal / STAMP_OR_SEAL @ 990, 8, 158, 180 | Barangay Quirino 2C emblem was not annotated |
| Repair | 7.0 | bbox [x,y,w,h] | 985, 496, 229, 52 | 985, 496, 228, 52 | box extended 1 px past the right image edge; clamped to the image width |


## Resolutions after review

Decisions made by the user after reviewing the NEEDS_REVIEW list:

| Item | Decision | Result |
|---|---|---|
| 11 image-level items (005, 006, 011, 012, 017, 054, 058, 059, 064, 068, 096) | Images belong in this category | No change |
| 16 STAMP_OR_SEAL boxes with no visible seal (002 b17, 009 b2, 010 b1, 012 b10, 030 b11, 040 b15, 057 b17, 059 b10, 069 b15, 077 b11, 087 b11, 088 b12, 089 b12, 091 b16, 095 b13, 099 b11) | Remove | Removed in commit d2dcf23 (detection and transcription rows) |
| 6 `patient_signature` boxes (009, 021, 030, 036, 045, 048) | Add the class to the class list | `patient_signature` added to `annotation_label_classes.json` in commit ed6dd14; 0 boxes now have a label outside the class list |
| Name suffixes ("JR.") and the "G." honorific (007 b9, 008 b6, 049 b1, 055 b8, 084 b7, 091 b1, 096 b2), 054 b8, 099 b1 | Keep as is | No change |

After these decisions: 2,572 boxes, 0 invalid labels, 0 invalid box types.
