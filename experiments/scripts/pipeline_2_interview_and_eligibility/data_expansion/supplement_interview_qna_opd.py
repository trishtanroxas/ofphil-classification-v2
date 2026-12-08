"""
OFPHIL Pipeline 2: supplement interview-qna-dataset.csv (1,500 rows) with 540 OPD-grounded Q&A rows.

Inputs (read-only): interview-qna-dataset.csv, the OPD log (via expand_charity_patient_opd_1390.py helpers).
Output: interview-qna-dataset-supplemented.csv (original 1,500 rows unchanged, then 540 new rows).

Design
  * 54 new patient groups (SPT0001..SPT0054), 5 question categories each, PRE + POST per question -> 540 rows.
    Language assigned per row, exactly 180 English / 180 Filipino / 180 Taglish.
  * Clinical context (laterality, procedure family -> medical_procedure, cost range) comes from real OPD visits;
    socioeconomic values are synthetic, NCR-anchored (PSA 2023 poverty threshold PHP 3,142.58/capita/month).
  * Questions and answers are composed from hand-written EN / FIL / Taglish phrase banks (several independent slots:
    hedge, core, optional context sentence), not the SCENARIO_RULE templates of the original file. Hard negatives
    ("irrelevant") are (a) keyword-adjacent answers to a different sub-question on the same topic (who / where /
    when instead of how much / which), (b) answers to another category, (c) off-topic clinic talk.
  * Label columns follow the exact rules of the original file (relevance / completeness / consistency /
    cross-field / clarification, scoring_justification format).
  * label_source = SUPPLEMENTARY_SCENARIO_RULE, reference_scope = SUPPLEMENTARY_OPD_GROUNDED_SCENARIO,
    template_family prefixed "SUPP_", split assigned by patient_group_id.
"""
from __future__ import annotations

import importlib.util
import random
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / "interview-qna-dataset.csv"
OUT = ROOT / "interview-qna-dataset-supplemented.csv"
SEED = 20261209
N_GROUPS = 54
POVERTY_PC = 3142.583333
CATS = ["household_size", "number_of_dependents", "monthly_family_income", "monthly_household_expenses",
        "monthly_utility_expenses", "cost_of_treatment", "employment_status", "housing_status", "laterality",
        "medical_procedure"]
NUMERIC = CATS[:6]
CROSS = {"household_size": "number_of_dependents", "number_of_dependents": "household_size",
         "monthly_household_expenses": "monthly_utility_expenses", "monthly_utility_expenses": "monthly_household_expenses"}
LANGS = ["English", "Filipino", "Taglish"]

rng = random.Random(SEED)
nrng = np.random.default_rng(SEED)
pick = lambda seq: seq[rng.randrange(len(seq))]


def join_hedge(hedge: str, core: str) -> str:
    """'Hmm, ' + 'We are 4' -> 'Hmm, we are 4' (keep 'I', 'Dr.', currency and digits as they are)."""
    if hedge.endswith(", ") and core and not core.startswith(("I ", "I'm", "I've", "Dr", "₱"))             and not core[0].isdigit():
        core = core[0].lower() + core[1:]
    return hedge + core

spec = importlib.util.spec_from_file_location("opd1390", HERE / "expand_charity_patient_opd_1390.py")
opd_mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(opd_mod)

# ============================================================================ rendering helpers
FIL_NUM = ["wala", "isa", "dalawa", "tatlo", "apat", "lima", "anim", "pito", "walo", "siyam", "sampu"]


def peso(v: int, lang: str) -> str:
    r = rng.random()
    if v >= 1000 and v % 1000 == 0 and r < 0.25:
        k = v // 1000
        return {"English": f"{k} thousand pesos", "Filipino": f"{k} libong piso", "Taglish": f"{k}k"}[lang]
    if v >= 1000 and v % 500 == 0 and r < 0.4:
        return f"{v / 1000:g}k" if lang != "English" else f"about {v / 1000:g} thousand"
    return f"₱{v:,}"


def count(n: int, lang: str) -> str:
    if lang == "Filipino" and n <= 10 and rng.random() < 0.6:
        return FIL_NUM[n]
    return str(n)


EYE_TXT = {"English": {"OD": ["my right eye", "the right eye", "the right one"],
                       "OS": ["my left eye", "the left eye", "the left one"],
                       "OU": ["both eyes", "both of my eyes"]},
           "Filipino": {"OD": ["kanang mata", "sa kanan po"], "OS": ["kaliwang mata", "sa kaliwa po"],
                        "OU": ["parehong mata", "dalawang mata"]},
           "Taglish": {"OD": ["right eye", "yung right eye"], "OS": ["left eye", "yung left eye"],
                       "OU": ["both eyes", "parehong eyes"]}}
PROC_TXT = {
    "PHACO": {"English": "cataract operation", "Filipino": "operasyon sa katarata", "Taglish": "cataract surgery"},
    "PPV": {"English": "retina operation", "Filipino": "operasyon sa retina", "Taglish": "vitrectomy"},
    "TRAB": {"English": "glaucoma operation", "Filipino": "operasyon para sa glaucoma", "Taglish": "glaucoma surgery"},
    "PTERYG": {"English": "pterygium removal", "Filipino": "pagtanggal ng pterygium", "Taglish": "pterygium surgery"},
    "AVASTIN": {"English": "eye injection", "Filipino": "iniksyon sa mata", "Taglish": "injection sa mata"},
    "YAG": {"English": "laser for the clouded lens capsule", "Filipino": "laser sa mata", "Taglish": "YAG laser"},
    "PRP": {"English": "retina laser sessions", "Filipino": "laser sa retina", "Taglish": "laser sessions sa retina"},
    "FLT": {"English": "focal laser", "Filipino": "laser sa mata", "Taglish": "focal laser"},
    "LI": {"English": "laser iridotomy", "Filipino": "laser sa mata", "Taglish": "laser iridotomy"},
    "DIAG": {"English": "check-up and tests", "Filipino": "konsulta at mga test", "Taglish": "check-up at tests"},
}
DX_TXT = {"PHACO": {"English": "cataract", "Filipino": "katarata", "Taglish": "katarata"},
          "PPV": {"English": "bleeding inside the eye", "Filipino": "pagdurugo sa loob ng mata", "Taglish": "bleeding sa retina"},
          "TRAB": {"English": "glaucoma", "Filipino": "glaucoma", "Taglish": "glaucoma"},
          "PTERYG": {"English": "pterygium", "Filipino": "pterygium", "Taglish": "pterygium"},
          "AVASTIN": {"English": "swelling in the retina", "Filipino": "pamamaga sa retina", "Taglish": "macular edema"},
          "YAG": {"English": "clouding after my cataract surgery", "Filipino": "panlalabo ulit pagkatapos ng operasyon", "Taglish": "PCO daw"},
          "PRP": {"English": "diabetic damage to the retina", "Filipino": "diabetes sa mata", "Taglish": "diabetic retinopathy"},
          "FLT": {"English": "swelling from diabetes", "Filipino": "pamamaga dahil sa diabetes", "Taglish": "diabetic edema"},
          "LI": {"English": "narrow angles", "Filipino": "makitid na daluyan sa mata", "Taglish": "narrow angle"},
          "DIAG": {"English": "blurry vision", "Filipino": "panlalabo ng paningin", "Taglish": "blurry vision"}}

