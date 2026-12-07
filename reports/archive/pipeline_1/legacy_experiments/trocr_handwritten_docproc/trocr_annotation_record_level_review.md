# Read-Only Record-Level Annotation Review — TrOCR Handwritten

**Date:** 2026-11-30  
**Scope:** All `727` records flagged by the TrOCR dataset synchronization audit (`134` `text_modality=handwritten & box_type=FORM_SECTION` + `5` `box_type=HANDWRITTEN_ENTRY & text_modality=printed` + `588` `annotation_status=pending` in the handwritten-tagged pool).  
**Mode:** Strictly read-only. Zero CSVs, labels, statuses, manifests, configs, or checkpoints were modified.

---

## 1. Executive Summary

Visual crop inspection of all three groups confirms that **the current `312` verified handwritten crops (`247` train / `30` val / `35` test) are NOT missing hundreds of hidden handwritten records**:

- **Group 1 (`134` records: `text_modality=handwritten` + `box_type=FORM_SECTION`):** Visually confirmed to be **100% printed text** (photocopied IDs and printed Certificates of Indigency) whose `text_modality` column was left as `handwritten` after earlier label cleanup. **Additional TrOCR Handwritten crops: `0`.** Recommended action: change `text_modality` from `handwritten` → `printed` (recovering `134` crops for **TrOCR Printed**).
- **Group 2 (`5` records: `box_type=HANDWRITTEN_ENTRY` + `text_modality=printed`):** Visually confirmed to be **100% genuine handwritten patient names on green sticky notes** (`human_review_group2_5_crops.png`). **Additional TrOCR Handwritten crops: `+5`.** Recommended action: change `text_modality` from `printed` → `handwritten`.
- **Group 3 (`588` records: `annotation_status=pending` in handwritten-tagged pool):**
  - **Category 1 (Actually complete & awaiting status correction — Handwritten):** **`7` records** (`HANDWRITTEN_ENTRY` with verified non-empty text).
  - **Category 1 (Actually complete & awaiting status correction — Printed, mis-tagged modality):** **`83` records** (`FORM_SECTION` printed text with `text_modality=handwritten`; suitable for **TrOCR Printed**, NOT Handwritten).
  - **Category 2 / Non-Text Visual Objects (Correctly excluded from OCR):** **`498` records** (`SIGNATURE`: `342`, `LOGO`: `82`, `SEAL`: `68`, `THUMBMARK`: `6`; all empty `""` transcription).
  - **Category 3 / 4 (Invalid / Requires Human Review):** **`0` records**.

### Estimated Additional Valid TrOCR Handwritten Crops
- **Confirmed Recoverable:** **`+12` crops** (`5` from Group 2 + `7` from Group 3 `HANDWRITTEN_ENTRY`), bringing total verified handwritten crops from `312` → **`324`**.
- **Conclusion:** The handwritten dataset is genuinely small (`~324` total crops), which confirms that **aspect-ratio pad-to-square preprocessing, handwriting data augmentation, `trocr-small-handwritten` / partial ViT unfreezing, and beam search** are the primary levers needed to improve TrOCR Handwritten accuracy.

---

## 2. Human-Review Contact Sheets Generated
- `human_review_group2_5_crops.png` — All `5` Group 2 crops (confirmed handwritten sticky notes).
- `human_review_group1_sample24.png` — Representative `24` Group 1 crops (confirmed printed text).
- `human_review_group3_pending_text_sample24.png` — Representative `24` Group 3 `pending` text crops (confirmed printed text).

---

## 3. Group 2 — All 5 Records (`HANDWRITTEN_ENTRY` + `text_modality=printed`)

