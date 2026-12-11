"""
OFPHIL Pipeline 2 Part B — Feature Correlation & Association Matrix Analysis.

Computed strictly on original authentic development records BEFORE SMOTENC (N = 332).
Generates:
  1. 6 x 6 Numerical Feature Correlation Matrix (Spearman rho) — 300 DPI PNG + CSV
  2. 17 x 17 Categorical Feature Association Matrix (Bias-Corrected Cramer's V) — 300 DPI PNG + CSV
  3. 23 x 23 Mixed-Type Feature Association Matrix (|Spearman rho| for Num-Num,
     Bias-Corrected Cramer's V for Cat-Cat, Correlation Ratio eta for Num-Cat) — 300 DPI PNG + CSV
  4. Feature-to-Target Association Analysis — 300 DPI PNG + CSV
  5. Missing-Value Analysis — 300 DPI PNG + CSV
  6. Feature Redundancy Analysis (pairs >= 0.70) — JSON summary
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import chi2_contingency, pointbiserialr, spearmanr

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility"
OUT_DIR = PROJECT_ROOT / "reports/pipeline_2/final_pretraining_verification/feature_associations"

NUM_COLS = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]
CAT_COLS = [
    "employment_status",
    "residence_status",
    "housing_condition",
    "sectoral_membership",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
    "patient_clinical_type",
    "assistance_type",
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
ALL_COLS = NUM_COLS + CAT_COLS


def cramers_v_corrected(x: pd.Series, y: pd.Series) -> float:
    """Bias-corrected Cramer's V (Bergsma 2013) in [0, 1]."""
    ct = pd.crosstab(x.fillna("MISSING").astype(str), y.fillna("MISSING").astype(str))
    n = ct.to_numpy().sum()
    if n == 0 or ct.shape[0] < 2 or ct.shape[1] < 2:
        return 0.0
    chi2 = chi2_contingency(ct, correction=False)[0]
    phi2 = chi2 / n
    r, k = ct.shape
    phi2_corr = max(0.0, phi2 - ((k - 1) * (r - 1)) / max(1, n - 1))
    r_corr = r - ((r - 1) ** 2) / max(1, n - 1)
    k_corr = k - ((k - 1) ** 2) / max(1, n - 1)
    denom = min(k_corr - 1, r_corr - 1)
    return float(np.sqrt(phi2_corr / denom)) if denom > 0 else 0.0


