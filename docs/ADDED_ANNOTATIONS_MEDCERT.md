# Added Annotations: Authentic Medical Certificate

Boxes added to `med_a_001`–`med_a_100` on branch `fix/authentic-medcert-annotations`.
Each box was drawn from the image and checked against a crop or overlay before it was recorded.
Coordinates are `x, y, width, height` in original image pixels.
Boxes created only by splitting an existing `patient_name` box into name components are listed in `FIX_REPORT_AUTHENTIC_MEDCERT.md`, not here.

Total boxes added: **1079** across **70** images.

## Boxes added per class

| Class | Boxes added |
|---|---:|
| medication_name | 150 |
| dosage_instructions | 132 |
| remarks | 91 |
| logo | 70 |
| license_no | 57 |
| doctor_signature | 55 |
| surname | 52 |
| first_name | 52 |
| address | 49 |
| date_issue | 48 |
| age | 44 |
| contact_no | 43 |
| hospital_name | 42 |
| sex | 42 |
| doctor_name | 40 |
| designation | 20 |
| findings_or_diagnosis | 19 |
| ptr_no | 17 |
| purpose | 8 |
| diagnosis | 7 |
| issuing_authority | 6 |
| middle_initial | 6 |
| document_number | 6 |
| patient_signature | 5 |
| document_title | 4 |
| recipient | 4 |
| procedure | 3 |
| date_of_birth | 2 |
| middle_name | 2 |
| picture | 1 |
| date_of_issuance | 1 |
| philhealth_membership | 1 |

## Image-level labels completed

| File | image_quality_label | authenticity_label | verification_status |
|---|---|---|---|
| med_a_054.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_055.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_056.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_057.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_058.jpg | LOW_RESOLUTION | AUTHENTIC | VERIFIED |
| med_a_059.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_060.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_061.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_062.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_063.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_064.jpeg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_065.jpeg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_066.jpeg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_067.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_068.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_069.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_070.jpeg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_071.jpeg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_072.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_073.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_074.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_075.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_076.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_077.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_078.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_079.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_080.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_081.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_082.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_083.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_084.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_085.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_086.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_087.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_088.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_089.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_090.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_091.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_092.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_093.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_094.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_095.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_096.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_097.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_098.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_099.jpg | CLEAR | AUTHENTIC | VERIFIED |
| med_a_100.jpg | CLEAR | AUTHENTIC | VERIFIED |

## Boxes added per file

### med_a_002.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 29.0 | diagnosis | HANDWRITTEN_ENTRY | 878, 2522, 470, 56 | HPN II DM II CONTROLLED | Assessment line was not annotated separately |
| 30.0 | doctor_name | FORM_SECTION | 1415, 3050, 375, 38 | Ma. Glenda Paras-Guinto M.D. | printed physician name above the license line was not annotated |
| 31.0 | logo | LOGO | 595, 1290, 185, 172 |  | Sta. Rosa Hospital and Medical Center logo was not annotated |
| 32.0 | logo | LOGO | 1597, 1278, 205, 152 |  | First Cabuyao Hospital and Medical Center logo was not annotated |

### med_a_003.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 14.0 | logo | LOGO | 242, 580, 452, 178 |  | OFPHIL eye logo was not annotated |
| 15.0 | designation | FORM_SECTION | 425, 2860, 564, 96 | Attending Ophthalmologist | printed designation under the signature line was not annotated |

### med_a_004.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 54.0 | logo | LOGO | 1635, 650, 105, 155 |  | printed figure logo at the right of the first header was not annotated |
| 55.0 | logo | LOGO | 1632, 2330, 106, 155 |  | printed figure logo at the right of the second header was not annotated |

### med_a_010.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 21.0 | findings_or_diagnosis | FORM_SECTION | 681, 3159, 1160, 277 | COLOR DOPPLER STUDY / Mitral Regurgitation, Moderate to Severe / Tricuspid Regurgitation, Mild / Pulmonic Regurgitation, Mild / Normal mitral inflow pattern and mitral annular e' velocities | printed Color Doppler study findings at the bottom of the page were not annotated |

### med_a_011.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 28.0 | logo | LOGO | 285, 500, 195, 230 |  | printed RITM seal in the letterhead was not annotated |

### med_a_012.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 18.0 | logo | LOGO | 1090, 812, 82, 76 |  | printed Chinese General Hospital logo was not annotated |
| 19.0 | logo | LOGO | 2075, 790, 72, 62 |  | printed JDMH logo was not annotated |

### med_a_015.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 21.0 | logo | LOGO | 175, 440, 130, 145 |  | printed Rizal Medical Center logo was not annotated |

### med_a_018.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 32.0 | logo | LOGO | 88, 600, 410, 180 |  | printed OFPHIL eye logo was not annotated |

### med_a_022.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 35.0 | logo | LOGO | 1590, 650, 205, 168 |  | printed figure logo at the right of the letterhead was not annotated |
| 36.0 | logo | LOGO | 1570, 2095, 208, 160 |  | printed figure logo at the right of the second letterhead was not annotated |

### med_a_024.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 23.0 | logo | LOGO | 1690, 365, 218, 220 |  | printed Antipolo City Hospital System emblem at the right of the letterhead was not annotated |

### med_a_025.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 23.0 | logo | LOGO | 1555, 695, 180, 175 |  | printed Antipolo City Hospital System emblem at the right of the letterhead was not annotated |

### med_a_026.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 25.0 | remarks | FORM_SECTION | 209, 1838, 600, 54 | Recommended bed rest for N/A days. | printed recommendation line was not annotated |
| 26.0 | remarks | FORM_SECTION | 127, 2072, 654, 62 | Continue meds for now - see prescription | printed recommendation line was not annotated |
| 27.0 | remarks | FORM_SECTION | 136, 2369, 494, 65 | FF up April 2026 with new labs | printed recommendation line was not annotated |

### med_a_029.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 29.0 | doctor_name | FORM_SECTION | 4440, 7505, 1075, 85 | Ma. Glenda Paras-Guinto M.D. | printed physician name above the license line was not annotated |
| 30.0 | logo | LOGO | 5035, 2060, 665, 505 |  | First Cabuyao Hospital and Medical Center logo was not annotated |

### med_a_030.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 15.0 | logo | LOGO | 245, 195, 420, 180 |  | OFPHIL eye logo was not annotated |
| 16.0 | designation | FORM_SECTION | 424, 2223, 498, 85 | Attending Ophthalmologist | printed designation under the signature line was not annotated |

### med_a_031.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 55.0 | logo | LOGO | 5045, 710, 295, 435 |  | printed figure logo at the right of the first header was not annotated |
| 56.0 | logo | LOGO | 4795, 5745, 295, 425 |  | printed figure logo at the right of the second header was not annotated |

### med_a_033.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 19.0 | logo | LOGO | 4495, 2115, 710, 750 |  | printed Barangay Balong-Bato seal at the right of the letterhead was not annotated |

### med_a_034.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 20.0 | patient_signature | SIGNATURE | 1945, 1118, 475, 122 |  | margin signature 'Francisca Falcon' (patient) was not annotated (same as med_a_007 b23-25) |
| 21.0 | patient_signature | SIGNATURE | 1955, 1618, 500, 108 |  | margin signature 'Francisca Falcon' (patient) was not annotated (same as med_a_007 b23-25) |
| 22.0 | patient_signature | SIGNATURE | 2015, 2192, 450, 112 |  | margin signature 'Francisca Falcon' (patient) was not annotated (same as med_a_007 b23-25) |
| 23.0 | patient_signature | SIGNATURE | 1600, 2425, 192, 88 |  | patient's signature on the 'Received by' line of the records stamp was not annotated (same as med_a_007 b19) |
| 24.0 | logo | LOGO | 418, 548, 65, 75 |  | printed Rizal Medical Center logo was not annotated |

### med_a_037.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 20.0 | findings_or_diagnosis | FORM_SECTION | 632, 2634, 1034, 240 | COLOR DOPPLER STUDY / Mitral Regurgitation, Moderate to Severe / Tricuspid Regurgitation, Mild / Pulmonic Regurgitation, Mild / Normal mitral inflow pattern and mitral annular e' velocities | printed Color Doppler study findings at the bottom of the page were not annotated (same as med_a_010) |

### med_a_039.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 18.0 | logo | LOGO | 522, 330, 46, 46 |  | printed Chinese General Hospital logo was not annotated |
| 19.0 | logo | LOGO | 1135, 298, 45, 42 |  | printed JDMH logo was not annotated |

### med_a_042.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 22.0 | logo | LOGO | 268, 172, 117, 128 |  | printed Rizal Medical Center logo was not annotated |

### med_a_045.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 31.0 | logo | LOGO | 185, 258, 470, 215 |  | printed OFPHIL eye logo was not annotated |
| 32.0 | remarks | FORM_SECTION | 1023, 423, 892, 71 | *A non-stock, non-profit & PCNC Accredited* | printed accreditation line under the header was not annotated (same as med_a_018 b2) |

### med_a_051.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 23.0 | logo | LOGO | 925, 182, 115, 100 |  | printed Antipolo City Hospital System emblem at the right of the letterhead was not annotated |

### med_a_053.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 25.0 | remarks | FORM_SECTION | 110, 905, 385, 45 | Recommended bed rest for N/A days. | printed recommendation line was not annotated (same as med_a_026) |
| 26.0 | remarks | FORM_SECTION | 54, 1060, 415, 42 | Continue meds for now - see prescription | printed recommendation line was not annotated (same as med_a_026) |
| 27.0 | remarks | FORM_SECTION | 55, 1252, 314, 36 | FF up April 2026 with new labs | printed recommendation line was not annotated (same as med_a_026) |

### med_a_054.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | hospital_name | FORM_SECTION | 363, 1381, 1333, 140 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 2.0 | address | FORM_SECTION | 555, 1521, 927, 51 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 3.0 | contact_no | FORM_SECTION | 465, 1572, 395, 48 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 865, 1572, 711, 48 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 1433, 1626, 310, 102 | 5/15/25 | image had no annotations; date_issue annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 565, 1712, 185, 83 | cruz | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 800, 1704, 285, 96 | Araceli | image had no annotations; first_name annotated from the image |
| 8.0 | medication_name | HANDWRITTEN_ENTRY | 435, 1862, 885, 133 | NaCl eye drops #1 | image had no annotations; medication_name annotated from the image |
| 9.0 | dosage_instructions | HANDWRITTEN_ENTRY | 340, 2000, 940, 250 | Sig. 1 drop 8 x 1/day / to the right eye | image had no annotations; dosage_instructions annotated from the image |
| 10.0 | doctor_signature | SIGNATURE | 1360, 2120, 265, 142 |  | image had no annotations; doctor_signature annotated from the image |
| 11.0 | doctor_name | HANDWRITTEN_ENTRY | 1195, 2236, 581, 82 | michelle aranita md | image had no annotations; doctor_name annotated from the image |
| 12.0 | license_no | FORM_SECTION | 1318, 2300, 354, 56 | Lic. No.: 126544 | image had no annotations; license_no annotated from the image |
| 13.0 | ptr_no | FORM_SECTION | 1318, 2352, 444, 53 | PTR. No.: 10473042 | image had no annotations; ptr_no annotated from the image |

### med_a_055.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 738, 912, 690, 78 | Philip G. Casiño, M.D. | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 890, 996, 390, 45 | INTERNAL MEDICINE | image had no annotations; designation annotated from the image |
| 3.0 | doctor_name | FORM_SECTION | 644, 1043, 872, 77 | SUZETTE C. TABANDA, M.D. | image had no annotations; doctor_name annotated from the image |
| 4.0 | designation | FORM_SECTION | 773, 1126, 625, 46 | Eye, Ear, Nose & Throat Specialist | image had no annotations; designation annotated from the image |
| 5.0 | address | FORM_SECTION | 814, 1173, 531, 45 | 81 G. Aglipay St., Mandaluyong City | image had no annotations; address annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 745, 1450, 135, 80 | Cruz | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 940, 1445, 210, 85 | Araceli | image had no annotations; first_name annotated from the image |
| 8.0 | date_issue | HANDWRITTEN_ENTRY | 1440, 1495, 270, 70 | 3-27-25 | image had no annotations; date_issue annotated from the image |
| 9.0 | medication_name | HANDWRITTEN_ENTRY | 815, 1758, 897, 122 | Levothyroxin 50 #180 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | HANDWRITTEN_ENTRY | 765, 1882, 935, 140 | 1 tab. before almusal / 6 months | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | remarks | HANDWRITTEN_ENTRY | 1285, 2175, 530, 295 | 5/20 / For thyroid prescription / 2KA | image had no annotations; remarks annotated from the image |
| 12.0 | doctor_signature | SIGNATURE | 1465, 2770, 230, 145 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_056.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | issuing_authority | FORM_SECTION | 640, 890, 545, 118 | Republic of the Philippines / OFFICE OF THE SENIOR CITIZENS AFFAIRS / City of Mandaluyong | image had no annotations; issuing_authority annotated from the image |
| 2.0 | first_name | FORM_SECTION | 722, 1040, 192, 60 | ARACELI | image had no annotations; first_name annotated from the image |
| 3.0 | middle_initial | FORM_SECTION | 968, 1022, 62, 53 | B. | image had no annotations; middle_initial annotated from the image |
| 4.0 | surname | FORM_SECTION | 1097, 1006, 117, 52 | CRUZ | image had no annotations; surname annotated from the image |
| 5.0 | picture | FORM_SECTION | 1270, 852, 330, 285 |  | image had no annotations; picture annotated from the image |
| 6.0 | address | FORM_SECTION | 726, 1110, 504, 148 | 426 Busilak St. / Brgy. Barangka Drive | image had no annotations; address annotated from the image |
| 7.0 | date_of_birth | FORM_SECTION | 818, 1240, 296, 72 | Jan. 07, 1950 | image had no annotations; date_of_birth annotated from the image |
| 8.0 | age | FORM_SECTION | 1268, 1214, 75, 56 | 69 | image had no annotations; age annotated from the image |
| 9.0 | sex | FORM_SECTION | 1496, 1200, 49, 48 | F | image had no annotations; sex annotated from the image |
| 10.0 | remarks | FORM_SECTION | 745, 1270, 665, 138 | THIS CARD IS NON-TRANSFERABLE AND / VALID ANYWHERE IN THE COUNTRY | image had no annotations; remarks annotated from the image |
| 11.0 | date_of_issuance | HANDWRITTEN_ENTRY | 806, 1390, 199, 68 | 8/22/19 | image had no annotations; date_of_issuance annotated from the image |
| 12.0 | document_number | FORM_SECTION | 582, 1456, 360, 86 | I.D. No. 70971 | image had no annotations; document_number annotated from the image |
| 13.0 | patient_signature | SIGNATURE | 1098, 1340, 528, 118 |  | image had no annotations; patient_signature annotated from the image |
| 14.0 | logo | LOGO | 570, 1594, 152, 89 |  | image had no annotations; logo annotated from the image |
| 15.0 | hospital_name | FORM_SECTION | 732, 1555, 754, 85 | MANDALUYONG CITY MEDICAL CENTER | image had no annotations; hospital_name annotated from the image |
| 16.0 | address | FORM_SECTION | 570, 1640, 916, 88 | C3 ROAD F. MARTINEZ BRGY. ADDITION HILLS, MANDALUYONG CITY | image had no annotations; address annotated from the image |
| 17.0 | date_issue | FORM_SECTION | 1262, 1668, 219, 68 | April 26, 2025 | image had no annotations; date_issue annotated from the image |
| 18.0 | surname | FORM_SECTION | 682, 1770, 103, 56 | CRUZ | image had no annotations; surname annotated from the image |
| 19.0 | first_name | FORM_SECTION | 782, 1758, 152, 58 | ARACELI | image had no annotations; first_name annotated from the image |
| 20.0 | middle_name | FORM_SECTION | 938, 1746, 174, 60 | BARROSA | image had no annotations; middle_name annotated from the image |
| 21.0 | date_of_birth | FORM_SECTION | 1440, 1756, 169, 55 | 01/07/1950 | image had no annotations; date_of_birth annotated from the image |
| 22.0 | age | FORM_SECTION | 773, 1815, 155, 55 | 75Y3M20D | image had no annotations; age annotated from the image |
| 23.0 | sex | FORM_SECTION | 938, 1806, 130, 54 | Female | image had no annotations; sex annotated from the image |
| 24.0 | medication_name | FORM_SECTION | 600, 2126, 580, 77 | Cefuroxime 500 mg \| ( Zoltax ) \| | image had no annotations; medication_name annotated from the image |
| 25.0 | dosage_instructions | FORM_SECTION | 604, 2160, 866, 98 | SIG: 1 cap every 12 hrs for 7 days \| DISPENSE: #14 | image had no annotations; dosage_instructions annotated from the image |
| 26.0 | doctor_signature | SIGNATURE | 1455, 2410, 129, 360 |  | image had no annotations; doctor_signature annotated from the image |
| 27.0 | doctor_name | FORM_SECTION | 1194, 2538, 434, 80 | Ruth ann V. Buenaventura, MD, FPAFP | image had no annotations; doctor_name annotated from the image |
| 28.0 | designation | FORM_SECTION | 1322, 2598, 208, 58 | Family Medicine | image had no annotations; designation annotated from the image |
| 29.0 | license_no | FORM_SECTION | 1327, 2648, 218, 64 | Lic. No. 122605 | image had no annotations; license_no annotated from the image |
| 30.0 | remarks | FORM_SECTION | 983, 2784, 419, 71 | This Prescription is valid until | image had no annotations; remarks annotated from the image |
| 31.0 | remarks | FORM_SECTION | 1505, 2805, 247, 59 | 4/26/2025 10:25:08 AM | image had no annotations; remarks annotated from the image |

### med_a_057.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | hospital_name | FORM_SECTION | 420, 1536, 1325, 152 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 2.0 | address | FORM_SECTION | 618, 1684, 914, 58 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 3.0 | contact_no | FORM_SECTION | 520, 1720, 390, 52 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 915, 1728, 717, 58 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 585, 1798, 223, 57 | DE BELEN | image had no annotations; surname annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 853, 1798, 109, 57 | DINO | image had no annotations; first_name annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 792, 1860, 59, 55 | 51 | image had no annotations; age annotated from the image |
| 8.0 | sex | HANDWRITTEN_ENTRY | 851, 1860, 39, 55 | m | image had no annotations; sex annotated from the image |
| 9.0 | medication_name | HANDWRITTEN_ENTRY | 580, 1994, 1005, 102 | Tobramycin + Dexamethasone Eye drops #1 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | HANDWRITTEN_ENTRY | 648, 2097, 849, 159 | Sig. 1 drop 4x1 day to left eye / (8am- 12nn- 4pm- 8pm) | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | doctor_name | FORM_SECTION | 1305, 2400, 450, 70 | ROBERTO E. FLAMINIANO MD | image had no annotations; doctor_name annotated from the image |
| 12.0 | license_no | FORM_SECTION | 1358, 2468, 370, 60 | Lic. No.: 86155 | image had no annotations; license_no annotated from the image |

