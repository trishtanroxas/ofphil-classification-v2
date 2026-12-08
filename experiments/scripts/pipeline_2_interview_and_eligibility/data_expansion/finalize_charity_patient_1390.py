"""
OFPHIL Pipeline 2: charity-patient-expanded-1390.csv  ->  charity-patient-final-1390.csv  (70 columns, utf-8-sig)

Fixes requested in review (all 1,390 rows):
  1. drop `data_source` (provenance moves to a sidecar CSV in reports/, without names/contacts)
  2. whole-number columns: household_size >= 1, 0 <= number_of_dependents <= household_size - 1,
     total_supporting_documents / document_category_diversity recomputed from the document-presence columns
     (rounded when no document column is filled; diversity <= total); stray peso decimals rounded
  3. duplicates:
       * the 38 extra copies of exact-duplicate rows (33 SYNTHETIC, 5 AUTHENTIC copies) are replaced by fresh
         OPD-grounded rows with the same eligibility/status (first copy kept);
       * every SYNTHETIC row gets a new identity (it previously re-used an AUTHENTIC patient's name, phone,
         birthday, PhilHealth no. and street address): unique Filipino name, unique contact no., birthday
         consistent with age, re-randomised PhilHealth digits, barangay/city-level address;
       * charity_patient_no made unique for all 1,390 rows: AUTHENTIC rows keep their ID unless an earlier
         AUTHENTIC row already holds it (then renumbered within the same MMYY; mapping logged).
  AUTHENTIC rows are otherwise kept as recorded (only integer formatting / the one 11946.89 value change).
"""
from __future__ import annotations

import importlib.util
import random
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / "charity-patient-expanded-1390.csv"
OUT = ROOT / "charity-patient-final-1390.csv"
PROV = ROOT / "reports/pipeline_2/dataset_expansion/charity_patient_final_1390_provenance.csv"
SEED = 20261210

spec = importlib.util.spec_from_file_location("gen", HERE / "expand_charity_patient_opd_1390.py")
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
gen.rng, gen.nrng = random.Random(SEED), np.random.default_rng(SEED)  # fresh streams for replacement rows
rng = random.Random(SEED + 1)

COUNT_COLS = ["age", "household_size", "number_of_dependents", "total_supporting_documents", "document_category_diversity"]
PESO_COLS = ["monthly_family_income", "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
             "estimated_treatment_expenses", "total_amount", "approved_financial_assistance", "existing_financial_assistance",
             "outstanding_medical_bills", "remaining_medical_expenses"]
TEXT_COLS = ["address", "other_sources_of_financial_support", "case_study_narrative", "interview_responses",
             "social_economic_assessment", "assessment_notes", "relevant_social_worker_findings", "quotation_remarks"]
BARANGAYS = ("Poblacion|San Isidro|San Roque|Santo Niño|San Antonio|Santa Cruz|San Jose|San Rafael|San Vicente|Santa Lucia|"
             "San Nicolas|Bagong Silang|Bagumbayan|Malanday|Ibaba|Ilaya|Mabini|Rizal|Bonifacio|Burgos|Mabuhay|San Miguel|"
             "Concepcion|San Pedro|Santo Cristo|San Agustin|Del Pilar|Maligaya|Pag-asa|Bagong Barrio|Magsaysay|Luna|"
             "San Francisco|Santa Maria|San Bartolome|Santa Teresita|Sto. Rosario|Calvario|Kaunlaran|Bagong Pag-asa").split("|")  # names common to many LGUs
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def to_num(s):
    v = pd.to_numeric(str(s).replace(",", "").replace("₱", "").strip(), errors="coerce") if pd.notna(s) else np.nan
    return v


def fmt_date(d: datetime) -> str:
    return f"{d.day}-{MONTHS[d.month - 1]}-{d.year % 100:02d}"


def parse_date(s):
    if pd.isna(s):
        return None
    d = pd.to_datetime(s, format="mixed", errors="coerce", dayfirst=False)
    return None if pd.isna(d) else d.to_pydatetime()


def swap_token(text, old: str, new: str):
    """Replace a whole-word name token, keeping UPPER / Title case of the match."""
    if not isinstance(text, str) or not old or len(old) < 3:
        return text
    def rep(m):
        t = m.group(0)
        return new.upper() if t.isupper() else new.title() if t[:1].isupper() else new.lower()
    return re.sub(rf"\b{re.escape(old)}\b", rep, text, flags=re.I)


