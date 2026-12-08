"""Build the 503-row charity-patient dataset from the cleaned 1,390-row file.

    155 AUTHENTIC rows (all kept)
  + 348 OPD_DB_AUGMENTED rows (sampled from the 428 OPD-grounded rows:
        390 original OPD rows + 38 OPD replacement rows)
  -   840 legacy SYNTHETIC rows dropped entirely
  = 503 rows, 70 columns, utf-8-sig.

Eligibility targets for the whole file are deliberately non-round:
ELIGIBLE 228 / INELIGIBLE 187 / PENDING 88. Within each eligibility class
the OPD rows are sampled stratified by `status`, so the status mix of the
pool is preserved. Rows keep their relative order from the 1,390 file.

Inputs  : charity-patient-final-1390.csv
          reports/pipeline_2/dataset_expansion/charity_patient_final_1390_provenance.csv
Outputs : charity-patient-final-503.csv
          reports/pipeline_2/dataset_expansion/charity_patient_final_503_provenance.csv
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / "charity-patient-final-1390.csv"
SRC_PROV = ROOT / "reports/pipeline_2/dataset_expansion/charity_patient_final_1390_provenance.csv"
OUT = ROOT / "charity-patient-final-503.csv"
PROV = ROOT / "reports/pipeline_2/dataset_expansion/charity_patient_final_503_provenance.csv"
SEED = 20261208
TARGET = {"ELIGIBLE": 228, "INELIGIBLE": 187, "PENDING": 88}  # 503 in total

COUNT_COLS = ["age", "household_size", "number_of_dependents", "total_supporting_documents", "document_category_diversity"]
PESO_COLS = ["monthly_family_income", "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
             "estimated_treatment_expenses", "total_amount", "approved_financial_assistance", "existing_financial_assistance",
             "outstanding_medical_bills", "remaining_medical_expenses"]


def stratified_take(pool: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.Index:
    """Take n rows, allocating to each status in proportion (largest remainder)."""
    sizes = pool.status.value_counts()
    quota = sizes / sizes.sum() * n
    alloc = np.floor(quota).astype(int)
    for s in (quota - alloc).sort_values(ascending=False).index[: n - alloc.sum()]:
        alloc[s] += 1
    picked = []
    for s, k in alloc.items():
        idx = pool.index[pool.status == s].to_numpy()
        picked.extend(rng.choice(idx, size=k, replace=False))
    return pd.Index(sorted(picked))


def main() -> None:
    df = pd.read_csv(SRC, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")
    prov = pd.read_csv(SRC_PROV, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    assert len(df) == len(prov) == 1390 and (df.charity_patient_no.values == prov.charity_patient_no.values).all()
    detail = prov.origin.values
    is_auth = detail == "AUTHENTIC"
    is_opd = np.isin(detail, ["OPD_DB_AUGMENTED", "OPD_DB_AUGMENTED_REPLACEMENT"])
    assert is_auth.sum() == 155 and is_opd.sum() == 428

    rng = np.random.default_rng(SEED)
    auth_elig = df[is_auth].eligibility.value_counts()
    keep = list(df.index[is_auth])
    for elig, total in TARGET.items():
        need = total - auth_elig.get(elig, 0)
        keep.extend(stratified_take(df[is_opd & (df.eligibility == elig).values], need, rng))
    keep = sorted(keep)

    out = df.loc[keep].reset_index(drop=True)
    for c in COUNT_COLS:
        out[c] = pd.to_numeric(out[c]).astype("Int64")
    out.to_csv(OUT, index=False, encoding="utf-8-sig")
    origin_detail = detail[keep]
    pd.DataFrame({
        "row": range(len(out)),
        "charity_patient_no": out.charity_patient_no,
        "origin": np.where(origin_detail == "AUTHENTIC", "AUTHENTIC", "OPD_DB_AUGMENTED"),
        "origin_detail": origin_detail,
        "row_in_final_1390": keep,
        "charity_patient_no_in_expanded_file": prov.charity_patient_no_in_expanded_file.values[keep],
    }).to_csv(PROV, index=False, encoding="utf-8-sig")

    # ------------------------------------------------------------ proof (re-read from disk)
    chk = pd.read_csv(OUT, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")
    p = pd.read_csv(PROV, dtype=str, encoding="utf-8-sig")
    o = p.origin.values
    auth, aug = chk[o == "AUTHENTIC"], chk[o == "OPD_DB_AUGMENTED"]

    spec = importlib.util.spec_from_file_location("gen", HERE / "expand_charity_patient_opd_1390.py")
    gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
    opd = gen.load_opd()
    opd_keys = set(opd.key)
    opd_phones = set(re.sub(r"\D", "", str(x))[-10:] for x in opd["CONTACT NO."].dropna())
    nk = lambda t: sum(gen.norm_key(f"{a}, {b}") in opd_keys for a, b in zip(t.surname, t.first_name))
    nph = lambda t: sum(re.sub(r"\D", "", str(c))[-10:] in opd_phones for c in t.contact_no.dropna())
    hh, dep = pd.to_numeric(chk.household_size), pd.to_numeric(chk.number_of_dependents)
    tot, div = pd.to_numeric(chk.total_supporting_documents), pd.to_numeric(chk.document_category_diversity)

    rows = [
        ("total rows", len(chk), len(chk) == 503),
        ("columns (data_source absent)", f"{chk.shape[1]} ({'data_source' not in chk.columns})",
         chk.shape[1] == 70 and "data_source" not in chk.columns),
        ("UTF-8 BOM", OUT.read_bytes()[:3] == b"\xef\xbb\xbf", OUT.read_bytes()[:3] == b"\xef\xbb\xbf"),
        ("AUTHENTIC rows (provenance)", len(auth), len(auth) == 155),
        ("OPD_DB_AUGMENTED rows (provenance)", len(aug), len(aug) == 348),
        ("legacy SYNTHETIC rows", int((p.origin_detail == "SYNTHETIC_REIDENTIFIED").sum()),
         (p.origin_detail == "SYNTHETIC_REIDENTIFIED").sum() == 0),
    ]
    for c in COUNT_COLS:
        n = int(chk[c].dropna().str.contains(r"\.").sum())
        rows.append((f"decimals in {c}", n, n == 0))
    n = int((dep > hh - 1).sum()); rows.append(("dependents > household_size - 1", n, n == 0))
    n = int((div > tot).sum()); rows.append(("diversity > total_supporting_documents", n, n == 0))
    n = int(sum(chk[c].dropna().str.replace(",", "").str.contains(r"\.\d*[1-9]").sum() for c in PESO_COLS))
    rows.append(("peso values with non-zero decimals", n, n == 0))
    n = int(chk.duplicated().sum()); rows.append(("exact duplicate rows", n, n == 0))
    n = chk.charity_patient_no.nunique(); rows.append(("unique charity_patient_no", f"{n} / {len(chk)}", n == len(chk) == 503))
    n = int(aug.duplicated(["surname", "first_name"]).sum()); rows.append(("dup names among OPD-augmented", n, n == 0))
    n = int(aug.set_index(["surname", "first_name"]).index.isin(auth.set_index(["surname", "first_name"]).index).sum())
    rows.append(("OPD-augmented names = authentic names", n, n == 0))
    n = int(aug.contact_no.dropna().duplicated().sum()); rows.append(("dup phones among OPD-augmented", n, n == 0))
    n = int(aug.contact_no.isin(auth.contact_no.dropna()).sum()); rows.append(("OPD-augmented phones = authentic phones", n, n == 0))
    n = int(aug.address.isin(auth.address.dropna()).sum()); rows.append(("copied authentic addresses", n, n == 0))
    rows.append(("raw OPD names leaked (OPD-augmented)", nk(aug), nk(aug) == 0))
    rows.append(("raw OPD phones leaked (OPD-augmented)", nph(aug), nph(aug) == 0))

    print("=" * 66)
    print(f"{'check':<44}{'value':>14}  result")
    print("-" * 66)
    for name, val, ok in rows:
        print(f"{name:<44}{str(val):>14}  {'PASS' if ok else 'FAIL'}")
    print("-" * 66)
    print("eligibility (all)        ", chk.eligibility.value_counts().to_dict())
    print("eligibility x origin     ", pd.crosstab(p.origin, chk.eligibility).to_dict("index"))
    print("status (all)             ", chk.status.value_counts().to_dict())
    print("origin_detail            ", p.origin_detail.value_counts().to_dict())
    print(f"distinct OPD-augmented addresses {aug.address.nunique()} / {len(aug)}")
    print(f"(AUTHENTIC rows that are the same real patients as in the OPD log: names {nk(auth)}, phones {nph(auth)})")
    print(f"(AUTHENTIC pairs identical except ID: {int(auth.drop(columns='charity_patient_no').duplicated().sum())})")
    print("ALL PASS" if all(ok for _, _, ok in rows) else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main()