def correlation_ratio_eta(categories: pd.Series, values: pd.Series) -> float:
    """Correlation ratio (eta) for categorical-numerical association in [0, 1]."""
    df_tmp = pd.DataFrame({"cat": categories.fillna("MISSING").astype(str), "val": pd.to_numeric(values, errors="coerce")}).dropna(subset=["val"])
    if len(df_tmp) < 2 or df_tmp["val"].var() == 0:
        return 0.0
    grand_mean = df_tmp["val"].mean()
    ss_total = ((df_tmp["val"] - grand_mean) ** 2).sum()
    if ss_total == 0:
        return 0.0
    ss_between = sum(
        len(g) * ((g["val"].mean() - grand_mean) ** 2) for _, g in df_tmp.groupby("cat")
    )
    return float(np.sqrt(np.clip(ss_between / ss_total, 0.0, 1.0)))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dev = pd.read_csv(DATA_DIR / "eligibility_dev_10fold.csv")

    # 1. 6 x 6 Numerical Correlation Matrix (Spearman)
    num_df = dev[NUM_COLS].apply(pd.to_numeric, errors="coerce")
    num_corr = num_df.corr(method="spearman")
    num_corr.to_csv(OUT_DIR / "numerical_6x6_spearman.csv")

    plt.figure(figsize=(9, 7.5), dpi=300)
    sns.heatmap(
        num_corr,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        center=0,
        square=True,
        linewidths=0.5,
        cbar_kws={"label": "Spearman Rank Correlation (rho)"},
    )
    plt.title("OFPHIL Part B: 6x6 Numerical Feature Correlation Matrix\n(Spearman rho, Authentic Dev Set N=332, Pre-SMOTENC)", fontsize=11, pad=12)
    plt.xticks(rotation=35, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "numerical_6x6_spearman_300dpi.png", dpi=300)
    plt.close()

    # 2. 17 x 17 Categorical Association Matrix (Bias-Corrected Cramer's V)
    cat_mat = pd.DataFrame(np.eye(len(CAT_COLS)), index=CAT_COLS, columns=CAT_COLS)
    for i, c1 in enumerate(CAT_COLS):
        for j in range(i + 1, len(CAT_COLS)):
            c2 = CAT_COLS[j]
            v = cramers_v_corrected(dev[c1], dev[c2])
            cat_mat.loc[c1, c2] = v
            cat_mat.loc[c2, c1] = v
    cat_mat.to_csv(OUT_DIR / "categorical_17x17_cramers_v.csv")

    plt.figure(figsize=(14, 12), dpi=300)
    sns.heatmap(
        cat_mat,
        annot=True,
        fmt=".2f",
        annot_kws={"size": 7.5},
        cmap="YlGnBu",
        vmin=0,
        vmax=1,
        square=True,
        linewidths=0.4,
        cbar_kws={"label": "Bias-Corrected Cramer's V [0, 1]"},
    )
    plt.title("OFPHIL Part B: 17x17 Categorical Feature Association Matrix\n(Bias-Corrected Cramer's V, Authentic Dev Set N=332, Pre-SMOTENC)", fontsize=12, pad=14)
    plt.xticks(rotation=45, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "categorical_17x17_cramers_v_300dpi.png", dpi=300)
    plt.close()

    # 3. 23 x 23 Mixed-Type Association Matrix (distinct from Pearson!)
    mix_mat = pd.DataFrame(np.eye(len(ALL_COLS)), index=ALL_COLS, columns=ALL_COLS)
    for i, c1 in enumerate(ALL_COLS):
        for j in range(i + 1, len(ALL_COLS)):
            c2 = ALL_COLS[j]
            if c1 in NUM_COLS and c2 in NUM_COLS:
                val = abs(float(num_corr.loc[c1, c2]))
            elif c1 in CAT_COLS and c2 in CAT_COLS:
                val = float(cat_mat.loc[c1, c2])
            elif c1 in CAT_COLS and c2 in NUM_COLS:
                val = correlation_ratio_eta(dev[c1], dev[c2])
            else:
                val = correlation_ratio_eta(dev[c2], dev[c1])
            mix_mat.loc[c1, c2] = val
            mix_mat.loc[c2, c1] = val
    mix_mat.to_csv(OUT_DIR / "mixed_23x23_association.csv")

    plt.figure(figsize=(17, 15), dpi=300)
    sns.heatmap(
        mix_mat,
        annot=True,
        fmt=".2f",
        annot_kws={"size": 7},
        cmap="viridis",
        vmin=0,
        vmax=1,
        square=True,
        linewidths=0.35,
        cbar_kws={"label": "Mixed-Type Association Strength [0, 1]\n(|Spearman rho| / Cramer's V / Correlation Ratio eta)"},
    )
    plt.title(
        "OFPHIL Part B: 23x23 Mixed-Type Feature Association Matrix (Non-Pearson)\n"
        "Num-Num: |Spearman rho| | Cat-Cat: Bias-Corrected Cramer's V | Num-Cat: Correlation Ratio eta (Dev N=332, Pre-SMOTENC)",
        fontsize=12,
        pad=14,
    )
    plt.xticks(rotation=45, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "mixed_23x23_association_300dpi.png", dpi=300)
    plt.close()

    # 4. Feature-to-Target Association Analysis
    target_rows = []
    y = dev["target"].astype(int)
    for c in NUM_COLS:
        valid = dev[[c, "target"]].dropna()
        rho, p_rho = spearmanr(valid[c], valid["target"])
        r_pb, p_pb = pointbiserialr(valid["target"], valid[c])
        target_rows.append({
            "feature": c,
            "type": "numerical",
            "measure": "|Spearman rho|",
            "association": round(abs(float(rho)), 4),
            "signed_stat": round(float(rho), 4),
            "p_value": round(float(p_rho), 6),
            "point_biserial_r": round(float(r_pb), 4),
        })
    for c in CAT_COLS:
        v = cramers_v_corrected(dev[c], y)
        ct = pd.crosstab(dev[c].fillna("MISSING").astype(str), y)
        p_chi = float(chi2_contingency(ct)[1]) if ct.shape[0] > 1 else 1.0
        target_rows.append({
            "feature": c,
            "type": "categorical",
            "measure": "Cramer's V",
            "association": round(v, 4),
            "signed_stat": round(v, 4),
            "p_value": round(p_chi, 6),
            "point_biserial_r": None,
        })
    target_df = pd.DataFrame(target_rows).sort_values("association", ascending=False)
    target_df.to_csv(OUT_DIR / "feature_to_target_association.csv", index=False)

    plt.figure(figsize=(10, 8), dpi=300)
    colors = ["#2b5c8f" if t == "categorical" else "#d95f02" for t in target_df["type"]]
    plt.barh(target_df["feature"][::-1], target_df["association"][::-1], color=colors[::-1])
    plt.xlabel("Association Strength with Eligibility Target [0, 1] (Cramer's V / |Spearman rho|)")
    plt.title("OFPHIL Part B: Feature-to-Target Association (Authentic Dev Set N=332, Pre-SMOTENC)")
    plt.xlim(0, 1.0)
    plt.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "feature_to_target_association_300dpi.png", dpi=300)
    plt.close()

    # 5. Missing-Value Analysis (counting both NaN and explicit 'MISSING' string)
    miss_rows = []
    for c in ALL_COLS:
        if c in NUM_COLS:
            n_miss = int(dev[c].isna().sum())
        else:
            n_miss = int((dev[c].isna() | (dev[c].astype(str) == "MISSING")).sum())
        miss_rows.append({
            "feature": c,
            "type": "numerical" if c in NUM_COLS else "categorical",
            "missing_count_dev": n_miss,
            "missing_pct_dev": round(100.0 * n_miss / len(dev), 2),
        })
    miss_df = pd.DataFrame(miss_rows).sort_values("missing_pct_dev", ascending=False)
    miss_df.to_csv(OUT_DIR / "missing_value_analysis_dev.csv", index=False)

    plt.figure(figsize=(10, 8), dpi=300)
    plt.barh(miss_df["feature"][::-1], miss_df["missing_pct_dev"][::-1], color="#6a51a3")
    plt.xlabel("Missing Percentage (%) in Authentic Dev Set (N=332)")
    plt.title("OFPHIL Part B: Missing-Value Distribution Across 23 Approved Predictors (Pre-Imputation)")
    plt.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "missing_value_analysis_300dpi.png", dpi=300)
    plt.close()

    # 6. Feature Redundancy Analysis (pairs >= 0.70)
    redundant_pairs = []
    for i, c1 in enumerate(ALL_COLS):
        for j in range(i + 1, len(ALL_COLS)):
            c2 = ALL_COLS[j]
            val = float(mix_mat.loc[c1, c2])
            if val >= 0.70:
                redundant_pairs.append({
                    "feature_1": c1,
                    "feature_2": c2,
                    "association": round(val, 4),
                    "pair_type": (
                        "num-num" if (c1 in NUM_COLS and c2 in NUM_COLS)
                        else "cat-cat" if (c1 in CAT_COLS and c2 in CAT_COLS)
                        else "num-cat"
                    ),
                })
    redundant_pairs.sort(key=lambda x: x["association"], reverse=True)

    summary = {
        "dev_n": int(len(dev)),
        "top_5_target_associations": target_df.head(5).to_dict(orient="records"),
        "redundant_pairs_ge_070": redundant_pairs,
        "top_5_missing_features": miss_df.head(5).to_dict(orient="records"),
    }
    with (OUT_DIR / "feature_association_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
