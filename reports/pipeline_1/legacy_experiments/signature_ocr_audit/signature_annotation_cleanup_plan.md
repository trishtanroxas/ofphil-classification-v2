# Signature Annotation & OCR Cleanup Plan (Approval Gate)

**Status:** **PROPOSAL ONLY — AWAITING EXPLICIT USER APPROVAL.** No annotations, manifests, or OCR files have been modified.

---

## Phase 1 — Backup & Versioned Snapshot
1. Create a timestamped read-only backup of `data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv`, `text_detection_annotations.csv`, and `standardized/` equivalents before any edit.
2. Preserve all original `label_name` and `ground_truth_transcription` values in `legacy_label_name` and `legacy_transcription` audit columns.

## Phase 2 — Deterministic Low-Risk Remapping (Automated, Reversible)
1. **Unify Non-Text Object OCR Transcriptions:**
   - For all verified `box_type in {"SIGNATURE", "STAMP_OR_SEAL", "THUMBMARK"}` rows whose `ground_truth_transcription` is a bracketed placeholder (`[SIGNATURE]`, `[signature]`, `[stamp]`, `[SEAL]`, `[seal]`, `[thumbmark]`, `[THUMBMARK]` — `926` rows), clear `ground_truth_transcription` to `""` and set `is_ocr_target = False`.
2. **Direct 1-to-1 Semantic Renames:**
   - `doctor_signature` (`60` rows) -> `med_cert_signature`
   - `evaluator_signature` (`1` row) -> `official_signature`
   - `signatory_sign` rows with `[thumbmark]` (`2` rows) -> `thumbmark` (`box_type = THUMBMARK`)

## Phase 3 — Visual Verification Queue (Human / Visual Crop Review Required)
Do **not** blindly remap ambiguous classes without inspecting the cropped regions:
1. **`signatory_sign` (`534` remaining rows across `186` docs):** Visually route by document category & region position into `patient_signature`, `barangay_signature`, `med_cert_signature`, `id_signature`, or `official_signature`.
2. **`signature` (`84` synthetic-only rows):** Visually route by document category into `id_signature`, `patient_signature`, `barangay_signature`, or `med_cert_signature`, and clear noisy non-text OCR strings (`{`, `1 S`).
3. **`patient_name` with `[signature]` (`5` rows):** Inspect crops; reclassify to `patient_signature` (`box_type = SIGNATURE`) if confirmed to be signature strokes.
4. **Multi-Signature Documents (`210` docs):** Verify that every document with `>= 2` signatures has distinct, non-merged boxes with accurate role labels.
5. **`logo` (`110` synthetic-only rows):** Separate non-text logos (`is_ocr_target = False`) from readable header text (`43` rows containing words like `QUEZON CITY`, `BAGONG SILANG`).

## Phase 4 — Validation & Downstream Sync
1. Verify `0` bracketed placeholders remain in `is_ocr_target == True` rows before any TrOCR fine-tuning.
2. Verify identical `label_name` vocabulary across `authentic` and `synthetic` subsets (no domain-exclusive class names).
3. Regenerate standardized manifests only after Phase 3 sign-off.
