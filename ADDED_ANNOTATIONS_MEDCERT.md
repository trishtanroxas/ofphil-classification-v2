# Added Annotations: Authentic Medical Certificate

Boxes added to `med_a_001`–`med_a_100` on branch `fix/authentic-medcert-annotations`.
Each box was drawn from the image and checked against a crop or overlay before it was recorded.
Coordinates are `x, y, width, height` in original image pixels.
Boxes created only by splitting an existing `patient_name` box into name components are listed in `FIX_REPORT_AUTHENTIC_MEDCERT.md`, not here.

Total boxes added: **43** across **23** images.

## Boxes added per class

| Class | Boxes added |
|---|---:|
| logo | 25 |
| remarks | 7 |
| patient_signature | 4 |
| doctor_name | 2 |
| designation | 2 |
| findings_or_diagnosis | 2 |
| diagnosis | 1 |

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