| ID | File | Box | BBox `(x,y,w,h)` | Label | Transcription | Actual Modality | Suitable for TrOCR HW? | Recommended Action |
|---|---|---:|---|---|---|---|---|---|
| `TRN_ind_p_019_22` | `ind_p_019.jpeg` | `22` | `[299, 283, 622, 168]` | `patient_name` | `JOEL L. LIGAYA` | **Handwritten** | **Yes** | Set `text_modality=handwritten` |
| `TRN_ind_p_023_29` | `ind_p_023.jpeg` | `29` | `[217, 314, 610, 228]` | `patient_name` | `MANUEL LENTE LAMBONAO` | **Handwritten** | **Yes** | Set `text_modality=handwritten` |
| `TRN_ind_p_024_14` | `ind_p_024.jpeg` | `14` | `[234, 214, 528, 197]` | `patient_name` | `MARIANNE JOY PANZO` | **Handwritten** | **Yes** | Set `text_modality=handwritten` |
| `TRN_ind_p_027_14` | `ind_p_027.jpeg` | `14` | `[339, 405, 553, 143]` | `patient_name` | `NORE ANTENIERO ELENTORIO` | **Handwritten** | **Yes** | Set `text_modality=handwritten` |
| `TRN_ind_p_028_13` | `ind_p_028.jpeg` | `13` | `[183, 271, 428, 235]` | `patient_name` | `ROGEL PIOL ANTONIO` | **Handwritten** | **Yes** | Set `text_modality=handwritten` |

## 4. Group 3 (`pending`) — All 7 Handwritten Candidates (`HANDWRITTEN_ENTRY`)

| ID | File | Box | BBox `(x,y,w,h)` | Label | Transcription | Status / Verified | Category | Recommended Action |
|---|---|---:|---|---|---|---|---|---|
| `TRN_id_p_024_04` | `id_p_024.jpeg` | `4` | `[295, 3225, 851, 291]` | `contact_no` | `09694114970` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |
| `TRN_id_p_024_15` | `id_p_024.jpeg` | `15` | `[409, 1441, 824, 73]` | `patient_name` | `LIBERTAD B. JIMENEZ` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |
| `TRN_id_p_044_15` | `id_p_044.jpg` | `15` | `[1314, 3203, 763, 208]` | `contact_no` | `0912 421 9604` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |
| `TRN_id_p_049_02` | `id_p_049.jpg` | `2` | `[784, 688, 589, 135]` | `contact_no` | `0995-3106554` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |
| `TRN_id_p_049_12` | `id_p_049.jpg` | `12` | `[1058, 1768, 72, 108]` | `middle_initial` | `T.` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |
| `TRN_id_p_049_15` | `id_p_049.jpg` | `15` | `[1114, 3119, 518, 93]` | `surname` | `BONAGUA JR.` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |
| `TRN_id_p_049_16` | `id_p_049.jpg` | `16` | `[1010, 3141, 100, 93]` | `middle_initial` | `T.` | `pending` / `True` | 1 (Complete, awaiting status) | Set `annotation_status=completed`, `text_modality=handwritten` |

## 5. Group 1 Summary (`134` Records: `text_modality=handwritten` + `box_type=FORM_SECTION`)

All `134` records are verified (`True`), completed (`completed`), non-empty **printed** text fields (`government_id`: `71`, `certificate_of_indigency`: `63`) with stale `text_modality=handwritten`. Recommended action: set `text_modality=printed` (do **not** add to TrOCR Handwritten).