# ============================================================================ question banks
Q = {
    "household_size": {
        "English": (["How many people live in your home, including you?", "How many members does your household have right now?",
                     "Counting yourself, how many of you stay under one roof?", "Who lives with you? Please give me the total number of people.",
                     "What is the total number of persons in your household?"],
                    ["Just to confirm, how many people are in your household in total?", "Can you recount for me how many of you live together?",
                     "Earlier the number of household members wasn't clear. How many are you at home?"]),
        "Filipino": (["Ilan po kayong nakatira sa bahay, kasama na kayo?", "Ilang tao po ang bumubuo sa inyong sambahayan ngayon?",
                      "Kung bibilangin po pati kayo, ilan kayong magkakasama sa bahay?", "Ilan po lahat ang miyembro ng pamilya na kasama ninyo sa bahay?"],
                     ["Babalikan ko lang po, ilan po talaga kayo sa bahay?", "Pakilinaw lang po, ilan po lahat ang nakatira sa inyo?",
                      "Para matiyak po, ilang tao po ang kasama ninyo sa bahay?"]),
        "Taglish": (["Ilan po kayo sa household, including yourself?", "How many po kayong nakatira sa bahay ngayon?",
                     "Pwede po malaman kung ilan lahat ang members ng household ninyo?", "Sa bahay po, ilan kayo in total?"],
                    ["Just to confirm po, ilan talaga kayo sa house?", "Follow-up lang po, how many po ang household members ninyo?",
                     "Pa-clarify lang po, ilan kayo lahat sa bahay?"]),
    },
    "number_of_dependents": {
        "English": (["How many people depend on you or your family for financial support?", "How many dependents are you supporting at the moment?",
                     "Is anyone relying on your income? How many?", "How many family members can't support themselves and rely on you?"],
                    ["To confirm, how many dependents do you have?", "Let's go back to dependents. How many people rely on you financially?",
                     "Could you clarify the number of people you support?"]),
        "Filipino": (["Ilan po ang umaasa sa inyo pagdating sa gastusin?", "Ilan po ang sinusuportahan ninyo sa ngayon?",
                      "May umaasa po ba sa kita ninyo? Ilan po sila?", "Ilang miyembro po ng pamilya ang wala pang sariling kita at umaasa sa inyo?"],
                     ["Pakilinaw lang po, ilan po ang umaasa sa inyo?", "Babalikan ko lang po, ilan po ang dependents ninyo?",
                      "Para sa record po, ilan po ang tinutustusan ninyo?"]),
        "Taglish": (["Ilan po ang dependents ninyo financially?", "How many po ang umaasa sa income ninyo?",
                     "May sinusuportahan po ba kayo? How many po?", "Ilan po ang naka-depend sa inyo for daily expenses?"],
                    ["Pa-confirm lang po, ilan po ang dependents ninyo?", "Follow-up po, how many ang sinusuportahan ninyo?",
                     "Just to be clear po, ilan po ang umaasa sa inyo?"]),
    },
    "monthly_family_income": {
        "English": (["How much does your whole family earn in a month?", "What is your family's combined monthly income?",
                     "If you add up everyone's earnings, how much comes in each month?", "Roughly what is the total monthly income of your household?"],
                    ["I need to confirm the family income. How much is it per month?", "Can you restate your family's total monthly earnings?",
                     "For the record, what is the combined income of your family each month?"]),
        "Filipino": (["Magkano po ang kabuuang kinikita ng pamilya ninyo kada buwan?", "Kung pagsasamahin po ang kita ng lahat, magkano po bawat buwan?",
                      "Magkano po ang buwanang kita ng inyong sambahayan?", "Gaano po kalaki ang kinikita ng pamilya sa isang buwan?"],
                     ["Pakiulit lang po, magkano po ang kita ng pamilya kada buwan?", "Babalikan ko lang po ang kita, magkano po buwan-buwan?",
                      "Para matiyak po, magkano po ang pinagsamang kita ninyo?"]),
        "Taglish": (["Magkano po ang total monthly income ng family ninyo?", "How much po ang kinikita ng buong family every month?",
                     "Combined po, magkano ang income ng household monthly?", "Pwede po malaman ang monthly family income ninyo?"],
                    ["Pa-confirm lang po ng family income, magkano monthly?", "Follow-up po, how much po talaga ang kita ng family per month?",
                     "Just to clarify po, magkano po ang combined income ninyo?"]),
    },
    "monthly_household_expenses": {
        "English": (["How much does your household spend in a typical month?", "What are your total monthly household expenses?",
                     "Including food, rent, and bills, how much do you spend each month?", "About how much goes out for household needs every month?"],
                    ["Let me confirm your monthly expenses. How much in total?", "Could you repeat how much your household spends per month?",
                     "For our record, what is the total monthly spending at home?"]),
        "Filipino": (["Magkano po ang nagagastos ng pamilya ninyo sa isang buwan?", "Kasama na po ang pagkain, upa at bayarin, magkano po ang gastos buwan-buwan?",
                      "Magkano po ang kabuuang gastusin sa bahay kada buwan?", "Gaano po kalaki ang gastos ninyo sa bahay bawat buwan?"],
                     ["Pakilinaw lang po, magkano po ang gastos ninyo buwan-buwan?", "Babalikan ko po ang gastusin, magkano po lahat?",
                      "Para sa record po, magkano po ang buwanang gastos sa bahay?"]),
        "Taglish": (["Magkano po ang monthly expenses ng household ninyo?", "How much po ang gastos ninyo sa bahay every month?",
                     "Including food at bills po, magkano monthly?", "Ano po ang total household expenses ninyo per month?"],
                    ["Pa-confirm lang po ng monthly expenses, magkano po?", "Follow-up po, how much po talaga ang gastos sa bahay monthly?",
                     "Just to be sure po, magkano ang total expenses ninyo?"]),
    },
    "monthly_utility_expenses": {
        "English": (["How much are your electricity and water bills combined each month?", "What do you usually pay for utilities monthly?",
                     "Adding your power and water bills, how much is that per month?", "How much goes to electricity and water every month?"],
                    ["To confirm, how much are your monthly utility bills?", "Could you clarify the combined electricity and water bill?",
                     "For the record, what is your total utility expense per month?"]),
        "Filipino": (["Magkano po ang pinagsamang bayad sa kuryente at tubig kada buwan?", "Magkano po ang binabayaran ninyo sa ilaw at tubig buwan-buwan?",
                      "Gaano po kalaki ang bayarin sa kuryente at tubig sa isang buwan?", "Kung pagsasamahin po ang kuryente at tubig, magkano po?"],
                     ["Pakiulit lang po, magkano po ang kuryente at tubig kada buwan?", "Babalikan ko lang po ang bayarin sa ilaw at tubig, magkano po?",
                      "Para matiyak po, magkano po ang buwanang utilities ninyo?"]),
        "Taglish": (["Magkano po ang Meralco at water bill ninyo monthly?", "How much po ang utilities ninyo every month, kuryente at tubig?",
                     "Combined po, magkano ang electric at water bills?", "Ano po ang total ng bills sa kuryente at tubig per month?"],
                    ["Pa-confirm lang po, magkano ang utility bills monthly?", "Follow-up po, how much po talaga ang kuryente at tubig?",
                     "Just to clarify po, magkano ang combined bills ninyo?"]),
    },
    "cost_of_treatment": {
        "English": (["How much is the quotation for your treatment?", "What amount did the billing office quote for your procedure?",
                     "How much will the treatment cost based on the estimate you received?", "What is the total estimated cost of your eye treatment?"],
                    ["Let me confirm the treatment quotation. How much was it?", "Could you repeat the estimated cost of the procedure?",
                     "For our record, what is the quoted amount for your treatment?"]),
        "Filipino": (["Magkano po ang quotation para sa inyong gamutan?", "Magkano po ang sinabing halaga ng billing para sa procedure?",
                      "Batay po sa estimate, magkano po ang magagastos sa gamutan?", "Magkano po ang kabuuang halaga ng gamutan sa mata?"],
                     ["Pakilinaw lang po, magkano po ang quotation?", "Babalikan ko lang po, magkano po ang estimate ng gamutan?",
                      "Para sa record po, magkano po ang halaga ng procedure?"]),
        "Taglish": (["Magkano po ang quotation for your treatment?", "How much po ang estimate na binigay ng billing?",
                     "Ano po ang total cost ng procedure based sa quotation?", "Magkano po ang sinabing cost ng treatment ninyo?"],
                    ["Pa-confirm lang po ng quotation amount?", "Follow-up po, how much po talaga ang treatment cost?",
                     "Just to be clear po, magkano ang estimate?"]),
    },
    "employment_status": {
        "English": (["Are you currently working?", "What is your current work situation?", "Do you have a job or a source of livelihood right now?",
                     "Are you employed, self-employed, or not working at the moment?"],
                    ["To confirm, what is your employment status now?", "Could you clarify whether you are working at present?",
                     "For our record, are you currently employed?"]),
        "Filipino": (["May trabaho po ba kayo ngayon?", "Ano po ang kasalukuyang hanapbuhay ninyo?", "Nagtatrabaho po ba kayo sa ngayon o may sariling negosyo?",
                      "Ano po ang kalagayan ninyo pagdating sa trabaho?"],
                     ["Pakilinaw lang po, may trabaho po ba kayo ngayon?", "Babalikan ko po, ano po ang hanapbuhay ninyo sa kasalukuyan?",
                      "Para sa record po, nagtatrabaho po ba kayo?"]),
        "Taglish": (["May work po ba kayo ngayon?", "Ano po ang employment status ninyo ngayon?", "Employed po ba kayo, may business, or wala pong work?",
                     "Working po ba kayo currently?"],
                    ["Pa-confirm lang po, may work po ba kayo now?", "Follow-up po, ano po talaga ang employment status ninyo?",
                     "Just to clarify po, nagwo-work po ba kayo?"]),
    },
    "housing_status": {
        "English": (["Do you own the house you live in, or do you rent?", "What is your housing arrangement?", "Is your home owned, rented, or something else?",
                     "How do you occupy your current home?"],
                    ["To confirm, do you own or rent your home?", "Could you clarify your housing situation?", "For the record, what is your living arrangement at home?"]),
        "Filipino": (["Sa inyo po ba ang bahay na tinitirhan ninyo o umuupa po kayo?", "Ano po ang kalagayan ng tinitirhan ninyo?",
                      "Sariling bahay po ba, inuupahan, o iba pang kaayusan?", "Paano po kayo nakatira sa bahay ninyo ngayon?"],
                     ["Pakilinaw lang po, sa inyo po ba ang bahay o upa?", "Babalikan ko po, ano po ang ayos ng tirahan ninyo?",
                      "Para sa record po, sariling bahay po ba ito?"]),
        "Taglish": (["Owned po ba yung house ninyo or nagre-rent kayo?", "Ano po ang housing situation ninyo?", "Sa inyo po ba yung bahay, rented, or iba?",
                     "What's your living arrangement po sa bahay?"],
                    ["Pa-confirm lang po, owned or rented ang house?", "Follow-up po, ano po talaga ang housing status ninyo?",
                     "Just to clarify po, kanino po yung bahay?"]),
    },
    "laterality": {
        "English": (["Which eye needs the treatment?", "Which eye did the doctor say is affected?", "Is it your right eye, left eye, or both?",
                     "Which eye is going to be treated?"],
                    ["To confirm, which eye is scheduled for treatment?", "Could you clarify which eye has the problem?",
                     "For the record, which eye is involved?"]),
        "Filipino": (["Aling mata po ang gagamutin?", "Aling mata po ang sinabi ng doktor na may problema?", "Kanan, kaliwa, o parehong mata po ba?",
                      "Saang mata po gagawin ang procedure?"],
                     ["Pakilinaw lang po, aling mata po ang gagamutin?", "Babalikan ko po, aling mata po ang apektado?", "Para sa record po, saang mata po?"]),
        "Taglish": (["Which eye po ang ita-treat?", "Anong eye po ang may problema sabi ng doctor?", "Right, left, or both eyes po ba?",
                     "Saang eye po gagawin ang procedure?"],
                    ["Pa-confirm lang po, which eye po?", "Follow-up po, aling eye po talaga ang affected?", "Just to clarify po, right or left eye?"]),
    },
    "medical_procedure": {
        "English": (["What treatment did the doctor recommend?", "Do you need surgery, an outpatient procedure, or just a consultation?",
                     "What kind of procedure are you scheduled for?", "What did the clinic advise for your eye?"],
                    ["To confirm, what type of treatment was recommended?", "Could you clarify whether it is surgery or outpatient care?",
                     "For our record, what procedure will you undergo?"]),
        "Filipino": (["Ano po ang gamutang inirekomenda ng doktor?", "Kailangan po ba ng operasyon, outpatient na procedure, o konsulta lang?",
                      "Anong klaseng procedure po ang nakatakda sa inyo?", "Ano po ang payo ng klinika para sa mata ninyo?"],
                     ["Pakilinaw lang po, anong gamutan po ang inirekomenda?", "Babalikan ko po, operasyon po ba o outpatient?",
                      "Para sa record po, anong procedure po ang gagawin?"]),
        "Taglish": (["Ano po ang treatment na ni-recommend ng doctor?", "Surgery po ba, outpatient procedure, or consultation lang?",
                     "Anong procedure po ang naka-schedule sa inyo?", "What did the clinic advise po for your eye?"],
                    ["Pa-confirm lang po, anong treatment po?", "Follow-up po, surgery po ba talaga or outpatient?", "Just to clarify po, anong procedure po?"]),
    },
}
Q_PREFIX = {"English": (["", "", "For your assistance application, ", "For the social case study, "], [""]),
            "Filipino": (["", "", "Para po sa inyong aplikasyon sa tulong, ", "Para po sa social case study, "], [""]),
            "Taglish": (["", "", "For your charity application po, ", "Para sa assessment po, "], [""])}

