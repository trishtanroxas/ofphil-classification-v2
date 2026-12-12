"""Rule-based answer-type check for interview relevance (English / Filipino / Taglish).

Each intake question expects a certain kind of answer: an amount for income/expenses/bills/cost, a count for
household size/dependents, a side (kanan/kaliwa/right/left) for laterality, etc. This module
  1. infers the question category from the question text (no category label needed at inference), and
  2. reports whether the answer contains a cue of the expected type, and whether it instead contains a
     specific cue of a different type (e.g. "kaliwang mata" given to an income question).
The cue lists were written from the TRAIN split's questions/answers only. Deterministic and explainable.
"""
from __future__ import annotations

import re

_W = r"(?<![a-z0-9])"   # word start
_E = r"(?![a-z0-9])"    # word end


def _rx(words: str) -> re.Pattern:
    return re.compile(_W + "(?:" + words + ")" + _E, re.I)


NUM_WORDS = ("isa|isang|dalawa|dalawang|tatlo|tatlong|apat|apat na|lima|limang|anim|anim na|pito|pitong|walo|walong|"
             "siyam|siyam na|sampu|sampung|labing[- ]?\\w+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve")
CUES = {
    "MONEY": re.compile(r"₱|" + _W + r"(?:php|peso|pesos|piso|libo|libong|thousand|hundred|daan|sandaan|k)" + _E +
                        r"|\d[\d,\.]*\s*k" + _E + r"|\d{1,3},\d{3}|" + _W + r"\d{3,}" + _E, re.I),
    "NO_INCOME": re.compile(r"(?:wala|walang)\s+(?:po\s+)?(?:kita|kinikita|income|sahod|trabaho)|no income|nothing comes in", re.I),
    "COUNT": re.compile(_W + r"\d{1,2}" + _E + "|" + _W + "(?:" + NUM_WORDS + r"|mag-?isa|alone|just me|ako lang|kami lang|"
                        r"anak|apo|kids|children|grandchild\w*|members?|people|persons?|dependents?|umaasa|sinusuportahan|"
                        r"naka-?depend|wala po(?:ng)? umaasa|none)" + _E, re.I),
    "EMPLOY": _rx(r"trabaho|nagtatrabaho|work\w*|job|employ\w*|unemploy\w*|retir\w*|nagretiro|pension\w*|vendor|tinda\w*|"
                  r"tindera|nagtitinda|driver|negosyo|business|sideline|raket|laundry|labandera|construction|kargador|"
                  r"farmer|magsasaka|mangingisda|housewife|maybahay|self-employed|freelance\w*|contractual|part-time|"
                  r"estudyante|student|caregiver|helper|kasambahay|guard|sweldo|sahod|on-?call|seasonal|kontrata\w*"),
    "HOUSING": _rx(r"own|owned|sarili|sariling|rent\w*|renta\w*|upa|nangungupahan|inuupahan|uupahan|nakikitira|libre|"
                   r"mortgage\w*|hulog|inherited|minana|squat\w*|informal settler\w*|boarding|caretaker|bantay|"
                   r"pag-?aari|amortization|amortisasyon|kamag-?anak|relatives?"),
    "EYE_SIDE": _rx(r"kanan|kanang|kaliwa|kaliwang|right|left|both|parehong|pareho|magkabila|magkabilang|od|os|ou"),
    "PROCEDURE": _rx(r"surgery|opera\w*|operasyon|operation|procedure|cataract|katarata|glaucoma|laser|injection|"
                     r"iniksyon|vitrectomy|lens|retina|pterygium|consult\w*|konsulta|check-?up|eye ?drops|patak|"
                     r"tanggalin|treatment|admission|outpatient|confine\w*|observation|obserbasyon"),
    "UTILITY": _rx(r"kuryente|tubig|ilaw|meralco|maynilad|electric\w*|water|bills?|power"),
}
EXPECTED = {
    "monthly_family_income": ("MONEY", "NO_INCOME"),
    "monthly_household_expenses": ("MONEY",),
    "monthly_utility_expenses": ("MONEY", "UTILITY"),
    "cost_of_treatment": ("MONEY",),
    "household_size": ("COUNT",),
    "number_of_dependents": ("COUNT",),
    "employment_status": ("EMPLOY",),
    "housing_status": ("HOUSING",),
    "laterality": ("EYE_SIDE",),
    "medical_procedure": ("PROCEDURE",),
}
SPECIFIC = ("EMPLOY", "HOUSING", "EYE_SIDE", "PROCEDURE", "UTILITY", "MONEY")