| ID | File | Box | BBox `(x,y,w,h)` | Label | Transcription | Actual Modality | Recommended Action |
|---|---|---:|---|---|---|---|---|
| `2406` | `id_p_054.jpg` | `3` | `[1514, 1392, 203, 64]` | `surname` | `NOLASCO` | Printed | Set `text_modality=printed` |
| `2407` | `id_p_054.jpg` | `4` | `[1706, 1389, 55, 60]` | `sex` | `M` | Printed | Set `text_modality=printed` |
| `2410` | `id_p_054.jpg` | `7` | `[1516, 1536, 161, 34]` | `date_of_birth` | `MAY 6, 1964` | Printed | Set `text_modality=printed` |
| `2414` | `id_p_054.jpg` | `11` | `[614, 1356, 216, 46]` | `surname` | `MAGSIPOC` | Printed | Set `text_modality=printed` |
| `2415` | `id_p_054.jpg` | `12` | `[388, 1410, 320, 56]` | `document_number` | `181-849-049-000` | Printed | Set `text_modality=printed` |
| `TRN_id_p_050_02` | `id_p_050.jpg` | `2` | `[1190, 901, 56, 189]` | `surname` | `DE JUAN` | Printed | Set `text_modality=printed` |
| `TRN_id_p_050_03` | `id_p_050.jpg` | `3` | `[1187, 1091, 58, 37]` | `middle_initial` | `B.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_050_04` | `id_p_050.jpg` | `4` | `[1190, 1129, 50, 118]` | `first_name` | `MARIA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_053_01` | `id_p_053.jpg` | `1` | `[693, 1103, 363, 94]` | `issuing_authority` | `REPUBLIC OF THE PHILIPPINES Philippine Health Insurance` | Printed | Set `text_modality=printed` |
| `TRN_id_p_053_04` | `id_p_053.jpg` | `4` | `[1078, 1337, 122, 34]` | `first_name` | `MELITA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_053_06` | `id_p_053.jpg` | `6` | `[962, 1363, 150, 35]` | `date_of_birth` | `JULY 26, 1973` | Printed | Set `text_modality=printed` |
| `TRN_id_p_053_07` | `id_p_053.jpg` | `7` | `[1124, 1371, 106, 36]` | `sex` | `FEMALE` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_041_13` | `ind_p_041.jpg` | `13` | `[1540, 2706, 486, 71]` | `signatory_name` | `JAIME O. VENAL` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_041_14` | `ind_p_041.jpg` | `14` | `[1496, 2761, 519, 91]` | `signatory_title` | `Barangay Chairperson` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_042_14` | `ind_p_042.jpg` | `14` | `[1571, 2835, 313, 56]` | `signatory_name` | `JAIME O. VENAL` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_042_15` | `ind_p_042.jpg` | `15` | `[1505, 2895, 428, 58]` | `signatory_title` | `Barangay Chairperson` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_043_13` | `ind_p_043.jpg` | `13` | `[862, 1072, 1069, 231]` | `document_title` | `BARANGAY RESIDENCY AND INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_043_17` | `ind_p_043.jpg` | `17` | `[1336, 2602, 499, 80]` | `signatory_name` | `DINO C. GENESTON` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_043_18` | `ind_p_043.jpg` | `18` | `[1407, 2693, 355, 60]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_043_19` | `ind_p_043.jpg` | `19` | `[786, 3021, 446, 73]` | `signatory_name` | `RICARDO M. TUBOG` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_043_20` | `ind_p_043.jpg` | `20` | `[881, 3090, 226, 62]` | `signatory_title` | `KAGAWAD` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_044_18` | `ind_p_044.jpg` | `18` | `[724, 1039, 1227, 169]` | `document_title` | `CERTIFICATE OF INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_044_19` | `ind_p_044.jpg` | `19` | `[1263, 2386, 521, 113]` | `signatory_name` | `RIZZA R. PASCUAL` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_044_20` | `ind_p_044.jpg` | `20` | `[1347, 2440, 384, 120]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_045_15` | `ind_p_045.jpg` | `15` | `[567, 1137, 1142, 164]` | `document_title` | `BARANGAY INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_045_16` | `ind_p_045.jpg` | `16` | `[1115, 2355, 679, 44]` | `signatory_name` | `MARC ALBERT D. BARZAGA` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_045_17` | `ind_p_045.jpg` | `17` | `[1265, 2393, 350, 62]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_046_14` | `ind_p_046.jpg` | `14` | `[1070, 1387, 861, 168]` | `document_title` | `CERTIFICATE OF INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_046_16` | `ind_p_046.jpg` | `16` | `[1133, 2428, 684, 106]` | `signatory_name` | `HON. RICARDO T. JORDAN JR.` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_047_15` | `ind_p_047.jpg` | `15` | `[469, 2616, 1305, 188]` | `signatory_name` | `HON. JOHN FELIX N. FERNAN` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_048_14` | `ind_p_048.jpg` | `14` | `[304, 1010, 1667, 134]` | `document_title` | `CERTIFICATE OF INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_048_15` | `ind_p_048.jpg` | `15` | `[489, 2768, 1359, 100]` | `signatory_name` | `HON. JOHN FELIX N. FERNAN` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_048_16` | `ind_p_048.jpg` | `16` | `[788, 2879, 647, 157]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_049_15` | `ind_p_049.jpg` | `15` | `[668, 742, 1080, 120]` | `document_title` | `CERTIFICATE OF INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_049_18` | `ind_p_049.jpg` | `18` | `[1452, 2023, 527, 86]` | `signatory_name` | `HON. EDGAR E. CELIS` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_049_19` | `ind_p_049.jpg` | `19` | `[1575, 2106, 342, 66]` | `signatory_title` | `Barangay Chairman` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_050_16` | `ind_p_050.jpg` | `16` | `[908, 2382, 815, 57]` | `signatory_name` | `HON. PETER ARNOLD S. PAPEL JR.` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_050_17` | `ind_p_050.jpg` | `17` | `[1116, 2459, 331, 34]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_051_17` | `ind_p_051.jpg` | `17` | `[1042, 2254, 878, 51]` | `signatory_name` | `HON. PETER ARNOLD S. PAPEL JR.` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_051_18` | `ind_p_051.jpg` | `18` | `[1244, 2300, 402, 71]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_051_19` | `ind_p_051.jpg` | `19` | `[449, 799, 1379, 148]` | `document_title` | `CERTIFICATE OF INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_052_20` | `ind_p_052.jpg` | `20` | `[651, 1190, 926, 157]` | `document_title` | `BARANGAY INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_052_21` | `ind_p_052.jpg` | `21` | `[343, 2317, 484, 74]` | `signatory_name` | `HON. JOJO M. ABAD` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_052_22` | `ind_p_052.jpg` | `22` | `[352, 2385, 356, 54]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_052_23` | `ind_p_052.jpg` | `23` | `[326, 2545, 516, 80]` | `signatory_name` | `HON. CEDI D. ABAD` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_052_24` | `ind_p_052.jpg` | `24` | `[338, 2619, 385, 57]` | `signatory_title` | `Barangay Kagawad` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_053_17` | `ind_p_053.jpg` | `17` | `[546, 987, 983, 106]` | `document_title` | `INDIGENCY CERTIFICATE` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_053_20` | `ind_p_053.jpg` | `20` | `[1375, 2374, 547, 60]` | `signatory_name` | `HON. MACARIO P. SUAREZ` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_054_15` | `ind_p_054.jpg` | `15` | `[648, 767, 1479, 194]` | `document_title` | `BARANGAY RESIDENCY AND INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_054_16` | `ind_p_054.jpg` | `16` | `[1706, 2437, 427, 83]` | `signatory_name` | `FRANCIS P. OCAMPO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_054_17` | `ind_p_054.jpg` | `17` | `[1823, 2491, 265, 83]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_054_18` | `ind_p_054.jpg` | `18` | `[674, 2468, 488, 40]` | `signatory_name` | `ANTONINO E. ALAMO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_055_19` | `ind_p_055.jpg` | `19` | `[1304, 2046, 630, 123]` | `signatory_name` | `SOLIEN R. ALVAREZ` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_055_20` | `ind_p_055.jpg` | `20` | `[1435, 2157, 388, 86]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_056_15` | `ind_p_056.jpg` | `15` | `[859, 887, 883, 174]` | `document_title` | `BARANGAY INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_056_17` | `ind_p_056.jpg` | `17` | `[848, 2611, 504, 71]` | `signatory_name` | `ROBIN RIN SALANDANAN` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_056_18` | `ind_p_056.jpg` | `18` | `[948, 2676, 288, 46]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_057_14` | `ind_p_057.jpg` | `14` | `[503, 987, 1263, 234]` | `document_title` | `CERTIFICATE OF INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_057_15` | `ind_p_057.jpg` | `15` | `[141, 2340, 653, 123]` | `signatory_name` | `AILEEN J. ENRIQUEZ, RSW` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_057_16` | `ind_p_057.jpg` | `16` | `[141, 2405, 416, 117]` | `signatory_title` | `MGDH-MSWDO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_057_17` | `ind_p_057.jpg` | `17` | `[158, 2465, 519, 117]` | `license_no` | `License No.: 0011961` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_058_11` | `ind_p_058.jpg` | `11` | `[1161, 1874, 496, 77]` | `signatory_name` | `HON. THELMA L. AQUINO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_058_12` | `ind_p_058.jpg` | `12` | `[1181, 1932, 291, 51]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_16` | `ind_p_059.jpg` | `16` | `[318, 699, 1542, 197]` | `document_title` | `BARANGAY CLEARANCE / INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_19` | `ind_p_059.jpg` | `19` | `[1215, 2434, 673, 108]` | `signatory_name` | `CHRISTOPHER D. TEJOSO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_20` | `ind_p_059.jpg` | `20` | `[1355, 2511, 450, 100]` | `signatory_title` | `Barangay Kagawad` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_21` | `ind_p_059.jpg` | `21` | `[181, 2437, 467, 88]` | `signatory_name` | `SUSETA F. VARON` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_22` | `ind_p_059.jpg` | `22` | `[221, 2511, 373, 66]` | `signatory_title` | `Barangay Secretary` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_23` | `ind_p_059.jpg` | `23` | `[1290, 2736, 504, 77]` | `signatory_name` | `CHARLES D. TEJOSO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_059_24` | `ind_p_059.jpg` | `24` | `[1361, 2805, 365, 106]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_060_17` | `ind_p_060.jpg` | `17` | `[1238, 2582, 607, 108]` | `signatory_name` | `CHRISTOPHER D. TEJOSO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_060_18` | `ind_p_060.jpg` | `18` | `[1352, 2653, 482, 106]` | `signatory_title` | `Barangay Kagawad` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_060_19` | `ind_p_060.jpg` | `19` | `[1290, 2836, 462, 80]` | `signatory_name` | `CHARLES D. TEJOSO` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_060_20` | `ind_p_060.jpg` | `20` | `[1352, 2916, 339, 63]` | `signatory_title` | `Punong Barangay` | Printed | Set `text_modality=printed` |
| `TRN_ind_p_060_21` | `ind_p_060.jpg` | `21` | `[258, 884, 1559, 165]` | `document_title` | `BARANGAY CLEARANCE / INDIGENCY` | Printed | Set `text_modality=printed` |
| `TRN_id_p_003_17` | `id_p_003.jpg` | `17` | `[919, 2051, 341, 27]` | `signatory_name` | `CARMELITA A. ABALOS` | Printed | Set `text_modality=printed` |
| `TRN_id_p_003_18` | `id_p_003.jpg` | `18` | `[494, 2027, 303, 56]` | `signatory_name` | `LUISITO E. ESPINOSA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_003_19` | `id_p_003.jpg` | `19` | `[554, 2078, 198, 20]` | `signatory_title` | `O.S.C.A. Head` | Printed | Set `text_modality=printed` |
| `TRN_id_p_003_20` | `id_p_003.jpg` | `20` | `[1009, 2073, 162, 27]` | `signatory_title` | `City Mayor` | Printed | Set `text_modality=printed` |
| `TRN_id_p_002_15` | `id_p_002.jpeg` | `15` | `[747, 2180, 528, 80]` | `signatory_name` | `EMMANUEL R. LEDESMA, JR.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_002_16` | `id_p_002.jpeg` | `16` | `[682, 2240, 696, 68]` | `signatory_title` | `President and Chief Executive Officer` | Printed | Set `text_modality=printed` |
| `TRN_id_p_004_14` | `id_p_004.jpg` | `14` | `[647, 2091, 566, 55]` | `signatory_name` | `EDWIN M. MERCADO, MD, MHA, MMSc.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_004_15` | `id_p_004.jpg` | `15` | `[755, 2140, 366, 53]` | `signatory_title` | `Acting President and CEO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_006_19` | `id_p_006.jpeg` | `19` | `[601, 2240, 255, 55]` | `signatory_name` | `WES Gatchalian` | Printed | Set `text_modality=printed` |
| `TRN_id_p_006_20` | `id_p_006.jpeg` | `20` | `[652, 2284, 158, 62]` | `signatory_title` | `City Mayor` | Printed | Set `text_modality=printed` |
| `TRN_id_p_007_08` | `id_p_007.jpeg` | `8` | `[823, 2151, 399, 67]` | `signatory_name` | `DR. REY B. AQUINO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_008_14` | `id_p_008.jpeg` | `14` | `[533, 2144, 786, 89]` | `signatory_name` | `BGEN. RICARDO C. MORALES, AFP (RET) FICD` | Printed | Set `text_modality=printed` |
| `TRN_id_p_008_15` | `id_p_008.jpeg` | `15` | `[544, 2209, 768, 69]` | `signatory_title` | `President and Chief Executive Officer (CEO)` | Printed | Set `text_modality=printed` |
| `TRN_id_p_009_17` | `id_p_009.jpg` | `17` | `[883, 1447, 135, 22]` | `signatory_title` | `Chairman` | Printed | Set `text_modality=printed` |
| `TRN_id_p_010_16` | `id_p_010.jpg` | `16` | `[658, 2092, 545, 37]` | `signatory_name` | `EDWIN M. MERCADO, MD, MHA, MMSc.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_010_17` | `id_p_010.jpg` | `17` | `[766, 2128, 348, 53]` | `signatory_title` | `Acting President and CEO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_012_15` | `id_p_012.jpg` | `15` | `[681, 1363, 393, 31]` | `signatory_name` | `HON. FRANCISCO JAVIER M. ZAMORA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_012_17` | `id_p_012.jpg` | `17` | `[828, 1394, 125, 41]` | `signatory_title` | `City Mayor` | Printed | Set `text_modality=printed` |
| `TRN_id_p_013_17` | `id_p_013.jpg` | `17` | `[237, 1648, 360, 36]` | `signatory_name` | `HON. FRANCISCO JAVIER M. ZAMORA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_013_18` | `id_p_013.jpg` | `18` | `[360, 1683, 116, 37]` | `signatory_title` | `City Mayor` | Printed | Set `text_modality=printed` |
| `TRN_id_p_015_17` | `id_p_015.jpeg` | `17` | `[419, 930, 487, 51]` | `signatory_name` | `HON. FRANCISCO JAVIER M. ZAMORA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_015_19` | `id_p_015.jpeg` | `19` | `[563, 972, 163, 42]` | `signatory_title` | `City Mayor` | Printed | Set `text_modality=printed` |
| `TRN_id_p_016_20` | `id_p_016.jpg` | `20` | `[1115, 1301, 410, 51]` | `signatory_name` | `MARCY R. TEODORO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_016_21` | `id_p_016.jpg` | `21` | `[1218, 1346, 241, 56]` | `signatory_title` | `CITY MAYOR` | Printed | Set `text_modality=printed` |
| `TRN_id_p_017_18` | `id_p_017.jpg` | `18` | `[619, 2245, 142, 38]` | `signatory_name` | `VICO SOTTO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_017_20` | `id_p_017.jpg` | `20` | `[614, 2274, 154, 58]` | `signatory_title` | `CITY MAYOR` | Printed | Set `text_modality=printed` |
| `TRN_id_p_020_09` | `id_p_020.jpg` | `9` | `[1389, 1548, 211, 49]` | `signatory_name` | `CORAZON S. DE LA PAZ` | Printed | Set `text_modality=printed` |
| `TRN_id_p_021_18` | `id_p_021.jpg` | `18` | `[866, 2082, 416, 33]` | `signatory_name` | `HON. JOHN REYNALD M. TIANGCO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_024_21` | `id_p_024.jpeg` | `21` | `[352, 2916, 494, 64]` | `signatory_name` | `Conrado E. Buenaventura` | Printed | Set `text_modality=printed` |
| `TRN_id_p_024_22` | `id_p_024.jpeg` | `22` | `[459, 2966, 263, 58]` | `signatory_title` | `OSCA HEAD` | Printed | Set `text_modality=printed` |
| `TRN_id_p_024_23` | `id_p_024.jpeg` | `23` | `[1153, 2919, 512, 36]` | `signatory_name` | `Feliciano R. Belmonte, Jr.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_024_24` | `id_p_024.jpeg` | `24` | `[1277, 2950, 276, 78]` | `signatory_title` | `CITY MAYOR` | Printed | Set `text_modality=printed` |
| `TRN_id_p_025_16` | `id_p_025.jpeg` | `16` | `[1182, 2314, 307, 45]` | `signatory_name` | `RONALD V. LARA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_025_17` | `id_p_025.jpeg` | `17` | `[1231, 2362, 205, 47]` | `signatory_title` | `Municipal Mayor` | Printed | Set `text_modality=printed` |
| `TRN_id_p_025_18` | `id_p_025.jpeg` | `18` | `[545, 2291, 292, 67]` | `signatory_name` | `TESSIE A. MOCA` | Printed | Set `text_modality=printed` |
| `TRN_id_p_025_19` | `id_p_025.jpeg` | `19` | `[597, 2349, 183, 56]` | `signatory_title` | `OSCA HEAD` | Printed | Set `text_modality=printed` |
| `TRN_id_p_026_15` | `id_p_026.jpeg` | `15` | `[1102, 2461, 607, 76]` | `signatory_name` | `HON. BENJAMIN S. ABALOS` | Printed | Set `text_modality=printed` |
| `TRN_id_p_030_12` | `id_p_030.jpeg` | `12` | `[1340, 736, 312, 54]` | `signatory_name` | `CARLOS A. ARELLANO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_030_13` | `id_p_030.jpeg` | `13` | `[1418, 774, 183, 53]` | `signatory_title` | `SSS PRESIDENT` | Printed | Set `text_modality=printed` |
| `TRN_id_p_032_20` | `id_p_032.jpeg` | `20` | `[403, 2225, 318, 60]` | `signatory_name` | `MA. FATIMA C. AUTOR, RSW` | Printed | Set `text_modality=printed` |
| `TRN_id_p_032_21` | `id_p_032.jpeg` | `21` | `[478, 2292, 203, 67]` | `signatory_title` | `OSCA Head` | Printed | Set `text_modality=printed` |
| `TRN_id_p_032_22` | `id_p_032.jpeg` | `22` | `[894, 2260, 688, 51]` | `signatory_name` | `HON. ART JOSEPH FRANCIS MERCADO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_036_16` | `id_p_036.jpg` | `16` | `[722, 2866, 555, 56]` | `signatory_name` | `EDWIN M. MERCADO, MD, MHA, MMSc.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_037_16` | `id_p_037.jpg` | `16` | `[1248, 1288, 325, 60]` | `signatory_name` | `ATTY. VIGOR D. MENDOZA II` | Printed | Set `text_modality=printed` |
| `TRN_id_p_042_17` | `id_p_042.jpg` | `17` | `[1479, 1099, 102, 53]` | `signatory_title` | `Chairman` | Printed | Set `text_modality=printed` |
| `TRN_id_p_047_26` | `id_p_047.jpg` | `26` | `[369, 2483, 379, 54]` | `signatory_name` | `EMMANUEL R. LEDESMA, JR.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_048_21` | `id_p_048.jpg` | `21` | `[555, 2332, 300, 42]` | `signatory_name` | `EMMANUEL R. LEDESMA, JR.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_057_15` | `id_p_057.jpg` | `15` | `[739, 1190, 225, 62]` | `signatory_name` | `JOSE A.R. MELO` | Printed | Set `text_modality=printed` |
| `TRN_id_p_057_16` | `id_p_057.jpg` | `16` | `[802, 1246, 123, 31]` | `signatory_title` | `Chairman` | Printed | Set `text_modality=printed` |
| `TRN_id_p_058_16` | `id_p_058.jpg` | `16` | `[910, 2674, 543, 62]` | `signatory_name` | `EDWIN M. MERCADO, MD, MHA, MMSc.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_061_36` | `id_p_061.jpg` | `36` | `[349, 1784, 528, 49]` | `signatory_name` | `HON. CASIMIRO A. YNARES III, M.D.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_060_27` | `id_p_060.jpg` | `27` | `[447, 1786, 434, 76]` | `signatory_name` | `HON. CASIMIRO A. YNARES III, M.D.` | Printed | Set `text_modality=printed` |
| `TRN_id_p_060_28` | `id_p_060.jpg` | `28` | `[591, 1826, 134, 51]` | `signatory_title` | `CITY MAYOR` | Printed | Set `text_modality=printed` |
| `TRN_id_p_066_16` | `id_p_066.jpg` | `16` | `[1573, 1288, 280, 29]` | `signatory_name` | `ATTY. VIGOR D. MENDOZA II` | Printed | Set `text_modality=printed` |
| `TRN_id_p_066_17` | `id_p_066.jpg` | `17` | `[1622, 1317, 196, 35]` | `signatory_title` | `Assistant Secretary` | Printed | Set `text_modality=printed` |
| `TRN_id_p_065_16` | `id_p_065.jpg` | `16` | `[791, 1277, 251, 33]` | `signatory_name` | `ATTY. VIGOR D. MENDOZA II` | Printed | Set `text_modality=printed` |
| `TRN_id_p_065_17` | `id_p_065.jpg` | `17` | `[829, 1295, 182, 44]` | `signatory_title` | `Assistant Secretary` | Printed | Set `text_modality=printed` |
| `TRN_id_p_064_13` | `id_p_064.jpg` | `13` | `[1232, 1106, 339, 56]` | `signatory_name` | `ATTY. VIGOR D. MENDOZA II` | Printed | Set `text_modality=printed` |
| `TRN_id_p_064_14` | `id_p_064.jpg` | `14` | `[1286, 1153, 231, 42]` | `signatory_title` | `Assistant Secretary` | Printed | Set `text_modality=printed` |

## 6. Group 3 Summary (`588` Pending Records Breakdown)

| Review Category | Count | `box_type` Breakdown | Recommended Action |
|---|---:|---|---|
| **1A. Complete Handwritten (awaiting status)** | `7` | `HANDWRITTEN_ENTRY` (`7`) | Set `annotation_status=completed`, `text_modality=handwritten` |
| **1B. Complete Printed (mis-tagged modality)** | `83` | `FORM_SECTION` (`83`) | Set `annotation_status=completed`, `text_modality=printed` (for TrOCR Printed) |
| **2. Non-Text Visual Objects (not OCR text)** | `498` | `SIGNATURE` (`342`), `LOGO` (`82`), `SEAL` (`68`), `THUMBMARK` (`6`) | Keep excluded from OCR (`is_ocr_target=False`); mark object status `completed` |
| **3/4. Invalid / Requires Human Review** | `0` | — | None remaining |

---

**Strict Read-Only Confirmation:** No files, CSVs, manifests, configs, or checkpoints were modified. Awaiting explicit user approval before applying any corrections.
