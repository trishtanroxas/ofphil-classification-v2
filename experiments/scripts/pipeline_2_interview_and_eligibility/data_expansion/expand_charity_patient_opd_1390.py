"""
OFPHIL Pipeline 2: expand charity-patient.csv (1,000 rows) by +390 OPD-grounded rows -> 1,390 rows.

Inputs (read-only):
  charity-patient.csv                                     existing 1,000 x 71 (kept byte-for-byte as the first 1,000 rows)
  2025-2026 OPD.xlsx - OPD AND PROCEDURES 2025.csv        clinic OPD log (6,509 visit rows)
  ../original_dataset.csv                                 PENDING-row conventions

Output:
  charity-patient-expanded-1390.csv

What is REAL vs SYNTHETIC in the 390 added rows (data_source = "OPD_DB_AUGMENTED"):
  REAL (from one representative OPD visit per unique patient):
      age, sex, city/province (address coarsened to city/province), diagnosis (abbreviations expanded),
      procedure (done or planned "FOR <PROC>"), laterality, AP consultant / surgeon, Old/New,
      visit date (date_registered), next logged visit or written follow-up date (follow_up_date),
      referral facility when one is written.
  SYNTHETIC (not in the OPD log): names, contact numbers, birthdays (consistent with real age),
      PhilHealth numbers, socioeconomic profile, quotation / assistance amounts, documents, MSW text,
      status / eligibility. Categorical socioeconomic values and document-presence patterns are bootstrapped
      from the 160 AUTHENTIC rows of the same outcome; numeric values are drawn inside outcome-specific
      ranges anchored to the AUTHENTIC quantiles and the PSA 2023 NCR poverty threshold (PHP 3,142.58/capita/month).

Privacy (RA 10173): no OPD name, phone number, or street address is written to the output.
"""
from __future__ import annotations

import random
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
CHARITY = ROOT / "charity-patient.csv"
_OPD_NAME = "2025-2026 OPD.xlsx - OPD AND PROCEDURES 2025.csv"
# the raw OPD log must stay OUT of the repo: env override, else repo root (legacy), else ~/Downloads
OPD = next((p for p in [Path(__import__("os").environ.get("OFPHIL_OPD_CSV", "")), ROOT / _OPD_NAME,
                        Path.home() / "Downloads" / _OPD_NAME] if str(p) not in ("", ".") and p.is_file()),
           ROOT / _OPD_NAME)
OUT = ROOT / "charity-patient-expanded-1390.csv"
SEED = 20261208
N_PER_CLASS = 130
POVERTY_PC = 3142.58  # PSA 2023 NCR poverty threshold, PHP per capita per month
SOURCE_TAG = "OPD_DB_AUGMENTED"

rng = random.Random(SEED)
nrng = np.random.default_rng(SEED)

SUPPORT_DOCS = ["proof_of_income_employment", "certificate_of_indigency", "social_welfare_assessment_certification",
                "government_assistance_certification", "ngo_charity_assistance_certification", "government_id",
                "payslip_document", "utility_bill_document", "referral_letter", "philhealth_document"]
DOC_CATEGORIES = {
    "income": ["proof_of_income_employment", "payslip_document"],
    "indigency_welfare": ["certificate_of_indigency", "social_welfare_assessment_certification"],
    "assistance": ["government_assistance_certification", "ngo_charity_assistance_certification"],
    "identity": ["government_id", "philhealth_document"],
    "residence": ["utility_bill_document"],
    "referral": ["referral_letter"],
}
MEDICAL_DOCS = ["medical_abstract_or_certificate", "medical_record_diagnosis_treatment_plan"]

# ----------------------------------------------------------------------------- OPD parsing
NCR = {"SAN JUAN", "QUEZON", "MANDALUYONG", "MANILA", "PASIG", "TAGUIG", "CALOOCAN", "MAKATI", "LAS PIÑAS",
       "LAS PINAS", "MARIKINA", "VALENZUELA", "PARAÑAQUE", "PARANAQUE", "PASAY", "MALABON", "NAVOTAS", "MUNTINLUPA",
       "PATEROS"}
ADDRESS_FIX = {"SAN JAUN CITY": "SAN JUAN CITY", "SANJUAN CITY": "SAN JUAN CITY", "MARIKINA": "MARIKINA CITY",
               "MANDALUYONG": "MANDALUYONG CITY", "QC": "QUEZON CITY", "PASIG": "PASIG CITY", "TAGUIG": "TAGUIG CITY"}
CITY_PROVINCE = {"ANTIPOLO CITY": "Rizal", "CAINTA": "Rizal", "TAYTAY": "Rizal", "SAN MATEO": "Rizal",
                 "RODRIGUEZ": "Rizal", "BACOOR": "Cavite", "DASMARIÑAS": "Cavite", "IMUS": "Cavite",
                 "CALAMBA": "Laguna", "SANTA ROSA": "Laguna", "SAN PEDRO": "Laguna", "MALOLOS": "Bulacan",
                 "SAN JOSE DEL MONTE": "Bulacan", "MEYCAUAYAN": "Bulacan"}