### med_a_058.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | hospital_name | FORM_SECTION | 480, 222, 350, 46 | SAN JUAN MEDICAL CENTER | image had no annotations; hospital_name annotated from the image |
| 2.0 | logo | LOGO | 355, 247, 95, 60 |  | image had no annotations; logo annotated from the image |
| 3.0 | address | FORM_SECTION | 525, 255, 260, 60 |  | image had no annotations; address annotated from the image |
| 4.0 | surname | HANDWRITTEN_ENTRY | 366, 318, 102, 38 | baluyot | image had no annotations; surname annotated from the image |
| 5.0 | first_name | HANDWRITTEN_ENTRY | 494, 322, 82, 32 |  | image had no annotations; first_name annotated from the image |
| 6.0 | age | HANDWRITTEN_ENTRY | 790, 328, 50, 32 |  | image had no annotations; age annotated from the image |
| 7.0 | sex | HANDWRITTEN_ENTRY | 895, 322, 45, 30 | M | image had no annotations; sex annotated from the image |
| 8.0 | medication_name | HANDWRITTEN_ENTRY | 326, 502, 524, 58 | 1) Losartan 50mg/tab  100mg 1/2 tab  100 15 5/6 | image had no annotations; medication_name annotated from the image |
| 9.0 | dosage_instructions | HANDWRITTEN_ENTRY | 384, 560, 366, 43 | S: 1 tab orally once daily | image had no annotations; dosage_instructions annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 326, 627, 514, 65 | 2) Amlodipine 5mg/tab  #100 30 5/6 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 378, 690, 337, 41 | S: 1 tab orally once daily | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 326, 752, 456, 65 |  | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 394, 813, 336, 43 | S: 1 tab orally once daily | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | HANDWRITTEN_ENTRY | 336, 883, 519, 64 | 4) Atorvastatin 40mg/tab  #110 30 5/6 | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | HANDWRITTEN_ENTRY | 420, 966, 372, 38 | S: 1 tab orally once daily | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | medication_name | HANDWRITTEN_ENTRY | 326, 1029, 424, 54 | 5) NAC 600mg  #11 5/6 | image had no annotations; medication_name annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 400, 1082, 335, 115 | S: one sachet dissolve in 1/2 cup water once daily | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | doctor_signature | SIGNATURE | 880, 1004, 85, 106 |  | image had no annotations; doctor_signature annotated from the image |
| 19.0 | doctor_name | FORM_SECTION | 824, 1036, 200, 36 | Carl Erik F. Abdon M.D. | image had no annotations; doctor_name annotated from the image |
| 20.0 | license_no | FORM_SECTION | 834, 1066, 143, 27 | License No. 0163188 | image had no annotations; license_no annotated from the image |
| 21.0 | document_number | FORM_SECTION | 851, 1228, 149, 27 | SJMC-NBO-2025-00322 | image had no annotations; document_number annotated from the image |

### med_a_059.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 720, 340, 194, 125 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1704, 311, 130, 145 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 958, 310, 676, 98 | SAN JUAN MEDICAL CENTER / (Dr. Lorenzo M. Hocson Memorial Hospital) | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 1048, 404, 497, 34 | 71 N. Domingo St., Balong Bato, San Juan City | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 1116, 436, 367, 36 | 87254064/ 87243461/ 87243266 | image had no annotations; contact_no annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 846, 475, 174, 71 | 2/18/26 | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 904, 550, 234, 54 | Baluyot, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 1138, 542, 180, 58 | Erlinda | image had no annotations; first_name annotated from the image |
| 9.0 | middle_initial | HANDWRITTEN_ENTRY | 1338, 550, 76, 44 | G. | image had no annotations; middle_initial annotated from the image |
| 10.0 | age | HANDWRITTEN_ENTRY | 1559, 542, 97, 44 | 72 | image had no annotations; age annotated from the image |
| 11.0 | sex | HANDWRITTEN_ENTRY | 1757, 547, 45, 58 | F | image had no annotations; sex annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 1014, 706, 768, 96 | Trimetazidine 35g/tab # 200 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 855, 812, 531, 126 | S. 1 - 0 - 1 | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | remarks | HANDWRITTEN_ENTRY | 1535, 774, 275, 154 | -30 3/19 / -30 5/20 | image had no annotations; remarks annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 1058, 957, 704, 115 | Losartan 50g/tab # 100 | image had no annotations; medication_name annotated from the image |
| 16.0 | dosage_instructions | HANDWRITTEN_ENTRY | 846, 1101, 405, 125 | S. 1 - 0 - 0 | image had no annotations; dosage_instructions annotated from the image |
| 17.0 | remarks | HANDWRITTEN_ENTRY | 1521, 1026, 270, 142 | -30 3/19 / -30 5/20 | image had no annotations; remarks annotated from the image |
| 18.0 | medication_name | HANDWRITTEN_ENTRY | 1029, 1158, 753, 134 | Atorvastatin 40g/tab # 100 | image had no annotations; medication_name annotated from the image |
| 19.0 | dosage_instructions | HANDWRITTEN_ENTRY | 877, 1310, 577, 120 | S. 0 - 0 - 1 | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | remarks | HANDWRITTEN_ENTRY | 1480, 1274, 345, 66 | -20 5/20 -30 3/19 | image had no annotations; remarks annotated from the image |
| 21.0 | license_no | STAMP_OR_SEAL | 1620, 1324, 261, 112 | Lalaine R. De La Cruz, MD / Internal Medicine / Lic. No. 0147222 | image had no annotations; license_no annotated from the image |
| 22.0 | doctor_signature | SIGNATURE | 1704, 1333, 65, 122 |  | image had no annotations; doctor_signature annotated from the image |
| 23.0 | medication_name | HANDWRITTEN_ENTRY | 1058, 1417, 841, 154 | Metoprolol succinate 47.5 g/tab #100 | image had no annotations; medication_name annotated from the image |
| 24.0 | dosage_instructions | HANDWRITTEN_ENTRY | 872, 1598, 823, 112 | S. 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 25.0 | medication_name | HANDWRITTEN_ENTRY | 1049, 1737, 781, 112 | Vitamin B complex tab # 100 | image had no annotations; medication_name annotated from the image |
| 26.0 | remarks | HANDWRITTEN_ENTRY | 1713, 1802, 177, 66 | -20 3/3 | image had no annotations; remarks annotated from the image |
| 27.0 | dosage_instructions | HANDWRITTEN_ENTRY | 942, 1867, 558, 131 | S. 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 28.0 | license_no | STAMP_OR_SEAL | 1536, 1914, 270, 130 | Lalaine R. De La Cruz, MD / Internal Medicine / Lic. No. 0147222 | image had no annotations; license_no annotated from the image |
| 29.0 | doctor_signature | SIGNATURE | 1676, 1895, 56, 149 |  | image had no annotations; doctor_signature annotated from the image |
| 30.0 | remarks | HANDWRITTEN_ENTRY | 682, 2062, 228, 159 | back / 7/20/26 | image had no annotations; remarks annotated from the image |
| 31.0 | remarks | HANDWRITTEN_ENTRY | 1035, 2071, 391, 140 | 4/1 *3/20 4/20 | image had no annotations; remarks annotated from the image |
| 32.0 | document_number | FORM_SECTION | 1597, 2178, 256, 43 | SJMC-NSO-2025-0032.2 | image had no annotations; document_number annotated from the image |
| 33.0 | medication_name | HANDWRITTEN_ENTRY | 2362, 702, 759, 78 | Amlodipine 10g/tab # 100 | image had no annotations; medication_name annotated from the image |
| 34.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2461, 865, 493, 176 | 1 tab once a day / at evening. | image had no annotations; dosage_instructions annotated from the image |
| 35.0 | remarks | HANDWRITTEN_ENTRY | 2984, 762, 208, 176 | -30 3/19 / -30 5/20 | image had no annotations; remarks annotated from the image |
| 36.0 | license_no | STAMP_OR_SEAL | 2711, 1118, 259, 129 | Lalaine R. De La Cruz, MD / Internal Medicine / Lic. No. 0147222 | image had no annotations; license_no annotated from the image |
| 37.0 | doctor_signature | SIGNATURE | 2746, 1118, 113, 169 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_060.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 684, 1166, 173, 114 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1505, 1175, 97, 101 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 893, 1152, 554, 84 | SAN JUAN MEDICAL CENTER / (Dr. Lorenzo M. Hocson Memorial Hospital) | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 888, 1236, 568, 37 | 71 N. Domingo St., Balong Bato, San Juan City | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 1033, 1273, 274, 36 | 87254064/ 87243461 | image had no annotations; contact_no annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1442, 1279, 214, 87 | 2/13/26 | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 888, 1361, 255, 74 | BALUYOT, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 1143, 1361, 223, 74 | ERLINDA | image had no annotations; first_name annotated from the image |
| 9.0 | address | HANDWRITTEN_ENTRY | 952, 1422, 110, 52 | SJC | image had no annotations; address annotated from the image |
| 10.0 | age | HANDWRITTEN_ENTRY | 1269, 1480, 88, 58 | 72 | image had no annotations; age annotated from the image |
| 11.0 | sex | HANDWRITTEN_ENTRY | 1469, 1466, 83, 76 | F | image had no annotations; sex annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 779, 1561, 850, 181 | 1.) Losartan 50mg tab #100 / (Lifezar) | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 829, 1740, 414, 84 | S: 1 - 0 - 0 | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | HANDWRITTEN_ENTRY | 661, 1820, 977, 176 | 2) Atorvastatin 40mg tab #100 / (AVAMAX) | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | HANDWRITTEN_ENTRY | 802, 1994, 400, 75 | S: 0 - 0 - 1 | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | remarks | HANDWRITTEN_ENTRY | 1483, 1656, 169, 64 | -30 3/19 | image had no annotations; remarks annotated from the image |
| 17.0 | remarks | HANDWRITTEN_ENTRY | 1424, 2051, 141, 50 | -30 3/19 | image had no annotations; remarks annotated from the image |
| 18.0 | doctor_signature | SIGNATURE | 1365, 2196, 196, 222 |  | image had no annotations; doctor_signature annotated from the image |
| 19.0 | license_no | STAMP_OR_SEAL | 1255, 2290, 445, 128 | Paul Jude Melson B. Aquino, MD / INTERNAL MEDICINE / 0159265 | image had no annotations; license_no annotated from the image |
| 20.0 | document_number | FORM_SECTION | 1437, 2474, 260, 44 | SJMC-NSO-2024-000 | image had no annotations; document_number annotated from the image |

### med_a_061.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 435, 1023, 302, 272 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 727, 1076, 1176, 66 | MEDGO LABORATORY AND DIAGNOSTIC CENTER | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 780, 1145, 1060, 29 | MEDGO COMPLEX UNIT 102 103 & 104 DONA SOLEDAD EXTENSION BRGY. DON BOSCO, PARANAQUE CITY | image had no annotations; address annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 989, 1186, 637, 66 |  | image had no annotations; contact_no annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 879, 1332, 146, 62 | Baluyot, | image had no annotations; surname annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 1025, 1332, 183, 62 | Erlinda | image had no annotations; first_name annotated from the image |
| 7.0 | date_issue | HANDWRITTEN_ENTRY | 1590, 1321, 198, 68 | 5/10/2026 | image had no annotations; date_issue annotated from the image |
| 8.0 | age | HANDWRITTEN_ENTRY | 1579, 1405, 83, 57 | 72 | image had no annotations; age annotated from the image |
| 9.0 | sex | HANDWRITTEN_ENTRY | 1663, 1405, 47, 57 | F | image had no annotations; sex annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 638, 1666, 941, 83 | 1 Losartan 50mg/tab #90 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 738, 1744, 637, 73 | Sig. 1 —— 0 —— 0 | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 618, 1881, 1029, 98 | 2 Atorvastatin 10mg/tab #90 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 701, 1980, 658, 83 | Sig. 0 —— 0 —— 1 | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | HANDWRITTEN_ENTRY | 628, 2147, 1050, 104 | 3 Amlodipine 5mg/tab #90 | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | HANDWRITTEN_ENTRY | 701, 2252, 684, 88 | Sig. 0 —— 0 —— 1 | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | license_no | STAMP_OR_SEAL | 1375, 2811, 303, 83 | I. Peteros, RMT, MD / Lic. No. 0178171 | image had no annotations; license_no annotated from the image |
| 17.0 | doctor_signature | SIGNATURE | 1396, 2779, 188, 240 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_062.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 637, 1080, 161, 153 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1445, 1092, 168, 172 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 811, 1096, 617, 62 | BALONG-BATO HEALTH CENTER | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 873, 1156, 493, 84 | 19 F. Roman Street / Brgy. Balong-Bato, San Juan City | image had no annotations; address annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 1314, 1270, 280, 64 | May 21, 2026 | image had no annotations; date_issue annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 827, 1343, 180, 49 | ERLINDA | image had no annotations; first_name annotated from the image |
| 7.0 | middle_initial | HANDWRITTEN_ENTRY | 1039, 1351, 37, 41 | A | image had no annotations; middle_initial annotated from the image |
| 8.0 | surname | HANDWRITTEN_ENTRY | 1086, 1347, 176, 49 | BALUYOT | image had no annotations; surname annotated from the image |
| 9.0 | age | HANDWRITTEN_ENTRY | 1422, 1440, 72, 48 | 72 | image had no annotations; age annotated from the image |
| 10.0 | sex | HANDWRITTEN_ENTRY | 1499, 1440, 53, 48 | F | image had no annotations; sex annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 610, 1706, 899, 64 | 1 Losartan 50mg/tab #30 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 634, 1795, 883, 145 | Sig: Take one (1) tablet once a day / in the morning | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 580, 1954, 925, 75 | 2 Amlodipine 10mg/tab #30 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 637, 2066, 891, 137 | Sig: Take one (1) tablet once a day / at night | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 549, 2259, 937, 87 | 3 Atorvastatin 40mg/tab #30 | image had no annotations; medication_name annotated from the image |
| 16.0 | dosage_instructions | HANDWRITTEN_ENTRY | 626, 2355, 891, 138 | Sig: Take one (1) tablet once a day / at night | image had no annotations; dosage_instructions annotated from the image |
| 17.0 | doctor_name | HANDWRITTEN_ENTRY | 1124, 2549, 308, 56 | ROWENA MARCOS | image had no annotations; doctor_name annotated from the image |
| 18.0 | doctor_signature | SIGNATURE | 1414, 2467, 238, 188 |  | image had no annotations; doctor_signature annotated from the image |
| 19.0 | license_no | HANDWRITTEN_ENTRY | 1113, 2618, 269, 60 | Lic # 102235 | image had no annotations; license_no annotated from the image |

### med_a_063.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 176, 1174, 166, 163 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 993, 1171, 171, 166 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 355, 1186, 622, 47 | BALONG-BATO HEALTH CENTER | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 420, 1233, 495, 84 | 19 F. Roman Street / Brgy. Balong-Bato, San Juan City | image had no annotations; address annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 879, 1346, 250, 56 | May 21, 2026 | image had no annotations; date_issue annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 397, 1434, 167, 45 | ERLINDA | image had no annotations; first_name annotated from the image |
| 7.0 | middle_initial | HANDWRITTEN_ENTRY | 588, 1434, 37, 45 | A. | image had no annotations; middle_initial annotated from the image |
| 8.0 | surname | HANDWRITTEN_ENTRY | 646, 1434, 162, 48 | BALUYOT | image had no annotations; surname annotated from the image |
| 9.0 | age | HANDWRITTEN_ENTRY | 978, 1518, 71, 48 | 72 | image had no annotations; age annotated from the image |
| 10.0 | sex | HANDWRITTEN_ENTRY | 1051, 1518, 48, 48 | F | image had no annotations; sex annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 118, 1793, 985, 89 | 4 Metoprolol succinate 47.5mg/tab #30 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 203, 1882, 781, 74 | Sig: Take one (1) tablet once a day | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 126, 1992, 946, 108 | 5 Trimetazidine 35mg/tab #60 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 195, 2100, 931, 215 | Sig: Take one (1) tablet in the morning / and one (1) tablet in the evening / aftermeals | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 130, 2328, 881, 86 | 6 Vitamin B complex tab #30 | image had no annotations; medication_name annotated from the image |
| 16.0 | dosage_instructions | HANDWRITTEN_ENTRY | 203, 2414, 854, 100 | Sig: Take one (1) tablet once a day | image had no annotations; dosage_instructions annotated from the image |
| 17.0 | doctor_signature | SIGNATURE | 1008, 2496, 175, 201 |  | image had no annotations; doctor_signature annotated from the image |
| 18.0 | doctor_name | HANDWRITTEN_ENTRY | 707, 2630, 281, 44 | ROWENA MARCOS | image had no annotations; doctor_name annotated from the image |
| 19.0 | license_no | HANDWRITTEN_ENTRY | 699, 2679, 289, 64 | Lic # 102235 | image had no annotations; license_no annotated from the image |

