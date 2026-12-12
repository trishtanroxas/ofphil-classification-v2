"""
Extend OFPHIL_COMPLETE_RESEARCH_ARCHIVE with 09_PANEL_COMPLIANCE_AND_DOCUMENTARY_EVIDENCE,
update SHA256SUMS.txt, and re-compress C:/Users/ASUS TUF/Desktop/OFPHIL_COMPLETE_RESEARCH_ARCHIVE.zip.

Strictly read-only on source repo; zero PII, zero unredacted sensitive files,
distinguishes researcher-confirmed completion from documentary verification.
"""
from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = Path(r"C:\Users\ASUS TUF\Desktop")
ARCHIVE_NAME = "OFPHIL_COMPLETE_RESEARCH_ARCHIVE"
ARCHIVE_DIR = DESKTOP / ARCHIVE_NAME
ARCHIVE_ZIP = DESKTOP / f"{ARCHIVE_NAME}.zip"

BASE_09 = "09_PANEL_COMPLIANCE_AND_DOCUMENTARY_EVIDENCE"
SUBDIRS_09 = [
    f"{BASE_09}/ORIGINAL_PANEL_RECOMMENDATIONS",
    f"{BASE_09}/STATISTICIAN_CONSULTATION",
    f"{BASE_09}/DATA_VALIDATION",
    f"{BASE_09}/PATIENT_CONSENT_DOCUMENTATION",
    f"{BASE_09}/INSTITUTIONAL_AUTHORIZATION",
    f"{BASE_09}/DOCUMENTARY_EVIDENCE_INVENTORY",
    f"{BASE_09}/FEATURE_SELECTION_MATRIX",
    f"{BASE_09}/ELIGIBILITY_CRITERIA",
    f"{BASE_09}/SECURITY_COMPLIANCE",
    f"{BASE_09}/SYSTEM_SCREENING_DEMONSTRATION",
    f"{BASE_09}/MANUSCRIPT_REVISION_REQUIREMENTS",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    assert ARCHIVE_DIR.exists(), "Run build_complete_research_archive.py first."
    for rel_d in SUBDIRS_09:
        (ARCHIVE_DIR / rel_d).mkdir(parents=True, exist_ok=True)

    d09 = ARCHIVE_DIR / BASE_09

    # 1. PANEL_COMPLIANCE_MATRIX.csv (All 17 recommendations across all 3 panelists)
    matrix_headers = [
        "Rec_ID", "Panel_Member", "Original_Recommendation", "Action_Taken",
        "Previous_Implementation", "Current_Implementation", "Supporting_Technical_Evidence",
        "Supporting_Documentary_Evidence", "Affected_Manuscript_Section",
        "Compliance_Status", "Remaining_Requirements", "Recommended_Defense_Explanation",
    ]
    matrix_rows = [
        ["MAT-01", "Dr. Shiela Marie Matias", "Data validation", "Conducted data validation & built 244-record MSW validation worksheet", "Uncorroborated 503-row status table", "244-record corroborated cohort + MSW worksheet", "OFPHIL_SOP1_DATA_VALIDATION_RESULTS.json", "Researcher-confirmed completed; worksheet in reports/pipeline_2/", "Ch 3 & Ch 4 SOP 1", "Completed as confirmed by researchers", "Attach signed MSW validation form/worksheet", "Data validation was conducted with OFPHIL; signed documentation is being compiled for appendix."],
        ["MAT-02", "Dr. Shiela Marie Matias", "Data privacy consent", "Collected patient consent & added RA 10173 privacy section", "Minimal privacy discussion", "RA 10173 compliance section + consent protocol + local-only OCR", "configs/stage2_paddleocr_frozen_production_ready.yaml", "Researcher-confirmed collected (unredacted forms kept offline)", "Ch 1, Ch 3, Ch 4 SOP 2", "Completed as confirmed by researchers", "Attach redacted blank consent template & summary count", "Patient consent was collected; raw signed forms remain confidential under RA 10173."],
        ["MAT-03", "Dr. Shiela Marie Matias", "Document legitimacy detection", "Implemented 4-stage screening pipeline (ResNet-50, Hybrid PaddleOCR, YOLO11s-Seg V5, EfficientNetV2-S)", "Basic document upload", "4-stage automated risk screening + MSW human review", "OFPHIL_CONSOLIDATED_MODEL_COMPARISON_INVENTORY.md", "Stage 1-4 evaluation reports", "Ch 3 & Ch 4 SOP 2", "Completed and verified", "Complete 30-val/30-test DBNet polygon eval", "System provides automated screening risk indicators; legal authenticity remains under MSW/issuer verification."],
        ["MAT-04", "Dr. Shiela Marie Matias", "Basis of charity patient eligibility", "Documented OFPHIL institutional criteria & DOH-PIE / financial rubric", "Unspecified eligibility basis", "Separate rule-based financial/PIE rubric + 16-feature ML decision support", "configs/pipeline2_consolidated_eligibility_assessment.yaml", "PATIENT_ELIGIBILITY_BASIS_AND_CRITERIA.md", "Ch 1, Ch 3, Ch 4 SOP 1", "Completed and verified", "Confirm final MSW sign-off on 244 labels", "Eligibility basis aligns with OFPHIL institutional interviews, financial capacity, and MSW judgment."],
        ["MAT-05", "Dr. Shiela Marie Matias", "Inclusion of eligibility criteria", "Documented explicit financial tiers (PCPT PHP 3,368.40 multipliers) & clinical/socioeconomic criteria", "Implicit criteria only", "Explicit rubric & criteria documentation", "PATIENT_ELIGIBILITY_RUBRIC_AND_SCORING.md", "PATIENT_ELIGIBILITY_FINANCIAL_TIER_MAPPING.md", "Ch 3 & Ch 4 SOP 1", "Completed and verified", "None", "Explicit institutional financial tiers and clinical needs are documented separately from ML predictions."],
        ["MAT-06", "Dr. Shiela Marie Matias", "Statistician consultation", "Conducted statistician consultation & prepared consultation form", "No formal statistical review", "StratifiedGroupKFold CV, bias-corrected association tests, SMOTENC protocol", "OFPHIL_SOP1_COMPREHENSIVE_DATA_ANALYSIS.md", "Researcher-confirmed completed; certificate pending release", "Ch 3 & Ch 4", "Completed as confirmed by researchers", "Attach signed Statistician Consultation Certificate", "Statistician consultation was conducted; formal certificate is awaiting institutional release."],
        ["DIM-01", "Dr. Kathleen Dimaano", "Pipeline presentation in Chapter 3", "Structured Chapter 3 around modular Pipeline 1 (Stages 1-4) and Pipeline 2 (Parts A & B)", "Flat/older architecture description", "Clear modular pipeline diagrams & architecture docs", "06_SYSTEM_ARCHITECTURE/", "Chapter 3 revision notes", "Ch 3", "Implemented but pending documentation", "Verify final Chapter 3 diagram matches frozen Stage 2 & Stage 3", "Chapter 3 presents each pipeline stage sequentially with clear inputs, models, and human-in-the-loop outputs."],
        ["DIM-02", "Dr. Kathleen Dimaano", "Relevant demographic information", "Excluded age, sex, marital status, and education from ML predictors; retained age/sex separately for fairness audit", "Demographics included in 27/31-feature models", "16 pre-decision socioeconomic/financial/clinical/assistance predictors", "PIPELINE2_PARTB_SOP1_PANEL_COMPLIANCE_REPORT.md", "eligibility_fairness_subgroups.csv", "Ch 3 & Ch 4 SOP 1", "Completed and verified", "Confirm panel acceptance of 16-feature reduction at defense", "Irrelevant demographics were excluded from ML inputs to reduce bias while retained separately for fairness auditing."],
        ["DIM-03", "Dr. Kathleen Dimaano", "Document verification feature under SOP 2", "Integrated Stage 1-5 document screening & rule-based validation under SOP 2", "Limited SOP 2 document verification", "Full Stage 1-4 ML + Stage 5 rule validation under SOP 2", "OFPHIL_SOP2_STAGE5_VALIDATION_REPORT.md", "Stage 1-4 reports", "Ch 1 & Ch 4 SOP 2", "Completed and verified", "Complete DBNet full-doc evaluation", "SOP 2 explicitly covers document classification, OCR, element localization, manipulation screening, and privacy."],
        ["DIM-04", "Dr. Kathleen Dimaano", "Feature matrix originally requested for 31 features", "Prepared Final 16-Predictor Matrix + Historical 31-to-16 Feature Exclusion Matrix", "31-feature multimodal matrix", "16-predictor pre-decision matrix with full exclusion traceability", "FINAL_16_PREDICTOR_MATRIX.csv", "HISTORICAL_31_TO_16_EXCLUSION_MATRIX.csv", "Ch 3 & Appendix", "Partially addressed", "Formal panel acceptance of 31->16 reduction at defense", "We documented all 16 retained predictors and explicitly traced why each of the 15 historical features was excluded (leakage/demographics)."],
        ["DIM-05", "Dr. Kathleen Dimaano", "Documentary evidence", "Organized Documentary Evidence Inventory separating confirmed activities from scanned attachments", "Unorganized documentation", "Structured Documentary Evidence Inventory", "DOCUMENTARY_EVIDENCE_INVENTORY.csv", "Researcher-confirmed activities logged; photos limited", "Appendix", "Partially addressed", "Attach available photos, certificates, and redacted forms", "All available documentary evidence is inventoried honestly without fabricating missing photographs."],
        ["DIM-06", "Dr. Kathleen Dimaano", "Informed consent under the Data Privacy Act", "Aligned consent workflow with RA 10173 (Philippine Data Privacy Act of 2012)", "Basic consent mention", "RA 10173 consent & data minimization policy", "OFPHIL_STAGE2_OCR_FINAL_FREEZE_REPORT.md", "Researcher-confirmed consent collected", "Ch 3 & Ch 4 SOP 2", "Completed as confirmed by researchers", "Include redacted consent template in Appendix", "Consent collection followed RA 10173; external cloud OCR is disabled to prevent unauthorized data transmission."],
        ["DIM-07", "Dr. Kathleen Dimaano", "Patient screening process", "Documented end-to-end MSW screening workflow & consolidated 8-section output", "Fragmented workflow description", "Documented 8-section human-in-the-loop screening process", "PATIENT_ELIGIBILITY_SCREENING_PROCESS.md", "configs/pipeline2_consolidated_eligibility_assessment.yaml", "Ch 3 & Ch 4", "Completed and verified", "None", "The screening workflow integrates documentary verification, interview assessment, financial/PIE rubric, and MSW sign-off."],
        ["DIM-08", "Dr. Kathleen Dimaano", "Charity patient eligibility detection", "Prepared CatBoost + EBM Equal Soft-Voting Ensemble with EBM explainability", "Unverified legacy synthetic models", "16-feature authentic-only CatBoost + EBM ensemble (decision support only)", "train_pipeline2_partb_16feat_final.py", "OFPHIL_SOP1_COMPREHENSIVE_DATA_ANALYSIS.md", "Ch 3 & Ch 4 SOP 3-4", "Partially addressed", "Execute final training/locked test after MSW 244 sign-off", "The ML classifier serves strictly as decision support; final training awaits MSW label sign-off to prevent circularity."],
        ["LAG-01", "Dr. Erwin Lagda", "Patient consent", "Confirmed patient consent collection & documented RA 10173 safeguards", "Basic consent", "RA 10173 consent + no external document transmission", "configs/stage2_paddleocr_frozen_production_ready.yaml", "Researcher-confirmed collected", "Ch 3 & Ch 4 SOP 2", "Completed as confirmed by researchers", "Attach redacted consent template", "Patient consent was obtained; documents are processed locally without external cloud transmission."],
        ["LAG-02", "Dr. Erwin Lagda", "Password security", "Implemented server-side authentication, Bearer JWT, and RBAC (backend/app/core/rbac.py)", "Basic auth", "Server-side Bearer-authenticated RBAC + hashed passwords", "backend/app/core/rbac.py", "SECURITY_IMPLEMENTATION_AUDIT.md", "Ch 3 & Ch 4 SOP 2", "Requires verification", "Verify production SECRET_KEY override & password hashing algorithm in deployment", "Server-side RBAC and authentication are implemented; production secret rotation is enforced via environment variables."],
        ["LAG-03", "Dr. Erwin Lagda", "File encryption", "HTTPS/TLS in transit (Vercel/Nginx); local storage permissions", "Unencrypted local files", "TLS in transit + private loopback backend + storage access controls", "SECURITY_IMPLEMENTATION_AUDIT.md", "deploy/nginx/ofphil.conf & Azure CI/CD", "Ch 3 & Ch 4 SOP 2", "Partially addressed", "Document/implement explicit AES/Fernet file-at-rest encryption if required", "Data in transit uses HTTPS/TLS; explicit application-level file encryption at rest is documented as a planned hardening step."],
    ]

    with (d09 / "PANEL_COMPLIANCE_MATRIX.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(matrix_headers)
        w.writerows(matrix_rows)

    with (d09 / "PANEL_RECOMMENDATION_TRACEABILITY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Rec_ID", "Panel_Member", "Recommendation", "Status", "Evidence_Path"])
        for r in matrix_rows:
            w.writerow([r[0], r[1], r[2], r[9], r[6]])

    # 2. Final 16-Predictor Matrix & Historical 31-to-16 Exclusion Matrix
    f16_headers = [
        "Feature_Name", "Description", "Data_Type", "Possible_Values_or_Units", "Institutional_Source",
        "Eligibility_Relevance", "Inclusion_Justification", "Pre_Decision_Availability",
        "Missing_Value_Handling", "Potential_Bias", "Supporting_Evidence",
    ]
    f16_rows = [
        ["household_size", "Total members in household", "Numeric (int)", "Positive integer (>=1)", "OFPHIL Intake Form", "Household dependency burden", "Core socioeconomic capacity indicator", "Yes", "Fold-internal median (0% missing in N=244)", "Large-family correlation", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["number_of_dependents", "Number of financial dependents", "Numeric (int)", "Integer (0..household_size)", "OFPHIL Intake Form", "Financial obligation load", "Direct determinant of disposable income", "Yes", "Fold-internal median (0% missing)", "Household structure variance", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["monthly_family_income", "Combined monthly household income", "Numeric (float)", "PHP / month (>=0)", "OFPHIL Intake Form", "Primary financial capacity", "Directly aligns with PCPT financial rubric", "Yes", "Fold-internal median (0% missing)", "Self-reported income uncertainty", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["monthly_household_obligations_expenses", "Recurring monthly household expenses", "Numeric (float)", "PHP / month (>=0)", "OFPHIL Intake Form", "Net financial capacity", "Captures non-medical financial strain", "Yes", "Fold-internal median (0% missing)", "Self-reported variance", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["monthly_utility_expenses", "Monthly electricity/water expenses", "Numeric (float)", "PHP / month (>=0)", "OFPHIL Intake / Utility Bill", "Living-cost proxy", "Corroborated by Stage 1/2 utility bills", "Yes", "Fold-internal median (0% missing)", "Regional utility rate differences", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["cost_of_treatment", "Estimated ophthalmological treatment cost", "Numeric (float)", "PHP (>=0)", "OFPHIL Medical/Billing Est.", "Catastrophic medical expense", "Primary driver of charity assistance need", "Yes", "Fold-internal median (0% missing)", "Procedure pricing outliers retained", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["employment_status", "Primary earner employment category", "Categorical", "Employed / Unemployed / Self-employed / etc.", "OFPHIL Intake Form", "Income stability", "Distinguishes stable vs. precarious income", "Yes", "Unknown / Missing category", "Rare categories (n<10)", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["residence_status", "Housing tenure status", "Categorical", "Owned / Rented / Living with relatives / etc.", "OFPHIL Intake Form", "Asset & housing security", "Indicator of socioeconomic vulnerability", "Yes", "Unknown / Missing category", "Rare categories (n<10)", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["housing_condition", "Physical condition of residence", "Categorical", "Concrete / Semi-concrete / Light materials", "OFPHIL Intake Form", "Living condition indicator", "Standard MSW socioeconomic indicator", "Yes", "Unknown / Missing (1.23% missing)", "Subjective MSW coding", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["sectoral_membership", "Vulnerable sector membership", "Categorical", "4Ps / Senior / Indigent / PWD / None", "OFPHIL Intake Form", "Social protection status", "Institutional priority vulnerability group", "Yes", "Unknown / Missing (35.66% missing)", "High missingness (35.66%)", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["disability_status", "Presence of disability", "Categorical", "Yes / No / Type", "OFPHIL Intake Form", "Clinical vulnerability", "Impacts earning capacity & care need", "Yes", "Unknown / Missing (1.64% missing)", "Under-reporting", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["diagnosis_severity", "Clinical severity of eye condition", "Categorical", "Mild / Moderate / Severe / Sight-threatening", "OFPHIL Clinical Record", "Medical urgency", "Prioritizes sight-saving intervention", "Yes", "Unknown / Missing (2.87% missing)", "Clinical coding variability", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["type_of_treatment_surgery", "Planned ophthalmological procedure", "Categorical", "Cataract / Glaucoma / Retina / etc.", "OFPHIL Clinical Record", "Clinical intervention scope", "Directly linked to medical need & cost", "Yes", "Unknown / Missing category", "Rare surgical types (n<10)", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["laterality", "Affected eye(s)", "Categorical", "OD / OS / OU (Bilateral)", "OFPHIL Clinical Record", "Functional visual impact", "Bilateral conditions carry higher disability risk", "Yes", "Unknown / Missing category", "None significant", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["patient_clinical_type", "Patient clinical classification", "Categorical", "OPD / Surgical / Charity / etc.", "OFPHIL Clinical Record", "Care pathway context", "Contextualizes treatment urgency", "Yes", "Unknown / Missing category", "Institutional intake routing", "OFPHIL_SOP1_FEATURE_DICTIONARY.csv"],
        ["assistance_type", "Requested charity assistance category", "Categorical", "Surgical / Diagnostic / Optical / etc.", "OFPHIL Intake Form", "Scope of requested aid", "Aligns request with OFPHIL aid programs", "Pending MSW timing confirmation", "Unknown / Missing category", "Verify strictly pre-decision", "PIPELINE2_PARTB_SOP1_PANEL_COMPLIANCE_REPORT.md"],
    ]
    with (d09 / "FEATURE_SELECTION_MATRIX/FINAL_16_PREDICTOR_MATRIX.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(f16_headers)
        w.writerows(f16_rows)

    with (d09 / "FEATURE_SELECTION_MATRIX/HISTORICAL_31_TO_16_EXCLUSION_MATRIX.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Excluded_Feature_or_Group", "Historical_Version", "Exclusion_Reason", "Preserved_Separately", "Formal_Panel_Approval_Status"])
        w.writerows([
            ["age", "31-feat / 27-feat", "Excluded per panel recommendation to reduce irrelevant demographic influence", "Yes (eligibility_fairness_subgroups.csv)", "Pending formal defense confirmation"],
            ["sex / gender", "31-feat / 27-feat", "Excluded per panel recommendation to reduce irrelevant demographic influence", "Yes (eligibility_fairness_subgroups.csv)", "Pending formal defense confirmation"],
            ["marital_status", "31-feat / 27-feat", "Excluded per panel recommendation (irrelevant demographic)", "Yes (raw source untouched)", "Pending formal defense confirmation"],
            ["educational_attainment", "31-feat / 27-feat", "Excluded per panel recommendation (irrelevant demographic)", "Yes (raw source untouched)", "Pending formal defense confirmation"],
            ["administrative status / raw eligibility / PROMISSORY / MAX", "Legacy", "Direct target leakage / post-decision label circularity", "Yes (raw source untouched)", "Required for scientific validity"],
            ["patient PII / record_id / patient_group_id", "Legacy", "Identifier leakage & RA 10173 privacy", "Grouping key only (never model input)", "Required for scientific validity"],
            ["direct visual/textual multimodal fusion columns", "31-feat", "Replaced by centralized evidence consolidation across independent pipelines", "Evaluated separately in Pipeline 1 & Part A", "Pending formal defense confirmation"],
        ])

    # 3. Security Compliance Audit
    (d09 / "SECURITY_COMPLIANCE/SECURITY_IMPLEMENTATION_AUDIT.md").write_text(
        "# OFPHIL Security Compliance Verification Audit\n\n"
        "## Implemented Security Mechanisms (Verified in Repository Code)\n"
        "- **Server-Side RBAC (`backend/app/core/rbac.py`):** Enforces `UserRole` checks strictly from verified Bearer token claims; explicitly rejects client-supplied `x-user-role` headers.\n"
        "- **Audit Logging (`backend/app/core/audit.py`):** Logs role-attributed actions for administrative inspection.\n"
        "- **Local-Only OCR Privacy (`configs/stage2_paddleocr_frozen_production_ready.yaml`):** Google Cloud Vision fallback is strictly disabled (`google_cloud_vision_enabled: false`); zero external transmission of patient documents.\n"
        "- **Encryption in Transit (HTTPS/TLS):** Enforced on Vercel frontend (`https://ofphil-foundation.vercel.app`) and configured via Nginx/Caddy TLS 1.2/1.3 reverse proxy for hosted backend.\n"
        "- **Credential & Repo Hygiene:** `.env` files, `storage/`, and raw patient CSVs excluded from Git and portable research archives.\n\n"
        "## Planned / Verification-Pending Hardening\n"
        "- **Production Secret Rotation:** `backend/app/core/config.py` has a development default `SECRET_KEY`; production deployment must override via environment variable.\n"
        "- **Application-Level File Encryption at Rest:** Explicit AES/Fernet encryption for stored document files at rest is documented as a planned production hardening step (currently relies on OS/server storage permissions and private loopback isolation).\n",
        encoding="utf-8",
    )

    # 4. Documentary Evidence Inventory
    with (d09 / "DOCUMENTARY_EVIDENCE_INVENTORY/DOCUMENTARY_EVIDENCE_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Evidence_Item", "Activity_Status", "Documentary_Status", "Location_or_Reference", "Included_In_Shareable_Archive"])
        w.writerows([
            ["Original Panel Recommendations (Roxas, alexis.docx, Nov 10, 2026)", "Completed", "Provided by researchers", "External researcher document (Roxas, alexis.docx)", "Summarized in PANEL_COMPLIANCE_MATRIX.csv"],
            ["Statistician Consultation", "Completed as confirmed by researchers", "Certificate pending institutional release", "reports/pipeline_2/OFPHIL_STATISTICIAN_CONSULTATION_FORM.md", "Form template referenced; signed cert pending"],
            ["Data Validation (OFPHIL / MSW)", "Completed as confirmed by researchers", "Worksheet prepared; signed copy pending", "reports/pipeline_2/OFPHIL_MSW_ELIGIBILITY_VALIDATION_WORKSHEET_244.csv", "Excluded (confidential); aggregate stats included"],
            ["Patient Consent Collection (RA 10173)", "Completed as confirmed by researchers", "Signed forms kept offline (confidential)", "Offline institutional records", "NO (PII protected under RA 10173)"],
            ["Data Gathering & Consultation Photographs", "Limited photographic documentation", "Partially available offline", "Researcher local storage", "Not included (privacy/availability)"],
            ["System Screenshots & Evaluation Figures", "Completed and verified", "Available in repository", "reports/ (371 archived figures)", "YES (sanitized figures in archive)"],
        ])

    # 5. Document Legitimacy & Panel Compliance Report & Remaining Requirements
    (d09 / "ELIGIBILITY_CRITERIA/DOCUMENT_LEGITIMACY_AND_ELIGIBILITY_BASIS.md").write_text(
        "# Document Legitimacy Screening Capabilities & Limitations\n\n"
        "OFPHIL addresses Dr. Matias's document legitimacy recommendation through a 4-stage automated screening pipeline:\n"
        "1. **ResNet-50 (`final_v6_jpeg95_10ep`):** Classifies uploaded supporting document categories.\n"
        "2. **Hybrid PaddleOCR (DBNet + V4 Printed `89.31%` CA + Official Handwritten `49.69%` CA):** Extracts text for Stage 5 cross-checking (Google Cloud Vision disabled).\n"
        "3. **YOLO11s-Seg V5 (`76.79%` Box / `74.87%` Mask mAP50):** Localizes `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO` presence.\n"
        "4. **EfficientNetV2-S (`v8_clean_imagenet`):** Flags visual manipulation risk indicators.\n\n"
        "**Critical Limitation:** Detecting a signature, stamp, logo, or manipulation risk does **not** establish legal document authenticity or prove issuance by a legitimate institution. Automated outputs serve strictly as risk indicators for MSW review and verification with the issuing institution.\n",
        encoding="utf-8",
    )
    (d09 / "PANEL_COMPLIANCE_REPORT.md").write_text(
        "# OFPHIL Panel Recommendation Compliance Report (Ref: Roxas, alexis.docx — Nov 10, 2026)\n\n"
        "Summarizes compliance across all 17 recommendations from **Dr. Shiela Marie Matias** (6), **Dr. Kathleen Dimaano** (8), and **Dr. Erwin Lagda** (3). "
        "Researcher-confirmed completions (statistician consultation, data validation, patient consent) are explicitly distinguished from documentary verification.\n\n"
        "See `PANEL_COMPLIANCE_MATRIX.csv` for full traceability and defense explanations.\n",
        encoding="utf-8",
    )
    (d09 / "REMAINING_PANEL_REQUIREMENTS.md").write_text(
        "# Remaining Panel Requirements Before Final Defense\n\n"
        "1. Obtain signed Statistician Consultation Certificate and signed 244-record MSW validation confirmation.\n"
        "2. Include redacted blank patient consent template in thesis Appendix.\n"
        "3. Confirm formal panel acceptance of the reduced 16-predictor matrix (31 → 16) during defense.\n"
        "4. Verify production `SECRET_KEY` override and document file-at-rest encryption roadmap.\n"
        "5. Complete 30-val / 30-test human DBNet polygon annotation and MobileNetV3-Small script router training.\n",
        encoding="utf-8",
    )

    for rel_d in SUBDIRS_09:
        dpath = ARCHIVE_DIR / rel_d
        if not any(dpath.iterdir()):
            (dpath / "STATUS_NOTE.md").write_text(
                f"# {dpath.name}\n\nDocumented in `PANEL_COMPLIANCE_MATRIX.csv` and `DOCUMENTARY_EVIDENCE_INVENTORY.csv`. Unredacted confidential records are intentionally excluded from this shareable archive.\n",
                encoding="utf-8",
            )

    # Regenerate SHA256SUMS.txt and re-compress unified ZIP
    sums_lines = []
    all_files = sorted(p for p in ARCHIVE_DIR.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    for p in all_files:
        sums_lines.append(f"{sha256_file(p)}  {p.relative_to(ARCHIVE_DIR).as_posix()}")
    (ARCHIVE_DIR / "00_MASTER_INDEX/SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    if ARCHIVE_ZIP.exists():
        ARCHIVE_ZIP.unlink()
    with zipfile.ZipFile(ARCHIVE_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(ARCHIVE_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, f"{ARCHIVE_NAME}/{p.relative_to(ARCHIVE_DIR).as_posix()}")

    with zipfile.ZipFile(ARCHIVE_ZIP, "r") as zf:
        bad = zf.testzip()
        total_zip_files = len(zf.namelist())

    print(json.dumps({
        "zip_path": str(ARCHIVE_ZIP),
        "zip_size_mb": round(ARCHIVE_ZIP.stat().st_size / (1024 * 1024), 2),
        "zip_total_files": total_zip_files,
        "zip_integrity_ok": bad is None,
        "panel_recommendations_tracked": len(matrix_rows),
        "retained_predictors_documented": len(f16_rows),
    }, indent=2))


if __name__ == "__main__":
    main()