# ============================================================================ answer banks
HEDGE = {"English": ["", "", "", "Hmm, ", "Let me think. ", "Honestly, ", "If I remember right, ", "Well, "],
         "Filipino": ["", "", "", "Ah, ", "Teka po, ", "Sa pagkakaalam ko po, ", "Opo, ", "Ganito po, "],
         "Taglish": ["", "", "", "Ahm, ", "Actually po, ", "Wait lang po, ", "Sa pagkakaalala ko po, ", "Ah opo, "]}
TAIL = {"English": ["", "", "", " It has been hard since my eyesight got worse.", " My daughter can confirm that if needed.",
                    " I brought the papers if you need to see them.", " That's what we have right now."],
        "Filipino": ["", "", "", " Mahirap po talaga ngayon.", " Pwede pong kumpirmahin ng anak ko.", " Dala ko po ang mga papeles kung kailangan.",
                     " Iyan po ang sitwasyon namin ngayon."],
        "Taglish": ["", "", "", " Medyo mahirap po talaga ngayon.", " Pwede po i-confirm ng anak ko.", " Dala ko po yung documents if needed.",
                    " Ganun po yung situation namin."]}


def core_answer(cat: str, v, lang: str, ctx: dict) -> tuple[str, int]:
    """Return (sentence stating value v for category, variant index)."""
    L = lang
    if cat == "household_size":
        n = int(v)
        if n == 1:
            opts = {"English": ["I live alone.", "It's just me in the house.", "Only me, nobody else lives with me."],
                    "Filipino": ["Mag-isa lang po ako sa bahay.", "Ako lang po ang nakatira roon.", "Wala po akong kasama sa bahay, ako lang."],
                    "Taglish": ["Mag-isa lang po ako, I live alone.", "Ako lang po sa house.", "Solo lang po ako sa bahay."]}[L]
        else:
            c = count(n, L)
            opts = {"English": [f"There are {c} of us living together, me included.", f"{c} people, counting myself.",
                                f"It's a household of {c}.", f"We are {c} in the house right now."],
                    "Filipino": [f"{c} po kami sa bahay, kasama na ako.", f"Bale {c} po kaming magkakasama sa bahay.",
                                 f"Sa bahay po, {c} kami lahat.", f"{c} po kaming nakatira roon, pati ako."],
                    "Taglish": [f"{c} po kami sa house, kasama na ako.", f"Bale {c} kami lahat sa bahay, including me.",
                                f"{c} po ang household members namin.", f"We're {c} po sa bahay."]}[L]
    elif cat == "number_of_dependents":
        n = int(v)
        if n == 0:
            opts = {"English": ["Nobody depends on me financially.", "None. If anything, my children support me.", "I have no dependents."],
                    "Filipino": ["Wala pong umaasa sa akin, ako pa nga po ang inaalagaan.", "Wala po akong sinusuportahan.", "Wala po, walang umaasa sa kita ko."],
                    "Taglish": ["Wala po, walang naka-depend sa akin financially.", "Zero po, wala akong dependents.", "Wala po, ako pa nga yung sinusuportahan."]}[L]
        else:
            c = count(n, L)
            opts = {"English": [f"{c} people depend on me financially.", f"I'm supporting {c} right now, mostly for schooling and food.",
                                f"{c}. They don't have any income of their own.", f"I have {c} dependents."],
                    "Filipino": [f"{c} po ang umaasa sa akin.", f"{c} po ang sinusuportahan ko ngayon, karamihan po ay nag-aaral pa.",
                                 f"{c} po ang tinutustusan ko.", f"May {c} po akong umaasa sa kita ko."],
                    "Taglish": [f"{c} po ang dependents ko.", f"{c} po ang naka-depend sa akin, nag-aaral pa po yung iba.",
                                f"Bale {c} po ang sinusuportahan ko.", f"{c} po yung umaasa sa income ko."]}[L]
    elif cat in ("monthly_family_income", "monthly_household_expenses", "monthly_utility_expenses", "cost_of_treatment"):
        p = peso(int(v), L)
        proc = PROC_TXT[ctx["fam"]][L]
        if cat == "monthly_family_income" and int(v) == 0:
            opts = {"English": ["We have no regular income right now; relatives help us.", "Nothing at the moment. We get by with help from family."],
                    "Filipino": ["Wala po kaming regular na kita ngayon, umaasa lang po sa kamag-anak.", "Wala po talagang pumapasok na kita ngayon."],
                    "Taglish": ["Wala po kaming regular income ngayon, sa relatives lang po umaasa.", "Zero po talaga ang income namin now."]}[L]
        else:
            opts = {
                "monthly_family_income": {
                    "English": [f"Altogether the family brings in about {p} a month.", f"Combined, it's {p} monthly.",
                                f"Everyone's earnings add up to {p} a month.", f"Our total family income is {p} per month."],
                    "Filipino": [f"Mga {p} po kada buwan ang kinikita ng buong pamilya.", f"Ang pinagsama-samang kita po namin ay {p} isang buwan.",
                                 f"{p} po ang pumapasok sa amin buwan-buwan.", f"Kung pagsasamahin po lahat, {p} kada buwan."],
                    "Taglish": [f"Around {p} po monthly ang total income ng family.", f"{p} a month po, combined na lahat ng kita.",
                                f"Total po ng family income namin is {p} per month.", f"Mga {p} po every month ang kita namin."]},
                "monthly_household_expenses": {
                    "English": [f"We spend roughly {p} a month on everything, food, rent and medicines.", f"Monthly household spending comes to {p}.",
                                f"About {p} goes out every month for the house.", f"Our expenses at home are {p} a month."],
                    "Filipino": [f"Umaabot po sa {p} ang gastos namin buwan-buwan, kasama na pagkain at gamot.", f"{p} po ang gastos sa bahay kada buwan.",
                                 f"Nasa {p} po ang nauubos namin sa isang buwan.", f"Mga {p} po ang gastusin namin bawat buwan."],
                    "Taglish": [f"Mga {p} po monthly ang gastos namin sa bahay, food and bills na.", f"Total expenses po namin ay {p} every month.",
                                f"{p} po per month ang household expenses.", f"Nasa {p} po yung monthly gastos namin."]},
                "monthly_utility_expenses": {
                    "English": [f"Electricity and water together come to about {p} a month.", f"Our power and water bills add up to {p} monthly.",
                                f"We pay {p} a month for utilities.", f"The two bills total {p} each month."],
                    "Filipino": [f"Sa kuryente at tubig po, mga {p} kada buwan.", f"Ang pinagsamang bayarin po sa ilaw at tubig ay {p}.",
                                 f"{p} po ang binabayaran namin sa kuryente at tubig buwan-buwan.", f"Nasa {p} po ang ilaw at tubig namin."],
                    "Taglish": [f"Mga {p} po monthly ang bills sa kuryente at tubig.", f"{p} po yung Meralco plus water bill namin every month.",
                                f"Combined po, {p} per month ang utilities.", f"{p} po ang total ng bills namin monthly."]},
                "cost_of_treatment": {
                    "English": [f"The quotation the billing office gave us is {p}.", f"They told us the {proc} would cost {p}.",
                                f"{p}, based on the estimate from the clinic.", f"The estimate for the {proc} is {p}."],
                    "Filipino": [f"Ayon po sa quotation, {p} ang magagastos sa {proc}.", f"{p} po ang sinabi ng billing para sa gamutan.",
                                 f"Ang estimate po para sa {proc} ay {p}.", f"{p} po ang nakasulat sa quotation."],
                    "Taglish": [f"{p} po yung quotation from billing.", f"Ang estimate po for the {proc} ay {p}.",
                                f"{p} po ang total cost sabi ng billing.", f"Sa quotation po, {p} for the {proc}."]},
            }[cat][L]
    elif cat == "employment_status":
        occ = ctx["occupation"].lower()
        opts = {
            "Employed": {"English": [f"Yes, I'm employed. I work as a {occ}.", "I have a regular job.", "I'm working full-time."],
                         "Filipino": ["Opo, may trabaho po ako.", "Nagtatrabaho po ako, regular po.", "May hanapbuhay po ako, empleyado po ako."],
                         "Taglish": ["Yes po, employed po ako.", "May regular work po ako.", "Working po ako, full-time."]},
            "Unemployed": {"English": ["I'm not working at the moment.", "No job right now; my eyesight made it hard to keep working.", "I've been jobless for a while."],
                           "Filipino": ["Wala po akong trabaho ngayon.", "Hindi na po ako nakakapagtrabaho dahil sa mata ko.", "Wala po akong hanapbuhay sa ngayon."],
                           "Taglish": ["Wala po akong work ngayon.", "Unemployed po ako currently.", "Hindi na po ako nagwo-work since lumabo ang mata ko."]},
            "Self-employed": {"English": ["I run my own small business.", "I'm self-employed; I sell in the market.", "I work for myself, no employer."],
                              "Filipino": ["May maliit po akong negosyo.", "Sariling negosyo po, nagtitinda po ako.", "Ako po ang may-ari ng maliit na tindahan."],
                              "Taglish": ["Self-employed po ako, may small business.", "May sariling business po ako.", "Nagbu-business po ako, maliit lang."]},
            "Retired": {"English": ["I'm retired; I stopped working a few years ago.", "Retired already.", "I no longer work, I retired."],
                        "Filipino": ["Retirado na po ako.", "Hindi na po ako nagtatrabaho, nagretiro na po.", "Matagal na po akong retirado."],
                        "Taglish": ["Retired na po ako.", "Retired na po, ilang years na.", "Hindi na po ako working, retired na."]},
            "Pensioner": {"English": ["I'm a pensioner; I receive a monthly pension.", "I live on my pension.", "I get a pension every month."],
                          "Filipino": ["Pensiyonado po ako.", "Pensyon lang po ang inaasahan ko buwan-buwan.", "Tumatanggap po ako ng pensyon."],
                          "Taglish": ["Pensioner po ako.", "Pension lang po ang source ko monthly.", "May pension po ako every month."]},
            "Student": {"English": ["I'm still a student.", "I'm studying, not working."],
                        "Filipino": ["Estudyante pa po ako.", "Nag-aaral pa po ako."],
                        "Taglish": ["Student pa po ako.", "Nag-aaral pa po ako, hindi pa working."]},
        }[v][L]
    elif cat == "housing_status":
        opts = {
            "Owned": {"English": ["We own the house; it's fully paid.", "The house is ours, inherited from my parents.", "It's our own home."],
                      "Filipino": ["Sa amin po ang bahay, bayad na po.", "Sariling bahay po namin iyon.", "Minana po namin ang bahay sa magulang ko."],
                      "Taglish": ["Owned po namin yung house.", "Sa amin po yung bahay, fully paid na.", "Sariling bahay po, owned."]},
            "Rented": {"English": ["We rent; we pay the landlord every month.", "We're renting a small unit.", "It's a rented place."],
                       "Filipino": ["Umuupa po kami.", "Nangungupahan po kami, buwan-buwan po ang bayad.", "Paupahan po ang tinitirhan namin."],
                       "Taglish": ["Nagre-rent po kami.", "Rented po yung place namin.", "Umuupa po kami, monthly ang bayad."]},
            "Rent-free": {"English": ["We stay at my sister's house without paying rent.", "We live there for free; it belongs to a relative.", "Rent-free, a relative lets us stay."],
                          "Filipino": ["Nakikitira po kami sa kapatid ko, wala pong bayad.", "Libre po kaming nakatira, sa kamag-anak po ang bahay.", "Hindi po kami nagbabayad ng upa, sa pinsan ko po iyon."],
                          "Taglish": ["Rent-free po, sa relative namin yung bahay.", "Nakikitira lang po kami, walang bayad.", "Libre po, sa kapatid ko yung house."]},
            "Mortgaged": {"English": ["We're still paying the housing loan.", "It's mortgaged; we pay Pag-IBIG monthly.", "The house is under a loan we're paying off."],
                          "Filipino": ["Hinuhulugan pa po namin ang bahay.", "Naka-loan po sa Pag-IBIG ang bahay.", "May utang pa po kami sa bahay, hulugan po."],
                          "Taglish": ["Mortgaged po, hinuhulugan pa namin.", "Naka-housing loan po kami.", "Pag-IBIG loan po yung bahay, monthly hulog."]},
            "Informal settler": {"English": ["We built our house on land that isn't ours.", "We're informal settlers near the creek.", "We don't have papers for the land."],
                                 "Filipino": ["Nakatira po kami sa lupang hindi amin.", "Iskwater po kami, malapit sa estero.", "Wala po kaming titulo sa lupa."],
                                 "Taglish": ["Informal settlers po kami.", "Wala po kaming papers sa lupa.", "Nakatira lang po kami sa lupa ng iba."]},
        }[v][L]
    elif cat == "laterality":
        e = pick(EYE_TXT[L][v])
        dx = DX_TXT[ctx["fam"]][L]
        opts = {"English": [f"It's {e}.", f"{e[0].upper() + e[1:]}, that's where the {dx} is.", f"The doctor said {e}."],
                "Filipino": [f"Sa {e} po." if not e.startswith("sa ") else e[0].upper() + e[1:] + ".", f"Ang {e.replace('sa ', '').replace(' po', '')} po ang may {dx}.", f"Sabi po ng doktor, {e.replace(' po', '')} po."],
                "Taglish": [f"{e[0].upper() + e[1:]} po.", f"{e[0].upper() + e[1:]} po yung may {dx}.", f"Sabi ng doctor, {e} po."]}[L]
    elif cat == "medical_procedure":
        proc = PROC_TXT[ctx["fam"]][L]
        opts = {
            "Surgery": {"English": [f"The doctor recommended an operation, a {proc}.", "I need surgery.", "They said I have to be operated on."],
                        "Filipino": [f"Operasyon po ang payo ng doktor, {proc}.", "Kailangan ko pong maoperahan.", "Ooperahan po ako sabi ng doktor."],
                        "Taglish": [f"Surgery po, {proc}.", "Kailangan ko daw po ng operation.", "Na-advise po ako for surgery."]},
            "Outpatient": {"English": [f"Just an outpatient procedure, the {proc}; no need to be admitted.", "It's done in the clinic and I can go home the same day.", f"Outpatient, a {proc}."],
                           "Filipino": [f"Outpatient lang po, {proc}, hindi na kailangang ma-admit.", "Sa klinika lang po gagawin, uuwi rin po ako agad.", f"{proc[0].upper() + proc[1:]} po, outpatient."],
                           "Taglish": [f"Outpatient lang po, {proc}.", "Same day po, hindi na ia-admit.", f"{proc[0].upper() + proc[1:]} po, outpatient procedure."]},
            "Diagnostic / Consultation": {"English": ["For now it's only check-ups and tests.", "Just a consultation and some diagnostic tests first.", "Only an eye exam for now."],
                                          "Filipino": ["Konsulta at mga test pa lang po.", "Pagsusuri pa lang po muna.", "Check-up pa lang po ang ipinayo."],
                                          "Taglish": ["Consultation at tests pa lang po.", "Check-up lang muna po.", "Diagnostic tests pa lang po for now."]},
        }[v][L]
    idx = rng.randrange(len(opts))
    return opts[idx], idx