### med_a_064.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 235, 1247, 276, 195 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 291, 1321, 294, 158 | Brother Francisco / Perez Clinic | image had no annotations; hospital_name annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 581, 1031, 700, 226 | ST. JOHN CALABRIA FOUNDATION, INC. | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 593, 1099, 584, 232 | Calabrian Compound, San Lorenzo Ruiz / Bgy. San Juan, Taytay, Rizal – 1920 | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 612, 1136, 737, 263 | Landline no. (632) 8-4265113 / Mobile no. 09154659330 / Email: bfpc.calabrians@gmail.com / clinic.calabrians@gmail.com | image had no annotations; contact_no annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1000, 1216, 485, 202 | March 27, 2025 | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 433, 1519, 263, 133 | FALCON, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 692, 1401, 448, 177 | FRANCISCA | image had no annotations; first_name annotated from the image |
| 9.0 | purpose | HANDWRITTEN_ENTRY | 716, 1556, 442, 145 | CP Clearance | image had no annotations; purpose annotated from the image |
| 10.0 | age | HANDWRITTEN_ENTRY | 568, 1790, 91, 78 | 68 | image had no annotations; age annotated from the image |
| 11.0 | sex | HANDWRITTEN_ENTRY | 1019, 1624, 250, 139 | female | image had no annotations; sex annotated from the image |
| 12.0 | purpose | HANDWRITTEN_ENTRY | 482, 1728, 1139, 282 | for CP clearance prior to Cataract Sx. | image had no annotations; purpose annotated from the image |
| 13.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 458, 1790, 1212, 750 | (-) hx HPN, (-) DM, (-) asthma / (-) PTB / (+) Breast surgery for Breast CA stage I / on ANASTROZOLE, Caltrate / (-) cough, (-) fever | image had no annotations; findings_or_diagnosis annotated from the image |
| 14.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 1080, 2308, 763, 220 | chest X-ray: Surgical clips, apical density | image had no annotations; findings_or_diagnosis annotated from the image |
| 15.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 513, 2530, 479, 269 | CBC (N) / FBS: 4.96 | image had no annotations; findings_or_diagnosis annotated from the image |
| 16.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 624, 2641, 762, 294 | BP 130/90  HR: 86 | image had no annotations; findings_or_diagnosis annotated from the image |
| 17.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 846, 2653, 997, 417 | chest: clear breath sounds / CV: regular rate (N) rhythm | image had no annotations; findings_or_diagnosis annotated from the image |
| 18.0 | diagnosis | HANDWRITTEN_ENTRY | 605, 2838, 1077, 454 | A: Low risk for CP complication / May go ahead | image had no annotations; diagnosis annotated from the image |
| 19.0 | license_no | STAMP_OR_SEAL | 1327, 2888, 577, 380 | Irene S. Sanchez, M.D. / Internal Medicine FPCP / Lic. No. 72601 | image had no annotations; license_no annotated from the image |
| 20.0 | doctor_signature | SIGNATURE | 1524, 2851, 405, 232 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_065.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | hospital_name | FORM_SECTION | 463, 639, 1754, 155 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 2.0 | address | FORM_SECTION | 665, 794, 1330, 68 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 3.0 | contact_no | FORM_SECTION | 531, 862, 562, 68 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 1103, 862, 1040, 68 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 685, 1003, 206, 97 | Falcon, | image had no annotations; surname annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 968, 1009, 354, 98 | Francisca | image had no annotations; first_name annotated from the image |
| 7.0 | date_issue | HANDWRITTEN_ENTRY | 1695, 1009, 260, 138 | 4/10/25 | image had no annotations; date_issue annotated from the image |
| 8.0 | medication_name | HANDWRITTEN_ENTRY | 470, 1184, 1545, 224 | 1 Brimonidine + timolol (Combigan) #1 | image had no annotations; medication_name annotated from the image |
| 9.0 | dosage_instructions | HANDWRITTEN_ENTRY | 605, 1410, 1444, 160 | Sig. 1 drop to left eye 3x a day | image had no annotations; dosage_instructions annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 423, 1555, 1478, 225 | 2 Acetazolamide 250mg/tab #21 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 712, 1752, 731, 244 | Sig. 1 tab 3x a day | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | doctor_name | HANDWRITTEN_ENTRY | 1695, 1669, 610, 118 | Leandro Rivera MD | image had no annotations; doctor_name annotated from the image |
| 13.0 | license_no | HANDWRITTEN_ENTRY | 1615, 1797, 643, 91 | Lic. No. 0139401 | image had no annotations; license_no annotated from the image |
| 14.0 | doctor_signature | SIGNATURE | 1850, 1521, 387, 401 |  | image had no annotations; doctor_signature annotated from the image |
| 15.0 | hospital_name | FORM_SECTION | 504, 2228, 1767, 162 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 16.0 | address | FORM_SECTION | 706, 2392, 1343, 70 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 17.0 | contact_no | FORM_SECTION | 571, 2462, 569, 72 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 18.0 | contact_no | FORM_SECTION | 1150, 2462, 1040, 72 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 19.0 | surname | HANDWRITTEN_ENTRY | 719, 2632, 257, 111 | Falcon, | image had no annotations; surname annotated from the image |
| 20.0 | first_name | HANDWRITTEN_ENTRY | 976, 2632, 359, 111 | Francisca | image had no annotations; first_name annotated from the image |
| 21.0 | age | HANDWRITTEN_ENTRY | 1466, 2632, 118, 104 | 68 | image had no annotations; age annotated from the image |
| 22.0 | sex | HANDWRITTEN_ENTRY | 1615, 2632, 97, 104 | F | image had no annotations; sex annotated from the image |
| 23.0 | date_issue | HANDWRITTEN_ENTRY | 1837, 2619, 421, 165 | 4/11/2025 | image had no annotations; date_issue annotated from the image |
| 24.0 | medication_name | HANDWRITTEN_ENTRY | 504, 2841, 1383, 145 | 1 Dorzolamide eye drops #2 | image had no annotations; medication_name annotated from the image |
| 25.0 | dosage_instructions | HANDWRITTEN_ENTRY | 881, 3003, 1006, 265 | Sig. 1 drop to left eye / 3x a day | image had no annotations; dosage_instructions annotated from the image |
| 26.0 | doctor_name | HANDWRITTEN_ENTRY | 1763, 3339, 555, 104 | Jan Cerqueira, MD | image had no annotations; doctor_name annotated from the image |
| 27.0 | license_no | HANDWRITTEN_ENTRY | 1648, 3400, 697, 111 | Lic. No. 137912 | image had no annotations; license_no annotated from the image |
| 28.0 | doctor_signature | SIGNATURE | 1958, 3097, 327, 495 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_066.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | hospital_name | FORM_SECTION | 722, 1228, 1568, 164 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 2.0 | address | FORM_SECTION | 960, 1390, 1086, 53 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 3.0 | contact_no | FORM_SECTION | 847, 1441, 462, 62 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 1316, 1433, 855, 67 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 1108, 1591, 201, 87 | FALCON, | image had no annotations; surname annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 1400, 1609, 301, 75 | FRANCISCA | image had no annotations; first_name annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 1792, 1621, 85, 69 | 68 | image had no annotations; age annotated from the image |
| 8.0 | sex | HANDWRITTEN_ENTRY | 1877, 1621, 68, 69 | F | image had no annotations; sex annotated from the image |
| 9.0 | date_issue | HANDWRITTEN_ENTRY | 1995, 1621, 271, 81 | 4/21/2025 | image had no annotations; date_issue annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 1328, 1757, 819, 189 | Potassium Chloride tab #7 / K-Lyte | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1067, 2049, 1027, 129 | 1 tab once a day x 7 days | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | doctor_name | HANDWRITTEN_ENTRY | 1982, 2203, 398, 82 | Dr. Flaminiano | image had no annotations; doctor_name annotated from the image |
| 13.0 | license_no | HANDWRITTEN_ENTRY | 1893, 2281, 456, 93 | Lic. No.: 86155 | image had no annotations; license_no annotated from the image |

### med_a_067.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 750, 530, 708, 170 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 460, 710, 1210, 80 | NEPHROCARE HEALTH CARE SERVICES PHILIPPINES INC. | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 540, 790, 1060, 60 | 182 VBM Building A. Bonifacio Street Bgy. Tañong, Marikina City | image had no annotations; address annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 848, 850, 455, 45 | Cell Phone #: 09694283305 | image had no annotations; contact_no annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 740, 895, 668, 60 | E-mail: ph.mrk.abs.cm@nephroplus.com | image had no annotations; contact_no annotated from the image |
| 6.0 | document_title | FORM_SECTION | 891, 1110, 379, 68 | PRESCRIPTION | image had no annotations; document_title annotated from the image |
| 7.0 | surname | FORM_SECTION | 401, 1229, 292, 51 | EVANGELISTA, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | FORM_SECTION | 693, 1229, 143, 51 | EDGAR | image had no annotations; first_name annotated from the image |
| 9.0 | middle_name | FORM_SECTION | 836, 1229, 210, 51 | SUMALJAG | image had no annotations; middle_name annotated from the image |
| 10.0 | age | FORM_SECTION | 1520, 1231, 52, 49 | 61 | image had no annotations; age annotated from the image |
| 11.0 | sex | FORM_SECTION | 1586, 1231, 94, 49 | Male | image had no annotations; sex annotated from the image |
| 12.0 | address | FORM_SECTION | 389, 1283, 950, 52 | #3 Catherine St. Sta. Teresita Village, Lamuan, Marikina | image had no annotations; address annotated from the image |
| 13.0 | date_issue | FORM_SECTION | 1488, 1281, 239, 56 | July 15, 2025 | image had no annotations; date_issue annotated from the image |
| 14.0 | medication_name | FORM_SECTION | 389, 1705, 1002, 57 | Carvedilol 12.5mg, OD #30 | image had no annotations; medication_name annotated from the image |
| 15.0 | medication_name | FORM_SECTION | 391, 1751, 1011, 65 | Irbesartan 300mg, OD #30 | image had no annotations; medication_name annotated from the image |
| 16.0 | medication_name | FORM_SECTION | 394, 1807, 1008, 59 | Amlodipine 10mg, OD #60 | image had no annotations; medication_name annotated from the image |
| 17.0 | medication_name | FORM_SECTION | 398, 1859, 1004, 64 | Metoprolol 50mg, BID #60 | image had no annotations; medication_name annotated from the image |
| 18.0 | medication_name | FORM_SECTION | 398, 1922, 1004, 61 | Losartan 50mg, OD #60 | image had no annotations; medication_name annotated from the image |
| 19.0 | medication_name | FORM_SECTION | 398, 1981, 1004, 65 | Glimepiride 2mg, OD #60 | image had no annotations; medication_name annotated from the image |
| 20.0 | medication_name | FORM_SECTION | 405, 2045, 993, 60 | Metformin 500mg,OD #60 | image had no annotations; medication_name annotated from the image |
| 21.0 | medication_name | FORM_SECTION | 405, 2102, 1001, 60 | Betahistine Hydrochloride 16mg, TID #30 | image had no annotations; medication_name annotated from the image |
| 22.0 | medication_name | FORM_SECTION | 407, 2163, 999, 57 | Multivitamins, OD #30 | image had no annotations; medication_name annotated from the image |
| 23.0 | medication_name | FORM_SECTION | 407, 2226, 1002, 53 | Tranexamic Acid, TID #30 | image had no annotations; medication_name annotated from the image |
| 24.0 | medication_name | FORM_SECTION | 407, 2282, 1002, 71 | Epoetin Alfa 4000 IU/INJ SQ, 3x/week #24 | image had no annotations; medication_name annotated from the image |
| 25.0 | doctor_signature | SIGNATURE | 413, 2563, 375, 136 |  | image had no annotations; doctor_signature annotated from the image |
| 26.0 | doctor_name | HANDWRITTEN_ENTRY | 198, 2653, 734, 124 | Delbric C. Langones M.D. | image had no annotations; doctor_name annotated from the image |
| 27.0 | license_no | HANDWRITTEN_ENTRY | 282, 2767, 560, 68 | LIC #: 101318 | image had no annotations; license_no annotated from the image |
| 28.0 | ptr_no | HANDWRITTEN_ENTRY | 282, 2832, 584, 68 | PTR: 9591280 | image had no annotations; ptr_no annotated from the image |
| 29.0 | remarks | FORM_SECTION | 1548, 2924, 334, 60 | not valid w/out dry seal | image had no annotations; remarks annotated from the image |

### med_a_068.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 719, 958, 206, 195 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 947, 932, 892, 71 | MANAOIS DIAGNOSTIC MEDICAL - MATERNITY CL | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 968, 1008, 485, 35 | 0985 M Naval Street San Jose, Navotas City | image had no annotations; address annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 973, 1041, 285, 28 | 09338520417/8351-8815 | image had no annotations; contact_no annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 973, 1069, 401, 34 | manaoisdiagnostic.clinic@gmail.com | image had no annotations; contact_no annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 973, 1259, 142, 69 | Ramos, | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 1142, 1249, 184, 68 | Josiela | image had no annotations; first_name annotated from the image |
| 8.0 | date_issue | HANDWRITTEN_ENTRY | 1581, 1233, 290, 73 | May 19, 2025 | image had no annotations; date_issue annotated from the image |
| 9.0 | age | HANDWRITTEN_ENTRY | 1628, 1291, 74, 58 | 48 | image had no annotations; age annotated from the image |
| 10.0 | procedure | HANDWRITTEN_ENTRY | 1036, 1524, 914, 121 | Contemplated procedure: Retinal detachment / repair (L) | image had no annotations; procedure annotated from the image |
| 11.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 846, 1735, 1093, 454 | Past medical History: / CKD 5 secondary to DM nephropathy - Nov 2023 / DM type II - 2017 on Insulin glargine 10units OD / HPN - 2024 - on maintenance / HD - 3x/wk - TTHS - with perm cath (R) | image had no annotations; findings_or_diagnosis annotated from the image |
| 12.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 857, 2268, 966, 137 | Patient CAP-LR - May 9, Ciprofloxacin BID / for 7 days | image had no annotations; findings_or_diagnosis annotated from the image |
| 13.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 778, 2475, 712, 205 | May 14 - repeat xray noted / noted dec pleural effusion (L) | image had no annotations; findings_or_diagnosis annotated from the image |
| 14.0 | license_no | STAMP_OR_SEAL | 1649, 2496, 280, 121 | JORQUIZA SALVADOR, MD / INTERNAL MEDICINE / 135955 | image had no annotations; license_no annotated from the image |
| 15.0 | doctor_signature | SIGNATURE | 1692, 2422, 184, 290 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_069.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 888, 790, 488, 139 |  | image had no annotations; logo annotated from the image |
| 2.0 | remarks | HANDWRITTEN_ENTRY | 1429, 724, 481, 125 | DIALYSIS PATIENT | image had no annotations; remarks annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 829, 975, 626, 53 | AXCESS HEALTH CARE INC. | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 459, 1038, 1366, 49 | G/F Cenel Place, 239, Gen. Luna St., Cor. Burgos St., Concepcion, Malabon City | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 585, 1091, 1114, 49 | Contact Nos.: +63 917 144 0220 / +63 919 098 8463 / 505 7968 | image had no annotations; contact_no annotated from the image |
| 6.0 | date_issue | FORM_SECTION | 1561, 1276, 336, 48 | FEBRUARY 19, 2025 | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | FORM_SECTION | 410, 1355, 138, 45 | RAMOS, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | FORM_SECTION | 556, 1355, 137, 45 | JOSIELA | image had no annotations; first_name annotated from the image |
| 9.0 | sex | FORM_SECTION | 1598, 1361, 144, 45 | FEMALE | image had no annotations; sex annotated from the image |
| 10.0 | address | FORM_SECTION | 441, 1434, 239, 45 | NAVOTS, CITY | image had no annotations; address annotated from the image |
| 11.0 | age | FORM_SECTION | 1536, 1441, 245, 44 | 48 YEARS OLD | image had no annotations; age annotated from the image |
| 12.0 | medication_name | FORM_SECTION | 369, 1678, 549, 51 | Feso4 325mg 1tab 3x a day # 300 | image had no annotations; medication_name annotated from the image |
| 13.0 | medication_name | FORM_SECTION | 363, 1761, 793, 50 | Sevelamer 800mg 1tab with meal 3x a day # 300 | image had no annotations; medication_name annotated from the image |
| 14.0 | medication_name | FORM_SECTION | 363, 1840, 522, 54 | Febuxostat 40mg 1tab OD #100 | image had no annotations; medication_name annotated from the image |
| 15.0 | medication_name | FORM_SECTION | 360, 1922, 539, 52 | Telmisartan 80mg 1tab OD #100 | image had no annotations; medication_name annotated from the image |
| 16.0 | medication_name | FORM_SECTION | 369, 2001, 774, 56 | Epo 4000 IU/ml 1 inject 3x a week after HD #36 | image had no annotations; medication_name annotated from the image |
| 17.0 | medication_name | FORM_SECTION | 356, 2084, 536, 52 | Amlodipine 10mg 1tab OD #100 | image had no annotations; medication_name annotated from the image |
| 18.0 | medication_name | FORM_SECTION | 354, 2166, 620, 52 | Furosemide 40mg 1tab 3x a day #300 | image had no annotations; medication_name annotated from the image |
| 19.0 | medication_name | FORM_SECTION | 350, 2245, 465, 54 | Insulin glargine bed time #3 | image had no annotations; medication_name annotated from the image |
| 20.0 | medication_name | FORM_SECTION | 350, 2328, 459, 55 | Atorvastatin 40mg 1tab OD | image had no annotations; medication_name annotated from the image |
| 21.0 | medication_name | FORM_SECTION | 347, 2410, 406, 53 | Vitamin C 1tab OD #100 | image had no annotations; medication_name annotated from the image |
| 22.0 | doctor_signature | SIGNATURE | 426, 2551, 304, 152 |  | image had no annotations; doctor_signature annotated from the image |
| 23.0 | doctor_name | FORM_SECTION | 256, 2664, 674, 48 | PASCO, MARK ANTHONY REMONTE, MD. | image had no annotations; doctor_name annotated from the image |
| 24.0 | designation | FORM_SECTION | 252, 2715, 315, 44 | In-House Physician | image had no annotations; designation annotated from the image |
| 25.0 | hospital_name | FORM_SECTION | 252, 2761, 377, 49 | Axcess Health Care Inc | image had no annotations; hospital_name annotated from the image |
| 26.0 | ptr_no | FORM_SECTION | 252, 2814, 234, 49 | PTR: 5275176 | image had no annotations; ptr_no annotated from the image |
| 27.0 | license_no | FORM_SECTION | 249, 2864, 342, 52 | License no. 0124821 | image had no annotations; license_no annotated from the image |

### med_a_070.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 599, 359, 1935, 135 | MELISSA CLAIRE UY, MD, FPCP, FPCEDM | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 922, 476, 1274, 168 | Internal Medicine - Endocrinology / Fellow, Philippine College of Physicians / Fellow, Philippine College of Endocrinology, Diabetes and Metabolism | image had no annotations; designation annotated from the image |
| 3.0 | logo | LOGO | 641, 659, 96, 90 |  | image had no annotations; logo annotated from the image |
| 4.0 | hospital_name | FORM_SECTION | 739, 653, 478, 96 | CHINESE GENERAL HOSPITAL / AND MEDICAL CENTER | image had no annotations; hospital_name annotated from the image |
| 5.0 | address | FORM_SECTION | 641, 746, 494, 48 | Rm 915, Medical Arts Building (MAB) | image had no annotations; address annotated from the image |
| 6.0 | contact_no | FORM_SECTION | 641, 837, 531, 47 | 8711-4141 local 1915 / 0995-5440323 | image had no annotations; contact_no annotated from the image |
| 7.0 | logo | LOGO | 1886, 653, 88, 66 |  | image had no annotations; logo annotated from the image |
| 8.0 | hospital_name | FORM_SECTION | 1980, 630, 399, 89 | DR. JESUS C. DELGADO / MEMORIAL HOSPITAL | image had no annotations; hospital_name annotated from the image |
| 9.0 | address | FORM_SECTION | 1886, 725, 358, 46 | Rm B5, Basement Clinics | image had no annotations; address annotated from the image |
| 10.0 | contact_no | FORM_SECTION | 1886, 803, 561, 51 | 8924-4051 (local 305) / 0905-3836238 | image had no annotations; contact_no annotated from the image |
| 11.0 | first_name | HANDWRITTEN_ENTRY | 881, 938, 216, 126 | Rogel | image had no annotations; first_name annotated from the image |
| 12.0 | surname | HANDWRITTEN_ENTRY | 1174, 945, 276, 81 | Antonio | image had no annotations; surname annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 584, 1435, 1005, 135 | 1 Insuget 70/30 / Novomix  200 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 1435, 524, 135 | 34  0  24 | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 584, 1570, 1005, 146 | 2 Sitagliptin (Arantha) 50mg  200 | image had no annotations; medication_name annotated from the image |
| 16.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 1570, 524, 146 | 1  0  0 | image had no annotations; dosage_instructions annotated from the image |
| 17.0 | medication_name | HANDWRITTEN_ENTRY | 584, 1720, 1005, 146 | 3 Amlife 100/10mg  200 | image had no annotations; medication_name annotated from the image |
| 18.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 1720, 524, 146 | 1  0  0 | image had no annotations; dosage_instructions annotated from the image |
| 19.0 | medication_name | HANDWRITTEN_ENTRY | 584, 1870, 1005, 168 |  | image had no annotations; medication_name annotated from the image |
| 20.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 1870, 524, 168 | 1  1  1 | image had no annotations; dosage_instructions annotated from the image |
| 21.0 | medication_name | HANDWRITTEN_ENTRY | 584, 2038, 1005, 147 | 5 Atorvastatin (Avator) 20mg  200 | image had no annotations; medication_name annotated from the image |
| 22.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 2038, 524, 147 | 0  0  1 | image had no annotations; dosage_instructions annotated from the image |
| 23.0 | medication_name | HANDWRITTEN_ENTRY | 584, 2185, 1005, 146 | 6 Clopidogrel (Norplat) 75mg  200 | image had no annotations; medication_name annotated from the image |
| 24.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 2185, 524, 146 | 0  1  0 | image had no annotations; dosage_instructions annotated from the image |
| 25.0 | medication_name | HANDWRITTEN_ENTRY | 584, 2335, 1005, 145 | 7 BD ultrafine 4mm  200 | image had no annotations; medication_name annotated from the image |
| 26.0 | medication_name | HANDWRITTEN_ENTRY | 584, 2485, 1005, 153 | 8 lancets  200 | image had no annotations; medication_name annotated from the image |
| 27.0 | medication_name | HANDWRITTEN_ENTRY | 584, 2642, 1005, 161 | 9 glucometer strips  200 | image had no annotations; medication_name annotated from the image |
| 28.0 | medication_name | HANDWRITTEN_ENTRY | 584, 2803, 1005, 195 | 10 Clonipres 75mg  200 | image had no annotations; medication_name annotated from the image |
| 29.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1608, 2803, 524, 195 | 1  1  1 | image had no annotations; dosage_instructions annotated from the image |
| 30.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2139, 1450, 432, 120 | before meal | image had no annotations; dosage_instructions annotated from the image |
| 31.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2193, 1618, 360, 645 | after meal | image had no annotations; dosage_instructions annotated from the image |
| 32.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2166, 2867, 423, 131 | for SBP ≥ 160 | image had no annotations; dosage_instructions annotated from the image |
| 33.0 | doctor_signature | SIGNATURE | 2013, 3292, 426, 305 |  | image had no annotations; doctor_signature annotated from the image |
| 34.0 | doctor_name | FORM_SECTION | 1990, 3385, 615, 67 | MELISSA CLAIRE UY, M.D. | image had no annotations; doctor_name annotated from the image |
| 35.0 | license_no | FORM_SECTION | 1990, 3452, 615, 83 | Lic No.: 0118886 | image had no annotations; license_no annotated from the image |