# question-category inference, checked in this order
_Q = [
    ("monthly_utility_expenses", r"tubig|kuryente|ilaw|water|electric\w*|power|utilit\w*|meralco|\bbills\b"),
    ("cost_of_treatment", r"(?:magkano|how much|halaga|cost|quot\w*|estimate|magagastos|bayaran|tantiya).{0,60}(?:gamutan|treatment|"
                          r"operasyon|surgery|procedure|opera\w*|clinic|klinika|paggamot|papel)|(?:gamutan|treatment|surgery|operasyon|"
                          r"paggamot).{0,40}(?:magkano|how much|cost|halaga|estimate|quot\w*)|quot\w*|\bestimate\b|billing|tantiya ng gastusin"),
    ("number_of_dependents", r"umaasa|depend\w*|financial support|sinusuportahan|suportahan|tinutustusan|support|relying"),
    ("monthly_family_income", r"\bkita\b|kinikita|income|earn\w*|sahod|sweldo|pumapasok|take-?home|comes in"),
    ("monthly_household_expenses", r"gastos|gastusin|nagagastos|nauubos|expenses?|spend\w*|set aside|basic needs|living costs?|goes out|household needs"),
    ("laterality", r"\b(?:aling|which|ano pong|ano po ang affected)\s+(?:po\s+)?(?:mata|eyes?)\b(?!\s+(?:treatment|procedure))|\b(?:kanan|kaliwa|right|left),|saang (?:mata|eye)|\b(?:right|left) (?:or left )?eye|"
                   r"affected eye|eye is (?:listed|affected)"),
    ("employment_status", r"trabaho|\bwork\w*|employ\w*|hanapbuhay|\bjob\b|livelihood"),
    ("housing_status", r"pag-?aari|\bowned?\b|\brent\w*|tinitirhan|living arrangement|occupy\w*|paninirahan|kasunduan|tenure|housing|tirahan|kanino.{0,10}bahay|sariling bahay|\bupa\b"),
    ("household_size", r"\bilan\b|\bilang\b|how many|household count|household members|nakatira|share your|household size|"
                       r"number of people|sambahayan|tahanan|bilangin|persons in|members"),
    ("medical_procedure", r"procedure|operasyon|operation|surgery|pangangalaga|consultation|konsulta|ipinayo|planned|nakaplano|"
                          r"recommend\w*|inirekomenda|treatment|gamutan|paggamot|pamamaraan|pagsusuri|nireseta|advise|payo"),
]
_QRX = [(c, re.compile(p, re.I)) for c, p in _Q]


def infer_category(question: str) -> str | None:
    q = str(question or "")
    for cat, rx in _QRX:
        if rx.search(q):
            return cat
    return None


def answer_type_features(question: str, answer: str, category: str | None = None) -> dict:
    cat = category or infer_category(question)
    a = str(answer or "")
    found = {k for k, rx in CUES.items() if rx.search(a)}
    if cat is None:
        return {"category": None, "expected_cue": 1, "conflicting_cue": 0, "cues": sorted(found)}
    exp = set(EXPECTED[cat])
    has_exp = int(bool(found & exp))
    other = (found & set(SPECIFIC)) - exp
    # MONEY is "expected-adjacent" for employment (salary) and counts can appear in money answers: not conflicts
    if cat == "employment_status":
        other -= {"MONEY"}
    return {"category": cat, "expected_cue": has_exp, "conflicting_cue": int(bool(other) and not has_exp), "cues": sorted(found)}