def partial_answer(cat: str, lo: int, hi: int, lang: str) -> str:
    if cat in ("household_size", "number_of_dependents"):
        a, b = count(lo, lang), count(hi, lang)
        what = {"household_size": {"English": "people at home", "Filipino": "kami sa bahay", "Taglish": "kami sa house"},
                "number_of_dependents": {"English": "who depend on me", "Filipino": "ang umaasa sa akin", "Taglish": "ang dependents ko"}}[cat][lang]
        return pick({"English": [f"{a} or {b} {what}; it changes when my nephew stays over.", f"Somewhere between {a} and {b} {what}, I'm not sure of the exact count."],
                     "Filipino": [f"{a} o {b} po {what}, depende po kung umuuwi ang pamangkin ko.", f"Mga {a} hanggang {b} po {what}, hindi ko po matiyak."],
                     "Taglish": [f"{a} or {b} po {what}, depende po minsan.", f"Around {a} to {b} po {what}, hindi ko sure yung exact."]}[lang])
    pl, ph = peso(lo, lang), peso(hi, lang)
    return pick({"English": [f"Somewhere between {pl} and {ph}; I'm not sure of the exact amount.",
                             f"Probably {pl} to {ph}. My daughter handles it, so I can't say exactly.",
                             f"It varies, around {pl} up to {ph}."],
                 "Filipino": [f"Mga {pl} hanggang {ph} po siguro, hindi ko po matiyak.", f"Nasa pagitan po ng {pl} at {ph}, ang anak ko po kasi ang may hawak.",
                              f"Pabago-bago po, mga {pl} hanggang {ph}."],
                 "Taglish": [f"Siguro around {pl} to {ph} po, hindi ko sure yung exact.", f"Between {pl} and {ph} po, si anak kasi ang nagha-handle.",
                             f"Nag-iiba po, mga {pl} up to {ph}."]}[lang])