### med_a_071.jpeg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 786, 309, 1623, 99 | PETER PAUL L. UY, MD, FPCP, FPSG, FPSDE | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 1160, 399, 835, 69 | Internal Medicine - Gastroenterology | image had no annotations; designation annotated from the image |
| 3.0 | logo | LOGO | 1033, 496, 92, 86 |  | image had no annotations; logo annotated from the image |
| 4.0 | hospital_name | FORM_SECTION | 1127, 496, 914, 64 | CHINESE GENERAL HOSPITAL AND MEDICAL CENTER | image had no annotations; hospital_name annotated from the image |
| 5.0 | address | FORM_SECTION | 1321, 552, 520, 43 | Rm 915, Medical Arts Building (MAB) | image had no annotations; address annotated from the image |
| 6.0 | contact_no | FORM_SECTION | 1297, 637, 567, 49 | 8711-4141 local 1915 / 0995-5440323 | image had no annotations; contact_no annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 1026, 757, 308, 106 | ANTONIO, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 1347, 750, 254, 86 | ROGEL | image had no annotations; first_name annotated from the image |
| 9.0 | date_issue | HANDWRITTEN_ENTRY | 2096, 737, 327, 85 |  | image had no annotations; date_issue annotated from the image |
| 10.0 | age | HANDWRITTEN_ENTRY | 2009, 844, 126, 79 | 58 | image had no annotations; age annotated from the image |
| 11.0 | sex | HANDWRITTEN_ENTRY | 2283, 877, 113, 52 | M | image had no annotations; sex annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 953, 1098, 1409, 273 | 1) Tenofovir (Tenofo B) 300mg/tab / # 200 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1321, 1419, 272, 139 | (1-0-0) | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | HANDWRITTEN_ENTRY | 946, 1579, 1343, 300 | 2) Propranolol (Inderal) 40mg/tab / # 300 | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1301, 1940, 279, 106 | (1-0-1) | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | medication_name | HANDWRITTEN_ENTRY | 926, 2067, 1329, 354 | 3) Silymarin (Liver Prime) / # 300 | image had no annotations; medication_name annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1314, 2475, 279, 113 | (1-0-1) | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | medication_name | HANDWRITTEN_ENTRY | 919, 2589, 1457, 326 | 4) Lactulose (Movelax) 120ml / # 13 | image had no annotations; medication_name annotated from the image |
| 19.0 | dosage_instructions | HANDWRITTEN_ENTRY | 966, 2810, 1042, 466 | 30cc at bed time as / needed for / constipation | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | remarks | HANDWRITTEN_ENTRY | 1989, 1272, 293, 139 | quantity | image had no annotations; remarks annotated from the image |
| 21.0 | remarks | HANDWRITTEN_ENTRY | 1936, 1767, 306, 139 | quantity | image had no annotations; remarks annotated from the image |
| 22.0 | remarks | HANDWRITTEN_ENTRY | 2043, 2302, 313, 152 | quantity | image had no annotations; remarks annotated from the image |
| 23.0 | remarks | HANDWRITTEN_ENTRY | 639, 2669, 219, 72 | 367.00 | image had no annotations; remarks annotated from the image |
| 24.0 | doctor_signature | SIGNATURE | 2083, 2716, 313, 260 |  | image had no annotations; doctor_signature annotated from the image |
| 25.0 | doctor_name | FORM_SECTION | 1929, 2950, 560, 66 | PETER PAUL L. UY, M.D. | image had no annotations; doctor_name annotated from the image |
| 26.0 | license_no | FORM_SECTION | 1929, 3024, 560, 72 | Lic No.: 113078 | image had no annotations; license_no annotated from the image |

### med_a_072.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | issuing_authority | FORM_SECTION | 943, 425, 481, 104 | Republic of the Philippines / Provincial of Rizal | image had no annotations; issuing_authority annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 757, 539, 854, 44 | ANTIPOLO CITY HOSPITAL SYSTEM-CABADING | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 916, 598, 531, 40 | Brgy. Inarawan, Antipolo City | image had no annotations; address annotated from the image |
| 4.0 | date_issue | HANDWRITTEN_ENTRY | 1516, 598, 277, 113 | 6/17/24 | image had no annotations; date_issue annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 743, 698, 290, 72 | Adrales, | image had no annotations; surname annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 1034, 671, 231, 190 | Sonny / Roberto | image had no annotations; first_name annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 1525, 725, 70, 58 | 60 | image had no annotations; age annotated from the image |
| 8.0 | sex | HANDWRITTEN_ENTRY | 1595, 725, 70, 58 | M | image had no annotations; sex annotated from the image |
| 9.0 | medication_name | HANDWRITTEN_ENTRY | 739, 880, 931, 185 | Losartan 50mg tab #100 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | HANDWRITTEN_ENTRY | 816, 1089, 899, 149 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 752, 1343, 936, 186 | Amlodipine 5mg tab #100 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 807, 1516, 876, 177 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | license_no | STAMP_OR_SEAL | 775, 2125, 336, 104 | Elisse M. Laxamana-de Jesus, MD / Lic No.: 0133056 | image had no annotations; license_no annotated from the image |
| 14.0 | doctor_signature | SIGNATURE | 907, 2062, 140, 203 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_073.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | issuing_authority | FORM_SECTION | 836, 380, 478, 126 | Republic of the Philippines / Provincial of Rizal | image had no annotations; issuing_authority annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 644, 487, 846, 89 | ANTIPOLO CITY HOSPITAL SYSTEM-CABADING | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 808, 560, 526, 69 | Brgy. Inarawan, Antipolo City | image had no annotations; address annotated from the image |
| 4.0 | date_issue | HANDWRITTEN_ENTRY | 1390, 598, 280, 107 | 6/17/24 | image had no annotations; date_issue annotated from the image |
| 5.0 | age | HANDWRITTEN_ENTRY | 1397, 712, 79, 78 | 60 | image had no annotations; age annotated from the image |
| 6.0 | sex | HANDWRITTEN_ENTRY | 1476, 712, 99, 78 | M | image had no annotations; sex annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 677, 650, 293, 102 | Adrales, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 970, 650, 168, 139 | Sonny | image had no annotations; first_name annotated from the image |
| 9.0 | medication_name | HANDWRITTEN_ENTRY | 628, 864, 918, 202 | Losartan 50mg tab #100 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | HANDWRITTEN_ENTRY | 706, 1089, 886, 156 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 645, 1330, 918, 178 | Amlodipine 5mg tab #100 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 702, 1473, 853, 206 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | license_no | STAMP_OR_SEAL | 673, 2102, 322, 89 | Elisse M. Laxamana-de Jesus, MD / Lic No.: 0133056 | image had no annotations; license_no annotated from the image |
| 14.0 | doctor_signature | SIGNATURE | 799, 2016, 130, 175 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_074.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 430, 850, 288, 146 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 790, 840, 877, 73 | SAN JUAN MEDICAL CENTER | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 805, 903, 821, 66 | N. DOMINGO ST. SAN JUAN, METRO MANILA | image had no annotations; address annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 841, 954, 745, 108 | Tel. Nos. 8724-3266 * 8724-5567 * 8724-3461 / Fax# 8725 3765 | image had no annotations; contact_no annotated from the image |
| 5.0 | first_name | HANDWRITTEN_ENTRY | 567, 1079, 217, 90 | Jaime | image had no annotations; first_name annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 882, 1068, 212, 111 | Aquino | image had no annotations; surname annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 1196, 1058, 88, 55 | 64 | image had no annotations; age annotated from the image |
| 8.0 | sex | HANDWRITTEN_ENTRY | 1284, 1058, 43, 55 | M | image had no annotations; sex annotated from the image |
| 9.0 | date_issue | HANDWRITTEN_ENTRY | 1389, 1053, 334, 91 | 6.13.25 | image had no annotations; date_issue annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 594, 1439, 1063, 298 | Tamsulosin 400mcg/cap / # 90 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 653, 1855, 1039, 288 | take 1 cap once a day / at bedtime x 90 days | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | remarks | HANDWRITTEN_ENTRY | 339, 1510, 166, 85 | TAMSID | image had no annotations; remarks annotated from the image |
| 13.0 | remarks | HANDWRITTEN_ENTRY | 298, 1632, 329, 95 | 38.00/each | image had no annotations; remarks annotated from the image |
| 14.0 | remarks | HANDWRITTEN_ENTRY | 318, 1758, 273, 96 | PROSTAZIN. | image had no annotations; remarks annotated from the image |
| 15.0 | doctor_signature | SIGNATURE | 1095, 2809, 445, 136 |  | image had no annotations; doctor_signature annotated from the image |
| 16.0 | doctor_name | HANDWRITTEN_ENTRY | 1206, 2895, 268, 65 | ALABAN | image had no annotations; doctor_name annotated from the image |
| 17.0 | license_no | HANDWRITTEN_ENTRY | 1115, 3001, 582, 63 | License No. 89615 | image had no annotations; license_no annotated from the image |
| 18.0 | ptr_no | HANDWRITTEN_ENTRY | 1115, 3059, 582, 58 | PTR No. 1246869 | image had no annotations; ptr_no annotated from the image |

### med_a_075.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 643, 541, 250, 212 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 917, 620, 830, 166 | CAINTA MUNICIPAL HOSPITAL | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 917, 694, 811, 120 | Municipal Compound, A. Bonifacio Ave., Brgy. Sto. Domingo, Cainta Rizal | image had no annotations; address annotated from the image |
| 4.0 | date_issue | HANDWRITTEN_ENTRY | 1437, 828, 189, 83 | 9/4/25 | image had no annotations; date_issue annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 917, 870, 208, 83 | Ramiro, | image had no annotations; surname annotated from the image |
| 6.0 | first_name | HANDWRITTEN_ENTRY | 1205, 903, 129, 64 | Alvin | image had no annotations; first_name annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 1441, 930, 67, 64 | 28 | image had no annotations; age annotated from the image |
| 8.0 | sex | HANDWRITTEN_ENTRY | 1508, 930, 62, 64 | M | image had no annotations; sex annotated from the image |
| 9.0 | medication_name | HANDWRITTEN_ENTRY | 769, 1172, 778, 147 | Dapagliflozin 10mg #100 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | HANDWRITTEN_ENTRY | 639, 1302, 602, 161 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 681, 1469, 657, 124 | Atorvastatin 40mg #100 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 546, 1571, 598, 96 | S: 1 tab at bedtime | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 643, 1715, 630, 101 | Febuxostat 40mg #100 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 513, 1812, 584, 87 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 537, 1905, 532, 78 | Ferrous sulfate #100 | image had no annotations; medication_name annotated from the image |
| 16.0 | dosage_instructions | HANDWRITTEN_ENTRY | 455, 1974, 466, 74 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 17.0 | medication_name | HANDWRITTEN_ENTRY | 555, 2030, 338, 73 | Vit C #100 | image had no annotations; medication_name annotated from the image |
| 18.0 | dosage_instructions | HANDWRITTEN_ENTRY | 455, 2081, 498, 73 | S: 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 19.0 | license_no | STAMP_OR_SEAL | 1242, 1910, 301, 115 | Monechelle V. Sierra, MD / License No. 123395 | image had no annotations; license_no annotated from the image |
| 20.0 | doctor_signature | SIGNATURE | 1265, 1886, 176, 171 |  | image had no annotations; doctor_signature annotated from the image |
| 21.0 | remarks | FORM_SECTION | 565, 2109, 1043, 231 | Brand prescribing and unauthorized use of non-PNDF Drugs are / Violations of Universally Accessible Cheaper and Quality Medicines / Act of 2008 (R.A. 9502) and Philhealth Rules & Regulations | image had no annotations; remarks annotated from the image |

### med_a_076.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 988, 906, 581, 246 |  | image had no annotations; logo annotated from the image |
| 2.0 | document_title | FORM_SECTION | 958, 1242, 640, 94 | PRESCRIPTION | image had no annotations; document_title annotated from the image |
| 3.0 | surname | HANDWRITTEN_ENTRY | 752, 1419, 168, 80 | Ramiro, | image had no annotations; surname annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 1032, 1419, 131, 72 | Alvin | image had no annotations; first_name annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 1821, 1389, 212, 87 |  | image had no annotations; date_issue annotated from the image |
| 6.0 | recipient | HANDWRITTEN_ENTRY | 605, 1758, 521, 109 | TO OFPHIL: | image had no annotations; recipient annotated from the image |
| 7.0 | procedure | HANDWRITTEN_ENTRY | 634, 1994, 1399, 278 | - For EB PPV MP GFX EL / SO Avastin OD | image had no annotations; procedure annotated from the image |
| 8.0 | remarks | HANDWRITTEN_ENTRY | 560, 2421, 1001, 168 | - Please Apply w/ Social / Service | image had no annotations; remarks annotated from the image |
| 9.0 | remarks | HANDWRITTEN_ENTRY | 634, 2716, 360, 102 | Thank you! | image had no annotations; remarks annotated from the image |
| 10.0 | doctor_signature | SIGNATURE | 1673, 2303, 279, 375 |  | image had no annotations; doctor_signature annotated from the image |
| 11.0 | contact_no | FORM_SECTION | 833, 2863, 964, 58 | eyehelp@asianeyeinstitute.com • www.asianeyeinstitute.com | image had no annotations; contact_no annotated from the image |
| 12.0 | address | FORM_SECTION | 671, 2984, 293, 118 | ROCKWELL MAKATI / 8th, 9th, and 10th Floors, / PHINMA Plaza Rockwell Center, / Makati City | image had no annotations; address annotated from the image |
| 13.0 | contact_no | FORM_SECTION | 671, 3102, 293, 55 | Tel. Nos.: (02) 8898-2011 to 20 / Mobile No.: (0918) 898-2020 | image had no annotations; contact_no annotated from the image |
| 14.0 | address | FORM_SECTION | 985, 2984, 326, 89 | TRINOMA / Level 1, Garden Restaurants / EDSA cor. North Ave., Quezon City | image had no annotations; address annotated from the image |
| 15.0 | contact_no | FORM_SECTION | 985, 3070, 326, 54 | Tel. Nos.: (02) 7901-3931 to 32 / Mobile No.: (0917) 897-2020 | image had no annotations; contact_no annotated from the image |
| 16.0 | address | FORM_SECTION | 1330, 2978, 298, 83 | MALL OF ASIA / 2/F, Wellness Zone, Mall of Asia, / Pasay City | image had no annotations; address annotated from the image |
| 17.0 | contact_no | FORM_SECTION | 1330, 3061, 298, 56 | Tel. Nos.: (02) 8556-4996 to 97 / Mobile No.: (0908) 894-6185 | image had no annotations; contact_no annotated from the image |
| 18.0 | address | FORM_SECTION | 1663, 2978, 296, 110 | COMMERCENTER ALABANG / Unit 106 G/F, Commercenter, / Commerce Ave., cor. Filinvest Ave., / Alabang, Muntinlupa City | image had no annotations; address annotated from the image |
| 19.0 | contact_no | FORM_SECTION | 1663, 3085, 296, 59 | Tel. Nos.: (02) 8403-9013 / Mobile No.: (0917) 628-2807 | image had no annotations; contact_no annotated from the image |

### med_a_077.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 572, 368, 1036, 75 | LARISSA KYLA A. CRUZ, MD, DPCP | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 792, 444, 581, 56 | INTERNAL MEDICINE | image had no annotations; designation annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 516, 557, 336, 29 | HI-PRECISION DIAGNOSTICS | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 511, 587, 561, 66 | 2/F Avisha Center Bldg. Gil Fernando Ave. corner / Mt. Vernon St., Marikina City | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 511, 682, 219, 32 | Tel no.: 8741 7777 | image had no annotations; contact_no annotated from the image |
| 6.0 | hospital_name | FORM_SECTION | 1231, 541, 352, 71 | HI-PRECISION DIAGNOSTICS / CAINTA BRANCH | image had no annotations; hospital_name annotated from the image |
| 7.0 | address | FORM_SECTION | 1231, 610, 331, 63 | Ground Floor, Garden Walk, / 105 Felix Ave., Cainta Rizal | image had no annotations; address annotated from the image |
| 8.0 | surname | HANDWRITTEN_ENTRY | 532, 756, 264, 76 | CLARONIÑO, | image had no annotations; surname annotated from the image |
| 9.0 | first_name | HANDWRITTEN_ENTRY | 838, 756, 168, 70 | EDGAR | image had no annotations; first_name annotated from the image |
| 10.0 | middle_initial | HANDWRITTEN_ENTRY | 1063, 771, 60, 45 | B. | image had no annotations; middle_initial annotated from the image |
| 11.0 | date_issue | FORM_SECTION | 1522, 751, 234, 50 | 26 JUN 2026 | image had no annotations; date_issue annotated from the image |
| 12.0 | age | HANDWRITTEN_ENTRY | 1471, 843, 81, 55 | 62 | image had no annotations; age annotated from the image |
| 13.0 | sex | HANDWRITTEN_ENTRY | 1711, 833, 61, 50 | M | image had no annotations; sex annotated from the image |
| 14.0 | procedure | HANDWRITTEN_ENTRY | 644, 1006, 1000, 254 | PROPOSED SURGICAL PROCEDURE: / MAJOR RETINA AND CATARACT / SURGERY, RIGHT UNDER SEDATION | image had no annotations; procedure annotated from the image |
| 15.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 394, 1297, 1255, 638 | CLINICAL EVALUATION: / No history of chest pain, easy fatigability, / orthopnea / No cough, colds, fever / BP: 106-136/63-75 / HR: 80's / Clear breath sounds | image had no annotations; findings_or_diagnosis annotated from the image |
| 16.0 | diagnosis | HANDWRITTEN_ENTRY | 353, 2012, 1296, 249 | DIAGNOSIS: / DIABETES MELLITUS, TYPE 2; HYPERTENSION; / CHRONIC KIDNEY DISEASE | image had no annotations; diagnosis annotated from the image |
| 17.0 | doctor_signature | SIGNATURE | 1359, 2278, 198, 249 |  | image had no annotations; doctor_signature annotated from the image |
| 18.0 | doctor_name | FORM_SECTION | 1139, 2441, 587, 60 | Larissa Kyla A. Cruz, MD, DPCP | image had no annotations; doctor_name annotated from the image |
| 19.0 | license_no | FORM_SECTION | 1139, 2499, 382, 53 | License No.: 0120742 | image had no annotations; license_no annotated from the image |