def coarsen_address(raw: str) -> str | None:
    """OPD addresses are already city/province level; normalise and add region/province context only."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    a = re.sub(r"\s+", " ", raw.upper().strip().rstrip(","))
    a = ADDRESS_FIX.get(a, a)
    a = a.split(",")[-1].strip() if "," in a and len(a.split(",")[-1].strip()) > 3 else a
    base = a.replace(" CITY", "").strip()
    title = a.title().replace("Ñ", "ñ").replace("Las Piñas", "Las Piñas")
    if base in NCR:
        return f"{title if 'City' in title or base in ('PATEROS', 'MANILA') else title + ' City'}, Metro Manila"
    for k, prov in CITY_PROVINCE.items():
        if base.startswith(k.replace(" CITY", "")):
            return f"{title}, {prov}"
    return title  # province-level (e.g. "Cavite", "Batangas", "Mindoro")


DX_ABBR = [
    (r"\bS/P\b", "STATUS POST"), (r"\bPHACO\b", "PHACOEMULSIFICATION"), (r"\bPCIOL\b", "POSTERIOR CHAMBER IOL"),
    (r"\bCSI\b", "CATARACT SENILE IMMATURE"), (r"\bCSM\b", "CATARACT SENILE MATURE"),
    (r"\bCSNS\b", "CATARACT SENILE NUCLEAR SCLEROTIC"), (r"\bPDR\b", "PROLIFERATIVE DIABETIC RETINOPATHY"),
    (r"\bNPDR\b", "NON-PROLIFERATIVE DIABETIC RETINOPATHY"), (r"\bDME\b", "DIABETIC MACULAR EDEMA"),
    (r"\bCSME\b", "CLINICALLY SIGNIFICANT MACULAR EDEMA"), (r"\bHR\b", "HIGH RISK"),
    (r"\bEOR\b", "ERROR OF REFRACTION"), (r"\bPCO\b", "POSTERIOR CAPSULE OPACIFICATION"),
    (r"\bPOAG\b", "PRIMARY OPEN ANGLE GLAUCOMA"), (r"\bPACG\b", "PRIMARY ANGLE CLOSURE GLAUCOMA"),
    (r"\bPACS\b", "PRIMARY ANGLE CLOSURE SUSPECT"), (r"\bAMD\b", "AGE-RELATED MACULAR DEGENERATION"),
    (r"\bCRVO\b", "CENTRAL RETINAL VEIN OCCLUSION"), (r"\bBRVO\b", "BRANCH RETINAL VEIN OCCLUSION"),
    (r"\bRRD\b", "RHEGMATOGENOUS RETINAL DETACHMENT"), (r"\bTRD\b", "TRACTIONAL RETINAL DETACHMENT"),
    (r"\bVH\b", "VITREOUS HEMORRHAGE"), (r"\bERM\b", "EPIRETINAL MEMBRANE"), (r"\bMH\b", "MACULAR HOLE"),
    (r"\bTRAB\b", "TRABECULECTOMY"), (r"\bPPV\b", "PARS PLANA VITRECTOMY"), (r"\bPTE\b", "PTERYGIUM"),
    (r"\bT/C\b", "TO CONSIDER"), (r"\bR/O\b", "RULE OUT"), (r"\bCNVM\b", "CHOROIDAL NEOVASCULAR MEMBRANE"),
    (r"\bSOI\b", "SILICONE OIL IN SITU"), (r"\bROSO\b", "REMOVAL OF SILICONE OIL"),
]

PROC_MAP = [  # (regex on procedure code, full name, family, treatment type)
    (r"PPV|VITRECT", "PARS PLANA VITRECTOMY, ENDO LASER", "PPV", "Surgery"),
    (r"PHACO", "PHACOEMULSIFICATION WITH INTRAOCULAR LENS IMPLANTATION", "PHACO", "Surgery"),
    (r"ECCE|SICS", "MANUAL SMALL INCISION / EXTRACAPSULAR CATARACT EXTRACTION WITH IOL", "PHACO", "Surgery"),
    (r"TRAB", "TRABECULECTOMY WITH MITOMYCIN C", "TRAB", "Surgery"),
    (r"PTE|PTERYG", "PTERYGIUM EXCISION WITH CONJUNCTIVAL AUTOGRAFT", "PTERYG", "Surgery"),
    (r"AVASTIN|ANTI-VEGF", "INTRAVITREAL INJECTION (ANTI-VEGF, BEVACIZUMAB)", "AVASTIN", "Outpatient"),
    (r"YAG", "ND:YAG LASER POSTERIOR CAPSULOTOMY", "YAG", "Outpatient"),
    (r"PRP|LASER AUG", "PANRETINAL PHOTOCOAGULATION (PRP)", "PRP", "Outpatient"),
    (r"FLT", "FOCAL LASER TREATMENT", "FLT", "Outpatient"),
    (r"\bLI\b", "LASER PERIPHERAL IRIDOTOMY", "LI", "Outpatient"),
]
TX_RE = r"PHACO|AVASTIN|ANTI-VEGF|YAG|PRP|TRAB|FLT|\bLI\b|PPV|VITRECT|ECCE|SICS|PTE|PTERYG|LASER AUG"
EYE = {"OD": "RIGHT EYE", "OS": "LEFT EYE", "OU": "BOTH EYES"}

# family -> (quotation particular options, min, max, step); ranges anchored to existing charity-patient quotations
COST = {
    "PHACO": (["ANESTHESIOLOGIST FEE; OR SUPPLIES", "ANESTHESIOLOGIST FEE", "ANESTH FEE; MONOFOCAL IOL",
               "OR SUPPLIES, CONSUMABLES & MEDICATIONS"], 7000, 18000, 500),
    "PPV": (["ANESTHESIOLOGIST FEE; OR SUPPLIES", "VITRECTOMY PACK; ENDO LASER PROBE; ANESTH FEE",
             "OR SUPPLIES, CONSUMABLES & MEDICATIONS"], 9000, 26000, 1000),
    "TRAB": (["ANESTHESIOLOGIST FEE; OR SUPPLIES", "OR SUPPLIES; MITOMYCIN C"], 7000, 16000, 500),
    "PTERYG": (["OR SUPPLIES; PROFESSIONAL FEE"], 6500, 9500, 500),
    "AVASTIN": (["INTRAVITREAL MEDICATION & PROCEDURE", "MEDICATION CONSUMABLES & PROCEDURE FEE"], 3500, 7000, 250),
    "YAG": (["LASER PROCEDURE FEE"], 3000, 5500, 250),
    "PRP": (["LASER PROCEDURE FEE (PER SESSION)", "LASER PROCEDURE FEE"], 4000, 8000, 500),
    "FLT": (["LASER PROCEDURE FEE"], 3000, 6000, 500),
    "LI": (["LASER PROCEDURE FEE"], 2500, 4500, 250),
}

FACILITY = {"AEI": "Asian Eye Institute (AEI)", "OFPHIL": "OFPHIL", "ERCI": "ERCI", "TRINOMA": "AEI Trinoma"}
MONTHS = {m: i + 1 for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT",
                                           "NOV", "DEC"])}


def parse_date(s: str) -> datetime | None:
    if not isinstance(s, str):
        return None
    m = re.search(r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEPT?|OCT|NOV|DEC)[A-Z]*\.?\s*(\d{1,2})?,?\s*(20\d\d)",
                  s.upper())
    if not m:
        return None
    try:
        return datetime(int(m.group(3)), MONTHS[m.group(1)[:3]], int(m.group(2) or 15))
    except ValueError:
        return None


def fmt(d: datetime | None) -> str | None:
    return None if d is None or pd.isna(d) else f"{d.day}-{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.month-1]}-{d.year % 100:02d}"


def expand_dx(dx: str) -> str:
    s = re.sub(r"\s+", " ", dx.upper().strip())
    for pat, rep in DX_ABBR:
        s = re.sub(pat, rep, s)
    return s


def laterality(*texts: str) -> str | None:
    for t in texts:
        m = re.findall(r"\bO([DSU])\b", (t or "").upper())
        if m:
            return "O" + m[0]
    return None


def norm_key(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^A-ZÑ, ]", "", str(name).upper())).strip()


def load_opd() -> pd.DataFrame:
    d = pd.read_csv(OPD, dtype=str)
    d["visit_date"] = d["Unnamed: 0"].ffill().map(parse_date)
    d = d[d["PATIENT'S NAME"].notna()].copy()
    d["key"] = d["PATIENT'S NAME"].map(norm_key)
    m = d["AGE/SEX"].fillna("").str.extract(r"(\d{1,3})\s*/\s*([MF])", flags=re.I)
    d["age"], d["sex"] = pd.to_numeric(m[0], errors="coerce"), m[1].str.upper()
    proc = d["PROCEDURE"].fillna("").str.upper().str.strip()
    d["tx_code"] = proc.where(proc.str.contains(TX_RE, regex=True))
    d["planned"] = d["REMARKS"].fillna("").str.upper().str.extract(
        r"FOR\s+((?:PHACO|AVASTIN|YAG CAP|PRP|TRAB|PPV|LI|FLT)\s*O[DSU])")[0]
    d["code"] = d["tx_code"].fillna(d["planned"])
    d["is_planned"] = d["tx_code"].isna() & d["planned"].notna()
    full = ["age", "sex", "DX", "AP", "OLD/NEW", "ADDRESS"]
    d["score"] = d["tx_code"].notna() * 4 + d["planned"].notna() * 2 + d[full].notna().sum(axis=1)
    return d


def representative_visits(d: pd.DataFrame, exclude_keys: set[str]) -> pd.DataFrame:
    d = d.sort_values(["key", "score", "visit_date"], ascending=[True, False, True])
    reps = []
    for key, g in d.groupby("key", sort=True):
        if key in exclude_keys or not key or "," not in key:
            continue
        r = g.iloc[0].copy()
        if pd.isna(r["code"]) or pd.isna(r["age"]) or not 1 <= r["age"] <= 100 or pd.isna(r["sex"]) or pd.isna(r["DX"]) or pd.isna(r["visit_date"]):
            continue
        later = sorted(v for v in g["visit_date"].dropna() if v > r["visit_date"])
        r["next_visit"] = later[0] if later else parse_date(r.get("REFERRED BY"))
        # surgery-day rows carry the POST-op DX ("S/P PHACO PCIOL OD"); a charity request needs the PRE-op DX
        r["dx_source"] = "OPD_VISIT"
        code_u, dx_u = str(r["code"]).upper(), str(r["DX"]).upper()
        fam_kw = next((k for k in ("PHACO", "TRAB", "PPV") if k in code_u), None)
        if fam_kw and re.search(rf"S/P\s+{fam_kw}|PSEUDOPHAKIA|^PCIOL", dx_u):
            pre_re = {"PHACO": r"CATARACT|\bCS[IMN]\b|\bCSNS\b|\bPCO\b", "TRAB": r"GLAUCOMA|POAG|PACG|PAC\b",
                      "PPV": r"\bVH\b|HEMORRHAGE|DETACHMENT|RRD|TRD|\bMH\b|ERM|PDR|SOI"}[fam_kw]
            pre = [x for x in g.sort_values("visit_date")["DX"].dropna()
                   if re.search(pre_re, x.upper()) and not re.search(r"S/P\s+" + fam_kw, x.upper())]
            eye = laterality(code_u) or ""
            if pre:
                r["DX"], r["dx_source"] = pre[0], "OPD_EARLIER_VISIT"
            else:
                r["DX"] = {"PHACO": "CATARACT", "TRAB": "GLAUCOMA", "PPV": "VITREORETINAL DISEASE"}[fam_kw] + f" {eye}".rstrip()
                r["dx_source"] = "DERIVED_FROM_PROCEDURE"
        reps.append(r)
    return pd.DataFrame(reps)


# ----------------------------------------------------------------------------- synthetic identity
SURNAMES = ("Abad Abella Acosta Agbayani Alcantara Almario Alvarez Amante Andaya Angeles Antonio Aquino Arcilla "
            "Arellano Atienza Bacani Bagtas Balagtas Baluyot Barrientos Bautista Belmonte Benitez Bernal Buenaventura "
            "Bustamante Cabrera Cajucom Calderon Camacho Canlas Capistrano Carandang Carpio Castillo Castro Catacutan "
            "Cayabyab Concepcion Cortez Cruz Cuevas Dacanay Dalisay Datu David Delos Reyes De Guzman De Leon Del Mundo "
            "Dimaculangan Dizon Domingo Dumlao Ebreo Enriquez Esguerra Espiritu Estrada Evangelio Fajardo Feliciano "
            "Fernando Flores Francisco Gabriel Galang Gamboa Garcia Gatchalian Gomez Gonzaga Gregorio Guevarra "
            "Gutierrez Hernandez Ignacio Ilagan Javier Jimenez Labrador Lacson Lagman Lapid Laurel Lazaro Legaspi "
            "Lim Llamas Lopez Lucero Mabini Macaraeg Magbanua Magsaysay Malonzo Manalo Manansala Mangubat Marquez "
            "Matias Medina Mendoza Mercado Miranda Montemayor Morales Nacpil Natividad Navarro Nepomuceno Nicolas "
            "Ocampo Olivares Ong Ordoñez Pacheco Padilla Pagdanganan Palma Panganiban Pascual Pasion Perez Pineda "
            "Ponce Quiambao Quiazon Quijano Quintos Ramirez Ramos Regalado Reyes Rivera Robles Rodriguez Roque Rosales "
            "Sablan Salazar Salvador Samonte Santiago Santos Sarmiento Serrano Sison Soriano Sta. Maria Suarez Tabora "
            "Tagle Tamayo Tan Tolentino Torres Tuazon Umali Valdez Valencia Velasco Venturina Villanueva Villareal "
            "Yambao Ylagan Zamora Zaragoza").replace("Delos Reyes", "Delos_Reyes").replace("De Guzman", "De_Guzman") \
    .replace("De Leon", "De_Leon").replace("Del Mundo", "Del_Mundo").replace("Sta. Maria", "Sta._Maria").split()
SURNAMES = [s.replace("_", " ") for s in SURNAMES]
FIRST_F = ("Adelaida Agnes Alma Amelia Analyn Angelita Aurora Belen Carmelita Celia Cecilia Concepcion Corazon "
           "Cristina Dolores Edna Elena Elvira Emelita Erlinda Estrella Evangeline Felicidad Flordeliza Gloria "
           "Imelda Jocelyn Josefina Leonora Leticia Lilia Lourdes Luzviminda Ma. Teresa Marilou Marites Maricel "
           "Merlinda Milagros Myrna Nenita Norma Ofelia Perla Remedios Rosalinda Rosario Teresita Virginia Wilma "
           "Zenaida Rowena Shirley Daisy Jennifer Rhodora Liza Grace Ana Marie Joy").replace("Ma. Teresa", "Ma._Teresa") \
    .replace("Ana Marie", "Ana_Marie").split()
FIRST_M = ("Alberto Alfredo Andres Antonio Arnel Arturo Benjamin Bernardo Carlos Cesar Danilo Dante Domingo Eduardo "
           "Efren Emmanuel Ernesto Feliciano Fernando Florencio Gerardo Gregorio Herminio Isagani Jaime Joel Jose "
           "Leonardo Lorenzo Manuel Marcelo Mario Nestor Noel Orlando Pablo Pedro Ramon Renato Reynaldo Ricardo "
           "Roberto Rodolfo Rogelio Romeo Ronaldo Rolando Rommel Sergio Teodoro Virgilio Wilfredo Edgardo Jun Mark "
           "Ariel Rey Allan Jonathan").split()
FIRST_F = [s.replace("_", " ") for s in FIRST_F]
MOBILE_PREFIX = ["0905", "0906", "0915", "0916", "0917", "0926", "0927", "0935", "0936", "0945", "0955", "0956",
                 "0961", "0965", "0966", "0975", "0977", "0995", "0997", "0908", "0909", "0912", "0918", "0919",
                 "0920", "0921", "0928", "0929", "0939", "0947", "0949", "0951", "0961", "0970", "0981", "0985",
                 "0991", "0992", "0993", "0994"]


# ----------------------------------------------------------------------------- helpers
def money(x: float, step: int = 50) -> int:
    return int(max(0, round(x / step) * step))


def pick(seq):
    return seq[rng.randrange(len(seq))]


def clean_str(s):
    return s.strip() if isinstance(s, str) else s


def num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(r"[,₱\s]", "", regex=True).str.split(";").str[0], errors="coerce")


def bootstrap(pool: pd.Series, normalize: dict | None = None):
    vals = [clean_str(v) for v in pool.dropna().tolist()]
    v = pick(vals) if vals else None
    return normalize.get(v, v) if normalize else v


RES_NORM = {"Owned": "Owner", "Renting": "Renter", "Common-Law": "Common-law partner"}
PROC_SHORT = {"PHACO": "cataract surgery (phacoemulsification)", "PPV": "vitrectomy", "TRAB": "trabeculectomy",
              "PTERYG": "pterygium excision", "AVASTIN": "anti-VEGF injection", "YAG": "Nd:YAG capsulotomy",
              "PRP": "PRP laser", "FLT": "focal laser", "LI": "laser iridotomy"}
PLAIN = {"PHACO": "cataract", "PPV": "retinal / vitreous", "TRAB": "glaucoma", "PTERYG": "pterygium",
         "AVASTIN": "retinal (anti-VEGF)", "YAG": "posterior capsule", "PRP": "diabetic retinal laser",
         "FLT": "macular laser", "LI": "angle-closure laser"}


def severity(dx: str, fam: str) -> str:
    d = dx.upper()
    if re.search(r"MATURE(?! *IMMATURE)|HIGH RISK|DETACHMENT|HEMORRHAGE|NEOVASCULAR|ADVANCED|ABSOLUTE|MACULAR HOLE", d) \
            and "IMMATURE" not in d:
        return "Severe"
    if fam in {"PPV", "TRAB"} or re.search(r"PROLIFERATIVE|GLAUCOMA|MACULAR EDEMA|OCCLUSION", d):
        return "Severe" if rng.random() < 0.6 else "Moderate"
    if fam in {"YAG", "LI", "FLT"}:
        return "Mild" if rng.random() < 0.4 else "Moderate"
    return "Moderate" if rng.random() < 0.75 else "Severe"


# ----------------------------------------------------------------------------- narrative banks
def narratives(p: dict, outcome: str, status: str) -> dict:
    sx = "female" if p["sex"] == "F" else "male"
    who = f"{p['age']}-year-old {sx} from {p['address']}"
    ill = PLAIN[p["fam"]]
    eye = EYE.get(p["laterality"] or "", "the affected eye").lower()
    inc, hh = p["income"], p["household_size"]
    pc = inc / hh if hh else inc
    occ = (p["occupation"] or "no stated occupation").lower()
    if occ in ("unemployed", "housewife", "non-pensioner", "no stated occupation"):
        occ = "irregular support from relatives"
    elif occ.startswith("student"):
        occ = "the parents' earnings"
    elif occ.startswith("retired") or occ.startswith("pensioner"):
        occ = "a small pension"
    else:
        occ = f"work as {occ}"
    if outcome == "ELIGIBLE":
        cs = pick([
            f"{who} seen at OPD for {ill} management of the {eye}. Household of {hh} relies on {occ}, about PHP {inc:,}/month; cannot shoulder the procedure quotation without assistance.",
            f"{who}; diagnosed with {p['dx_short']}. Family income (~PHP {inc:,}) is shared by {hh} members, below the subsistence level after rent, food and maintenance medicines.",
            f"Patient is a {who} with {ill} disease needing {p['proc_short']}. Income comes from {occ} and is irregular; household spending regularly exceeds income.",
            f"{who}. Vision loss in the {eye} has reduced the patient's capacity to work. {hh}-member household with limited and irregular income; requests charity support for the procedure.",
        ])
        ir = pick([
            "Patient and companion interviewed; confirmed no regular wage earner and no savings set aside for the operation.",
            "Interview done with patient; reports borrowing for daily needs and maintenance medicines; no HMO or company coverage.",
            "Interviewed with family member; household income covers food and utilities only; agreed to submit barangay indigency.",
            "Intake interview completed; patient verbalized inability to pay the quoted amount; supporting documents reviewed.",
        ])
        sea = pick([f"Per-capita income ~PHP {pc:,.0f}/month, below the PSA NCR poverty threshold (PHP 3,142.58). Assessed as indigent.",
                    f"Expenses exceed income; per-capita income ~PHP {pc:,.0f}. Family qualifies for charity subsidy.",
                    f"Low and irregular income with {hh} dependents in the household; assessed as financially incapable."])
        note = {"MAX": "Recommending maximum charity subsidy covering the procedure quotation.",
                "FIRST-TIME": f"Recommending approval of PHP {p['approved']:,} first-time financial assistance.",
                "APPROVED": f"Approved assistance of PHP {p['approved']:,} for the scheduled procedure."}[status]
        find = pick([f"Indigent household; {ill} case eligible for charity assistance.",
                     f"Financially incapable patient needing timely {ill} treatment; eligible.",
                     f"Meets charity criteria: low per-capita income and high expense burden."])
    elif outcome == "INELIGIBLE":
        cs = pick([
            f"{who} seen for {ill} treatment of the {eye}. Household of {hh} has a stable income of about PHP {inc:,}/month ({occ}).",
            f"{who}; diagnosed with {p['dx_short']}. Family has regular earnings (~PHP {inc:,}/month) and capacity to settle the quotation in installments.",
            f"Patient is a {who} requesting assistance for {p['proc_short']}. Household income is above charity ceilings; owns residence.",
        ])
        ir = pick([
            "Interview done; patient declared regular employment income and willingness to pay in installments.",
            "Interviewed with spouse; family has steady income and can settle the bill with a promissory arrangement.",
            "Intake interview completed; income documents show capacity above charity thresholds.",
        ])
        sea = pick([f"Per-capita income ~PHP {pc:,.0f}/month, well above the poverty threshold. Not qualified for charity.",
                    f"Stable formal income; household capacity exceeds charity ceiling (per capita ~PHP {pc:,.0f}).",
                    f"Income sufficient to cover treatment cost; does not meet indigency criteria."])
        note = {"DISAPPROVED": "Request disapproved; income exceeds charity ceiling. Advised regular payment scheme.",
                "PROMISSORY": "Promissory note signed; patient committed to settle charges in installments."}[status]
        find = pick(["Financially capable household; not eligible for charity grant.",
                     "Income and assets above threshold; referred to payment arrangement.",
                     "Does not meet indigency criteria."])
    else:  # PENDING
        cs = pick([
            f"{who} with {p['dx_short']}; needs {p['proc_short']}. Initial intake done; financial profile to be verified.",
            f"{who} referred for charity assessment for {ill} treatment of the {eye}. Awaiting complete supporting documents.",
            f"{who}. Application for assistance received; socioeconomic verification ongoing.",
        ])
        ir = pick(["Intake interview completed. Awaiting barangay certificate of indigency and updated social case study.",
                   "Initial interview done; patient to return with proof of income and valid ID.",
                   "Interview scheduled; companion submitted quotation only. Documents incomplete."])
        sea = pick(["Final assessment pending receipt of complete barangay documentation.",
                    "Socioeconomic status to be determined upon verification of income documents.",
                    "Assessment deferred pending home visit / collateral verification."])
        note = pick(["Case pending review pending submission of updated certificate of indigency.",
                     "Awaiting MSW evaluation and final quotation from billing.",
                     "For deliberation once supporting documents are complete."])
        find = pick(["Supporting documentation pending verification.",
                     "Eligibility cannot yet be determined; documents incomplete.",
                     "Pending social worker evaluation."])
    return dict(case_study_narrative=cs, interview_responses=ir, social_economic_assessment=sea,
                assessment_notes=note, relevant_social_worker_findings=find)


OTHER_SUPPORT = {
    "ELIGIBLE": ["Occasional help from children", "Social pension (PHP 1,000/mo)", "Remittance from sibling, irregular",
                 "Barangay assistance; church donations", "Daughter's part-time earnings", "None declared",
                 "4Ps cash grant", "Assistance from relatives in the province"],
    "INELIGIBLE": ["Spouse's regular salary", "Rental income from property", "Business income (sari-sari / eatery)",
                   "Pension and child's salary", "OFW remittance (regular)", "Company HMO partial coverage"],
}
OCC = {
    "ELIGIBLE": ["Unemployed", "Housewife", "Non-pensioner", "Vendor", "Tricycle Driver", "Laundrywoman",
                 "Construction Worker", "Jeepney Driver", "Barangay Tanod", "Sari-Sari Store Helper", "Retired",
                 "Farmer", "Fisherman", "Carpenter", "Kasambahay"],
    "INELIGIBLE": ["Government Employee", "Teacher", "Nurse", "Office Clerk", "Store Owner", "Bank Teller",
                   "Engineer", "Call Center Agent", "Seaman (on leave)", "Businessman", "Accountant",
                   "Pensioner (SSS/GSIS)", "Police Officer", "IT Specialist"],
}


# ----------------------------------------------------------------------------- main
def build_rows(sample, outcomes, elig_status, inel_status, pend_skeleton, auth, cols,
               taken_names, taken_phones, used_ids, month_start: int = 50) -> list[dict]:
    """Build one charity row per OPD representative visit (sample row i gets outcomes[i])."""
    month_counter: dict[str, int] = {}

    a_el, a_in = auth[auth.eligibility == "ELIGIBLE"], auth[auth.eligibility == "INELIGIBLE"]
    rows = []
    counters = {"ELIGIBLE": 0, "INELIGIBLE": 0, "PENDING": 0}
    for i, r in sample.iterrows():
        outcome = outcomes[i]
        k = counters[outcome]; counters[outcome] += 1
        status = {"ELIGIBLE": lambda: elig_status[k], "INELIGIBLE": lambda: inel_status[k],
                  "PENDING": lambda: "PENDING"}[outcome]()
        ref_pool = a_el if outcome == "ELIGIBLE" else a_in if outcome == "INELIGIBLE" else (a_el if rng.random() < .6 else a_in)

        # ---- real OPD fields
        age, sex = int(r["age"]), r["sex"]
        code = r["code"]
        fam = proc_name = ttype = None
        for pat, name, f, t in PROC_MAP:
            if re.search(pat, code):
                proc_name, fam, ttype = name, f, t
                break
        lat = laterality(code, r["DX"])
        procedure = proc_name + (f", {EYE[lat]}" if lat else "")
        if r["is_planned"]:
            procedure = procedure  # planned procedure (from "FOR <PROC>" remark)
        dx = expand_dx(r["DX"])
        ap_raw = re.sub(r"\s+", " ", str(r["AP"] or "").upper().strip())
        m = re.match(r"(DR\.?\s*[A-Z]+)\s*/\s*([A-Z .]+)$", ap_raw)
        ap_cons = (m.group(1).replace("DR.", "DR. ").replace("  ", " ") if m else ap_raw or None)
        doctor = f"Dr. {m.group(2).strip().title()}" if m else None
        ctype = {"OLD": "Old", "NEW": "New"}.get(str(r["OLD/NEW"]).strip().upper())
        address = coarsen_address(r["ADDRESS"])
        reg = r["visit_date"]
        fu = r["next_visit"] if isinstance(r["next_visit"], datetime) and not pd.isna(r["next_visit"]) else None
        refsrc = str(r.get("REFERRED BY") or "").upper()
        referred = next((v for k2, v in FACILITY.items() if k2 in refsrc), None)
        if referred is None:
            referred = "Walk-in" if ctype == "New" else "DR. REF"

        # ---- synthetic identity
        while True:
            sur = pick(SURNAMES); first = pick(FIRST_F if sex == "F" else FIRST_M); mid = pick(SURNAMES)
            if mid != sur and norm_key(f"{sur}, {first}") not in taken_names:
                taken_names.add(norm_key(f"{sur}, {first}")); break
        while True:
            ph = pick(MOBILE_PREFIX) + f"{rng.randrange(10**7):07d}"
            if ph[-10:] not in taken_phones:
                taken_phones.add(ph[-10:]); break
        contact = f"{ph[:4]} {ph[4:7]} {ph[7:]}"
        bday = reg - timedelta(days=int(age * 365.25 + rng.randrange(1, 360)))
        mmyy = reg.strftime("%m%y")
        n = month_counter.get(mmyy, month_start)
        while True:
            n += 1
            cid = f"MSW_FA_{mmyy}-{n:02d}"
            if cid not in used_ids:
                used_ids.add(cid); month_counter[mmyy] = n; break

        # ---- socioeconomic profile
        if outcome == "ELIGIBLE" or (outcome == "PENDING" and rng.random() < 0.6):
            hh = int(np.clip(round(nrng.normal(4.2, 1.6)), 1, 10))
            pc_target = float(np.clip(nrng.lognormal(np.log(2300), 0.55), 300, POVERTY_PC * 1.5))
            income = money(pc_target * hh, 100) if rng.random() > 0.06 else 0
            expense = money(income * nrng.uniform(1.15, 1.9) + nrng.uniform(1500, 5000), 100)
            utility = money(nrng.uniform(350, 2600), 10)
            emp = rng.choices(["Unemployed", "Self-Employed", "Employed", "Retired", "Pensioner"], [62, 14, 12, 7, 5])[0]
            occ = pick(OCC["ELIGIBLE"]) if emp != "Unemployed" or rng.random() < .3 else "Unemployed"
            if emp in ("Retired", "Pensioner"):
                occ = "Retired" if emp == "Retired" else "Pensioner (Social Pension)"
            res = rng.choices(["Renter", "Owner", "Informal Settler", "Rent-free", "Living with relatives"], [35, 25, 15, 15, 10])[0]
            house = rng.choices(["Wood / Light Materials", "Semi-concrete", "Concrete"], [40, 40, 20])[0]
            educ = rng.choices(["Elementary Level", "Elementary Graduate", "High School Level", "High School Graduate",
                                "Vocational", "College Level"], [12, 18, 20, 30, 10, 10])[0]
            prof = "low"
        else:
            hh = int(np.clip(round(nrng.normal(3.6, 1.1)), 1, 7))
            pc_target = nrng.uniform(POVERTY_PC * 1.9, POVERTY_PC * 4.0)
            income = money(max(pc_target * hh, 18000), 500)
            expense = money(income * nrng.uniform(0.45, 0.85), 100)
            utility = money(nrng.uniform(2200, 6500), 10)
            emp = rng.choices(["Employed", "Self-Employed", "Pensioner"], [55, 38, 7])[0]
            occ = pick(OCC["INELIGIBLE"])
            if emp == "Pensioner":
                occ = "Pensioner (SSS/GSIS)"
            res = rng.choices(["Owner", "Renter", "Mortgaged", "Rent-free"], [70, 15, 10, 5])[0]
            house = rng.choices(["Concrete", "Semi-concrete"], [85, 15])[0]
            educ = rng.choices(["High School Graduate", "Vocational", "College Level", "College Graduate"], [20, 10, 15, 55])[0]
            prof = "high"
        dep = int(np.clip(hh - 1 - rng.choice([0, 0, 1]), 0, hh - 1)) if hh > 1 else 0
        marital = bootstrap(ref_pool.marital_status, RES_NORM) or "Married"
        if age >= 60:
            sector = rng.choices(["Senior Citizen", "Senior Citizen; PWD", None], [70, 10, 20])[0]
        else:
            sector = rng.choices(["PWD", "Informal Economy", "4Ps Beneficiary", "Indigent", None],
                                 [15, 15, 10, 10, 50] if prof == "low" else [5, 0, 0, 0, 95])[0]
        disab = "Visual Disability" if sector and "PWD" in sector else rng.choice(["No", "No", "Yes"] if prof == "low" else ["No"])
        if age < 18:  # minor patient: household income/occupation fields describe a dependent child of the earners
            marital, emp, occ = "Single", "Student", "Student (minor; parent/guardian is the earner)"
            educ = "Elementary Level" if age < 12 else "High School Level"
            sector = None if sector != "PWD" else sector
        elif age <= 22:
            marital = "Single" if rng.random() < 0.85 else marital
            if educ == "College Graduate":
                educ = "College Level"

        # ---- quotation & assistance
        parts, lo, hi, step = COST[fam]
        total = money(nrng.uniform(lo, hi), step)
        qpart = pick(parts)
        if ";" in qpart and rng.random() < 0.6:
            a1 = money(total * nrng.uniform(0.45, 0.75), 500)
            qamt, qrem = f"{a1:,}; {total - a1:,}", f"{qpart.split(';')[0].strip()}: {a1:,.2f}; {qpart.split(';')[1].strip()}: {total - a1:,.2f}"
        else:
            qamt, qrem = f"{total:,}", None
        assist_type = rng.choices(["FIRST ASSISTANCE", "SECOND ASSISTANCE", "THIRD ASSISTANCE"],
                                  [88, 10, 2] if ctype != "New" else [97, 3, 0])[0]
        approved = existing = outstanding = remaining = None
        if status == "MAX":
            approved, remaining, qrem = total, 0, qrem or "APPROVED FOR MAXIMUM CHARITY SUBSIDY COVERING PROCEDURE CHARGES"
        elif status in ("FIRST-TIME", "APPROVED"):
            approved = min(total, money(total * nrng.uniform(0.4, 0.9), 500) or total)
            remaining = total - approved
            qrem = qrem or rng.choice(["C/O OFPHIL", "DISCOUNTED AMOUNT FOR SC/PWD", None])
        elif status == "PROMISSORY":
            outstanding = remaining = total
            qrem = "PROMISSORY NOTE SIGNED; PATIENT COMMITTED TO DIRECT SETTLEMENT OF CHARGES"
        elif status == "DISAPPROVED":
            remaining = total
            qrem = rng.choice(["NOT QUALIFIED FOR CHARITY; INCOME ABOVE CEILING", "REGULAR PAYMENT ADVISED"])
        else:  # PENDING
            outstanding = remaining = total
            qrem = rng.choice(["APPLICATION UNDER SOCIAL WORKER EVALUATION; PENDING COMPLETE BARANGAY INDIGENCY ENDORSEMENT.",
                               "AWAITING MSW REVIEW AND FINAL QUOTATION FROM BILLING.",
                               "PENDING SUBMISSION OF PROOF OF INCOME AND VALID ID.", None])
        if assist_type != "FIRST ASSISTANCE" and outcome == "ELIGIBLE":
            existing = money(nrng.uniform(2000, 8000), 500)

        # ---- documents: bootstrap a full document-presence vector from an AUTHENTIC row of the same outcome
        donor = ref_pool.sample(1, random_state=int(nrng.integers(1e9))).iloc[0]
        docs = {d: (donor[d] if isinstance(donor[d], str) else ("Absent" if rng.random() < .7 else None)) for d in SUPPORT_DOCS}
        med = "Present" if outcome != "PENDING" or rng.random() < .3 else "Absent"
        if outcome == "ELIGIBLE":
            docs["certificate_of_indigency"] = "Present" if rng.random() < .85 else docs["certificate_of_indigency"]
            docs["payslip_document"] = "Absent"
        elif outcome == "INELIGIBLE":
            if rng.random() < .55:
                docs["proof_of_income_employment"] = "Present"
            docs["certificate_of_indigency"] = "Absent" if rng.random() < .8 else docs["certificate_of_indigency"]
        else:
            for d in ("certificate_of_indigency", "proof_of_income_employment", "government_id"):
                if rng.random() < .7:
                    docs[d] = "Absent"
        other_cert = None
        if sector and "Senior" in sector and rng.random() < .5:
            other_cert = "Senior Citizen Identification Card"
        elif sector and "PWD" in sector and rng.random() < .5:
            other_cert = "PWD ID"
        phil_no = None
        if docs["philhealth_document"] == "Present" or rng.random() < .15:
            phil_no = f"{rng.choice(['01','02','03','08','11','12','19'])}-{rng.randrange(10**9):09d}-{rng.randrange(10)}"

        rating = {"ELIGIBLE": lambda: rng.choices(["POOREST", "POOR", "NEEDY", "INDIGENT", "SPECIAL CASE", None], [26, 15, 12, 5, 7, 35])[0],
                  "INELIGIBLE": lambda: rng.choices([None, "NOT QUALIFIED", "CATEGORY C"], [80, 12, 8])[0],
                  "PENDING": lambda: rng.choice(["PENDING EVALUATION", "UNDER EVALUATION", "PENDING"])}[outcome]()

        p = dict(sex=sex, age=age, address=address or "Metro Manila", fam=fam, laterality=lat, income=income,
                 household_size=hh, occupation=occ, dx_short=re.sub(r"\b(od|os|ou)\b",lambda m: m.group(1).upper(), dx.split(",")[0].lower()), proc_short=PROC_SHORT[fam],
                 approved=approved or 0)
        text = narratives(p, outcome, status)

        row = {c: None for c in cols}
        row.update(
            charity_patient_no=cid, surname=sur.upper(), first_name=first.upper(), middle_name=mid.upper(), age=age, sex=sex,
            marital_status=marital, contact_no=contact, address=address, birthday=fmt(bday),
            number_of_dependents=dep, monthly_family_income=income, monthly_household_obligations_expenses=expense,
            employment_status=emp, occupation=occ, household_size=hh, residence_status=res,
            educational_attainment=educ, sectoral_membership=sector, housing_condition=house,
            monthly_utility_expenses=utility, diagnosis=dx, diagnosis_severity=severity(dx, fam), procedure=procedure,
            type_of_treatment_surgery=ttype, doctor=doctor, ap_consultant=ap_cons, laterality=lat,
            patient_clinical_type=ctype, disability_status=disab, cost_of_treatment=total,
            estimated_treatment_expenses=total, follow_up_date=fmt(fu),
            medical_abstract_or_certificate=med, medical_record_diagnosis_treatment_plan=med,
            assistance_type=assist_type, quotation_particular=qpart, quotation_amount=qamt, quotation_remarks=qrem,
            total_amount=total, approved_financial_assistance=approved, existing_financial_assistance=existing,
            outstanding_medical_bills=outstanding,
            other_sources_of_financial_support=pick(OTHER_SUPPORT["ELIGIBLE" if prof == "low" else "INELIGIBLE"]),
            remaining_medical_expenses=remaining, social_worker_assessment_rating=rating, referred_by=referred,
            other_eligibility_certifications=other_cert, philhealth_no=phil_no,
            date_registered=fmt(reg), date_available=fmt(reg + timedelta(days=rng.randint(5, 21))),
            status=status, eligibility=outcome, data_source=SOURCE_TAG, **docs, **text,
        )
        if outcome == "PENDING" and k in pend_skeleton:
            # quotation-only PENDING skeleton, as in original_dataset.csv rows 46-49: clinical + quotation fields only
            keep = {"charity_patient_no", "surname", "first_name", "middle_name", "age", "sex", "contact_no", "address",
                    "birthday", "diagnosis", "procedure", "ap_consultant", "cost_of_treatment",
                    "estimated_treatment_expenses", "assistance_type", "quotation_particular", "quotation_amount",
                    "quotation_remarks", "total_amount", "date_registered", "status", "eligibility", "data_source",
                    "laterality", "patient_clinical_type", "doctor", "type_of_treatment_surgery", "follow_up_date"}
            row = {c: (v if c in keep else None) for c, v in row.items()}
            row["quotation_remarks"] = None
        # consistent document totals
        present = [d for d in SUPPORT_DOCS if row[d] == "Present"]
        any_doc = any(row[d] is not None for d in SUPPORT_DOCS)
        row["total_supporting_documents"] = len(present) if any_doc else None
        row["document_category_diversity"] = (sum(any(row[d] == "Present" for d in ds) for ds in DOC_CATEGORIES.values())
                                              if any_doc else None)
        rows.append(row)
    return rows


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT.name} already exists; refusing to overwrite.")
    base = pd.read_csv(CHARITY, dtype=str, keep_default_na=False, na_values=[""])
    cols = list(base.columns)
    assert len(base) == 1000 and len(cols) == 71
    auth = pd.read_csv(CHARITY)
    auth = auth[auth.data_source == "AUTHENTIC"]

    # exclude OPD patients already in charity-patient (exact "SURNAME, FIRST" match and surname+first-token match)
    ck = set(norm_key(f"{s}, {f}") for s, f in zip(base.surname.fillna(""), base.first_name.fillna("")))
    ck2 = {k.split(",")[0] + "|" + (k.split(",")[1].split() or [""])[0] for k in ck if "," in k}
    opd = load_opd()
    keys = set(opd.key)
    excl = {k for k in keys if k in ck or (k.split(",")[0] + "|" + ((k.split(",")[1].split() or [""])[0] if "," in k else "")) in ck2}
    reps = representative_visits(opd, excl)
    sample = reps.sample(n=3 * N_PER_CLASS, random_state=SEED).reset_index(drop=True)

    outcomes = ["ELIGIBLE"] * N_PER_CLASS + ["INELIGIBLE"] * N_PER_CLASS + ["PENDING"] * N_PER_CLASS
    rng.shuffle(outcomes)
    elig_status = ["FIRST-TIME"] * 85 + ["MAX"] * 41 + ["APPROVED"] * 4
    inel_status = ["DISAPPROVED"] * 70 + ["PROMISSORY"] * 60
    rng.shuffle(elig_status), rng.shuffle(inel_status)
    pend_skeleton = set(rng.sample(range(N_PER_CLASS), 35))  # quotation-only PENDING rows (original_dataset style)

    taken_names = keys | ck
    taken_phones = set(re.sub(r"\D", "", str(x))[-10:] for x in opd["CONTACT NO."].dropna()) | \
        set(re.sub(r"\D", "", str(x))[-10:] for x in base.contact_no.dropna())
    used_ids = set(base.charity_patient_no.dropna())
    rows = build_rows(sample, outcomes, elig_status, inel_status, pend_skeleton, auth, cols,
                      taken_names, taken_phones, used_ids)

    new = pd.DataFrame(rows, columns=cols)
    for c in ["age", "number_of_dependents", "household_size", "total_supporting_documents", "document_category_diversity",
              "monthly_family_income", "monthly_household_obligations_expenses", "monthly_utility_expenses",
              "cost_of_treatment", "estimated_treatment_expenses", "total_amount", "approved_financial_assistance",
              "existing_financial_assistance", "outstanding_medical_bills", "remaining_medical_expenses"]:
        new[c] = new[c].map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else str(int(v)))
    new = new.astype(object).where(new.notna(), None)

    out = pd.concat([base, new], ignore_index=True)
    out.to_csv(OUT, index=False, encoding="utf-8")

    # ---- verification
    chk = pd.read_csv(OUT, dtype=str, keep_default_na=False, na_values=[""])
    orig_same = chk.iloc[:1000].fillna("<NA>").equals(base.fillna("<NA>"))
    added = chk.iloc[1000:]
    opd_names = set(opd.key); opd_phones = set(re.sub(r"\D", "", str(x))[-10:] for x in opd["CONTACT NO."].dropna())
    name_leak = sum(norm_key(f"{s}, {f}") in opd_names for s, f in zip(added.surname, added.first_name))
    phone_leak = sum(re.sub(r"\D", "", str(x))[-10:] in opd_phones for x in added.contact_no.dropna())
    int_ok = all(added[c].dropna().str.fullmatch(r"\d+").all() for c in ["household_size", "number_of_dependents",
                                                                          "total_supporting_documents", "document_category_diversity"])
    print("=" * 70)
    print(f"total rows                         {len(chk)}  (original {len(base)} + added {len(added)})")
    print(f"columns                            {chk.shape[1]}")
    print(f"original 1,000 rows unchanged      {orig_same}")
    print("eligibility (added)               ", added.eligibility.value_counts().to_dict())
    print("eligibility (all)                 ", chk.eligibility.value_counts().to_dict())
    print("status (added)                    ", added.status.value_counts().to_dict())
    print("status (all)                      ", chk.status.value_counts().to_dict())
    print("data_source (all)                 ", chk.data_source.value_counts().to_dict())
    print(f"unique charity_patient_no (added)  {added.charity_patient_no.nunique()} / {len(added)}")
    print(f"added IDs colliding with original  {len(set(added.charity_patient_no) & set(base.charity_patient_no))}")
    print(f"exact duplicate rows (added)       {added.duplicated().sum()}")
    print(f"exact duplicate rows (added, excluding ID) {added.drop(columns='charity_patient_no').duplicated().sum()}")
    print(f"integer household/dependents/docs  {int_ok}")
    print(f"OPD real names in output           {name_leak}")
    print(f"OPD real phone numbers in output   {phone_leak}")
    print(f"OPD patients overlapping charity (excluded) {len(excl)}; eligible OPD candidates {len(reps)}")
    print("diagnosis provenance (added)      ", sample["dx_source"].value_counts().to_dict())


if __name__ == "__main__":
    main()
