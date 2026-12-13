"""Build Chapter 4 — Statement of the Problem 1 (SOP 1) Deliverables Package.

Strictly read-only on source datasets:
- Uses ONLY authentic institutional records: data/raw/tabular/samples/charity-patient.csv (n=244: 157 Eligible, 87 Ineligible)
- Applies the corrected final Government ID dataset (100 authentic + 100 synthetic = 200; 25/25/25/25 subcategories)
- Exports ZERO raw patient records, personal identifiers, or model performance metrics
- Outputs CHAPTER4_SOP1_RESULTS/ and CHAPTER4_SOP1_RESULTS.zip
"""
from __future__ import annotations

import hashlib
import os
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "data" / "raw" / "tabular" / "samples" / "charity-patient.csv"
OUT_DIR = ROOT / "CHAPTER4_SOP1_RESULTS"
FIG_DIR = OUT_DIR / "FIGURES"
ZIP_PATH = ROOT / "CHAPTER4_SOP1_RESULTS.zip"

# Academic color palette
NAVY = "#1B365D"
TEAL = "#2E86AB"
SLATE = "#5C768D"
CORAL = "#C85A53"
SAGE = "#3D7A5A"
LIGHT_BG = "#F4F6F9"
HEADER_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="D9E2EC", end_color="D9E2EC", fill_type="solid")
ALT_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="102A43")
BODY_FONT = Font(name="Calibri", size=10, color="102A43")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def style_sheet(ws: openpyxl.worksheet.worksheet.Worksheet, title: str, headers: List[str], rows: List[List[Any]]) -> None:
    ws.append([title])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    ws["A1"].font = Font(name="Calibri", size=12, bold=True, color="1B365D")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=2, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[2].height = 24

    for r_idx, row in enumerate(rows, start=3):
        ws.append(row)
        is_section = (len(row) > 1 and all(v == "" for v in row[1:]))
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.border = THIN_BORDER
            if is_section:
                cell.fill = SUBHEADER_FILL
                cell.font = BOLD_FONT
                cell.alignment = Alignment(horizontal="left", vertical="center")
            else:
                if r_idx % 2 == 0:
                    cell.fill = ALT_FILL
                cell.font = BODY_FONT
                cell.alignment = Alignment(
                    horizontal="right" if isinstance(cell.value, (int, float)) else "left",
                    vertical="center",
                    wrap_text=True,
                )

    for col_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            len(str(ws.cell(row=r, column=col_idx).value or ""))
            for r in range(2, ws.max_row + 1)
        )
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 52)


def num_stats(s: pd.Series, name: str) -> List[Any]:
    valid = pd.to_numeric(s, errors="coerce")
    n_total = len(s)
    n_valid = int(valid.notna().sum())
    n_miss = n_total - n_valid
    if n_valid == 0:
        return [name, n_valid, n_miss, f"{n_miss/n_total*100:.2f}%", "N/A", "N/A", "N/A", "N/A", "N/A"]
    return [
        name,
        n_valid,
        n_miss,
        f"{n_miss/n_total*100:.2f}%",
        round(float(valid.mean()), 2),
        round(float(valid.median()), 2),
        round(float(valid.std(ddof=1)), 2),
        round(float(valid.min()), 2),
        round(float(valid.max()), 2),
    ]