### med_a_078.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | date_issue | HANDWRITTEN_ENTRY | 1374, 1107, 412, 95 | 06/25/2026 | image had no annotations; date_issue annotated from the image |
| 2.0 | surname | HANDWRITTEN_ENTRY | 485, 1231, 309, 81 | Claronino | image had no annotations; surname annotated from the image |
| 3.0 | first_name | HANDWRITTEN_ENTRY | 809, 1231, 205, 88 | Edgar | image had no annotations; first_name annotated from the image |
| 4.0 | age | HANDWRITTEN_ENTRY | 1464, 1210, 122, 82 | 60 | image had no annotations; age annotated from the image |
| 5.0 | sex | HANDWRITTEN_ENTRY | 1822, 1183, 88, 81 | M | image had no annotations; sex annotated from the image |
| 6.0 | medication_name | HANDWRITTEN_ENTRY | 602, 1410, 1453, 151 | 1. Insulin Ryzodeg 70/30 —— # 1 | image had no annotations; medication_name annotated from the image |
| 7.0 | dosage_instructions | HANDWRITTEN_ENTRY | 726, 1548, 1191, 323 | inject 20 units SC / 15 mins pre breakfast | image had no annotations; dosage_instructions annotated from the image |
| 8.0 | medication_name | HANDWRITTEN_ENTRY | 568, 1865, 1432, 157 | 2. Teneligliptin 20mg/tab —— # 30 | image had no annotations; medication_name annotated from the image |
| 9.0 | dosage_instructions | HANDWRITTEN_ENTRY | 740, 2003, 929, 212 | 1 tab once a day after lunch | image had no annotations; dosage_instructions annotated from the image |
| 10.0 | license_no | STAMP_OR_SEAL | 1367, 2816, 674, 226 | Romulo M. Cunanan II MD FPCP FPCEDM / IM-Endocrinology / Lic No. 0122654 | image had no annotations; license_no annotated from the image |
| 11.0 | doctor_signature | SIGNATURE | 1581, 2754, 171, 191 |  | image had no annotations; doctor_signature annotated from the image |
| 12.0 | ptr_no | HANDWRITTEN_ENTRY | 1016, 3036, 667, 89 | PTR No. : 10438434 | image had no annotations; ptr_no annotated from the image |

### med_a_079.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 345, 700, 170, 155 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1410, 675, 175, 145 |  | image had no annotations; logo annotated from the image |
| 3.0 | issuing_authority | FORM_SECTION | 800, 700, 345, 97 | Republic of the Philippines / City Government of Antipolo / Province of Rizal | image had no annotations; issuing_authority annotated from the image |
| 4.0 | hospital_name | FORM_SECTION | 545, 782, 855, 56 | ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 5.0 | address | FORM_SECTION | 665, 838, 620, 64 |  | image had no annotations; address annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1230, 1207, 339, 79 | 06/25/2026 | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 492, 1305, 258, 68 | Claronino | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 757, 1305, 184, 91 | Edgar | image had no annotations; first_name annotated from the image |
| 9.0 | age | HANDWRITTEN_ENTRY | 1305, 1287, 103, 68 | 60 | image had no annotations; age annotated from the image |
| 10.0 | sex | HANDWRITTEN_ENTRY | 1599, 1276, 74, 56 | M | image had no annotations; sex annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 602, 1443, 1227, 132 | 1. Insulin Ryzodeg 70/30 —— # 1 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 700, 1547, 944, 258 | inject 20 units SC / 15 mins pre breakfast | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 573, 1789, 1158, 143 | 2. Teneligliptin 20mg/tab —— # 30 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 717, 1928, 754, 154 | 1 tab once a day after lunch | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | license_no | STAMP_OR_SEAL | 1224, 2533, 553, 189 | Romulo M. Cunanan II MD FPCP FPCEDM / IM-Endocrinology / Lic No. 0122654 | image had no annotations; license_no annotated from the image |
| 16.0 | doctor_signature | SIGNATURE | 1397, 2487, 143, 154 |  | image had no annotations; doctor_signature annotated from the image |
| 17.0 | ptr_no | HANDWRITTEN_ENTRY | 942, 2712, 552, 79 | PTR No. : 10438434 | image had no annotations; ptr_no annotated from the image |

### med_a_080.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 922, 456, 103, 130 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1593, 435, 103, 113 |  | image had no annotations; logo annotated from the image |
| 3.0 | issuing_authority | FORM_SECTION | 1209, 445, 217, 79 | Republic of the Philippines / City Government of Antipolo / Province of Rizal | image had no annotations; issuing_authority annotated from the image |
| 4.0 | hospital_name | FORM_SECTION | 1046, 514, 539, 48 | ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 5.0 | address | FORM_SECTION | 1119, 553, 394, 29 | #224 Sumulong Highway Brgy. Mambugan, Antipolo City | image had no annotations; address annotated from the image |
| 6.0 | contact_no | FORM_SECTION | 1126, 578, 376, 29 | (8)687 – 1118-19  achsmambugan@yahoo.com | image had no annotations; contact_no annotated from the image |
| 7.0 | date_issue | HANDWRITTEN_ENTRY | 1545, 750, 144, 48 | 6/25/26 | image had no annotations; date_issue annotated from the image |
| 8.0 | surname | HANDWRITTEN_ENTRY | 1067, 833, 179, 48 | Claroniño, | image had no annotations; surname annotated from the image |
| 9.0 | first_name | HANDWRITTEN_ENTRY | 1271, 829, 96, 41 | Edgar | image had no annotations; first_name annotated from the image |
| 10.0 | age | HANDWRITTEN_ENTRY | 1572, 816, 48, 37 | 62 | image had no annotations; age annotated from the image |
| 11.0 | sex | HANDWRITTEN_ENTRY | 1714, 805, 51, 34 | M | image had no annotations; sex annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 1039, 957, 529, 155 | 1. NaHCO3 650mg / # 300 | image had no annotations; medication_name annotated from the image |
| 13.0 | remarks | HANDWRITTEN_ENTRY | 1192, 1027, 182, 85 | -100 6/27/26 / (200) | image had no annotations; remarks annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1095, 1127, 373, 68 | 1 —— 0 —— 1 | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 956, 1224, 692, 155 | 2. Ketoanalogue 600mg / # 600 | image had no annotations; medication_name annotated from the image |
| 16.0 | remarks | HANDWRITTEN_ENTRY | 1133, 1303, 193, 100 | -100 6/27/26 / (500) | image had no annotations; remarks annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1043, 1400, 369, 55 | 2 —— 2 —— 2 | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | medication_name | HANDWRITTEN_ENTRY | 904, 1476, 761, 183 | 3. Amlodipine + perindopril 10/10mg / # 150 | image had no annotations; medication_name annotated from the image |
| 19.0 | dosage_instructions | HANDWRITTEN_ENTRY | 970, 1625, 484, 110 | 0 —— 0 —— 1 | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | license_no | STAMP_OR_SEAL | 1468, 1691, 273, 103 | Renee Mari C. Gula, MD / Adult Nephrology / Lic. No. 127536 | image had no annotations; license_no annotated from the image |
| 21.0 | doctor_signature | SIGNATURE | 1472, 1663, 203, 176 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_081.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 244, 595, 86, 108 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 795, 601, 84, 96 |  | image had no annotations; logo annotated from the image |
| 3.0 | issuing_authority | FORM_SECTION | 478, 601, 184, 64 | Republic of the Philippines / City Government of Antipolo / Province of Rizal | image had no annotations; issuing_authority annotated from the image |
| 4.0 | hospital_name | FORM_SECTION | 342, 660, 445, 32 | ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 5.0 | address | FORM_SECTION | 407, 691, 320, 19 | #224 Sumulong Highway Brgy. Mambugan, Antipolo City | image had no annotations; address annotated from the image |
| 6.0 | contact_no | FORM_SECTION | 407, 709, 320, 20 | (8)687 – 1118-19  achsmambugan@yahoo.com | image had no annotations; contact_no annotated from the image |
| 7.0 | date_issue | HANDWRITTEN_ENTRY | 744, 856, 130, 37 | 6/25/26 | image had no annotations; date_issue annotated from the image |
| 8.0 | surname | HANDWRITTEN_ENTRY | 358, 900, 124, 42 | Claroniño, | image had no annotations; surname annotated from the image |
| 9.0 | first_name | HANDWRITTEN_ENTRY | 500, 900, 107, 42 | Edgar | image had no annotations; first_name annotated from the image |
| 10.0 | age | HANDWRITTEN_ENTRY | 771, 900, 54, 37 | 62 | image had no annotations; age annotated from the image |
| 11.0 | sex | HANDWRITTEN_ENTRY | 885, 896, 48, 37 | M. | image had no annotations; sex annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 336, 1014, 434, 113 | 1. NaHCO3 650mg / # 300 | image had no annotations; medication_name annotated from the image |
| 13.0 | remarks | HANDWRITTEN_ENTRY | 456, 1063, 157, 64 | -100 6/27/26 / (200) | image had no annotations; remarks annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 380, 1144, 303, 48 | 1 —— 0 —— 1 | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 271, 1220, 564, 135 | 2. Ketoanalogue 600mg / # 600 | image had no annotations; medication_name annotated from the image |
| 16.0 | remarks | HANDWRITTEN_ENTRY | 407, 1269, 162, 86 | -100 6/27/26 / (500) | image had no annotations; remarks annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 336, 1356, 309, 37 | 2 —— 2 —— 2 | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | medication_name | HANDWRITTEN_ENTRY | 228, 1427, 624, 119 | 3. Amlodipine + perindopril 10/10mg / # 150 | image had no annotations; medication_name annotated from the image |
| 19.0 | dosage_instructions | HANDWRITTEN_ENTRY | 282, 1541, 390, 59 | 0 —— 0 —— 1 | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | license_no | STAMP_OR_SEAL | 679, 1596, 233, 80 | Renee Mari C. Gula, MD / Adult Nephrology / Lic. No. 127536 | image had no annotations; license_no annotated from the image |
| 21.0 | doctor_signature | SIGNATURE | 679, 1585, 173, 118 |  | image had no annotations; doctor_signature annotated from the image |
| 22.0 | medication_name | HANDWRITTEN_ENTRY | 1141, 584, 537, 173 |  | image had no annotations; medication_name annotated from the image |
| 23.0 | remarks | HANDWRITTEN_ENTRY | 1255, 655, 157, 108 | -30 6/27/26 / (120) | image had no annotations; remarks annotated from the image |
| 24.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1190, 715, 347, 102 | 1 —— 0 —— 0 | image had no annotations; dosage_instructions annotated from the image |
| 25.0 | doctor_signature | SIGNATURE | 1612, 842, 206, 221 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_082.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 859, 1008, 170, 107 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1483, 1025, 96, 102 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 1034, 1036, 413, 68 | SAN JUAN MEDICAL CENTER / EMERGENCY DEPARTMENT | image had no annotations; hospital_name annotated from the image |
| 4.0 | document_title | FORM_SECTION | 1076, 1105, 320, 33 | DISCHARGE INSTRUCTION SLIP | image had no annotations; document_title annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 1380, 1122, 193, 68 | 10/9/25 | image had no annotations; date_issue annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 1013, 1168, 137, 50 | DURAN, | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 1151, 1174, 142, 50 | LORNA | image had no annotations; first_name annotated from the image |
| 8.0 | age | HANDWRITTEN_ENTRY | 1088, 1225, 62, 45 | 50 | image had no annotations; age annotated from the image |
| 9.0 | sex | HANDWRITTEN_ENTRY | 1151, 1225, 50, 45 | F | image had no annotations; sex annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 738, 1294, 841, 171 | 1.) Telmisartan 80mg tab #90 / (Telmisartan) | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 773, 1462, 399, 66 | S: 1 - 0 - 0 | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 675, 1552, 835, 142 | 2.) Levamlodipine 5mg tab #90 / (ATOMEX) | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 750, 1701, 411, 73 | S: 0 - 0 - 1 | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | HANDWRITTEN_ENTRY | 675, 1781, 801, 142 | 3.) Carvedilol 12.5mg tab #180 / (DILABLOC) | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | HANDWRITTEN_ENTRY | 738, 1935, 400, 74 | S: 1 - 0 - 1 | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | medication_name | HANDWRITTEN_ENTRY | 670, 2016, 508, 153 | 4) Ketoanalogue 630mg tab #180 / (Ketoxan) | image had no annotations; medication_name annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 715, 2164, 257, 79 | S: 2 - 2 - 2 | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | license_no | STAMP_OR_SEAL | 1179, 2061, 377, 91 | DR. Paul Jude Melson B. Aquino RN, MD / INTERNAL MEDICINE / 0159265 | image had no annotations; license_no annotated from the image |
| 19.0 | doctor_signature | SIGNATURE | 1317, 1993, 113, 102 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_083.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | medication_name | HANDWRITTEN_ENTRY | 407, 866, 1099, 98 | 7 Atorvastatin 80mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 2.0 | dosage_instructions | HANDWRITTEN_ENTRY | 607, 959, 686, 152 | Sig. take 1 tab once a day / at night. | image had no annotations; dosage_instructions annotated from the image |
| 3.0 | remarks | HANDWRITTEN_ENTRY | 1620, 760, 372, 212 | 532.5 / 17.75 / 3,550 | image had no annotations; remarks annotated from the image |
| 4.0 | medication_name | HANDWRITTEN_ENTRY | 427, 1153, 1126, 85 | 8 Ranolazine mg/tab. # 400 | image had no annotations; medication_name annotated from the image |
| 5.0 | dosage_instructions | HANDWRITTEN_ENTRY | 694, 1239, 666, 92 | Sig. Take 1 tab 2x a day. | image had no annotations; dosage_instructions annotated from the image |
| 6.0 | remarks | HANDWRITTEN_ENTRY | 1661, 1026, 299, 172 | 2,100 / 35 / 14,000 | image had no annotations; remarks annotated from the image |
| 7.0 | medication_name | HANDWRITTEN_ENTRY | 447, 1359, 1113, 106 | 9 Tamsulosin 0.4mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 8.0 | dosage_instructions | HANDWRITTEN_ENTRY | 741, 1466, 585, 192 | Sig. Take 1 tab once a / day at night. | image had no annotations; dosage_instructions annotated from the image |
| 9.0 | remarks | HANDWRITTEN_ENTRY | 1628, 1233, 372, 185 | 1,515 / 50.50 / 10,100 | image had no annotations; remarks annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 414, 1673, 1152, 98 | 10 Multivitamins + minerals. # 200 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 701, 1779, 672, 99 | Sig. Take 1 tab once a day. | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | remarks | HANDWRITTEN_ENTRY | 1654, 1526, 339, 219 | 465 / 15.50 / 3,100 | image had no annotations; remarks annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 414, 1913, 1206, 125 | 11 Carvedilol 25mg/tab. # 400 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 734, 2006, 692, 106 | Sig. Take 1 tab 2x a day | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | remarks | HANDWRITTEN_ENTRY | 1694, 1820, 299, 172 | 780 / 13 / 5,200 | image had no annotations; remarks annotated from the image |
| 16.0 | medication_name | HANDWRITTEN_ENTRY | 441, 2166, 1125, 106 | 12 Omeprazole 40mg/cap. # 30 | image had no annotations; medication_name annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 794, 2253, 499, 232 | Sig. Take 1 cap once / a day 30 mins / bfr meal. | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | remarks | HANDWRITTEN_ENTRY | 1654, 2026, 399, 246 | 577.5 / 19.25 / 577.5 | image had no annotations; remarks annotated from the image |
| 19.0 | license_no | STAMP_OR_SEAL | 1261, 2507, 265, 105 | RMT, MD / Internal Medicine / Lic No. 0157182 | image had no annotations; license_no annotated from the image |
| 20.0 | doctor_signature | SIGNATURE | 1354, 2500, 79, 119 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_084.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 600, 1025, 205, 134 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1644, 1018, 140, 155 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 856, 1017, 715, 91 | SAN JUAN MEDICAL CENTER / (Dr. Lorenzo M. Hocson Memorial Hospital) | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 948, 1108, 531, 35 | 71 N. Domingo St., Balong Bato, San Juan City | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 1019, 1142, 389, 35 | 87254064/ 87243461/ 87243266 | image had no annotations; contact_no annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 640, 1215, 232, 53 | 8/8/2- | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 905, 1268, 167, 84 | Bonagua, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 1078, 1262, 110, 50 | Julian | image had no annotations; first_name annotated from the image |
| 9.0 | age | HANDWRITTEN_ENTRY | 1578, 1248, 64, 52 | 69 | image had no annotations; age annotated from the image |
| 10.0 | sex | HANDWRITTEN_ENTRY | 1698, 1246, 47, 46 | M | image had no annotations; sex annotated from the image |
| 11.0 | document_number | FORM_SECTION | 1519, 2981, 270, 32 | SJMC-NSO-2025-0032.2 | image had no annotations; document_number annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 529, 1525, 1135, 103 | 1 Ezetimibe 10mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 756, 1622, 673, 98 | Sig. Take 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | remarks | HANDWRITTEN_ENTRY | 1715, 1322, 375, 277 | 1,372.5 / 45.75 / 9,150 | image had no annotations; remarks annotated from the image |
| 15.0 | medication_name | HANDWRITTEN_ENTRY | 543, 1743, 1163, 105 | 2 Clopidogrel 75mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 16.0 | dosage_instructions | HANDWRITTEN_ENTRY | 778, 1828, 658, 140 | Sig. Take 1 tab once a day / (after meal). | image had no annotations; dosage_instructions annotated from the image |
| 17.0 | remarks | HANDWRITTEN_ENTRY | 1772, 1603, 318, 159 | 661.5 / 22.05 / 4,410 | image had no annotations; remarks annotated from the image |
| 18.0 | medication_name | HANDWRITTEN_ENTRY | 557, 1991, 1171, 85 | 3 Candesartan 16mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 19.0 | dosage_instructions | HANDWRITTEN_ENTRY | 792, 2089, 772, 99 | Sig. Sig. Take 1 tab once a day | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | remarks | HANDWRITTEN_ENTRY | 1800, 1821, 297, 218 | 450 / 15.00 / 3,000 | image had no annotations; remarks annotated from the image |
| 21.0 | medication_name | HANDWRITTEN_ENTRY | 565, 2197, 1170, 126 | 4 Trimetazidine 35mg/tab. # 400 | image had no annotations; medication_name annotated from the image |
| 22.0 | dosage_instructions | HANDWRITTEN_ENTRY | 877, 2292, 730, 138 | Sig. Take 1 tab 2x a day | image had no annotations; dosage_instructions annotated from the image |
| 23.0 | remarks | HANDWRITTEN_ENTRY | 1807, 2112, 290, 133 | 1,005 / 16.75 / 6,700 | image had no annotations; remarks annotated from the image |
| 24.0 | medication_name | HANDWRITTEN_ENTRY | 586, 2427, 1177, 138 | 5 Empagliflozin 10mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 25.0 | dosage_instructions | HANDWRITTEN_ENTRY | 898, 2524, 688, 140 | Sig. take 1 tab once a day / (lunch). | image had no annotations; dosage_instructions annotated from the image |
| 26.0 | remarks | HANDWRITTEN_ENTRY | 1821, 2325, 283, 190 | 1,657.5 / 55.25 / 11,050 | image had no annotations; remarks annotated from the image |
| 27.0 | medication_name | HANDWRITTEN_ENTRY | 593, 2694, 815, 119 | 6 ISMN 30mg/tab. # 200 | image had no annotations; medication_name annotated from the image |
| 28.0 | dosage_instructions | HANDWRITTEN_ENTRY | 827, 2779, 524, 176 | Sig. Take 1 tab once a / day | image had no annotations; dosage_instructions annotated from the image |
| 29.0 | remarks | HANDWRITTEN_ENTRY | 1374, 2768, 375, 201 | 652.5 / 21.75 / 4,350 | image had no annotations; remarks annotated from the image |
| 30.0 | license_no | STAMP_OR_SEAL | 1440, 2615, 270, 87 | Cassandra J. D. Armada, RMT, MD / Internal Medicine / Lic No. | image had no annotations; license_no annotated from the image |
| 31.0 | doctor_signature | SIGNATURE | 1518, 2615, 60, 115 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_085.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 349, 694, 1087, 85 | FELIMON D. FLAVIER, MD, FPCP | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 603, 780, 577, 45 | INTERNAL MEDICINE | image had no annotations; designation annotated from the image |
| 3.0 | contact_no | FORM_SECTION | 1080, 1216, 360, 34 | DR. FLAVIER'S: 09338132279 | image had no annotations; contact_no annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 548, 1368, 252, 84 | Fernando | image had no annotations; first_name annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 806, 1379, 150, 104 | Lopez | image had no annotations; surname annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1350, 1384, 113, 63 | 10/4 | image had no annotations; date_issue annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 1153, 1461, 82, 50 | 69 | image had no annotations; age annotated from the image |
| 8.0 | sex | HANDWRITTEN_ENTRY | 1386, 1466, 54, 45 | M | image had no annotations; sex annotated from the image |
| 9.0 | medication_name | HANDWRITTEN_ENTRY | 705, 1562, 790, 218 | Vildaxil 50mg/500 / plus # 200 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | HANDWRITTEN_ENTRY | 641, 1818, 694, 113 | S: 1 tab 2x a day | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 783, 1973, 657, 187 | Atorvastatin 20mg / (NORA) # 100 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 724, 2183, 470, 105 | S: (0 - 0 - 1) | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | doctor_name | FORM_SECTION | 1080, 2508, 347, 36 | FELIMON D. FLAVIER MD, FPCP | image had no annotations; doctor_name annotated from the image |
| 14.0 | license_no | FORM_SECTION | 1080, 2540, 159, 33 | Lic No.: 112188 | image had no annotations; license_no annotated from the image |
| 15.0 | doctor_signature | SIGNATURE | 1322, 2458, 77, 136 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_086.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 178, 238, 974, 77 | RITCHE O. GO, M.D., FPCP, FPCC | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 449, 325, 468, 63 | Internal Medicine-Adult Cardiology / Cardiac Rehabilitation | image had no annotations; designation annotated from the image |
| 3.0 | first_name | HANDWRITTEN_ENTRY | 205, 665, 179, 50 | Rita | image had no annotations; first_name annotated from the image |
| 4.0 | surname | HANDWRITTEN_ENTRY | 449, 679, 247, 41 | Martinez | image had no annotations; surname annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 996, 771, 289, 50 | 4-17-2026 | image had no annotations; date_issue annotated from the image |
| 6.0 | purpose | HANDWRITTEN_ENTRY | 265, 868, 648, 224 | CP risk stratification / prior to cataract / Surgery OS | image had no annotations; purpose annotated from the image |
| 7.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 63, 1102, 1057, 91 | Prev OR = Cholecystectomy 2019, Thyroidectomy | image had no annotations; findings_or_diagnosis annotated from the image |
| 8.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 63, 1199, 647, 335 | (-) chest pain   (-) NVE / ECE cms / (-) DOB / (-) palpitation / (-) for further | image had no annotations; findings_or_diagnosis annotated from the image |
| 9.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 776, 1199, 376, 551 | (-) DM / cataract max / (+) HPN / Telmisartan / Atorvastatin / (-) CVA/MI | image had no annotations; findings_or_diagnosis annotated from the image |
| 10.0 | diagnosis | HANDWRITTEN_ENTRY | 63, 1788, 1103, 344 | > No absolute contraindication / to the planned procedure / > Patient has low risk of / developing perioperative cardiac events / (0.1%) | image had no annotations; diagnosis annotated from the image |
| 11.0 | remarks | HANDWRITTEN_ENTRY | 81, 2170, 583, 132 | > Back to Ophtha for clearance | image had no annotations; remarks annotated from the image |
| 12.0 | doctor_name | FORM_SECTION | 780, 2151, 436, 41 | RITCHE O. GO, M.D., FPCP, FPCC | image had no annotations; doctor_name annotated from the image |
| 13.0 | license_no | FORM_SECTION | 780, 2183, 206, 36 | Lic. No. 103343 | image had no annotations; license_no annotated from the image |
| 14.0 | doctor_signature | SIGNATURE | 854, 2018, 289, 279 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_087.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 188, 370, 1099, 64 | Von Andre M. Medina, M.D, FPCP. | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 315, 437, 844, 83 | Internal Medicine - Diseases of the Adults / Fellow, Philippine College of Physicians | image had no annotations; designation annotated from the image |
| 3.0 | first_name | FORM_SECTION | 260, 974, 87, 38 | Rita | image had no annotations; first_name annotated from the image |
| 4.0 | surname | FORM_SECTION | 346, 974, 142, 38 | Martinez | image had no annotations; surname annotated from the image |
| 5.0 | address | FORM_SECTION | 260, 1028, 422, 41 | Palsara Balete Batangas | image had no annotations; address annotated from the image |
| 6.0 | age | FORM_SECTION | 1036, 981, 44, 38 | 66 | image had no annotations; age annotated from the image |
| 7.0 | sex | FORM_SECTION | 1082, 981, 132, 38 | Female | image had no annotations; sex annotated from the image |
| 8.0 | date_issue | FORM_SECTION | 1036, 1036, 212, 40 | 26-Mar-2026 | image had no annotations; date_issue annotated from the image |
| 9.0 | medication_name | FORM_SECTION | 131, 1190, 882, 51 | Silymarin + Vitamin E (Ziltran E)   #180 | image had no annotations; medication_name annotated from the image |
| 10.0 | dosage_instructions | FORM_SECTION | 134, 1242, 314, 42 | 1 cap after dinner | image had no annotations; dosage_instructions annotated from the image |
| 11.0 | medication_name | FORM_SECTION | 131, 1333, 882, 87 | Na Ascorbate + Zn (Immunpro) 500/10 / mg   #180 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | FORM_SECTION | 134, 1426, 405, 45 | 1 tablet after breakfast | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | FORM_SECTION | 134, 1519, 860, 85 | Orphenadrin+Paracetamol (Norpriexia / Forte) 35/650mg   #30 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | FORM_SECTION | 136, 1610, 648, 49 | 1 tablet 2 x a day as needed for pain | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | license_no | STAMP_OR_SEAL | 946, 2236, 371, 114 | Von Andre M. Medina M.D., FPCP / Internal Medicine-Adult Diseases / Lic # 122052 PTR 6860812 | image had no annotations; license_no annotated from the image |
| 16.0 | doctor_name | FORM_SECTION | 974, 2293, 372, 35 | Von Andre M. Medina, M.D. | image had no annotations; doctor_name annotated from the image |
| 17.0 | license_no | FORM_SECTION | 946, 2331, 180, 42 | Lic.# 122052 | image had no annotations; license_no annotated from the image |
| 18.0 | ptr_no | FORM_SECTION | 1127, 2331, 247, 42 | PTR No. 6860812 | image had no annotations; ptr_no annotated from the image |
| 19.0 | license_no | FORM_SECTION | 965, 2370, 381, 37 | S2 # S2009052PNP120827-D | image had no annotations; license_no annotated from the image |
| 20.0 | doctor_signature | SIGNATURE | 1074, 2007, 299, 328 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_088.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 1059, 671, 805, 39 | JOSEPH RAYMOND M. CUARESMA, M.D FPCP, FPCC, FPSE, MHA | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 1314, 702, 315, 41 | INTERNAL MEDICINE-CARDIOLOGY / ECHOCARDIOGRAPHY | image had no annotations; designation annotated from the image |
| 3.0 | logo | LOGO | 1011, 760, 80, 72 |  | image had no annotations; logo annotated from the image |
| 4.0 | hospital_name | FORM_SECTION | 1104, 744, 776, 42 | MAYON CLINICAL LABORATORY AND MEDICAL SERVICES | image had no annotations; hospital_name annotated from the image |
| 5.0 | address | FORM_SECTION | 1144, 776, 651, 26 |  | image had no annotations; address annotated from the image |
| 6.0 | contact_no | FORM_SECTION | 1144, 796, 621, 24 |  | image had no annotations; contact_no annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 1173, 881, 161, 48 |  | image had no annotations; first_name annotated from the image |
| 8.0 | surname | HANDWRITTEN_ENTRY | 1335, 881, 120, 48 |  | image had no annotations; surname annotated from the image |
| 9.0 | address | HANDWRITTEN_ENTRY | 1185, 938, 238, 52 |  | image had no annotations; address annotated from the image |
| 10.0 | date_issue | HANDWRITTEN_ENTRY | 1663, 918, 149, 44 |  | image had no annotations; date_issue annotated from the image |
| 11.0 | remarks | HANDWRITTEN_ENTRY | 1387, 999, 291, 48 |  | image had no annotations; remarks annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 1164, 1084, 461, 145 | Valugan #200 / 40/5 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1537, 1177, 157, 60 | - lunch | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1245, 1274, 178, 65 |  | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | remarks | HANDWRITTEN_ENTRY | 1638, 1270, 101, 44 | 26 | image had no annotations; remarks annotated from the image |
| 16.0 | remarks | HANDWRITTEN_ENTRY | 1711, 1011, 129, 149 | High blood | image had no annotations; remarks annotated from the image |
| 17.0 | medication_name | HANDWRITTEN_ENTRY | 1136, 1384, 456, 157 | Avator #200 / 20mg TJ | image had no annotations; medication_name annotated from the image |
| 18.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1553, 1489, 168, 52 | - dinner | image had no annotations; dosage_instructions annotated from the image |
| 19.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1262, 1598, 157, 81 |  | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | remarks | HANDWRITTEN_ENTRY | 1000, 1346, 99, 185 |  | image had no annotations; remarks annotated from the image |
| 21.0 | medication_name | HANDWRITTEN_ENTRY | 1112, 1751, 562, 195 | Acantis plus #200 / 50/500 | image had no annotations; medication_name annotated from the image |
| 22.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1703, 1772, 190, 60 |  | image had no annotations; dosage_instructions annotated from the image |
| 23.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1266, 1975, 230, 100 |  | image had no annotations; dosage_instructions annotated from the image |
| 24.0 | remarks | HANDWRITTEN_ENTRY | 1000, 1780, 83, 109 | SUGAR | image had no annotations; remarks annotated from the image |
| 25.0 | logo | LOGO | 1035, 2096, 218, 40 |  | image had no annotations; logo annotated from the image |
| 26.0 | doctor_name | FORM_SECTION | 1517, 1987, 534, 72 | JOSEPH RAYMOND M. CUARESMA, MD | image had no annotations; doctor_name annotated from the image |
| 27.0 | license_no | FORM_SECTION | 1521, 2064, 246, 48 | License No.: 118216 | image had no annotations; license_no annotated from the image |
| 28.0 | philhealth_membership | FORM_SECTION | 1525, 2104, 416, 60 | Philhealth No.: 1202-1948-1482-0 | image had no annotations; philhealth_membership annotated from the image |
| 29.0 | license_no | FORM_SECTION | 1529, 2161, 319, 56 | S2 No.: 023029RM22-030 | image had no annotations; license_no annotated from the image |
| 30.0 | ptr_no | FORM_SECTION | 1533, 2218, 242, 52 | PTR No.: 10081984 | image had no annotations; ptr_no annotated from the image |
| 31.0 | doctor_signature | SIGNATURE | 1663, 1914, 165, 153 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_089.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 477, 338, 183, 158 |  | image had no annotations; logo annotated from the image |
| 2.0 | doctor_name | FORM_SECTION | 651, 298, 1069, 89 | JOHN PAUL P. TIOPLANCO, MD, FPCP FPCC | image had no annotations; doctor_name annotated from the image |
| 3.0 | designation | FORM_SECTION | 854, 373, 584, 88 | Internal Medicine - Cardiology / Cardiac Catheterization & Intervention | image had no annotations; designation annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 680, 898, 143, 59 | Aldwin | image had no annotations; first_name annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 869, 893, 197, 54 | Montemar | image had no annotations; surname annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1473, 878, 143, 64 | 4/6/26 | image had no annotations; date_issue annotated from the image |
| 7.0 | purpose | HANDWRITTEN_ENTRY | 804, 1096, 663, 74 | Pre operative Risk Evaluation | image had no annotations; purpose annotated from the image |
| 8.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 646, 1225, 1094, 183 | > 55/m, hypertensive, diabetic, known CKD, / for Vitrectomy OS | image had no annotations; findings_or_diagnosis annotated from the image |
| 9.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 606, 1428, 956, 84 | • Denies angina and CHF symptoms | image had no annotations; findings_or_diagnosis annotated from the image |
| 10.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 581, 1523, 991, 83 | > Cardiopulmonary PE is unremarkable | image had no annotations; findings_or_diagnosis annotated from the image |
| 11.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 581, 1607, 1199, 167 | > Noted serum creatinine of 2.2 mg/dL, while the / rest of the ancillaries were unremarkable. | image had no annotations; findings_or_diagnosis annotated from the image |
| 12.0 | diagnosis | HANDWRITTEN_ENTRY | 576, 1785, 1224, 188 | > patient has low risk (< 1% by RCRI) of / developing CV complications during surgery. | image had no annotations; diagnosis annotated from the image |
| 13.0 | doctor_signature | SIGNATURE | 1290, 2025, 292, 203 |  | image had no annotations; doctor_signature annotated from the image |
| 14.0 | doctor_name | FORM_SECTION | 1393, 2146, 397, 40 | John Paul P. Tioplanco MD | image had no annotations; doctor_name annotated from the image |
| 15.0 | license_no | FORM_SECTION | 1570, 2184, 222, 37 | Lic. No. 105274 | image had no annotations; license_no annotated from the image |
| 16.0 | ptr_no | FORM_SECTION | 1382, 2263, 414, 43 | PTR No. 271997 | image had no annotations; ptr_no annotated from the image |