# keyword-adjacent hard negatives: same topic, different sub-question, no value for the asked slot
ADJ = {
    "household_size": {"English": ["Our house is in {city}, near the public market.", "My grandchildren go to the public school near our house.", "The house is small but it's close to the barangay hall."],
                       "Filipino": ["Sa {city} po kami nakatira, malapit sa palengke.", "Ang asawa ko po ang nag-aasikaso sa bahay habang nandito ako.", "Malapit lang po ang bahay namin sa barangay hall."],
                       "Taglish": ["Sa {city} po yung house namin, near the market.", "Yung mga apo ko po nag-aaral sa public school malapit sa bahay.", "Malapit lang po sa barangay hall yung bahay namin."]},
    "number_of_dependents": {"English": ["My grandson is the one who brings me to my check-ups.", "My children brought me here today.", "My son is studying engineering in Manila."],
                             "Filipino": ["Ang anak ko po ang naghatid sa akin dito.", "Ang apo ko po ang sumasama sa akin sa check-up.", "Nag-aaral po sa kolehiyo ang bunso ko."],
                             "Taglish": ["Yung pamangkin ko po ang kasama ko today.", "Si anak po ang naghatid sa akin dito sa clinic.", "Nasa college na po yung bunso ko."]},
    "monthly_family_income": {"English": ["My husband drives a tricycle; he leaves early every morning.", "My son's payday is every 15th and 30th.", "My daughter works abroad as a caregiver."],
                              "Filipino": ["Si mister po ay nagtitinda sa palengke tuwing umaga.", "Ang anak ko po ay nasa abroad, caregiver po siya.", "Tuwing kinsenas at katapusan po ang sahod ng anak ko."],
                              "Taglish": ["Yung anak ko po nagwo-work sa call center, night shift siya.", "Si mister po driver ng jeep, maaga siya umaalis.", "Every 15th and 30th po ang sahod ng anak ko."]},
    "monthly_household_expenses": {"English": ["We usually buy groceries at the wet market on weekends.", "My wife keeps the list of what we buy for the house.", "We cook at home most days."],
                                   "Filipino": ["Sa palengke po kami namimili tuwing Sabado.", "Si misis po ang humahawak ng listahan ng gastusin.", "Sa bahay po kami nagluluto araw-araw."],
                                   "Taglish": ["Sa grocery po kami bumibili every weekend.", "Si misis po ang nagma-manage ng budget sa bahay.", "Lutong-bahay po kami usually."]},
    "monthly_utility_expenses": {"English": ["My son pays the electric bill online through his phone.", "We had a brownout in our barangay last week.", "The water is sometimes cut off in the morning."],
                                 "Filipino": ["Ang anak ko po ang nagbabayad ng kuryente sa Bayad Center.", "Minsan po nawawalan kami ng tubig sa umaga.", "Nag-brownout po sa amin noong isang linggo."],
                                 "Taglish": ["Si anak po ang nagbabayad ng Meralco through GCash.", "Nagka-brownout po sa amin last week.", "Minsan po walang tubig sa umaga."]},
    "cost_of_treatment": {"English": ["We already went to the billing office this morning.", "The doctor explained the procedure takes about an hour.", "The billing staff told us to come back after the assessment."],
                          "Filipino": ["Pumunta na po kami sa billing kanina.", "Sabi po ng doktor isang oras lang po ang procedure.", "Pinababalik po kami ng billing pagkatapos ng assessment."],
                          "Taglish": ["Nag-inquire na po kami sa billing kanina.", "Sabi ng doctor po, one hour lang yung procedure.", "Pinapabalik po kami ng billing after assessment."]},
    "employment_status": {"English": ["My eyesight gets blurry when I read small print.", "I finished high school in the province.", "I used to love driving, but now my vision is poor."],
                          "Filipino": ["Nagtapos po ako ng high school sa probinsya.", "Lumalabo po ang paningin ko kapag nagbabasa.", "Taga-probinsya po ako, lumuwas lang po dito."],
                          "Taglish": ["Grumaduate po ako ng vocational course dati.", "Blurry po yung vision ko pag nagbabasa.", "Taga-province po talaga ako."]},
    "housing_status": {"English": ["Our house has two small rooms and a kitchen.", "We've lived in {city} for over twenty years.", "The roof leaks a little when it rains hard."],
                       "Filipino": ["Dalawang kwarto lang po ang bahay namin.", "Mahigit dalawampung taon na po kami sa {city}.", "Tumutulo po ang bubong kapag malakas ang ulan."],
                       "Taglish": ["Medyo maliit lang po yung house namin, two rooms.", "Twenty years na po kami sa {city}.", "May tulo po yung roof pag malakas ang ulan."]},
    "laterality": {"English": ["The doctor said it's {dx} and it needs treatment.", "My vision has been blurry for about six months.", "It started after I had a fever last year."],
                   "Filipino": ["Sabi po ng doktor ay {dx} daw po.", "Mga anim na buwan na pong malabo ang paningin ko.", "Nagsimula po iyan pagkatapos kong lagnatin."],
                   "Taglish": ["Sabi ng doctor po, {dx} daw.", "Blurry na po yung vision ko since last year.", "Nagstart po yan after ako nagkasakit."]},
    "medical_procedure": {"English": ["It's {eye} that has the problem.", "My next check-up is in two weeks.", "Dr. {doc} is the one handling my case."],
                          "Filipino": ["Sa {eye} po ang may problema.", "Sa makalawang linggo po ang balik ko.", "Si Dr. {doc} po ang may hawak sa akin."],
                          "Taglish": ["Yung {eye} po ang may problem.", "Next week po yung follow-up ko.", "Si Dr. {doc} po yung doctor ko."]},
}
OFFTOPIC = {"English": ["Is the restroom on this floor?", "My companion is just parking outside.", "Can I sit down first? I'm a bit dizzy.",
                        "Sorry, my phone keeps ringing.", "What time does the pharmacy close?"],
            "Filipino": ["Saan po ba ang CR dito?", "Nasa labas pa po ang kasama ko, nagpaparada.", "Pwede po ba akong maupo muna? Nahihilo po ako.",
                         "Pasensya na po, tumatawag po ang anak ko.", "Anong oras po nagsasara ang botika?"],
            "Taglish": ["Pwede po ba mag-CR muna?", "Nasa labas pa po yung kasama ko, nagpa-park.", "Upo muna po ako, medyo nahihilo.",
                        "Sorry po, tumatawag yung anak ko.", "Anong oras po close ng pharmacy?"]}