def coarse_address(addr) -> str:
    """Keep city/municipality + province, replace street/house details with a synthetic barangay."""
    parts = [p.strip() for p in str(addr).replace(" / ", ",").split(",") if p.strip()] if isinstance(addr, str) else []
    keep = [p for p in parts if not re.search(r"\d|\bSt\b|St\.|Street|Ave|Road|Rd\.|Blk|Block|Lot|Phase|Purok|Sitio|Brgy|Barangay|Package|Subd|Village|Compound", p, re.I)]
    tail = ", ".join(keep[-2:]) if keep else "Quezon City"
    return f"Brgy. {rng.choice(BARANGAYS)}, {tail}"


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT.name} already exists; refusing to overwrite.")
    df = pd.read_csv(SRC, dtype=str, keep_default_na=False, na_values=[""])
    assert df.shape == (1390, 71)
    origin = df["data_source"].map({"AUTHENTIC": "AUTHENTIC", "SYNTHETIC": "SYNTHETIC_REIDENTIFIED",
                                    "OPD_DB_AUGMENTED": "OPD_DB_AUGMENTED"}).tolist()
    orig_ids = df["charity_patient_no"].tolist()

    # ------------------------------------------------------------ 3a. replace extra copies of exact duplicates
    dup_mask = df.duplicated(keep="first")
    dup_idx = df.index[dup_mask].tolist()
    opd = gen.load_opd()
    base_names = set(gen.norm_key(f"{s}, {f}") for s, f in zip(df.surname.fillna(""), df.first_name.fillna("")))
    base_ck2 = {k.split(",")[0] + "|" + (k.split(",")[1].split() or [""])[0] for k in base_names if "," in k}
    excl = {k for k in set(opd.key) if k in base_names or
            (k.split(",")[0] + "|" + ((k.split(",")[1].split() or [""])[0] if "," in k else "")) in base_ck2}
    reps = gen.representative_visits(opd, excl)
    used_opd = set(reps.sample(n=3 * gen.N_PER_CLASS, random_state=gen.SEED)["key"])  # the 390 already in the file
    pool = reps[~reps["key"].isin(used_opd)].sample(n=len(dup_idx), random_state=SEED).reset_index(drop=True)

    outcomes = df.loc[dup_idx, "eligibility"].tolist()
    el_status = [s for s, e in zip(df.loc[dup_idx, "status"], outcomes) if e == "ELIGIBLE"]
    in_status = [s for s, e in zip(df.loc[dup_idx, "status"], outcomes) if e == "INELIGIBLE"]
    assert set(outcomes) <= {"ELIGIBLE", "INELIGIBLE"}
    auth_full = pd.read_csv(SRC)
    auth_full = auth_full[auth_full.data_source == "AUTHENTIC"]
    taken_names = set(opd.key) | base_names
    taken_phones = set(re.sub(r"\D", "", str(x))[-10:] for x in opd["CONTACT NO."].dropna()) | \
        set(re.sub(r"\D", "", str(x))[-10:] for x in df.contact_no.dropna())
    used_ids = set(df.charity_patient_no.dropna())
    new_rows = gen.build_rows(pool, outcomes, el_status, in_status, set(), auth_full, list(df.columns),
                              taken_names, taken_phones, used_ids, month_start=80)
    for i, r in zip(dup_idx, new_rows):
        df.loc[i] = pd.Series(r).astype(object).where(pd.Series(r).notna(), None).map(
            lambda v: None if v is None else (str(int(v)) if isinstance(v, (int, np.integer)) else str(v)))
        origin[i] = "OPD_DB_AUGMENTED_REPLACEMENT"

    # ------------------------------------------------------------ 3b. fresh identity for every SYNTHETIC row
    final_names = set(opd.key) | {gen.norm_key(f"{s}, {f}") for s, f, o in zip(df.surname, df.first_name, origin) if o != "SYNTHETIC_REIDENTIFIED"}
    phones_taken = set(re.sub(r"\D", "", str(x))[-10:] for x in opd["CONTACT NO."].dropna()) | \
        {re.sub(r"\D", "", str(c))[-10:] for c, o in zip(df.contact_no, origin) if o != "SYNTHETIC_REIDENTIFIED" and isinstance(c, str)}
    for i in df.index[[o == "SYNTHETIC_REIDENTIFIED" for o in origin]]:
        row = df.loc[i]
        sex = row["sex"] if row["sex"] in ("M", "F") else rng.choice(["M", "F"])
        while True:
            sur, first, mid = rng.choice(gen.SURNAMES), rng.choice(gen.FIRST_F if sex == "F" else gen.FIRST_M), rng.choice(gen.SURNAMES)
            if mid != sur and gen.norm_key(f"{sur}, {first}") not in final_names:
                final_names.add(gen.norm_key(f"{sur}, {first}")); break
        while True:
            ph = rng.choice(gen.MOBILE_PREFIX) + f"{rng.randrange(10 ** 7):07d}"
            if ph[-10:] not in phones_taken:
                phones_taken.add(ph[-10:]); break
        old_sur, old_first = str(row["surname"] or ""), str(row["first_name"] or "").split(" ")[0]
        for c in TEXT_COLS:
            if c != "address":
                v = swap_token(row[c], old_sur, sur)
                df.at[i, c] = swap_token(v, old_first, first.split(" ")[0])
        df.at[i, "surname"], df.at[i, "first_name"], df.at[i, "middle_name"] = sur.upper(), first.upper(), mid.upper()
        df.at[i, "contact_no"] = f"{ph[:4]} {ph[4:7]} {ph[7:]}"
        df.at[i, "address"] = coarse_address(row["address"])
        reg = parse_date(row["date_registered"]) or parse_date(row["date_available"]) or datetime(2025, 6, 1)
        age = to_num(row["age"])
        if pd.notna(age) and isinstance(row["birthday"], str):
            df.at[i, "birthday"] = fmt_date(reg - timedelta(days=int(age * 365.25 + rng.randrange(1, 360))))
        if isinstance(row["philhealth_no"], str):
            df.at[i, "philhealth_no"] = re.sub(r"\d", lambda _: str(rng.randrange(10)), row["philhealth_no"])

    # ------------------------------------------------------------ 3c. unique charity_patient_no
    seen: set[str] = set()
    month_next: dict[str, int] = {}
    def next_id(mmyy: str) -> str:
        n = month_next.get(mmyy, 0)
        while True:
            n += 1
            cid = f"MSW_FA_{mmyy}-{n:02d}"
            if cid not in seen and cid not in reserved:
                month_next[mmyy] = n; return cid
    reserved = {c for c, o in zip(df.charity_patient_no, origin) if o == "AUTHENTIC"}  # authentic IDs keep priority
    for i in df.index:  # authentic first, in file order
        if origin[i] != "AUTHENTIC":
            continue
        cid = df.at[i, "charity_patient_no"]
        if not isinstance(cid, str):  # blank ID in the source record -> derive from registration month
            reg = parse_date(df.at[i, "date_registered"]) or parse_date(df.at[i, "date_available"])
            cid = next_id(reg.strftime("%m%y") if reg else "0000")
        elif cid in seen:
            m = re.match(r"MSW_FA_(\d{4})-", str(cid))
            cid = next_id(m.group(1) if m else "0000")
        seen.add(cid); df.at[i, "charity_patient_no"] = cid
    for i in df.index:
        if origin[i] == "AUTHENTIC":
            continue
        cid = df.at[i, "charity_patient_no"]
        if origin[i] == "SYNTHETIC_REIDENTIFIED" or cid in seen or cid in reserved:
            reg = parse_date(df.at[i, "date_registered"]) or parse_date(df.at[i, "date_available"])
            m = re.match(r"MSW_FA_(\d{4})-", str(cid))
            mmyy = reg.strftime("%m%y") if reg else (m.group(1) if m else "0000")
            cid = next_id(mmyy)
        seen.add(cid); df.at[i, "charity_patient_no"] = cid

    # ------------------------------------------------------------ 2. whole numbers
    docs, cats = gen.SUPPORT_DOCS, gen.DOC_CATEGORIES
    for i in df.index:
        hh = to_num(df.at[i, "household_size"])
        hh = None if pd.isna(hh) else max(1, int(round(hh)))
        dep = to_num(df.at[i, "number_of_dependents"])
        dep = None if pd.isna(dep) else max(0, int(round(dep)))
        if hh is not None and dep is not None:
            dep = min(dep, hh - 1)
        df.at[i, "household_size"] = None if hh is None else str(hh)
        df.at[i, "number_of_dependents"] = None if dep is None else str(dep)
        tot, div = to_num(df.at[i, "total_supporting_documents"]), to_num(df.at[i, "document_category_diversity"])
        if origin[i] != "AUTHENTIC" and any(isinstance(df.at[i, d], str) for d in docs):
            tot = sum(df.at[i, d] == "Present" for d in docs)
            div = sum(any(df.at[i, d] == "Present" for d in ds) for ds in cats.values())
        tot = None if pd.isna(tot) else max(0, int(round(tot)))
        div = None if pd.isna(div) else max(0, int(round(div)))
        if tot is not None and div is not None:
            div = min(div, tot)
        df.at[i, "total_supporting_documents"] = None if tot is None else str(tot)
        df.at[i, "document_category_diversity"] = None if div is None else str(div)
        a = to_num(df.at[i, "age"])
        df.at[i, "age"] = None if pd.isna(a) else str(int(round(a)))
        for c in PESO_COLS:
            v = df.at[i, c]
            n = to_num(v)
            if pd.notna(n) and n % 1 != 0:
                df.at[i, c] = str(int(round(n)))

    df = df.drop(columns=["data_source"])
    for c in COUNT_COLS:
        df[c] = pd.to_numeric(df[c]).astype("Int64")
    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    PROV.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"row": range(len(df)), "charity_patient_no": df.charity_patient_no, "origin": origin,
                  "charity_patient_no_in_expanded_file": orig_ids}).to_csv(PROV, index=False, encoding="utf-8-sig")

    # ------------------------------------------------------------ 4. proof
    chk = pd.read_csv(OUT, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")
    o = pd.Series(origin)
    non_auth = chk[(o != "AUTHENTIC").values]
    opd_phones = set(re.sub(r"\D", "", str(x))[-10:] for x in opd["CONTACT NO."].dropna())
    print("=" * 72)
    print(f"rows / columns                         {len(chk)} / {chk.shape[1]}   data_source present: {'data_source' in chk.columns}")
    print(f"first bytes are UTF-8 BOM              {OUT.read_bytes()[:3] == b'\xef\xbb\xbf'}")
    for c in COUNT_COLS:
        print(f"decimal values in {c:<28} {chk[c].dropna().str.contains(r'\.').sum()}   (min {pd.to_numeric(chk[c]).min()}, max {pd.to_numeric(chk[c]).max()})")
    hh, dep = pd.to_numeric(chk.household_size), pd.to_numeric(chk.number_of_dependents)
    tot, div = pd.to_numeric(chk.total_supporting_documents), pd.to_numeric(chk.document_category_diversity)
    print(f"dependents > household_size - 1        {(dep > hh - 1).sum()}")
    print(f"diversity > total_supporting_documents {(div > tot).sum()}")
    peso_dec = sum(chk[c].dropna().str.replace(',', '').str.contains(r'\.\d*[1-9]').sum() for c in PESO_COLS)
    print(f"peso columns with non-zero decimals    {peso_dec}")
    print(f"exact duplicate rows                   {chk.duplicated().sum()}")
    print(f"exact duplicates ignoring ID           {chk.drop(columns='charity_patient_no').duplicated().sum()}")
    print(f"unique charity_patient_no              {chk.charity_patient_no.nunique()} / {len(chk)}")
    print(f"dup (surname, first_name) non-authentic {non_auth.duplicated(['surname', 'first_name']).sum()}")
    print(f"non-authentic names equal to authentic  {non_auth.set_index(['surname','first_name']).index.isin(chk[(o == 'AUTHENTIC').values].set_index(['surname','first_name']).index).sum()}")
    print(f"dup contact_no among non-authentic      {non_auth.contact_no.dropna().duplicated().sum()}")
    print(f"non-authentic contact_no = authentic    {non_auth.contact_no.isin(chk[(o == 'AUTHENTIC').values].contact_no.dropna()).sum()}")
    print(f"non-authentic address = authentic addr  {non_auth.address.isin(chk[(o == 'AUTHENTIC').values].address.dropna()).sum()}  (distinct non-authentic addresses {non_auth.address.nunique()})")
    nk = lambda t: sum(gen.norm_key(f"{a_}, {b_}") in set(opd.key) for a_, b_ in zip(t.surname, t.first_name))
    np_ = lambda t: sum(re.sub(r"\D", "", str(c))[-10:] in opd_phones for c in t.contact_no.dropna())
    auth_rows = chk[(o == "AUTHENTIC").values]
    print(f"raw OPD names / phones, non-authentic   {nk(non_auth)} / {np_(non_auth)}")
    print(f"  (AUTHENTIC rows that are the same real patients as in the OPD log: names {nk(auth_rows)}, phones {np_(auth_rows)})")
    print(f"AUTHENTIC pairs identical except ID     {auth_rows.drop(columns='charity_patient_no').duplicated().sum()}")
    print("eligibility                           ", chk.eligibility.value_counts().to_dict())
    print("status                                ", chk.status.value_counts().to_dict())
    print("origin (sidecar)                      ", o.value_counts().to_dict())
    ren = sum(1 for a_, b_, g in zip(chk.charity_patient_no, orig_ids, origin) if g == "AUTHENTIC" and a_ != b_)
    print(f"AUTHENTIC rows renumbered (ID clash)    {ren}   replaced exact-duplicate copies: {len(dup_idx)} "
          f"({sum(origin[i] == 'OPD_DB_AUGMENTED_REPLACEMENT' for i in dup_idx)} rows; were "
          f"{pd.Series(pd.read_csv(SRC, dtype=str).loc[dup_idx, 'data_source']).value_counts().to_dict()})")


if __name__ == "__main__":
    main()