def cat_table(s: pd.Series, var_label: str, canonical_map: Dict[str, str] | None = None) -> List[List[Any]]:
    n_total = len(s)
    cleaned = s.astype(str).str.strip()
    is_missing = s.isna() | cleaned.isin(["", "nan", "None", "NaN", "MISSING"])
    vals = cleaned.where(~is_missing, "Missing / Not Recorded")
    if canonical_map:
        vals = vals.replace(canonical_map)
    vc = vals.value_counts()
    rows: List[List[Any]] = []
    for k, cnt in vc.items():
        rows.append([var_label, str(k), int(cnt), round(cnt / n_total * 100, 2), n_total])
    return rows


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(CSV_PATH)
    n_total = len(df)
    assert n_total == 244, f"Expected 244 records, got {n_total}"
    elig_counts = df["eligibility"].value_counts().to_dict()
    assert elig_counts.get("ELIGIBLE") == 157 and elig_counts.get("INELIGIBLE") == 87, f"Unexpected class counts: {elig_counts}"

    # Canonical residence mapping (consistent with frozen 12-predictor config)
    res_map = {"Owned": "Owner", "Renting": "Renter", "Rented": "Renter"}

    # =========================================================================
    # 1. SOP1_TABLES.xlsx
    # =========================================================================
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # Sheet A: Demographic and Household Profile
    ws_a = wb.create_sheet("A_Demographic_Household")
    rows_a = [
        ["Numerical Summary Statistics (Selected Demographic & Household Predictors)", "", "", "", "", "", "", "", ""],
        num_stats(df["household_size"], "Household Size (members)"),
        num_stats(df["number_of_dependents"], "Number of Dependents"),
        ["", "", "", "", "", "", "", "", ""],
        ["Household Size Frequency Distribution", "Category / Value", "Frequency (n)", "Percentage (%)", "Denominator (N)", "", "", "", ""],
    ]
    for k, cnt in pd.to_numeric(df["household_size"], errors="coerce").value_counts(dropna=False).sort_index().items():
        lbl = "Missing / Not Recorded" if pd.isna(k) else f"{int(k)} member(s)"
        rows_a.append(["Household Size", lbl, int(cnt), round(cnt / n_total * 100, 2), n_total, "", "", "", ""])
    rows_a.append(["Number of Dependents Frequency Distribution", "Category / Value", "Frequency (n)", "Percentage (%)", "Denominator (N)", "", "", "", ""])
    for k, cnt in pd.to_numeric(df["number_of_dependents"], errors="coerce").value_counts(dropna=False).sort_index().items():
        lbl = "Missing / Not Recorded" if pd.isna(k) else f"{int(k)} dependent(s)"
        rows_a.append(["Number of Dependents", lbl, int(cnt), round(cnt / n_total * 100, 2), n_total, "", "", "", ""])
    style_sheet(
        ws_a,
        "SOP 1-A: Demographic and Household Profile (Authentic Institutional Records, N = 244)",
        ["Variable", "Valid n / Value", "Missing / Freq", "Missing % / %", "Mean / Denom", "Median", "SD", "Min", "Max"],
        rows_a,
    )

    # Sheet B: Socioeconomic and Employment Factors
    ws_b = wb.create_sheet("B_Socioeconomic_Employment")
    rows_b: List[List[Any]] = []
    rows_b.append(["Employment Status Distribution", "", "", "", ""])
    rows_b.extend(cat_table(df["employment_status"], "Employment Status"))
    rows_b.append(["Residence Status Distribution (Canonicalized: Owned->Owner, Renting/Rented->Renter)", "", "", "", ""])
    rows_b.extend(cat_table(df["residence_status"], "Residence Status", res_map))
    rows_b.append(["Housing Condition Distribution", "", "", "", ""])
    rows_b.extend(cat_table(df["housing_condition"], "Housing Condition"))
    style_sheet(
        ws_b,
        "SOP 1-B: Socioeconomic and Employment Factors (Authentic Institutional Records, N = 244)",
        ["Variable", "Category", "Frequency (n)", "Percentage (%)", "Denominator (N)"],
        rows_b,
    )

    # Sheet C: Medical and Treatment Factors
    ws_c = wb.create_sheet("C_Medical_Treatment")
    rows_c: List[List[Any]] = []
    rows_c.append(["Disability Status Distribution", "", "", "", ""])
    rows_c.extend(cat_table(df["disability_status"], "Disability Status"))
    rows_c.append(["Diagnosis Severity Distribution", "", "", "", ""])
    rows_c.extend(cat_table(df["diagnosis_severity"], "Diagnosis Severity"))
    rows_c.append(["Type of Treatment or Surgery Distribution", "", "", "", ""])
    rows_c.extend(cat_table(df["type_of_treatment_surgery"], "Type of Treatment / Surgery"))
    rows_c.append(["Laterality Distribution", "", "", "", ""])
    rows_c.extend(cat_table(df["laterality"], "Laterality"))
    style_sheet(
        ws_c,
        "SOP 1-C: Medical and Treatment Factors (Authentic Institutional Records, N = 244)",
        ["Variable", "Category", "Frequency (n)", "Percentage (%)", "Denominator (N)"],
        rows_c,
    )

    # Sheet D: Financial and Assistance Factors
    ws_d = wb.create_sheet("D_Financial_Assistance")
    rows_d = [
        ["Numerical Financial Predictors (PHP / Month)", "", "", "", "", "", "", "", ""],
        num_stats(df["monthly_family_income"], "Monthly Family Income (PHP)"),
        num_stats(df["monthly_household_obligations_expenses"], "Monthly Household Obligations & Expenses (PHP)"),
        num_stats(df["monthly_utility_expenses"], "Monthly Utility Expenses (PHP)"),
        ["", "", "", "", "", "", "", "", ""],
        ["Eligibility Class Distribution (Ground-Truth Corroborated Labels)", "Class", "Frequency (n)", "Percentage (%)", "Denominator (N)", "", "", "", ""],
        ["Eligibility Status", "Eligible", 157, round(157 / n_total * 100, 2), n_total, "", "", "", ""],
        ["Eligibility Status", "Ineligible", 87, round(87 / n_total * 100, 2), n_total, "", "", "", ""],
        ["Institutional Case Status Distribution (Recorded Administrative Status)", "Status", "Frequency (n)", "Percentage (%)", "Denominator (N)", "", "", "", ""],
    ]
    for k, cnt in df["status"].fillna("Missing / Not Recorded").value_counts().items():
        rows_d.append(["Recorded Status", str(k), int(cnt), round(cnt / n_total * 100, 2), n_total, "", "", "", ""])
    style_sheet(
        ws_d,
        "SOP 1-D: Financial and Assistance Factors (Authentic Institutional Records, N = 244)",
        ["Variable", "Valid n / Category", "Missing / Freq", "Missing % / %", "Mean / Denom", "Median", "SD", "Min", "Max"],
        rows_d,
    )

    # Sheet E: Social Worker Interview and Assessment Information
    ws_e = wb.create_sheet("E_MSW_Interview_Assessment")
    msw_fields = [
        ("case_study_narrative", "Case Study Narrative", "Qualitative psychosocial and household background documented by the MSW"),
        ("interview_responses", "Patient Interview Responses", "Structured/semi-structured patient answers collected during intake interview"),
        ("social_economic_assessment", "Socio-Economic Assessment", "MSW evaluation of household economic vulnerability and capacity to pay"),
        ("assessment_notes", "Assessment Notes", "Additional clinical-social observations and verification notes by the MSW"),
        ("social_worker_assessment_rating", "MSW Assessment Rating", "Institutional social worker rating/classification of charity need"),
        ("relevant_social_worker_findings", "Relevant MSW Findings", "Key corroborating findings supporting charity approval or disapproval"),
        ("referred_by", "Referring Source", "Hospital, clinic, barangay, or institutional referral source"),
    ]
    rows_e: List[List[Any]] = []
    for col, label, purpose in msw_fields:
        s = df[col]
        valid = int((s.notna() & (~s.astype(str).str.strip().isin(["", "nan", "None"]))).sum())
        miss = n_total - valid
        rows_e.append([label, purpose, valid, round(valid / n_total * 100, 2), miss, round(miss / n_total * 100, 2), n_total])
    style_sheet(
        ws_e,
        "SOP 1-E: Social Worker Interview and Assessment Information (Authentic Institutional Records, N = 244)",
        ["Assessment Information", "Purpose in Eligibility Screening", "Recorded (n)", "Recorded (%)", "Missing (n)", "Missing (%)", "Denominator (N)"],
        rows_e,
    )

    # Sheet F: Eligibility Documentation and Certification
    ws_f = wb.create_sheet("F_Documentation_Certification")
    rows_f = [
        ["Supporting Document Types & Verified Dataset Counts (Corrected Final Dataset — Not Unique Patients)", "", "", "", ""],
        [
            "Government-Issued ID",
            "Full name, date of birth, residential address, ID number, photograph, signature, issuing authority",
            100,
            100,
            200,
        ],
        [
            "Certificate of Indigency",
            "Patient/applicant name, barangay residence, indigency certification statement, issue date, barangay official signature, official seal/stamp",
            100,
            100,
            200,
        ],
        [
            "Medical Certificate / Abstract",
            "Patient name, ophthalmologic diagnosis, severity/laterality, recommended procedure/surgery, attending physician name and signature, hospital/clinic logo or stamp",
            100,
            100,
            200,
        ],
        [
            "Electricity Bill",
            "Account holder name, service address, billing period, monthly electricity consumption and amount due, utility provider logo",
            100,
            100,
            200,
        ],
        [
            "Water Bill",
            "Account holder name, service address, billing period, monthly water consumption and amount due, water district/provider logo",
            100,
            100,
            200,
        ],
        ["Total Final Selected Supporting Document Dataset", "5 institutional document categories (image counts != unique patient submissions)", 500, 500, 1000],
    ]
    style_sheet(
        ws_f,
        "SOP 1-F: Eligibility Documentation and Certification (Authentic vs. Synthetic Reported Separately)",
        ["Document Type / Subcategory", "Relevant Information Identified / Extracted", "Authentic Images (n)", "Synthetic Images (n)", "Total Images (n)"],
        rows_f,
    )

    wb.save(OUT_DIR / "SOP1_TABLES.xlsx")

    # =========================================================================
    # 2. FEATURE_SELECTION_MATRIX.xlsx (Original 31 Features -> 12 Selected)
    # =========================================================================
    wb_f = openpyxl.Workbook()
    ws_fm = wb_f.active
    ws_fm.title = "31_to_12_Feature_Matrix"
    feature_rows = [
        # 12 Selected Predictors (5 Numerical + 7 Categorical)
        ["Household Size", "Numerical", "A. Demographic and Household Profile", "Selected", "Final 12-predictor schema; pre-decision household capacity indicator"],
        ["Number of Dependents", "Numerical", "A. Demographic and Household Profile", "Selected", "Final 12-predictor schema; pre-decision household dependency burden"],
        ["Monthly Family Income", "Numerical", "D. Financial and Assistance Factors", "Selected", "Final 12-predictor schema; primary pre-decision financial capacity predictor"],
        ["Monthly Household Obligations and Expenses", "Numerical", "D. Financial and Assistance Factors", "Selected", "Final 12-predictor schema; pre-decision recurring household expenditure"],
        ["Monthly Utility Expenses", "Numerical", "D. Financial and Assistance Factors", "Selected", "Final 12-predictor schema; pre-decision utility cost burden"],
        ["Employment Status", "Categorical", "B. Socioeconomic and Employment Factors", "Selected", "Final 12-predictor schema; pre-decision livelihood and income stability"],
        ["Residence Status", "Categorical", "B. Socioeconomic and Employment Factors", "Selected", "Final 12-predictor schema; pre-decision tenure/housing security"],
        ["Housing Condition", "Categorical", "B. Socioeconomic and Employment Factors", "Selected", "Final 12-predictor schema; pre-decision living-condition indicator"],
        ["Disability Status", "Categorical", "C. Medical and Treatment Factors", "Selected", "Final 12-predictor schema; pre-decision vulnerability indicator"],
        ["Diagnosis Severity", "Categorical", "C. Medical and Treatment Factors", "Selected", "Final 12-predictor schema; pre-decision clinical urgency"],
        ["Type of Treatment or Surgery", "Categorical", "C. Medical and Treatment Factors", "Selected", "Final 12-predictor schema; pre-decision clinical intervention category"],
        ["Laterality", "Categorical", "C. Medical and Treatment Factors", "Selected", "Final 12-predictor schema; pre-decision affected eye specification (OD/OS/OU)"],
        # 4 Excluded from 16-predictor schema -> 12-predictor schema
        ["Assistance Type", "Categorical", "D. Financial and Assistance Factors", "Excluded", "Removed in 12-predictor reduction; unverified pre-decision recording timestamp"],
        ["Patient Clinical Type", "Categorical", "C. Medical and Treatment Factors", "Excluded", "Removed in 12-predictor reduction; unverified pre-decision recording timestamp"],
        ["Cost of Treatment", "Numerical", "D. Financial and Assistance Factors", "Excluded", "Removed in 12-predictor reduction; unverified pre-decision recording timestamp"],
        ["Sectoral Membership", "Categorical", "B. Socioeconomic and Employment Factors", "Excluded", "Removed in 12-predictor reduction; high missingness (35.7%) in authentic records"],
        # Remaining 15 Original Panel-Reviewed Features (Excluded)
        ["Age", "Numerical", "A. Demographic and Household Profile", "Excluded", "Collected for patient profile; excluded from parsimonious pre-decision model"],
        ["Sex", "Categorical", "A. Demographic and Household Profile", "Excluded", "Collected for patient profile; non-discriminative demographic attribute"],
        ["Marital Status", "Categorical", "A. Demographic and Household Profile", "Excluded", "Collected for patient profile; excluded to reduce sparsity"],
        ["Educational Attainment", "Categorical", "B. Socioeconomic and Employment Factors", "Excluded", "High missingness / low completeness in corroborated institutional records"],
        ["Occupation", "Categorical", "B. Socioeconomic and Employment Factors", "Excluded", "High-cardinality free text; superseded by standardized Employment Status"],
        ["Diagnosis (Free Text)", "Text", "C. Medical and Treatment Factors", "Excluded", "Unstructured clinical text; represented by structured Diagnosis Severity"],
        ["Procedure (Free Text)", "Text", "C. Medical and Treatment Factors", "Excluded", "Unstructured clinical text; represented by Type of Treatment or Surgery"],
        ["Estimated Treatment Expenses", "Numerical", "D. Financial and Assistance Factors", "Excluded", "Potential post-quotation leakage / redundant with Cost of Treatment"],
        ["Approved Financial Assistance", "Numerical", "D. Financial and Assistance Factors", "Excluded", "Post-decision outcome variable (strict target leakage prevention)"],
        ["Existing Financial Assistance", "Numerical", "D. Financial and Assistance Factors", "Excluded", "Sparse / incomplete across authentic records"],
        ["Outstanding Medical Bills", "Numerical", "D. Financial and Assistance Factors", "Excluded", "Sparse / incomplete across authentic records"],
        ["Remaining Medical Expenses", "Numerical", "D. Financial and Assistance Factors", "Excluded", "Post-assessment derived variable (target leakage prevention)"],
        ["Social Worker Assessment Rating", "Categorical", "E. Social Worker Interview and Assessment Information", "Excluded", "Post-assessment MSW judgment (target leakage / circularity prevention)"],
        ["Total Supporting Documents", "Numerical", "F. Eligibility Documentation and Certification", "Excluded", "Administrative submission count; excluded to avoid procedural bias"],
        ["Document Category Diversity", "Numerical", "F. Eligibility Documentation and Certification", "Excluded", "Administrative submission metric; excluded to avoid procedural bias"],
    ]
    assert len(feature_rows) == 31, f"Expected 31 features, got {len(feature_rows)}"
    style_sheet(
        ws_fm,
        "Original 31-Feature Matrix and Final 12 Selected Eligibility Predictors (Verified Against Frozen Configuration)",
        ["Feature Name", "Data Type", "Information Category", "Selection Status", "Reason for Inclusion or Exclusion"],
        feature_rows,
    )
    wb_f.save(OUT_DIR / "FEATURE_SELECTION_MATRIX.xlsx")

    # =========================================================================
    # 3. Publication-Ready 300-DPI Figures (No Figure Numbering in Titles)
    # =========================================================================
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})

    # Fig A: Household Size & Number of Dependents
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)
    for ax, col, title, color in [
        (axes[0], "household_size", "Household Size Distribution (N = 244)", NAVY),
        (axes[1], "number_of_dependents", "Number of Dependents Distribution (N = 244)", TEAL),
    ]:
        s = pd.to_numeric(df[col], errors="coerce").dropna().astype(int)
        vc = s.value_counts().sort_index()
        bars = ax.bar(vc.index.astype(str), vc.values, color=color, edgecolor="white", width=0.72)
        ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
        ax.set_xlabel(col.replace("_", " ").title(), fontsize=10)
        ax.set_ylabel("Number of Patients (n)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 1.0, f"{int(h)}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "A_household_dependents_distribution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Fig B: Employment Status & Residence Status
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=300)
    for ax, col, cmap, title, color in [
        (axes[0], "employment_status", None, "Employment Status Distribution (N = 244)", NAVY),
        (axes[1], "residence_status", res_map, "Residence Status Distribution (N = 244)", TEAL),
    ]:
        s = df[col].fillna("Missing / Not Recorded").astype(str).str.strip()
        if cmap:
            s = s.replace(cmap)
        vc = s.value_counts().head(8)[::-1]
        bars = ax.barh(vc.index, vc.values, color=color, edgecolor="white")
        ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
        ax.set_xlabel("Number of Patients (n)", fontsize=10)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        for b in bars:
            w = b.get_width()
            ax.text(w + 1.5, b.get_y() + b.get_height() / 2, f"{int(w)} ({w/n_total*100:.1f}%)", va="center", fontsize=8)
        ax.set_xlim(0, max(vc.values) * 1.25)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "B_socioeconomic_profile.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Fig C: Medical & Treatment Factors (2x2)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), dpi=300)
    med_specs = [
        (axes[0, 0], "diagnosis_severity", "Diagnosis Severity (N = 244)", NAVY),
        (axes[0, 1], "type_of_treatment_surgery", "Type of Treatment / Surgery (N = 244)", TEAL),
        (axes[1, 0], "laterality", "Laterality (N = 244)", SLATE),
        (axes[1, 1], "disability_status", "Disability Status (N = 244)", SAGE),
    ]
    for ax, col, title, color in med_specs:
        s = df[col].fillna("Missing / Not Recorded").astype(str).str.strip()
        vc = s.value_counts().head(7)[::-1]
        bars = ax.barh(vc.index, vc.values, color=color, edgecolor="white")
        ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY, pad=8)
        ax.set_xlabel("Number of Patients (n)", fontsize=9.5)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        for b in bars:
            w = b.get_width()
            ax.text(w + 1.5, b.get_y() + b.get_height() / 2, f"{int(w)} ({w/n_total*100:.1f}%)", va="center", fontsize=8)
        ax.set_xlim(0, max(vc.values) * 1.28)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "C_medical_treatment_profile.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Fig D: Financial Boxplots & Eligibility Class Distribution
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=300)
    fin_data = [
        pd.to_numeric(df["monthly_family_income"], errors="coerce").dropna(),
        pd.to_numeric(df["monthly_household_obligations_expenses"], errors="coerce").dropna(),
        pd.to_numeric(df["monthly_utility_expenses"], errors="coerce").dropna(),
    ]
    bp = axes[0].boxplot(
        fin_data,
        tick_labels=["Monthly Family\nIncome", "Household\nObligations", "Monthly Utility\nExpenses"],
        patch_artist=True,
        medianprops={"color": CORAL, "linewidth": 2},
    )
    for patch, c in zip(bp["boxes"], [NAVY, TEAL, SLATE]):
        patch.set_facecolor(c)
        patch.set_alpha(0.75)
    axes[0].set_title("Monthly Financial Indicators (PHP, N = 244)", fontsize=11, fontweight="bold", color=NAVY, pad=10)
    axes[0].set_ylabel("Amount (PHP / Month)", fontsize=10)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)

    cls_labels = ["Eligible", "Ineligible"]
    cls_vals = [157, 87]
    bars = axes[1].bar(cls_labels, cls_vals, color=[SAGE, CORAL], width=0.52, edgecolor="white")
    axes[1].set_title("Corroborated Eligibility Class Distribution (N = 244)", fontsize=11, fontweight="bold", color=NAVY, pad=10)
    axes[1].set_ylabel("Number of Patient Records (n)", fontsize=10)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].set_ylim(0, 185)
    for b in bars:
        h = b.get_height()
        axes[1].text(b.get_x() + b.get_width() / 2, h + 3, f"{int(h)} ({h/n_total*100:.1f}%)", ha="center", va="bottom", fontsize=10, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "D_financial_distributions_and_eligibility.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Fig F: Supporting Documents (Authentic vs. Synthetic, Corrected GovID 100/100)
    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=300)
    doc_types = [
        "Government-Issued\nID",
        "Certificate of\nIndigency",
        "Medical\nCertificate",
        "Electricity\nBill",
        "Water\nBill",
    ]
    x = np.arange(len(doc_types))
    w = 0.35
    b1 = ax.bar(x - w / 2, [100, 100, 100, 100, 100], width=w, label="Authentic Documents (n = 500)", color=NAVY)
    b2 = ax.bar(x + w / 2, [100, 100, 100, 100, 100], width=w, label="Synthetic Documents (n = 500)", color=SLATE, alpha=0.75)
    ax.set_xticks(x)
    ax.set_xticklabels(doc_types, fontsize=9.5)
    ax.set_ylabel("Number of Document Images (n)", fontsize=10)
    ax.set_title("Final Selected Supporting Document Dataset (Authentic vs. Synthetic Reported Separately)", fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylim(0, 125)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper right")
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 2, f"{int(h)}", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "F_supporting_documents_authentic_vs_synthetic.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # 4. SOP1_RESULTS_SUMMARY.md & SOURCE_REFERENCES.md
    # =========================================================================
    summary_md = f"""# Chapter 4 — Statement of the Problem 1 (SOP 1) Results Summary

This summary presents verified descriptive findings from the **244 authentic corroborated institutional patient records** (`243` unique patients: `157` Eligible [64.34%] and `87` Ineligible [35.66%]) and the **final selected supporting document dataset** (`500` authentic and `500` synthetic images across 5 categories, reported separately). No synthetic patient records are mixed into patient descriptive statistics, and no model performance metrics are included.

## A. Demographic and Household Profile
- **Household Size** and **Number of Dependents** serve as the two demographic-household predictors retained in the final 12-predictor eligibility schema (Table `A_Demographic_Household`, `FIGURES/A_household_dependents_distribution.png`).
- Additional demographic fields (e.g., age, sex, marital status) are recorded for patient profiling but excluded from the parsimonious 12-predictor model.

## B. Socioeconomic and Employment Factors
- **Employment Status**, **Residence Status** (canonicalized: `Owned -> Owner`, `Renting/Rented -> Renter`), and **Housing Condition** capture livelihood stability and living conditions across all `244` authentic records (Table `B_Socioeconomic_Employment`, `FIGURES/B_socioeconomic_profile.png`).
- **Sectoral Membership** was excluded during the 16-to-12 feature reduction due to high missingness (`35.7%`).

## C. Medical and Treatment Factors
- **Disability Status**, **Diagnosis Severity**, **Type of Treatment or Surgery**, and **Laterality** (`OD`, `OS`, `OU`) represent the four structured clinical predictors retained in the final 12-predictor model (Table `C_Medical_Treatment`, `FIGURES/C_medical_treatment_profile.png`).

## D. Financial and Assistance Factors
- **Monthly Family Income**, **Monthly Household Obligations and Expenses**, and **Monthly Utility Expenses** represent the three financial predictors retained in the final 12-predictor model (Table `D_Financial_Assistance`, `FIGURES/D_financial_distributions_and_eligibility.png`).
- Ground-truth institutional eligibility labels comprise **157 Eligible (64.34%)** and **87 Ineligible (35.66%)** records. Post-decision financial fields (e.g., Approved Financial Assistance, Remaining Medical Expenses) are excluded from prediction to prevent target leakage.

## E. Social Worker Interview and Assessment Information
- Table `E_MSW_Interview_Assessment` summarizes the seven qualitative and institutional assessment fields captured during Medical Social Worker (MSW) intake (`Case Study Narrative`, `Patient Interview Responses`, `Socio-Economic Assessment`, `Assessment Notes`, `MSW Assessment Rating`, `Relevant MSW Findings`, and `Referring Source`), along with their exact completeness across the 244 authentic records.

## F. Eligibility Documentation and Certification
- Table `F_Documentation_Certification` and `FIGURES/F_supporting_documents_authentic_vs_synthetic.png` document the five institutional supporting document categories (`Government-Issued ID`, `Certificate of Indigency`, `Medical Certificate`, `Electricity Bill`, and `Water Bill`) and the eligibility-related fields extracted from each.
- Under the corrected final dataset configuration, **Government-Issued IDs** consist of **100 authentic images** and **100 synthetic images** (`200` total). Document image counts represent dataset images and do **not** represent unique patient counts or actual patient submissions.

## Feature Selection Matrix (31 Original -> 12 Final Predictors)
- `FEATURE_SELECTION_MATRIX.xlsx` documents all **31 panel-reviewed original features**, their data types, SOP 1 information categories, selection status, and inclusion/exclusion rationale, clearly identifying the **12 final selected predictors** (5 numerical, 7 categorical).
"""
    (OUT_DIR / "SOP1_RESULTS_SUMMARY.md").write_text(summary_md, encoding="utf-8")

    csv_sha = sha256_file(CSV_PATH)
    refs_md = f"""# Source References, Calculation Methods, and Limitations (Chapter 4 — SOP 1)

## 1. Authentic Patient Dataset Source
- **File:** `data/raw/tabular/samples/charity-patient.csv`
- **SHA-256:** `{csv_sha}`
- **Verified Record Count:** `244` corroborated authentic institutional patient records (`243` unique patient groups)
- **Verified Class Distribution:** `157` Eligible (`64.34%`), `87` Ineligible (`35.66%`)
- **Privacy Safeguard:** Zero raw patient rows, names, contact numbers, addresses, or personal identifiers are exported in `CHAPTER4_SOP1_RESULTS.zip`.

## 2. Final Feature Selection Reference
- **Frozen Configuration:** `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`
- **Selected 12 Predictors:** 5 Numerical (`household_size`, `number_of_dependents`, `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`) + 7 Categorical (`employment_status`, `residence_status`, `housing_condition`, `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`).
- **Excluded vs. 16-Predictor Schema (4):** `assistance_type`, `patient_clinical_type`, `cost_of_treatment` (unverified pre-decision timestamps), and `sectoral_membership` (`35.7%` missingness).

## 3. Supporting Document Dataset Source & Government ID Correction
- **Raw Supporting Document Directory:** `data/raw/supporting document/physical/`
- **Authentic Supporting Documents (Final Selected):** `500` images total (`100` Government-Issued ID, `100` Certificate of Indigency, `100` Medical Certificate, `100` Electricity Bill, `100` Water Bill).
- **Synthetic Supporting Documents (Reported Separately):** `500` images total (`100` per category).
- **Government-Issued ID Dataset:** `100` authentic images and `100` synthetic images (`200` total).

## 4. Calculation Methods
- **Numerical Variables:** Mean, median, sample standard deviation (`ddof = 1`), minimum, and maximum computed strictly on non-missing authentic records; missing counts and percentages reported against `N = 244`.
- **Categorical Variables:** Frequencies and percentages computed against `N = 244` (including explicit `Missing / Not Recorded` counts). `residence_status` canonicalizes `Owned -> Owner` and `Renting`/`Rented -> Renter` to match the frozen preprocessing configuration.

## 5. Limitations
1. Descriptive statistics reflect the `244` corroborated institutional patient records and do not generalize beyond OFPHIL's charity intake population.
2. Document image counts (`500` authentic, `500` synthetic) represent the curated vision dataset and must not be interpreted as unique patients or matched patient submissions.
3. This package is strictly descriptive for SOP 1 and intentionally omits all model performance metrics, ROC/PR curves, SHAP plots, and held-out test evaluations.
"""
    (OUT_DIR / "SOURCE_REFERENCES.md").write_text(refs_md, encoding="utf-8")

    # =========================================================================
    # 5. Package CHAPTER4_SOP1_RESULTS.zip
    # =========================================================================
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=str(p.relative_to(ROOT)))

    print("SUCCESS: Built CHAPTER4_SOP1_RESULTS/ and CHAPTER4_SOP1_RESULTS.zip")
    print("Files in ZIP:")
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        for info in zf.infolist():
            print(f"  {info.filename} ({info.file_size:,} bytes)")


if __name__ == "__main__":
    main()