# ============================================================================ profiles
def make_profiles(orig: pd.DataFrame) -> list[dict]:
    opd = opd_mod.load_opd()
    reps = opd_mod.representative_visits(opd, set()).sample(n=N_GROUPS, random_state=SEED).reset_index(drop=True)
    grp = orig.drop_duplicates("patient_group_id")
    occ_by_emp = grp.groupby("employment_status").occupation.apply(list).to_dict()
    src_by_emp = grp.groupby("employment_status").source_of_income.apply(list).to_dict()
    cities = ["Quezon City", "San Juan City", "Pasig City", "Mandaluyong City", "Manila", "Caloocan City", "Taguig City", "Makati City", "Marikina City"]
    docs = ["Ajero", "Corcuera", "Garcia", "Javier", "Arcena", "Madrigal"]
    profiles = []
    for i, r in reps.iterrows():
        fam = next((f for pat, _, f, _ in opd_mod.PROC_MAP if __import__("re").search(pat, r["code"])), "PHACO")
        if rng.random() < 0.06:
            fam, proc_type, cost = "DIAG", "Diagnostic / Consultation", int(rng.choice([1500, 2500, 3500, 4500]))
        else:
            proc_type = "Surgery" if fam in ("PHACO", "PPV", "TRAB", "PTERYG") else "Outpatient"
            _, lo, hi, step = opd_mod.COST[fam]
            cost = int(round(nrng.uniform(lo, hi) / step) * step)
        lat = opd_mod.laterality(r["code"], r["DX"]) or "OD"
        low = rng.random() < 0.6
        if low:
            hh = int(np.clip(round(nrng.normal(4.0, 1.8)), 1, 10))
            emp = rng.choices(["Unemployed", "Self-employed", "Employed", "Retired", "Pensioner"], [55, 15, 12, 8, 10])[0]
            pc = float(np.clip(nrng.lognormal(np.log(2300), 0.6), 0, POVERTY_PC * 1.4))
            inc = 0 if rng.random() < 0.05 else int(round(pc * hh / 500) * 500)
            exp_ = int(round((inc * nrng.uniform(1.15, 1.8) + nrng.uniform(2000, 6000)) / 500) * 500)
            util = int(round(nrng.uniform(500, 3000) / 100) * 100)
            house = rng.choices(["Rented", "Owned", "Rent-free", "Informal settler", "Mortgaged"], [35, 30, 15, 15, 5])[0]
        else:
            hh = int(np.clip(round(nrng.normal(3.5, 1.2)), 1, 7))
            emp = rng.choices(["Employed", "Self-employed", "Pensioner"], [60, 30, 10])[0]
            inc = int(round(max(nrng.uniform(1.9, 4.0) * POVERTY_PC * hh, 18000) / 500) * 500)
            exp_ = int(round(inc * nrng.uniform(0.45, 0.85) / 500) * 500)
            util = int(round(nrng.uniform(2000, 6500) / 100) * 100)
            house = rng.choices(["Owned", "Mortgaged", "Rented"], [70, 15, 15])[0]
        util = min(util, max(exp_ - 500, 300))
        dep = int(np.clip(hh - 1 - rng.choice([0, 0, 1]), 0, max(hh - 1, 0)))
        occ = pick(occ_by_emp.get(emp, ["Unemployed"]))
        src = pick(src_by_emp.get(emp, ["Family / Relative Support"]))
        profiles.append(dict(
            patient_group_id=f"SPT{i + 1:04d}", occupation=occ, employment_status=emp, source_of_income=src,
            household_size=hh, number_of_dependents=dep, monthly_family_income=inc, monthly_household_expenses=exp_,
            housing_status=house, monthly_utility_expenses=util, laterality=lat, medical_procedure=proc_type,
            cost_of_treatment=cost, fam=fam, city=pick(cities), doc=pick(docs)))
    return profiles