### med_a_090.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 474, 712, 59, 59 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 917, 702, 74, 62 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 545, 707, 367, 57 | Republic of the Philippines / City Government of Antipolo / Province of Rizal / ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 595, 762, 262, 23 |  | image had no annotations; address annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 888, 910, 115, 36 | 3/24/1 | image had no annotations; date_issue annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 568, 955, 127, 31 | Montemar, | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 699, 955, 80, 31 | Aldwin | image had no annotations; first_name annotated from the image |
| 8.0 | age | HANDWRITTEN_ENTRY | 883, 952, 29, 26 | 55 | image had no annotations; age annotated from the image |
| 9.0 | sex | HANDWRITTEN_ENTRY | 1011, 955, 29, 26 | M | image had no annotations; sex annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 505, 1048, 347, 115 | NaHCO3   600 mg / # 300 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 530, 1184, 312, 50 | 1 — 0 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 505, 1300, 180, 115 | FeSO4 + FA / # 200 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 530, 1451, 337, 50 | 1 — 0 — 0 | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | license_no | STAMP_OR_SEAL | 797, 1537, 211, 64 |  | image had no annotations; license_no annotated from the image |
| 15.0 | doctor_signature | SIGNATURE | 807, 1497, 150, 165 |  | image had no annotations; doctor_signature annotated from the image |
| 16.0 | logo | LOGO | 1289, 700, 61, 66 |  | image had no annotations; logo annotated from the image |
| 17.0 | logo | LOGO | 1745, 700, 73, 64 |  | image had no annotations; logo annotated from the image |
| 18.0 | hospital_name | FORM_SECTION | 1365, 702, 374, 57 | Republic of the Philippines / City Government of Antipolo / Province of Rizal / ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 19.0 | address | FORM_SECTION | 1413, 757, 264, 28 |  | image had no annotations; address annotated from the image |
| 20.0 | date_issue | HANDWRITTEN_ENTRY | 1693, 929, 88, 25 | 3/24/1 | image had no annotations; date_issue annotated from the image |
| 21.0 | surname | HANDWRITTEN_ENTRY | 1381, 959, 138, 29 | Montemar, | image had no annotations; surname annotated from the image |
| 22.0 | first_name | HANDWRITTEN_ENTRY | 1527, 959, 77, 30 | Aldwin | image had no annotations; first_name annotated from the image |
| 23.0 | age | HANDWRITTEN_ENTRY | 1689, 967, 47, 23 | 55 | image had no annotations; age annotated from the image |
| 24.0 | sex | HANDWRITTEN_ENTRY | 1829, 958, 26, 27 | M | image had no annotations; sex annotated from the image |
| 25.0 | medication_name | HANDWRITTEN_ENTRY | 1366, 1028, 322, 95 | Linagliptin   5mg / # 200 | image had no annotations; medication_name annotated from the image |
| 26.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1336, 1149, 437, 39 | Take 1 tablet, once a day. | image had no annotations; dosage_instructions annotated from the image |
| 27.0 | medication_name | HANDWRITTEN_ENTRY | 1306, 1265, 357, 145 | Atorvastatin   20mg / # 200 | image had no annotations; medication_name annotated from the image |
| 28.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1356, 1426, 352, 45 | 0 — 0 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 29.0 | license_no | STAMP_OR_SEAL | 1628, 1552, 201, 60 |  | image had no annotations; license_no annotated from the image |
| 30.0 | doctor_signature | SIGNATURE | 1648, 1507, 130, 190 |  | image had no annotations; doctor_signature annotated from the image |
| 31.0 | medication_name | HANDWRITTEN_ENTRY | 822, 1849, 518, 120 | Febuxostat (Xenta)   40mg / # 700 | image had no annotations; medication_name annotated from the image |
| 32.0 | dosage_instructions | HANDWRITTEN_ENTRY | 853, 1970, 301, 60 | 1 — 0 — 0 | image had no annotations; dosage_instructions annotated from the image |
| 33.0 | medication_name | HANDWRITTEN_ENTRY | 807, 2111, 438, 145 | Telmisartan   40mg / # 200 | image had no annotations; medication_name annotated from the image |
| 34.0 | dosage_instructions | HANDWRITTEN_ENTRY | 828, 2247, 336, 55 | 1 — 0 — 0 | image had no annotations; dosage_instructions annotated from the image |
| 35.0 | medication_name | HANDWRITTEN_ENTRY | 812, 2383, 407, 125 | Amlodipine   5mg / # 200 | image had no annotations; medication_name annotated from the image |
| 36.0 | dosage_instructions | HANDWRITTEN_ENTRY | 817, 2549, 332, 45 | 0 — 0 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 37.0 | medication_name | HANDWRITTEN_ENTRY | 797, 2705, 463, 120 | Ketoanalogue   600mg / # 600 | image had no annotations; medication_name annotated from the image |
| 38.0 | dosage_instructions | HANDWRITTEN_ENTRY | 833, 2868, 389, 49 | 1 — 1 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 39.0 | license_no | STAMP_OR_SEAL | 1263, 2883, 219, 64 |  | image had no annotations; license_no annotated from the image |
| 40.0 | doctor_signature | SIGNATURE | 1253, 2823, 199, 199 |  | image had no annotations; doctor_signature annotated from the image |
| 41.0 | remarks | STAMP_OR_SEAL | 1311, 2287, 180, 151 | -20 / 18 APR 2026 / Mayor's Help Desk- CHO | image had no annotations; remarks annotated from the image |