# ============================================================================ labelling (rules of the original file)
def alt_value(cat: str, v, prof: dict):
    if cat in ("household_size", "number_of_dependents"):
        return max(0 if cat == "number_of_dependents" else 1, int(v) + rng.choice([-2, -1, 1, 2, 3]))
    if cat in NUMERIC:
        f = rng.choice([0.5, 0.65, 0.8, 1.25, 1.5, 2.0])
        nv = int(round(max(int(v), 1000) * f / 500) * 500)
        return nv if nv != int(v) else nv + 1000
    pools = {"employment_status": ["Employed", "Unemployed", "Self-employed", "Retired", "Pensioner", "Student"],
             "housing_status": ["Owned", "Rented", "Rent-free", "Mortgaged", "Informal settler"],
             "laterality": ["OD", "OS", "OU"], "medical_procedure": ["Surgery", "Outpatient", "Diagnostic / Consultation"]}
    return pick([x for x in pools[cat] if x != v])


def range_around(cat: str, v: int) -> tuple[int, int]:
    if cat in ("household_size", "number_of_dependents"):
        lo = max(0 if cat == "number_of_dependents" else 1, v - rng.choice([0, 1]))
        return lo, lo + rng.choice([1, 2])
    w = max(500, int(round(v * rng.uniform(0.1, 0.25) / 100) * 100))
    lo = max(0, int(round((v - w * rng.uniform(0.3, 1.0)) / 100) * 100))
    return lo, lo + 2 * w


def cross_ok(cat: str, val, prof: dict) -> bool:
    other = prof[CROSS[cat]]
    if cat == "household_size":
        return int(val) > int(other) or (int(val) == 1 and int(other) == 0)
    if cat == "number_of_dependents":
        return int(val) < int(prof["household_size"]) or int(val) == 0
    if cat == "monthly_household_expenses":
        return int(val) >= int(other)
    return int(val) <= int(prof["monthly_household_expenses"])


def sample_scenario(cat: str, phase: str, pre_scn: str | None) -> str:
    if phase == "PRE" or pre_scn in ("match", "no_evidence"):
        w = {"match": 20, "conflict": 12, "partial": 22, "irrelevant": 32, "missing": 9, "no_evidence": 5}
    else:
        w = {"match": 32, "conflict": 12, "partial": 16, "irrelevant": 27, "missing": 8, "no_evidence": 5}
    if cat not in NUMERIC:
        w.pop("partial")
    return rng.choices(list(w), list(w.values()))[0]


def build_row(prof: dict, qi: int, cat: str, phase: str, lang: str, scn: str, pre_scn: str | None) -> dict:
    v = prof[cat]
    pre_q, post_q = Q[cat][lang]
    qbank = pre_q if phase == "PRE" else post_q
    qidx = rng.randrange(len(qbank))
    prefix = pick(Q_PREFIX[lang][0 if phase == "PRE" else 1])
    question = prefix + (qbank[qidx][0].lower() + qbank[qidx][1:] if prefix else qbank[qidx])
    ctx = {"fam": prof["fam"], "occupation": prof["occupation"]}
    evidence, ref = "CASE_REFERENCE", str(v)
    expected = None
    if scn in ("match", "conflict", "no_evidence"):
        val = v if scn != "conflict" else alt_value(cat, v, prof)
        core, vi = core_answer(cat, val, lang, ctx)
        resp = join_hedge(pick(HEDGE[lang]), core) + pick(TAIL[lang])
        expected = str(val)
        fam_tag = f"core{vi}"
        if scn == "no_evidence":
            evidence, ref = "UNAVAILABLE", None
    elif scn == "partial":
        lo, hi = range_around(cat, int(v))
        resp = join_hedge(pick(HEDGE[lang]), partial_answer(cat, lo, hi, lang))
        expected = f"{lo}-{hi}"
        fam_tag = "range"
        if rng.random() < 0.08:
            evidence, ref = "UNAVAILABLE", None
    elif scn == "irrelevant":
        kind = rng.choices(["adjacent", "cross", "offtopic"], [50, 32, 18])[0]
        if kind == "adjacent":
            eye = pick(EYE_TXT[lang][prof["laterality"]]).replace("sa ", "").replace(" po", "")
            resp = join_hedge(pick(HEDGE[lang]), pick(ADJ[cat][lang]).format(city=prof["city"], dx=DX_TXT[prof["fam"]][lang], eye=eye, doc=prof["doc"]))
        elif kind == "cross":
            other = pick([c for c in CATS if c != cat])
            core, _ = core_answer(other, prof[other], lang, ctx)
            resp = join_hedge(pick(HEDGE[lang]), core)
        else:
            resp = pick(OFFTOPIC[lang])
        fam_tag = f"neg_{kind}"
    else:  # missing
        resp, fam_tag = None, "missing"

    if resp:
        resp = resp[0].upper() + resp[1:]
    relevant = scn in ("match", "conflict", "no_evidence", "partial")
    row = {
        "interview_phase": phase, "question_category": cat, "question": question, "encoded_response": resp, "language": lang,
        "reference_information": ref, "evidence_source": evidence, "expected_extraction": expected, "scenario_type": scn,
        "relevance_status": "RELEVANT" if relevant else ("MISSING_RESPONSE" if scn == "missing" else "IRRELEVANT"),
        "response_relevance_score": int(relevant),
        "completeness_status": "COMPLETE" if scn in ("match", "conflict", "no_evidence") else ("PARTIAL" if scn == "partial" else "INCOMPLETE"),
        "information_completeness_score": 1.0 if scn in ("match", "conflict", "no_evidence") else (0.5 if scn == "partial" else 0.0),
    }
    cons = {"match": "CONSISTENT", "conflict": "INCONSISTENT"}.get(scn, "NOT_ASSESSABLE")
    row.update(validation_status=cons, consistency_status=cons,
               information_consistency_score={"CONSISTENT": 1.0, "INCONSISTENT": 0.0}.get(cons))
    # cross-field
    if cat in CROSS:
        row["cross_field_reference"] = f"{CROSS[cat]}={prof[CROSS[cat]]}"
        if scn in ("match", "conflict", "no_evidence"):
            ok = cross_ok(cat, expected, prof)
            row["cross_field_status"], row["cross_field_consistency_score"] = ("CONSISTENT", 1.0) if ok else ("INCONSISTENT", 0.0)
        else:
            row["cross_field_status"], row["cross_field_consistency_score"] = "NOT_ASSESSABLE", None
    else:
        row["cross_field_reference"], row["cross_field_status"], row["cross_field_consistency_score"] = None, "NOT_APPLICABLE", None
    # clarification (POST rows following a PRE answer that needed clarification)
    if phase == "PRE" or pre_scn in ("match", "no_evidence"):
        row["clarification_status"], row["clarification_resolution_score"] = "NOT_APPLICABLE", None
    elif scn == "match":
        row["clarification_status"], row["clarification_resolution_score"] = "RESOLVED", 1.0
    elif scn == "no_evidence" or (scn == "partial" and evidence == "UNAVAILABLE"):
        row["clarification_status"], row["clarification_resolution_score"] = "NOT_ASSESSABLE", None
    else:
        row["clarification_status"], row["clarification_resolution_score"] = "UNRESOLVED", 0.0
    fmt = lambda x: "N/A" if x is None else str(int(x))
    row["scoring_justification"] = (f"{scn}; relevance={row['response_relevance_score']}; completeness={row['information_completeness_score']}; "
                                    f"reference agreement={fmt(row['information_consistency_score'])}; "
                                    f"cross-field={fmt(row['cross_field_consistency_score'])}; clarification={fmt(row['clarification_resolution_score'])}")
    row["template_family"] = f"SUPP_{cat}_{lang}_{phase}_q{qidx}_{fam_tag}"
    return row