### med_a_091.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 558, 734, 93, 98 |  | image had no annotations; logo annotated from the image |
| 2.0 | logo | LOGO | 1227, 742, 104, 90 |  | image had no annotations; logo annotated from the image |
| 3.0 | hospital_name | FORM_SECTION | 672, 731, 547, 95 | Republic of the Philippines / City Government of Antipolo / Province of Rizal / ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 4.0 | address | FORM_SECTION | 747, 823, 398, 18 | #224 Sumulong Highway, Brgy. Mambugan, Antipolo City | image had no annotations; address annotated from the image |
| 5.0 | contact_no | FORM_SECTION | 784, 840, 349, 20 |  | image had no annotations; contact_no annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1183, 1073, 151, 51 | 3/24/1 | image had no annotations; date_issue annotated from the image |
| 7.0 | surname | HANDWRITTEN_ENTRY | 722, 1128, 175, 47 | Montemar, | image had no annotations; surname annotated from the image |
| 8.0 | first_name | HANDWRITTEN_ENTRY | 908, 1128, 120, 47 | Aldwin | image had no annotations; first_name annotated from the image |
| 9.0 | age | HANDWRITTEN_ENTRY | 1176, 1135, 58, 37 | 55 | image had no annotations; age annotated from the image |
| 10.0 | sex | HANDWRITTEN_ENTRY | 1335, 1135, 54, 40 | M | image had no annotations; sex annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 650, 1286, 481, 154 | NaHCO3   600 mg / # 300 | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 687, 1486, 430, 58 | 1 — 0 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 677, 1641, 227, 157 | FeSO4 + FA / # 200 | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 715, 1841, 430, 61 | 1 — 0 — 0 | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | license_no | STAMP_OR_SEAL | 1061, 1954, 252, 72 |  | image had no annotations; license_no annotated from the image |
| 16.0 | doctor_signature | SIGNATURE | 1070, 1889, 192, 209 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_092.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | medication_name | HANDWRITTEN_ENTRY | 1037, 72, 677, 168 | Febuxostat   40mg / # 700 | image had no annotations; medication_name annotated from the image |
| 2.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1086, 237, 402, 79 | 1 — 0 — 0 | image had no annotations; dosage_instructions annotated from the image |
| 3.0 | medication_name | HANDWRITTEN_ENTRY | 1029, 422, 572, 168 | Telmisartan   40mg / # 200 | image had no annotations; medication_name annotated from the image |
| 4.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1062, 608, 442, 71 | 1 — 0 — 0 | image had no annotations; dosage_instructions annotated from the image |
| 5.0 | medication_name | HANDWRITTEN_ENTRY | 1046, 785, 522, 176 | Amlodipine   5mg / # 200 | image had no annotations; medication_name annotated from the image |
| 6.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1062, 987, 426, 63 | 0 — 0 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 7.0 | medication_name | HANDWRITTEN_ENTRY | 1046, 1173, 571, 168 | Ketoanalogue   600mg / # 600 | image had no annotations; medication_name annotated from the image |
| 8.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1086, 1350, 491, 79 | 1 — 1 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 9.0 | license_no | STAMP_OR_SEAL | 1619, 1375, 256, 87 |  | image had no annotations; license_no annotated from the image |
| 10.0 | doctor_signature | SIGNATURE | 1602, 1286, 241, 256 |  | image had no annotations; doctor_signature annotated from the image |
| 11.0 | logo | LOGO | 2484, 201, 98, 98 |  | image had no annotations; logo annotated from the image |
| 12.0 | logo | LOGO | 3129, 209, 102, 93 |  | image had no annotations; logo annotated from the image |
| 13.0 | hospital_name | FORM_SECTION | 2601, 192, 524, 93 | Republic of the Philippines / City Government of Antipolo / Province of Rizal / ANTIPOLO CITY HOSPITAL SYSTEM IV-MAMBUGAN | image had no annotations; hospital_name annotated from the image |
| 14.0 | address | FORM_SECTION | 2675, 285, 378, 19 | #224 Sumulong Highway, Brgy. Mambugan, Antipolo City | image had no annotations; address annotated from the image |
| 15.0 | contact_no | FORM_SECTION | 2678, 303, 367, 22 |  | image had no annotations; contact_no annotated from the image |
| 16.0 | date_issue | HANDWRITTEN_ENTRY | 3062, 548, 122, 36 | 3/24/1 | image had no annotations; date_issue annotated from the image |
| 17.0 | surname | HANDWRITTEN_ENTRY | 2630, 591, 154, 40 | Montemar, | image had no annotations; surname annotated from the image |
| 18.0 | first_name | HANDWRITTEN_ENTRY | 2827, 594, 118, 40 | Aldwin | image had no annotations; first_name annotated from the image |
| 19.0 | age | HANDWRITTEN_ENTRY | 3073, 598, 50, 33 | 55 | image had no annotations; age annotated from the image |
| 20.0 | sex | HANDWRITTEN_ENTRY | 3244, 591, 40, 40 | M | image had no annotations; sex annotated from the image |
| 21.0 | medication_name | HANDWRITTEN_ENTRY | 2551, 681, 510, 163 | Linagliptin   5mg / # 200 | image had no annotations; medication_name annotated from the image |
| 22.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2563, 858, 684, 71 | Take 1 tablet, once a day. | image had no annotations; dosage_instructions annotated from the image |
| 23.0 | medication_name | HANDWRITTEN_ENTRY | 2522, 1028, 507, 216 | Atorvastatin   20mg / # 200 | image had no annotations; medication_name annotated from the image |
| 24.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2595, 1254, 483, 71 | 0 — 0 — 1 | image had no annotations; dosage_instructions annotated from the image |
| 25.0 | license_no | STAMP_OR_SEAL | 2966, 1423, 265, 87 |  | image had no annotations; license_no annotated from the image |
| 26.0 | doctor_signature | SIGNATURE | 2982, 1367, 184, 248 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_093.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 965, 636, 190, 166 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 1256, 650, 371, 109 | Republic of the Philippines / DEPARTMENT OF HEALTH / East Avenue Medical Center | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 1275, 756, 333, 41 | East Avenue, Quezon City | image had no annotations; address annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 1356, 796, 176, 42 | (02) 9280611 | image had no annotations; contact_no annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 1686, 860, 198, 57 | 9/12 | image had no annotations; date_issue annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 1046, 894, 309, 62 | SALIMBAGAT, | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 1357, 894, 207, 67 | LIBERTY | image had no annotations; first_name annotated from the image |
| 8.0 | age | HANDWRITTEN_ENTRY | 1051, 976, 67, 48 | 50 | image had no annotations; age annotated from the image |
| 9.0 | sex | HANDWRITTEN_ENTRY | 1308, 991, 52, 42 | F | image had no annotations; sex annotated from the image |
| 10.0 | recipient | HANDWRITTEN_ENTRY | 1022, 1097, 659, 63 | TO Dr. Garcia (Ophtha), | image had no annotations; recipient annotated from the image |
| 11.0 | diagnosis | HANDWRITTEN_ENTRY | 1022, 1219, 853, 363 | patient SALIMBAGAT, LIBERTY / 50/F is cleared for the / the contemplated procedure / endocrine wise | image had no annotations; diagnosis annotated from the image |
| 12.0 | diagnosis | HANDWRITTEN_ENTRY | 1002, 1631, 853, 140 | A> Type 2 Diabetes mellitus / controlled | image had no annotations; diagnosis annotated from the image |
| 13.0 | license_no | STAMP_OR_SEAL | 1458, 1855, 378, 144 | Hector James R. Ceballos / Internal Medicine - Endocrine / License no.: 0148181 | image had no annotations; license_no annotated from the image |
| 14.0 | doctor_signature | SIGNATURE | 1614, 1723, 207, 315 |  | image had no annotations; doctor_signature annotated from the image |
| 15.0 | remarks | FORM_SECTION | 920, 2097, 426, 38 | "Generic Prescribing Only" | image had no annotations; remarks annotated from the image |
| 16.0 | document_number | FORM_SECTION | 1422, 2102, 404, 35 | FM-MED-COC-005/Rev. 0/Marc | image had no annotations; document_number annotated from the image |

### med_a_094.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 913, 550, 233, 153 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 775, 715, 507, 136 | ASIAN EYE / INSTITUTE | image had no annotations; hospital_name annotated from the image |
| 3.0 | document_title | FORM_SECTION | 743, 934, 551, 68 | PRESCRIPTION | image had no annotations; document_title annotated from the image |
| 4.0 | surname | HANDWRITTEN_ENTRY | 511, 1079, 225, 74 | Salimbagat, | image had no annotations; surname annotated from the image |
| 5.0 | first_name | HANDWRITTEN_ENTRY | 743, 1079, 212, 80 | Liberty | image had no annotations; first_name annotated from the image |
| 6.0 | date_issue | HANDWRITTEN_ENTRY | 1446, 1085, 193, 68 | 6/20/24 | image had no annotations; date_issue annotated from the image |
| 7.0 | age | HANDWRITTEN_ENTRY | 1515, 1166, 62, 49 | 49 | image had no annotations; age annotated from the image |
| 8.0 | recipient | HANDWRITTEN_ENTRY | 417, 1386, 319, 55 | Dr. OFPHIL, | image had no annotations; recipient annotated from the image |
| 9.0 | purpose | HANDWRITTEN_ENTRY | 530, 1593, 978, 225 | Respectfully referring patient for / Vitrectomy left eye under General Anesthesia | image had no annotations; purpose annotated from the image |
| 10.0 | remarks | HANDWRITTEN_ENTRY | 480, 1976, 256, 61 | Thank you! | image had no annotations; remarks annotated from the image |
| 11.0 | doctor_signature | SIGNATURE | 1377, 1932, 143, 174 |  | image had no annotations; doctor_signature annotated from the image |
| 12.0 | doctor_name | FORM_SECTION | 1270, 2076, 407, 56 | CHERYL A. ARCINUE, M.D. | image had no annotations; doctor_name annotated from the image |
| 13.0 | license_no | FORM_SECTION | 1421, 2126, 256, 49 | Lic. No.: 107860 | image had no annotations; license_no annotated from the image |
| 14.0 | ptr_no | HANDWRITTEN_ENTRY | 1421, 2164, 162, 49 | 1008157 | image had no annotations; ptr_no annotated from the image |
| 15.0 | contact_no | FORM_SECTION | 580, 2321, 808, 49 | eyehelp@asianeyeinstitute.com • www.asianeyeinstitute.com | image had no annotations; contact_no annotated from the image |

### med_a_095.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | hospital_name | FORM_SECTION | 471, 459, 1313, 193 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 2.0 | address | FORM_SECTION | 645, 607, 972, 143 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 3.0 | contact_no | FORM_SECTION | 538, 741, 582, 79 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 1095, 647, 652, 119 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 5.0 | date_issue | HANDWRITTEN_ENTRY | 1531, 734, 233, 72 | 2-18-2026 | image had no annotations; date_issue annotated from the image |
| 6.0 | surname | HANDWRITTEN_ENTRY | 639, 835, 260, 65 | PACAMARA, | image had no annotations; surname annotated from the image |
| 7.0 | first_name | HANDWRITTEN_ENTRY | 907, 821, 173, 66 | MARIFI | image had no annotations; first_name annotated from the image |
| 8.0 | age | HANDWRITTEN_ENTRY | 645, 908, 73, 73 | 52 | image had no annotations; age annotated from the image |
| 9.0 | sex | HANDWRITTEN_ENTRY | 718, 902, 47, 72 | F | image had no annotations; sex annotated from the image |
| 10.0 | recipient | HANDWRITTEN_ENTRY | 518, 1063, 287, 72 | Dear Doctor, | image had no annotations; recipient annotated from the image |
| 11.0 | purpose | HANDWRITTEN_ENTRY | 541, 1084, 1246, 248 | Respectfully referring the patient for evaluation / of left upper lid mass. She is a known case | image had no annotations; purpose annotated from the image |
| 12.0 | findings_or_diagnosis | HANDWRITTEN_ENTRY | 541, 1311, 1203, 116 | of congenital cataract OU s/p Phaco OD (12/06). | image had no annotations; findings_or_diagnosis annotated from the image |
| 13.0 | remarks | HANDWRITTEN_ENTRY | 553, 1446, 870, 172 | She is advised B-scan OS to / r/o Retinal detachment. Thank you! | image had no annotations; remarks annotated from the image |
| 14.0 | license_no | STAMP_OR_SEAL | 1605, 1311, 294, 113 | Marie Fernanda . Ajero, MD, DPBO / Ophthalmology / Lic. No. 0139068 | image had no annotations; license_no annotated from the image |
| 15.0 | doctor_signature | SIGNATURE | 1712, 1217, 93, 180 |  | image had no annotations; doctor_signature annotated from the image |
| 16.0 | hospital_name | FORM_SECTION | 498, 1653, 1266, 254 | Ophthalmological Foundation of the Phils., Inc. / OFPHIL Eye Clinic Surgicenter | image had no annotations; hospital_name annotated from the image |
| 17.0 | address | FORM_SECTION | 679, 1807, 924, 133 | #35 F. Blumentritt St., Brgy. Pedro Cruz, San Juan City | image had no annotations; address annotated from the image |
| 18.0 | contact_no | FORM_SECTION | 585, 1935, 542, 86 | Telefax: (02) 942-0266 | image had no annotations; contact_no annotated from the image |
| 19.0 | contact_no | FORM_SECTION | 1102, 1848, 636, 106 | E-mail: ophthafoundation_ph@yahoo.com | image had no annotations; contact_no annotated from the image |
| 20.0 | date_issue | HANDWRITTEN_ENTRY | 1591, 1942, 234, 72 | 2-18-2026 | image had no annotations; date_issue annotated from the image |
| 21.0 | surname | HANDWRITTEN_ENTRY | 712, 2042, 267, 73 | PACAMARA, | image had no annotations; surname annotated from the image |
| 22.0 | first_name | HANDWRITTEN_ENTRY | 987, 2035, 194, 59 | MARIFI | image had no annotations; first_name annotated from the image |
| 23.0 | age | HANDWRITTEN_ENTRY | 686, 2116, 72, 79 | 52 | image had no annotations; age annotated from the image |
| 24.0 | sex | HANDWRITTEN_ENTRY | 755, 2103, 57, 79 | F | image had no annotations; sex annotated from the image |
| 25.0 | medication_name | HANDWRITTEN_ENTRY | 553, 2108, 1339, 239 | PEG 400 (Systane Ultra) eye drops   #10 | image had no annotations; medication_name annotated from the image |
| 26.0 | dosage_instructions | HANDWRITTEN_ENTRY | 620, 2227, 1172, 239 | Sig: One drop to both eyes 4x a day | image had no annotations; dosage_instructions annotated from the image |
| 27.0 | license_no | STAMP_OR_SEAL | 1625, 2438, 274, 113 | Marie Fernanda . Ajero, MD, DPBO / Ophthalmology / Lic. No. 0139068 | image had no annotations; license_no annotated from the image |
| 28.0 | doctor_signature | SIGNATURE | 1705, 2351, 86, 287 |  | image had no annotations; doctor_signature annotated from the image |

### med_a_096.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | logo | LOGO | 209, 524, 243, 234 |  | image had no annotations; logo annotated from the image |
| 2.0 | hospital_name | FORM_SECTION | 897, 479, 463, 92 | MediCard Lipa Clinic | image had no annotations; hospital_name annotated from the image |
| 3.0 | address | FORM_SECTION | 735, 552, 789, 143 | Ground floor and Second Floor, RDC Plaza, JP Laurel / Highway, Lipa City, Batangas, Philippines | image had no annotations; address annotated from the image |
| 4.0 | contact_no | FORM_SECTION | 790, 657, 681, 101 | appt.lipa@medicardphils.com,0998-9632529 | image had no annotations; contact_no annotated from the image |
| 5.0 | date_issue | FORM_SECTION | 1503, 823, 208, 55 | Jan. 17, 2026 | image had no annotations; date_issue annotated from the image |
| 6.0 | first_name | FORM_SECTION | 296, 858, 107, 58 | CELSO | image had no annotations; first_name annotated from the image |
| 7.0 | middle_initial | FORM_SECTION | 405, 858, 42, 58 | M. | image had no annotations; middle_initial annotated from the image |
| 8.0 | surname | FORM_SECTION | 450, 858, 157, 58 | KATIGBAK | image had no annotations; surname annotated from the image |
| 9.0 | sex | FORM_SECTION | 1488, 877, 37, 48 | M | image had no annotations; sex annotated from the image |
| 10.0 | age | FORM_SECTION | 271, 914, 130, 55 | 56 years | image had no annotations; age annotated from the image |
| 11.0 | remarks | FORM_SECTION | 189, 934, 789, 82 | Company: ACTIVE REALTY AND DEVELOPMENT CORP | image had no annotations; remarks annotated from the image |
| 12.0 | medication_name | FORM_SECTION | 230, 1190, 535, 106 | 1. GLICLAZIDE , 60mg tablet , #100 / (Diamicron MR or Zeltine MR) | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | FORM_SECTION | 261, 1261, 670, 77 | Sig: one tablet once a day BEFORE breakfast. | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | FORM_SECTION | 233, 1350, 1067, 117 | 2. EMPAGLIFLOZIN + METFORMIN HCL , 12.5 mg/ 1000mg tablet , #100 / (Jardiance Duo) | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | FORM_SECTION | 266, 1437, 812, 103 | Sig: one tablet once a day AFTER lunch. / Drink 2-3 Liters of water everyday to avoid dehydration. | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | medication_name | FORM_SECTION | 237, 1564, 878, 111 | 3. SITAGLIPTIN + METFORMIN HCL , 50mg/1000mg , #100 / (ANY BRAND) | image had no annotations; medication_name annotated from the image |
| 17.0 | dosage_instructions | FORM_SECTION | 270, 1648, 397, 70 | Sig: one tablet once a day | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | medication_name | FORM_SECTION | 245, 1743, 677, 102 | 4. URIDIN+VITAMIN B12 + FOLIC ACID , #100 / (Keltican) | image had no annotations; medication_name annotated from the image |
| 19.0 | dosage_instructions | FORM_SECTION | 277, 1815, 503, 70 | Sig: 1 tablet once a day BEDTIME | image had no annotations; dosage_instructions annotated from the image |
| 20.0 | medication_name | FORM_SECTION | 248, 1910, 554, 68 | 5. PREGABALIN , 75mg tablet , #100 | image had no annotations; medication_name annotated from the image |
| 21.0 | dosage_instructions | FORM_SECTION | 281, 1990, 397, 99 | Sig: one tablet once a day / at BEDTIME | image had no annotations; dosage_instructions annotated from the image |
| 22.0 | doctor_signature | SIGNATURE | 1766, 2128, 300, 196 |  | image had no annotations; doctor_signature annotated from the image |
| 23.0 | doctor_name | FORM_SECTION | 1735, 2350, 376, 59 | LOU ERIKA RUBION, MD | image had no annotations; doctor_name annotated from the image |
| 24.0 | license_no | FORM_SECTION | 1401, 2417, 444, 63 | License No: 123417 | image had no annotations; license_no annotated from the image |
| 25.0 | ptr_no | FORM_SECTION | 1404, 2481, 481, 63 | PTR No: 33981569 | image had no annotations; ptr_no annotated from the image |
| 26.0 | remarks | HANDWRITTEN_ENTRY | 781, 1165, 87, 83 | -7 | image had no annotations; remarks annotated from the image |
| 27.0 | remarks | HANDWRITTEN_ENTRY | 1294, 1354, 74, 74 | -7 | image had no annotations; remarks annotated from the image |
| 28.0 | remarks | HANDWRITTEN_ENTRY | 1096, 1562, 92, 73 | -7 | image had no annotations; remarks annotated from the image |
| 29.0 | remarks | HANDWRITTEN_ENTRY | 964, 1722, 102, 83 | -7 | image had no annotations; remarks annotated from the image |
| 30.0 | remarks | HANDWRITTEN_ENTRY | 851, 1883, 120, 83 | -7 | image had no annotations; remarks annotated from the image |