# ============================================================================ main
def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT.name} already exists; refusing to overwrite.")
    orig = pd.read_csv(SRC, dtype=str, keep_default_na=False, na_values=[""])
    cols = list(orig.columns)
    assert orig.shape == (1500, 63)
    profiles = make_profiles(orig)

    # balanced category assignment: each category used 27 times across 54 groups x 5 slots
    # (every pair of groups splits a fresh permutation of the 10 categories -> each category exactly 27 times)
    group_cats = []
    for g in range(0, N_GROUPS, 2):
        perm = CATS[:]; rng.shuffle(perm)
        group_cats += [perm[:5], perm[5:]]
    assert len(group_cats) == N_GROUPS and all(len(set(c)) == 5 for c in group_cats)

    langs = LANGS * (N_GROUPS * 10 // 3)
    rng.shuffle(langs)
    split_list = ["train"] * 38 + ["validation"] * 8 + ["test"] * 8
    rng.shuffle(split_list)

    existing_pairs = set(zip(orig.question, orig.encoded_response.fillna("<NA>")))
    rows, seen, li = [], set(), 0
    for g, prof in enumerate(profiles):
        pc = round(prof["monthly_family_income"] / prof["household_size"], 2)
        base = {c: None for c in cols}
        base.update({k: prof[k] for k in ["patient_group_id", "occupation", "employment_status", "source_of_income", "household_size",
                                          "number_of_dependents", "monthly_family_income", "monthly_household_expenses", "housing_status",
                                          "monthly_utility_expenses", "laterality", "medical_procedure", "cost_of_treatment"]})
        base.update(region="NCR", psa_reference_year="2023", monthly_per_capita_income=pc,
                    psa_poverty_threshold_per_capita="3142.583333",
                    poverty_status="Below threshold" if pc < POVERTY_PC else "At or above threshold",
                    expense_to_income_ratio=(round(prof["monthly_household_expenses"] / prof["monthly_family_income"], 4)
                                             if prof["monthly_family_income"] else None),
                    psa_reference_url="https://psa.gov.ph/statistics/poverty/node/1684064929", psa_annual_threshold_per_capita="37711",
                    verification_status="UNREVIEWED_RULE_LABEL", split=split_list[g], split_status="PROVISIONAL_GROUP_SPLIT",
                    label_source="SUPPLEMENTARY_SCENARIO_RULE", reference_scope="SUPPLEMENTARY_OPD_GROUNDED_SCENARIO")
        for qi, cat in enumerate(group_cats[g], start=1):
            qid = f"{prof['patient_group_id']}_Q{qi:02d}"
            pre_scn = None
            for phase in ("PRE", "POST"):
                lang = langs[li]; li += 1
                for _ in range(50):  # resample on duplicate (question, response) pair
                    scn = sample_scenario(cat, phase, pre_scn)
                    r = build_row(prof, qi, cat, phase, lang, scn, pre_scn)
                    key = (r["question"], r["encoded_response"] or "<NA>")
                    if key not in seen and key not in existing_pairs:
                        break
                seen.add(key)
                row = dict(base); row.update(r)
                row.update(case_id=f"{qid}_{phase}", question_id=qid,
                           linked_pre_case_id=f"{qid}_PRE" if phase == "POST" else None)
                rows.append(row)
                pre_scn = scn

    new = pd.DataFrame(rows, columns=cols)
    for c in ["monthly_per_capita_income", "expense_to_income_ratio", "information_completeness_score", "information_consistency_score",
              "cross_field_consistency_score", "clarification_resolution_score"]:
        new[c] = new[c].map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else str(float(x)))
    new = new.astype(object).where(new.notna(), None)
    out = pd.concat([orig, new], ignore_index=True)
    out.to_csv(OUT, index=False, encoding="utf-8")

    # ---------------------------------------------------------------- audit
    chk = pd.read_csv(OUT, dtype=str, keep_default_na=False, na_values=[""])
    o, a = chk.iloc[:1500], chk.iloc[1500:]
    unchanged = o.fillna("<NA>").equals(orig.fillna("<NA>"))
    pairs = list(zip(chk.question, chk.encoded_response.fillna("<NA>")))
    dup_all = len(pairs) - len(set(pairs))
    dup_added = a.duplicated(["question", "encoded_response"]).sum()
    grp_overlap = len(set(o.patient_group_id) & set(a.patient_group_id))
    cross_split = (chk.groupby("patient_group_id").split.nunique() > 1).sum()
    valtest_fam = set(o[o.split.isin(["validation", "test"])].template_family)
    fam_overlap = len(set(a.template_family) & set(o.template_family))
    fam_overlap_vt = len(set(a.template_family) & valtest_fam)
    q_overlap = len(set(a.question) & set(o.question))
    r_overlap = len(set(a.encoded_response.dropna()) & set(o.encoded_response.dropna()))
    caseid_overlap = len(set(a.case_id) & set(o.case_id))
    print("=" * 72)
    print(f"rows: original {len(o)} + added {len(a)} = total {len(chk)}   columns {chk.shape[1]}   original unchanged {unchanged}")
    print("language (added)        ", a.language.value_counts().to_dict())
    print("language (total)        ", chk.language.value_counts().to_dict())
    print("interview_phase (added) ", a.interview_phase.value_counts().to_dict())
    print("relevance_status (added)", a.relevance_status.value_counts().to_dict())
    print("scenario_type (added)   ", a.scenario_type.value_counts().to_dict())
    print("scenario_type (orig %)  ", (o.scenario_type.value_counts(normalize=True) * 100).round(1).to_dict())
    print("scenario_type (added %) ", (a.scenario_type.value_counts(normalize=True) * 100).round(1).to_dict())
    print("question_category (added)", a.question_category.value_counts().to_dict())
    print("clarification (added)   ", a.clarification_status.value_counts().to_dict())
    print("cross_field (added)     ", a.cross_field_status.value_counts().to_dict())
    print("split rows (added)      ", a.split.value_counts().to_dict(), " groups:", a.groupby("split").patient_group_id.nunique().to_dict())
    print("label_source            ", chk.label_source.value_counts().to_dict())
    print("reference_scope         ", chk.reference_scope.value_counts().to_dict())
    print(f"patient_group_id overlap original vs added     {grp_overlap}")
    print(f"case_id overlap                                 {caseid_overlap}")
    print(f"groups spanning >1 split (all rows)             {cross_split}")
    print(f"duplicate (question, encoded_response) - added  {dup_added}")
    print(f"duplicate (question, encoded_response) - total  {dup_all}  (original-only duplicates: {len(list(zip(o.question, o.encoded_response.fillna('<NA>')))) - len(set(zip(o.question, o.encoded_response.fillna('<NA>'))))})")
    print(f"template_family overlap with original (all / val+test)  {fam_overlap} / {fam_overlap_vt}")
    print(f"exact question strings shared with original    {q_overlap}")
    print(f"exact response strings shared with original    {r_overlap}")
    print(f"distinct questions / responses in added rows   {a.question.nunique()} / {a.encoded_response.nunique()}")


if __name__ == "__main__":
    main()