### med_a_097.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 348, 357, 1509, 107 | TEODORO B. RAMOS, M.D., F.P.C.P., F.P.C.C. | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 767, 465, 680, 68 | Internal Medicine and Adult Cardiology | image had no annotations; designation annotated from the image |
| 3.0 | remarks | FORM_SECTION | 379, 891, 1494, 123 | FOR EMERGENCIES, PROCEED TO THE EMERGENCY ROOM OF ANY ABOVE HOSPITAL. | image had no annotations; remarks annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 779, 1020, 284, 99 | Aristeo | image had no annotations; first_name annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 1065, 1007, 232, 112 | Tovillo | image had no annotations; surname annotated from the image |
| 6.0 | age | HANDWRITTEN_ENTRY | 1560, 988, 169, 67 | 76 | image had no annotations; age annotated from the image |
| 7.0 | sex | HANDWRITTEN_ENTRY | 1769, 994, 150, 61 | Male | image had no annotations; sex annotated from the image |
| 8.0 | date_issue | HANDWRITTEN_ENTRY | 1592, 1058, 334, 93 | 20/4/2026 | image had no annotations; date_issue annotated from the image |
| 9.0 | purpose | HANDWRITTEN_ENTRY | 635, 1209, 1269, 153 | Adjustment in meds to lessen swelling / and improve blood sugar | image had no annotations; purpose annotated from the image |
| 10.0 | remarks | HANDWRITTEN_ENTRY | 305, 1550, 336, 532 | BP | image had no annotations; remarks annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 658, 1472, 889, 215 | ↓ Amlodipine 10mg #30 / (Betam) | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 805, 1681, 750, 123 | S. (1/2) tab daily (8a) | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 712, 1906, 882, 316 | + Furosemide 40mg #30 / + K 600mg / (Diumide K) | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 883, 2223, 672, 123 | S. 1/2 tab daily (8am) | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | remarks | HANDWRITTEN_ENTRY | 782, 2510, 750, 99 | continue other meds. | image had no annotations; remarks annotated from the image |
| 16.0 | remarks | HANDWRITTEN_ENTRY | 356, 2665, 231, 83 | SUGAR | image had no annotations; remarks annotated from the image |
| 17.0 | medication_name | HANDWRITTEN_ENTRY | 689, 2603, 827, 192 | + Metformin 500mg #60 / (Glucophage) | image had no annotations; medication_name annotated from the image |
| 18.0 | dosage_instructions | HANDWRITTEN_ENTRY | 860, 2789, 563, 223 | S. 1 tab daily (after / breakfast) | image had no annotations; dosage_instructions annotated from the image |
| 19.0 | doctor_signature | SIGNATURE | 1537, 2732, 472, 132 |  | image had no annotations; doctor_signature annotated from the image |
| 20.0 | license_no | FORM_SECTION | 1551, 2830, 362, 39 |  | image had no annotations; license_no annotated from the image |
| 21.0 | ptr_no | FORM_SECTION | 1551, 2863, 395, 42 |  | image had no annotations; ptr_no annotated from the image |

### med_a_098.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 360, 307, 1580, 133 | TEODORO B. RAMOS, M.D., F.P.C.P., F.P.C.C. | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 810, 457, 710, 51 | Internal Medicine and Adult Cardiology | image had no annotations; designation annotated from the image |
| 3.0 | remarks | FORM_SECTION | 367, 914, 1573, 59 | FOR EMERGENCIES, PROCEED TO THE EMERGENCY ROOM OF ANY ABOVE HOSPITAL. | image had no annotations; remarks annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 794, 1020, 329, 96 | Aristeo | image had no annotations; first_name annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 1126, 1012, 207, 104 | Tovillo | image had no annotations; surname annotated from the image |
| 6.0 | age | HANDWRITTEN_ENTRY | 1612, 1027, 194, 73 | 76 | image had no annotations; age annotated from the image |
| 7.0 | sex | HANDWRITTEN_ENTRY | 1808, 1020, 192, 80 | Male | image had no annotations; sex annotated from the image |
| 8.0 | date_issue | HANDWRITTEN_ENTRY | 1634, 1102, 344, 88 | 20/4/2026 | image had no annotations; date_issue annotated from the image |
| 9.0 | purpose | HANDWRITTEN_ENTRY | 614, 1222, 1356, 216 | Adjustment in meds to lessen swelling / and improve blood sugar | image had no annotations; purpose annotated from the image |
| 10.0 | remarks | HANDWRITTEN_ENTRY | 223, 1540, 344, 557 | BP | image had no annotations; remarks annotated from the image |
| 11.0 | medication_name | HANDWRITTEN_ENTRY | 615, 1486, 962, 233 | ↓ Amlodipine 10mg #30 / (Betam) | image had no annotations; medication_name annotated from the image |
| 12.0 | dosage_instructions | HANDWRITTEN_ENTRY | 786, 1720, 800, 161 | S. (1/2) tab daily (8a) | image had no annotations; dosage_instructions annotated from the image |
| 13.0 | medication_name | HANDWRITTEN_ENTRY | 651, 1972, 953, 296 | + Furosemide 40mg #30 / + K 600mg / (Diumide K) | image had no annotations; medication_name annotated from the image |
| 14.0 | dosage_instructions | HANDWRITTEN_ENTRY | 831, 2314, 710, 134 | S. 1/2 tab daily (8am) | image had no annotations; dosage_instructions annotated from the image |
| 15.0 | remarks | HANDWRITTEN_ENTRY | 678, 2575, 818, 116 | continue other meds. | image had no annotations; remarks annotated from the image |
| 16.0 | remarks | HANDWRITTEN_ENTRY | 191, 2762, 293, 100 | SUGAR | image had no annotations; remarks annotated from the image |
| 17.0 | medication_name | HANDWRITTEN_ENTRY | 570, 2710, 962, 206 | + Metformin 500mg #60 | image had no annotations; medication_name annotated from the image |
| 18.0 | dosage_instructions | HANDWRITTEN_ENTRY | 750, 2908, 611, 233 | S. 1 tab daily (after / breakfast) | image had no annotations; dosage_instructions annotated from the image |
| 19.0 | doctor_signature | SIGNATURE | 1490, 2874, 562, 139 |  | image had no annotations; doctor_signature annotated from the image |
| 20.0 | license_no | FORM_SECTION | 1514, 2998, 527, 34 |  | image had no annotations; license_no annotated from the image |
| 21.0 | ptr_no | FORM_SECTION | 1514, 3031, 527, 40 |  | image had no annotations; ptr_no annotated from the image |

### med_a_099.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 586, 394, 760, 46 | TEODORO B. RAMOS, M.D., F.P.C.P., F.P.C.C. | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 790, 438, 352, 26 |  | image had no annotations; designation annotated from the image |
| 3.0 | remarks | FORM_SECTION | 580, 634, 784, 28 |  | image had no annotations; remarks annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 724, 688, 178, 46 | Aristeo | image had no annotations; first_name annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 904, 688, 136, 46 | Tovillo | image had no annotations; surname annotated from the image |
| 6.0 | age | HANDWRITTEN_ENTRY | 1204, 688, 46, 28 | 76 | image had no annotations; age annotated from the image |
| 7.0 | sex | HANDWRITTEN_ENTRY | 1324, 688, 88, 34 | Male | image had no annotations; sex annotated from the image |
| 8.0 | date_issue | HANDWRITTEN_ENTRY | 1210, 718, 178, 46 | 10/4/2026 | image had no annotations; date_issue annotated from the image |
| 9.0 | remarks | HANDWRITTEN_ENTRY | 496, 904, 124, 436 | BP | image had no annotations; remarks annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 718, 838, 592, 64 | Amlodipine (Betam) 10mg #60 | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 778, 904, 352, 58 | S. 1 tab daily (8am) | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | medication_name | HANDWRITTEN_ENTRY | 730, 964, 604, 64 | Telmisartan (Telma) 80mg #60 | image had no annotations; medication_name annotated from the image |
| 13.0 | dosage_instructions | HANDWRITTEN_ENTRY | 790, 1030, 352, 58 | S. 1 tab daily (8am) | image had no annotations; dosage_instructions annotated from the image |
| 14.0 | medication_name | HANDWRITTEN_ENTRY | 664, 1090, 754, 82 | ↑ Metoprolol Tartrate 50mg #120 | image had no annotations; medication_name annotated from the image |
| 15.0 | dosage_instructions | HANDWRITTEN_ENTRY | 790, 1168, 520, 76 | S. 1 1/2 tab 2x a day (8am-8pm) | image had no annotations; dosage_instructions annotated from the image |
| 16.0 | medication_name | HANDWRITTEN_ENTRY | 682, 1252, 526, 64 | ↑ Clonidine (Catapres) 75mcg | image had no annotations; medication_name annotated from the image |
| 17.0 | dosage_instructions | HANDWRITTEN_ENTRY | 790, 1312, 634, 70 | S. 1 tab 3x a day (8am-3pm-bedtime) | image had no annotations; dosage_instructions annotated from the image |
| 18.0 | remarks | HANDWRITTEN_ENTRY | 450, 1456, 212, 100 | Cholesterol | image had no annotations; remarks annotated from the image |
| 19.0 | medication_name | HANDWRITTEN_ENTRY | 628, 1498, 628, 70 | Atorvastatin 80mg #90 | image had no annotations; medication_name annotated from the image |
| 20.0 | dosage_instructions | HANDWRITTEN_ENTRY | 706, 1564, 574, 70 | S. 1 tab daily (8pm) for 90 days | image had no annotations; dosage_instructions annotated from the image |
| 21.0 | remarks | HANDWRITTEN_ENTRY | 1264, 1528, 220, 58 | NEW request | image had no annotations; remarks annotated from the image |
| 22.0 | remarks | HANDWRITTEN_ENTRY | 742, 1630, 214, 58 | blood test | image had no annotations; remarks annotated from the image |
| 23.0 | doctor_signature | SIGNATURE | 1228, 1630, 286, 76 |  | image had no annotations; doctor_signature annotated from the image |
| 24.0 | license_no | FORM_SECTION | 1222, 1696, 298, 28 |  | image had no annotations; license_no annotated from the image |
| 25.0 | ptr_no | FORM_SECTION | 1222, 1716, 298, 32 |  | image had no annotations; ptr_no annotated from the image |
| 26.0 | doctor_name | FORM_SECTION | 541, 1887, 878, 106 | TEODORO B. RAMOS, M.D., F.P.C.P., F.P.C.C. | image had no annotations; doctor_name annotated from the image |
| 27.0 | designation | FORM_SECTION | 767, 1947, 412, 39 |  | image had no annotations; designation annotated from the image |
| 28.0 | first_name | HANDWRITTEN_ENTRY | 741, 2254, 172, 59 | Aristeo | image had no annotations; first_name annotated from the image |
| 29.0 | surname | HANDWRITTEN_ENTRY | 910, 2247, 156, 66 | Tovillo | image had no annotations; surname annotated from the image |
| 30.0 | age | HANDWRITTEN_ENTRY | 1254, 2220, 56, 44 | 76 | image had no annotations; age annotated from the image |
| 31.0 | sex | HANDWRITTEN_ENTRY | 1370, 2216, 115, 48 | Male | image had no annotations; sex annotated from the image |
| 32.0 | date_issue | HANDWRITTEN_ENTRY | 1254, 2256, 231, 75 | 10/4/2026 | image had no annotations; date_issue annotated from the image |
| 33.0 | remarks | HANDWRITTEN_ENTRY | 481, 2701, 178, 58 | SUGAR | image had no annotations; remarks annotated from the image |
| 34.0 | medication_name | HANDWRITTEN_ENTRY | 714, 2621, 679, 172 | Linagliptin (Trajenta) #60 / 5mg | image had no annotations; medication_name annotated from the image |
| 35.0 | dosage_instructions | HANDWRITTEN_ENTRY | 761, 2814, 578, 105 | S. 1 tab daily (after breakfast) | image had no annotations; dosage_instructions annotated from the image |
| 36.0 | doctor_signature | SIGNATURE | 1307, 3281, 319, 78 |  | image had no annotations; doctor_signature annotated from the image |
| 37.0 | license_no | FORM_SECTION | 1301, 3347, 332, 36 |  | image had no annotations; license_no annotated from the image |
| 38.0 | ptr_no | FORM_SECTION | 1301, 3374, 332, 39 |  | image had no annotations; ptr_no annotated from the image |

### med_a_100.jpg

| Box ID | Class | Box type | Box (x, y, w, h) | Text | Reason |
|---|---|---|---|---|---|
| 1.0 | doctor_name | FORM_SECTION | 1073, 201, 1063, 132 | TEODORO B. RAMOS, M.D., F.P.C.P., F.P.C.C. | image had no annotations; doctor_name annotated from the image |
| 2.0 | designation | FORM_SECTION | 1360, 282, 489, 76 | Internal Medicine and Adult Cardiology | image had no annotations; designation annotated from the image |
| 3.0 | remarks | FORM_SECTION | 1045, 572, 1063, 104 | FOR EMERGENCIES. PROCEED TO THE EMERGENCY ROOM OF ANY ABOVE HOSPITAL | image had no annotations; remarks annotated from the image |
| 4.0 | first_name | HANDWRITTEN_ENTRY | 1269, 656, 174, 69 | Aristeo | image had no annotations; first_name annotated from the image |
| 5.0 | surname | HANDWRITTEN_ENTRY | 1472, 663, 195, 62 | Tovillo | image had no annotations; surname annotated from the image |
| 6.0 | age | HANDWRITTEN_ENTRY | 1920, 691, 55, 55 | 76 | image had no annotations; age annotated from the image |
| 7.0 | sex | HANDWRITTEN_ENTRY | 2018, 698, 97, 62 | Male | image had no annotations; sex annotated from the image |
| 8.0 | date_issue | HANDWRITTEN_ENTRY | 1878, 754, 237, 76 | 10/4/2026 | image had no annotations; date_issue annotated from the image |
| 9.0 | remarks | HANDWRITTEN_ENTRY | 996, 1125, 132, 48 | SUGAR | image had no annotations; remarks annotated from the image |
| 10.0 | medication_name | HANDWRITTEN_ENTRY | 1192, 1132, 776, 153 | Linagliptin (Trajenta) #60 / 5mg | image had no annotations; medication_name annotated from the image |
| 11.0 | dosage_instructions | HANDWRITTEN_ENTRY | 1227, 1321, 650, 104 | S. 1 tab daily (after breakfast) | image had no annotations; dosage_instructions annotated from the image |
| 12.0 | doctor_signature | SIGNATURE | 1787, 1874, 307, 83 |  | image had no annotations; doctor_signature annotated from the image |
| 13.0 | license_no | FORM_SECTION | 1745, 1951, 345, 45 | License No.: 74678 | image had no annotations; license_no annotated from the image |
| 14.0 | ptr_no | FORM_SECTION | 1745, 1982, 345, 42 | PTR No.: 10470158 | image had no annotations; ptr_no annotated from the image |
| 15.0 | remarks | HANDWRITTEN_ENTRY | 3462, 293, 60, 93 | 51 | image had no annotations; remarks annotated from the image |
| 16.0 | doctor_name | FORM_SECTION | 2389, 293, 1052, 100 | TEODORO B. RAMOS, M.D., F.P.C.P., F.P.C.C. | image had no annotations; doctor_name annotated from the image |
| 17.0 | designation | FORM_SECTION | 2666, 367, 484, 59 | Internal Medicine and Adult Cardiology | image had no annotations; designation annotated from the image |
| 18.0 | remarks | FORM_SECTION | 2369, 657, 1058, 73 | FOR EMERGENCIES. PROCEED TO THE EMERGENCY ROOM OF ANY ABOVE HOSPITAL | image had no annotations; remarks annotated from the image |
| 19.0 | first_name | HANDWRITTEN_ENTRY | 2585, 732, 208, 66 | Aristeo | image had no annotations; first_name annotated from the image |
| 20.0 | surname | HANDWRITTEN_ENTRY | 2794, 732, 181, 66 | Tovillo | image had no annotations; surname annotated from the image |
| 21.0 | age | HANDWRITTEN_ENTRY | 3199, 759, 80, 52 | 76 | image had no annotations; age annotated from the image |
| 22.0 | sex | HANDWRITTEN_ENTRY | 3348, 765, 126, 53 | Male | image had no annotations; sex annotated from the image |
| 23.0 | date_issue | HANDWRITTEN_ENTRY | 3199, 813, 228, 66 | 10/4/2026 | image had no annotations; date_issue annotated from the image |
| 24.0 | remarks | HANDWRITTEN_ENTRY | 2250, 968, 178, 586 | BP | image had no annotations; remarks annotated from the image |
| 25.0 | medication_name | HANDWRITTEN_ENTRY | 2531, 927, 761, 127 | Amlodipine (Betam) 10mg #60 | image had no annotations; medication_name annotated from the image |
| 26.0 | remarks | HANDWRITTEN_ENTRY | 3287, 975, 174, 52 |  | image had no annotations; remarks annotated from the image |
| 27.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2558, 1015, 505, 86 | S. 1 tab daily (8am) | image had no annotations; dosage_instructions annotated from the image |
| 28.0 | medication_name | HANDWRITTEN_ENTRY | 2538, 1123, 795, 80 | Telmisartan (Telma) 80mg #60 | image had no annotations; medication_name annotated from the image |
| 29.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2612, 1197, 464, 87 | S. 1 tab daily (8am) | image had no annotations; dosage_instructions annotated from the image |
| 30.0 | medication_name | HANDWRITTEN_ENTRY | 2463, 1278, 951, 93 | ↑ Metoprolol Tartrate 50mg #120 | image had no annotations; medication_name annotated from the image |
| 31.0 | remarks | HANDWRITTEN_ENTRY | 3381, 1359, 87, 60 | 17 | image had no annotations; remarks annotated from the image |
| 32.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2605, 1359, 660, 100 | S. 1 1/2 tab 2x a day (8am-8pm) | image had no annotations; dosage_instructions annotated from the image |
| 33.0 | medication_name | HANDWRITTEN_ENTRY | 2470, 1454, 647, 86 | ↑ Clonidine (Catapres) 75mcg | image had no annotations; medication_name annotated from the image |
| 34.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2592, 1548, 808, 100 | S. 1 tab 3x a day (8am-3pm-bedtime) | image had no annotations; dosage_instructions annotated from the image |
| 35.0 | remarks | HANDWRITTEN_ENTRY | 2250, 1663, 205, 120 | Cholesterol | image had no annotations; remarks annotated from the image |
| 36.0 | medication_name | HANDWRITTEN_ENTRY | 2416, 1764, 842, 80 | Atorvastatin 80mg #90 | image had no annotations; medication_name annotated from the image |
| 37.0 | remarks | HANDWRITTEN_ENTRY | 3165, 1764, 93, 66 | 84 | image had no annotations; remarks annotated from the image |
| 38.0 | dosage_instructions | HANDWRITTEN_ENTRY | 2490, 1832, 667, 79 | S. 1 tab daily (8pm) for 90 days | image had no annotations; dosage_instructions annotated from the image |
| 39.0 | remarks | HANDWRITTEN_ENTRY | 3159, 1845, 268, 73 | NEW request | image had no annotations; remarks annotated from the image |
| 40.0 | remarks | HANDWRITTEN_ENTRY | 2544, 1920, 262, 59 | blood test | image had no annotations; remarks annotated from the image |
| 41.0 | remarks | HANDWRITTEN_ENTRY | 2787, 2028, 141, 79 | 8/24 | image had no annotations; remarks annotated from the image |
| 42.0 | doctor_signature | SIGNATURE | 3098, 1953, 349, 87 |  | image had no annotations; doctor_signature annotated from the image |
| 43.0 | license_no | FORM_SECTION | 3098, 2021, 349, 39 | License No.: 74678 | image had no annotations; license_no annotated from the image |
| 44.0 | ptr_no | FORM_SECTION | 3098, 2050, 349, 41 | PTR No.: 10470158 | image had no annotations; ptr_no annotated from the image |
