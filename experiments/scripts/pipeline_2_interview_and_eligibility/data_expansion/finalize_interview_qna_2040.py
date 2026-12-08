"""
OFPHIL Pipeline 2: interview-qna-dataset-supplemented.csv -> interview-qna-dataset-final-2040.csv (utf-8-sig)

* Every non-missing `encoded_response` (all 2,040 rows) is re-rendered as a natural, conversational patient answer
  in the row's own language, generated FROM the row's labels so semantics cannot drift:
    match / conflict / no_evidence -> states `expected_extraction` exactly
    partial                        -> states the `expected_extraction` range (lo-hi) with a reason for uncertainty
    irrelevant                     -> hard negative that does not answer the asked slot (topic-adjacent,
                                      another category's answer, or off-topic clinic talk)
    missing                        -> stays blank
  The old filler catchphrases ("Please note that down.", "Pakirecord na lang po.", ...) are not in any bank.
* Phrase frames are partitioned by split (train / validation / test use disjoint frames), and `template_family`
  is rewritten accordingly (prefix NAT_), so template families no longer leak across splits.
* Excel-corrupted ranges ("4-Feb" -> "2-4", "12-Oct" -> "10-12") fixed in every column.
* Labels, questions, ids, splits and profile columns are not changed.
"""
from __future__ import annotations

import random
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "interview-qna-dataset-supplemented.csv"
OUT = ROOT / "interview-qna-dataset-final-2040.csv"
SEED = 20261211
rng = random.Random(SEED)
L_EN, L_FIL, L_TAG = "English", "Filipino", "Taglish"
SPLIT_SLOT = {"train": (0, 1, 2), "validation": (3,), "test": (4,)}
BANNED = ["That is what I can report", "Please note that down", "Pakirecord na lang po", "Iyan po ang alam ko",
          "Iyan po ang ilagay ninyo", "Iyan po ang details na alam ko", "Iyan po ang masasabi ko sa ngayon",
          "From what I remember po", "As far as I know", "That is my answer for now", "That is what I remember",
          "Iyan po ang naaalala ko", "Iyan po ang natatandaan ko", "Iyan po ang answer ko for now"]
MONTH_NUM = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
FIL_NUM = ["wala", "isa", "dalawa", "tatlo", "apat", "lima", "anim", "pito", "walo", "siyam", "sampu"]


def fix_excel_range(v):
    if not isinstance(v, str):
        return v
    m = re.fullmatch(r"(\d{1,2})-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)", v.strip())
    if m:
        return f"{MONTH_NUM[m.group(2)]}-{int(m.group(1))}"
    m = re.fullmatch(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)-(\d{1,2})", v.strip())
    if m:
        return f"{MONTH_NUM[m.group(1)]}-{int(m.group(2))}"
    return v


# ============================================================================ value phrases
def amt(v: int, L: str) -> str:
    r = rng.random()
    if v >= 1000 and v % 1000 == 0 and r < 0.2:
        return {L_EN: f"{v // 1000} thousand pesos", L_FIL: f"{v // 1000} libong piso", L_TAG: f"{v // 1000}k"}[L]
    if v >= 1000 and v % 500 == 0 and r < 0.35 and L != L_EN:
        return f"{v / 1000:g}k"
    return f"₱{v:,}"


def cnt(n: int, L: str) -> str:
    return FIL_NUM[n] if L == L_FIL and n <= 10 and rng.random() < 0.6 else str(n)


EYE = {L_EN: {"OD": ["my right eye", "the right eye"], "OS": ["my left eye", "the left eye"], "OU": ["both of my eyes", "both eyes"]},
       L_FIL: {"OD": ["kanang mata ko", "kanang mata"], "OS": ["kaliwang mata ko", "kaliwang mata"], "OU": ["dalawang mata ko", "parehong mata"]},
       L_TAG: {"OD": ["right eye ko", "yung right eye"], "OS": ["left eye ko", "yung left eye"], "OU": ["both eyes ko", "parehong eyes"]}}
EMP = {L_EN: {"Employed": ["I'm employed full-time", "I have a regular job with a fixed salary"],
              "Unemployed": ["I'm not working at the moment", "I don't have a job right now"],
              "Self-employed": ["I'm self-employed with a small business", "I run my own small store"],
              "Retired": ["I'm already retired", "I retired from work a few years back"],
              "Pensioner": ["I'm a pensioner and live on my monthly pension", "I'm a pensioner now"],
              "Student": ["I'm still a student", "I'm still studying and not working"]},
       L_FIL: {"Employed": ["may regular na trabaho po ako", "empleyado po ako at may buwanang sahod"],
               "Unemployed": ["wala po akong trabaho ngayon", "hindi po ako nagtatrabaho sa kasalukuyan"],
               "Self-employed": ["may maliit po akong sariling negosyo", "sarili ko pong hanapbuhay, nagtitinda po ako"],
               "Retired": ["retirado na po ako", "nagretiro na po ako sa trabaho"],
               "Pensioner": ["pensiyonado na po ako", "pensyon na lang po ang inaasahan ko buwan-buwan"],
               "Student": ["estudyante pa po ako", "nag-aaral pa po ako at walang trabaho"]},
       L_TAG: {"Employed": ["employed po ako, may regular work", "may full-time job po ako"],
               "Unemployed": ["wala po akong work ngayon", "unemployed po ako currently"],
               "Self-employed": ["self-employed po ako, may small business", "may sariling business po ako"],
               "Retired": ["retired na po ako", "retired na po ako for a few years"],
               "Pensioner": ["pensioner na po ako", "pension na lang po ang source ko monthly"],
               "Student": ["student pa po ako", "nag-aaral pa po ako, hindi pa working"]}}
HOUSE = {L_EN: {"Owned": ["we own the house and it's fully paid", "it's our own home, we inherited it"],
                "Rented": ["we rent the place and pay the landlord monthly", "we're renting a small unit"],
                "Rent-free": ["we stay at a relative's house without paying rent", "we live rent-free in my sister's house"],
                "Mortgaged": ["we're still paying off the housing loan", "the house is mortgaged and we pay the loan monthly"],
                "Informal settler": ["we're informal settlers, the land isn't ours", "we built our house on land we don't own"]},
         L_FIL: {"Owned": ["sa amin po ang bahay at bayad na", "sariling bahay po namin, minana pa sa magulang"],
                 "Rented": ["umuupa po kami at buwan-buwan ang bayad", "nangungupahan po kami sa maliit na kwarto"],
                 "Rent-free": ["nakikitira po kami sa kamag-anak nang walang upa", "libre po kaming nakatira sa bahay ng kapatid ko"],
                 "Mortgaged": ["hinuhulugan pa po namin ang bahay", "naka-loan pa po ang bahay at buwan-buwan ang hulog"],
                 "Informal settler": ["nakatira po kami sa lupang hindi amin", "wala po kaming titulo sa lupang tinitirhan namin"]},
         L_TAG: {"Owned": ["owned po namin yung house, fully paid na", "sa amin po yung bahay, minana pa namin"],
                 "Rented": ["nagre-rent po kami, monthly ang bayad", "rented po yung place namin"],
                 "Rent-free": ["rent-free po kami, sa relative namin yung bahay", "nakikitira lang po kami, walang bayad"],
                 "Mortgaged": ["hinuhulugan pa po namin yung house loan", "mortgaged po, monthly ang hulog namin"],
                 "Informal settler": ["informal settlers po kami, hindi amin yung lupa", "wala po kaming papers sa lupa"]}}
PROC = {L_EN: {"Surgery": ["I need to have an operation", "surgery is needed"],
               "Outpatient": ["it's an outpatient procedure and I can go home the same day", "it's a clinic procedure with no admission"],
               "Diagnostic / Consultation": ["it's only a consultation and some tests for now", "they just want check-ups and diagnostic tests first"]},
        L_FIL: {"Surgery": ["kailangan ko pong maoperahan", "operasyon po ang kailangan"],
                "Outpatient": ["outpatient lang po at uuwi rin ako sa parehong araw", "sa klinika lang po gagawin, hindi na kailangang ma-admit"],
                "Diagnostic / Consultation": ["konsulta at mga test pa lang po muna", "pagsusuri pa lang po ang ipinayo"]},
        L_TAG: {"Surgery": ["kailangan ko daw po ng surgery", "operation po ang kailangan"],
                "Outpatient": ["outpatient procedure lang po, same day uwi", "sa clinic lang po gagawin, walang admission"],
                "Diagnostic / Consultation": ["consultation at tests pa lang po for now", "check-up at diagnostic tests muna po"]}}


def vp(table, L, v):
    return rng.choice(table[L][v])


# ============================================================================ core frames (value statement), >=5 per bank
def _hh(n, L):
    if n == 1:
        return {L_EN: "I live alone", L_FIL: "mag-isa lang po ako sa bahay", L_TAG: "mag-isa lang po ako sa house"}[L]
    return None


CORE = {
    "household_size": {
        L_EN: [lambda n, L: _hh(n, L) or f"there are {n} of us at home, including me",
               lambda n, L: _hh(n, L) or f"counting myself, we are {n} in the house",
               lambda n, L: _hh(n, L) or f"our household is {n} people in total",
               lambda n, L: _hh(n, L) or f"{n} of us live together under one roof",
               lambda n, L: _hh(n, L) or f"we're a household of {n}, me included"],
        L_FIL: [lambda n, L: _hh(n, L) or f"{cnt(n, L)} po kami sa bahay, kasama na ako",
                lambda n, L: _hh(n, L) or f"bale {cnt(n, L)} po kaming magkakasama sa iisang bahay",
                lambda n, L: _hh(n, L) or f"kung bibilangin po pati ako, {cnt(n, L)} kami lahat",
                lambda n, L: _hh(n, L) or f"{cnt(n, L)} po ang nakatira sa amin",
                lambda n, L: _hh(n, L) or f"sa bahay po, {cnt(n, L)} kaming lahat"],
        L_TAG: [lambda n, L: _hh(n, L) or f"{n} po kami sa house, including me",
                lambda n, L: _hh(n, L) or f"bale {n} po kami lahat sa bahay",
                lambda n, L: _hh(n, L) or f"{n} members po ang household namin",
                lambda n, L: _hh(n, L) or f"counting me po, {n} kami sa bahay",
                lambda n, L: _hh(n, L) or f"{n} po kaming nakatira together"]},
    "number_of_dependents": {
        L_EN: [lambda n, L: "nobody depends on me financially" if n == 0 else f"{n} {'person depends' if n == 1 else 'people depend'} on me financially",
               lambda n, L: "I don't have any dependents" if n == 0 else f"I'm supporting {n} {'person' if n == 1 else 'people'} right now",
               lambda n, L: "no one relies on my income" if n == 0 else f"{n} of my family members rely on me",
               lambda n, L: "I have zero dependents" if n == 0 else f"I have {n} {'dependent' if n == 1 else 'dependents'}",
               lambda n, L: "none, nobody relies on me for money" if n == 0 else f"{n} rely on me for their daily needs"],
        L_FIL: [lambda n, L: "wala pong umaasa sa akin" if n == 0 else f"{cnt(n, L)} po ang umaasa sa akin",
                lambda n, L: "wala po akong sinusuportahan" if n == 0 else f"{cnt(n, L)} po ang sinusuportahan ko ngayon",
                lambda n, L: "wala pong umaasa sa kita ko" if n == 0 else f"{cnt(n, L)} po ang tinutustusan ko",
                lambda n, L: "wala po akong dependent" if n == 0 else f"may {cnt(n, L)} po akong umaasa sa kita ko",
                lambda n, L: "wala po, walang umaasa sa akin" if n == 0 else f"{cnt(n, L)} po ang binubuhay ko"],
        L_TAG: [lambda n, L: "wala po akong dependents" if n == 0 else f"{n} po ang dependents ko",
                lambda n, L: "wala pong naka-depend sa akin" if n == 0 else f"{n} po ang naka-depend sa income ko",
                lambda n, L: "zero dependents po ako" if n == 0 else f"bale {n} po ang sinusuportahan ko",
                lambda n, L: "wala po, walang umaasa sa akin financially" if n == 0 else f"{n} po yung umaasa sa akin financially",
                lambda n, L: "wala pong umaasa sa income ko" if n == 0 else f"{n} po ang binubuhay ko ngayon"]},
    "monthly_family_income": {
        L_EN: [lambda v, L: "we have no regular income at all right now" if v == 0 else f"altogether our family brings in about {amt(v, L)} a month",
               lambda v, L: "there's no income coming in for now" if v == 0 else f"our combined income is {amt(v, L)} every month",
               lambda v, L: "honestly we earn nothing monthly at the moment" if v == 0 else f"everyone's earnings add up to {amt(v, L)} monthly",
               lambda v, L: "we have zero income this month" if v == 0 else f"the whole family makes {amt(v, L)} per month",
               lambda v, L: "nothing comes in regularly" if v == 0 else f"our total family income is {amt(v, L)} a month"],
        L_FIL: [lambda v, L: "wala po kaming regular na kita ngayon" if v == 0 else f"mga {amt(v, L)} po kada buwan ang kinikita ng buong pamilya",
                lambda v, L: "wala pong pumapasok na kita sa amin ngayon" if v == 0 else f"ang pinagsamang kita po namin ay {amt(v, L)} isang buwan",
                lambda v, L: "wala po talaga kaming kinikita buwan-buwan" if v == 0 else f"{amt(v, L)} po ang pumapasok sa amin buwan-buwan",
                lambda v, L: "walang-wala po kami ngayon, walang kita" if v == 0 else f"kung pagsasamahin po lahat, {amt(v, L)} kada buwan",
                lambda v, L: "wala po kaming kita sa ngayon" if v == 0 else f"nasa {amt(v, L)} po ang kita ng pamilya bawat buwan"],
        L_TAG: [lambda v, L: "wala po kaming regular income ngayon" if v == 0 else f"around {amt(v, L)} po monthly ang total income ng family",
                lambda v, L: "zero po talaga ang income namin now" if v == 0 else f"{amt(v, L)} a month po, combined na lahat ng kita",
                lambda v, L: "wala pong pumapasok na income" if v == 0 else f"total po ng family income namin is {amt(v, L)} per month",
                lambda v, L: "wala po kaming kinikita monthly" if v == 0 else f"mga {amt(v, L)} po every month ang kita namin",
                lambda v, L: "walang income po kami for now" if v == 0 else f"combined po, {amt(v, L)} ang monthly income namin"]},
    "monthly_household_expenses": {
        L_EN: [lambda v, L: f"we spend roughly {amt(v, L)} a month on everything at home",
               lambda v, L: f"our monthly household spending comes to {amt(v, L)}",
               lambda v, L: f"about {amt(v, L)} goes out every month for the house",
               lambda v, L: f"all our household expenses add up to {amt(v, L)} monthly",
               lambda v, L: f"we need around {amt(v, L)} each month to run the house"],
        L_FIL: [lambda v, L: f"umaabot po sa {amt(v, L)} ang gastos namin buwan-buwan",
                lambda v, L: f"{amt(v, L)} po ang gastos sa bahay kada buwan",
                lambda v, L: f"nasa {amt(v, L)} po ang nauubos namin sa isang buwan",
                lambda v, L: f"mga {amt(v, L)} po ang kabuuang gastusin namin bawat buwan",
                lambda v, L: f"kailangan po namin ng mga {amt(v, L)} buwan-buwan para sa bahay"],
        L_TAG: [lambda v, L: f"mga {amt(v, L)} po monthly ang gastos namin sa bahay",
                lambda v, L: f"total expenses po namin ay {amt(v, L)} every month",
                lambda v, L: f"{amt(v, L)} po per month ang household expenses",
                lambda v, L: f"nasa {amt(v, L)} po yung monthly gastos namin",
                lambda v, L: f"around {amt(v, L)} po ang nagagastos namin monthly"]},
    "monthly_utility_expenses": {
        L_EN: [lambda v, L: f"electricity and water together come to about {amt(v, L)} a month",
               lambda v, L: f"our power and water bills add up to {amt(v, L)} monthly",
               lambda v, L: f"we pay {amt(v, L)} a month for utilities",
               lambda v, L: f"the two bills total {amt(v, L)} every month",
               lambda v, L: f"utilities cost us around {amt(v, L)} per month"],
        L_FIL: [lambda v, L: f"sa kuryente at tubig po, mga {amt(v, L)} kada buwan",
                lambda v, L: f"ang pinagsamang bayarin po sa ilaw at tubig ay {amt(v, L)}",
                lambda v, L: f"{amt(v, L)} po ang binabayaran namin sa kuryente at tubig buwan-buwan",
                lambda v, L: f"nasa {amt(v, L)} po ang ilaw at tubig namin isang buwan",
                lambda v, L: f"umaabot po sa {amt(v, L)} ang kuryente at tubig kada buwan"],
        L_TAG: [lambda v, L: f"mga {amt(v, L)} po monthly ang bills sa kuryente at tubig",
                lambda v, L: f"{amt(v, L)} po yung Meralco plus water bill namin every month",
                lambda v, L: f"combined po, {amt(v, L)} per month ang utilities",
                lambda v, L: f"{amt(v, L)} po ang total ng bills namin monthly",
                lambda v, L: f"around {amt(v, L)} po ang binabayaran namin sa utilities"]},
    "cost_of_treatment": {
        L_EN: [lambda v, L: f"the quotation the billing office gave us is {amt(v, L)}",
               lambda v, L: f"they told us the treatment will cost {amt(v, L)}",
               lambda v, L: f"the estimate from the clinic is {amt(v, L)}",
               lambda v, L: f"the procedure is quoted at {amt(v, L)}",
               lambda v, L: f"we were told it would come to {amt(v, L)} in total"],
        L_FIL: [lambda v, L: f"ayon po sa quotation, {amt(v, L)} ang magagastos",
                lambda v, L: f"{amt(v, L)} po ang sinabi ng billing para sa gamutan",
                lambda v, L: f"ang estimate po para sa procedure ay {amt(v, L)}",
                lambda v, L: f"{amt(v, L)} po ang nakasulat sa quotation na ibinigay sa amin",
                lambda v, L: f"aabot daw po sa {amt(v, L)} ang kabuuang gastos"],
        L_TAG: [lambda v, L: f"{amt(v, L)} po yung quotation from billing",
                lambda v, L: f"ang estimate po for the treatment ay {amt(v, L)}",
                lambda v, L: f"{amt(v, L)} po ang total cost sabi ng billing",
                lambda v, L: f"sa quotation po, {amt(v, L)} lahat-lahat",
                lambda v, L: f"na-quote po kami ng {amt(v, L)} for the procedure"]},
    "employment_status": {
        L_EN: [lambda v, L: vp(EMP, L, v), lambda v, L: f"right now, {vp(EMP, L, v)}", lambda v, L: f"these days {vp(EMP, L, v)}",
               lambda v, L: f"to answer your question, {vp(EMP, L, v)}", lambda v, L: f"at the moment {vp(EMP, L, v)}"],
        L_FIL: [lambda v, L: vp(EMP, L, v), lambda v, L: f"sa ngayon po, {vp(EMP, L, v)}", lambda v, L: f"sa kasalukuyan, {vp(EMP, L, v)}",
                lambda v, L: f"ang totoo po, {vp(EMP, L, v)}", lambda v, L: f"ngayong taon po, {vp(EMP, L, v)}"],
        L_TAG: [lambda v, L: vp(EMP, L, v), lambda v, L: f"currently po, {vp(EMP, L, v)}", lambda v, L: f"for now po, {vp(EMP, L, v)}",
                lambda v, L: f"actually po, {vp(EMP, L, v)}", lambda v, L: f"sa ngayon po, {vp(EMP, L, v)}"]},
    "housing_status": {
        L_EN: [lambda v, L: vp(HOUSE, L, v), lambda v, L: f"as for our home, {vp(HOUSE, L, v)}", lambda v, L: f"as for the place we live in, {vp(HOUSE, L, v)}",
               lambda v, L: f"our arrangement is that {vp(HOUSE, L, v)}", lambda v, L: f"where we live, {vp(HOUSE, L, v)}"],
        L_FIL: [lambda v, L: vp(HOUSE, L, v), lambda v, L: f"tungkol po sa bahay, {vp(HOUSE, L, v)}", lambda v, L: f"sa tinitirhan po namin, {vp(HOUSE, L, v)}",
                lambda v, L: f"ang ayos po namin ay {vp(HOUSE, L, v)}", lambda v, L: f"sa ngayon po, {vp(HOUSE, L, v)}"],
        L_TAG: [lambda v, L: vp(HOUSE, L, v), lambda v, L: f"sa house po namin, {vp(HOUSE, L, v)}", lambda v, L: f"about sa bahay po, {vp(HOUSE, L, v)}",
                lambda v, L: f"ang setup po namin, {vp(HOUSE, L, v)}", lambda v, L: f"currently po, {vp(HOUSE, L, v)}"]},
    "laterality": {
        L_EN: [lambda v, L: f"it's {vp(EYE, L, v)} that needs the treatment", lambda v, L: f"the doctor said it's {vp(EYE, L, v)}",
               lambda v, L: f"they're going to treat {vp(EYE, L, v)}", lambda v, L: f"the problem is in {vp(EYE, L, v)}",
               lambda v, L: f"it's {vp(EYE, L, v)}, that's the one with the problem"],
        L_FIL: [lambda v, L: f"ang {vp(EYE, L, v)} po ang gagamutin", lambda v, L: f"sabi po ng doktor, sa {vp(EYE, L, v)}",
                lambda v, L: f"sa {vp(EYE, L, v)} po ang may problema", lambda v, L: f"ang {vp(EYE, L, v)} po ang ipapagamot ko",
                lambda v, L: f"yung {vp(EYE, L, v)} po ang apektado"],
        L_TAG: [lambda v, L: f"{vp(EYE, L, v)} po ang ita-treat", lambda v, L: f"sabi ng doctor po, {vp(EYE, L, v)}",
                lambda v, L: f"yung problem po is sa {vp(EYE, L, v)}", lambda v, L: f"{vp(EYE, L, v)} po yung affected",
                lambda v, L: f"sa {vp(EYE, L, v)} po gagawin yung procedure"]},
    "medical_procedure": {
        L_EN: [lambda v, L: f"the doctor said {vp(PROC, L, v)}", lambda v, L: f"based on my last check-up, {vp(PROC, L, v)}",
               lambda v, L: f"what they advised is that {vp(PROC, L, v)}", lambda v, L: f"from what the doctor explained, {vp(PROC, L, v)}",
               lambda v, L: f"the clinic told me {vp(PROC, L, v)}"],
        L_FIL: [lambda v, L: f"sabi po ng doktor, {vp(PROC, L, v)}", lambda v, L: f"ayon po sa huling check-up ko, {vp(PROC, L, v)}",
                lambda v, L: f"ang payo po sa akin ay {vp(PROC, L, v)}", lambda v, L: f"ipinaliwanag po ng doktor na {vp(PROC, L, v)}",
                lambda v, L: f"sinabi po ng klinika na {vp(PROC, L, v)}"],
        L_TAG: [lambda v, L: f"sabi ng doctor po, {vp(PROC, L, v)}", lambda v, L: f"based sa last check-up ko po, {vp(PROC, L, v)}",
                lambda v, L: f"ang advice po sa akin, {vp(PROC, L, v)}", lambda v, L: f"na-explain po ng doctor na {vp(PROC, L, v)}",
                lambda v, L: f"sinabi po ng clinic na {vp(PROC, L, v)}"]},
}

# ============================================================================ context sentences (value-neutral), >=5 per bank
CTX = {
    "household_size": {L_EN: ["We all share one small house near the market.", "It gets crowded, but we manage.", "We've been living together like this for years.",
                              "Everyone helps out with the chores at home.", "My family takes turns bringing me to my check-ups."],
                       L_FIL: ["Sama-sama po kami sa maliit na bahay.", "Masikip po minsan pero nagkakasya naman.", "Matagal na po kaming ganito kasama-sama.",
                               "Nagtutulungan po kami sa gawaing bahay.", "Salitan po sila sa paghatid sa akin dito sa klinika."],
                       L_TAG: ["Medyo masikip po yung house pero okay lang.", "Matagal na po kaming magkakasama sa bahay.", "Nagtutulungan po kami sa chores sa bahay.",
                               "Sila po ang salitan na naghahatid sa akin sa check-up.", "Simple lang po yung bahay namin pero sapat na."]},
    "number_of_dependents": {L_EN: ["Prices keep going up, so it's not easy.", "I do my best even with my eye problem.", "That's why this assistance matters to us.",
                                    "My eyesight affects how much I can provide.", "We try to budget everything carefully."],
                             L_FIL: ["Mahal po ng bilihin ngayon kaya hirap kami.", "Ginagawa ko po ang lahat kahit malabo ang mata ko.",
                                     "Kaya malaking tulong po talaga ang assistance.", "Kinukulang po kami lalo na ngayong may sakit ako.", "Tinitipid po namin ang lahat."],
                             L_TAG: ["Medyo mahirap po talaga ngayon sa budget.", "Ginagawa ko po best ko kahit may problem ang mata ko.",
                                     "Kaya malaking help po talaga itong assistance.", "Tight po talaga yung budget namin.", "Tipid po kami sa lahat ng bagay."]},
    "monthly_family_income": {L_EN: ["It barely covers our basic needs.", "It's not always enough once the bills come in.", "We try to make it last until the next payday.",
                                     "That's what we have to work with every month.", "It has been harder since my vision got worse."],
                              L_FIL: ["Halos sapat lang po sa pangunahing pangangailangan.", "Kulang pa po minsan kapag dumating ang mga bayarin.",
                                      "Pinagkakasya po namin hanggang sa susunod na sahod.", "Iyon po ang inaasahan namin bawat buwan.", "Mas humirap po simula nang lumabo ang mata ko."],
                              L_TAG: ["Sakto lang po sa basic needs namin.", "Minsan kulang pa po pag dumating ang bills.", "Pinapaabot po namin hanggang next sahod.",
                                      "Yun lang po talaga ang budget namin monthly.", "Mas humirap po since lumabo yung mata ko."]},
    "monthly_household_expenses": {L_EN: ["Food and transportation take up most of it.", "My maintenance medicines are a big part of that.", "Rice and viand alone eat up a lot of it.",
                                          "We cut back wherever we can.", "That includes the small loan we are paying off."],
                                   L_FIL: ["Karamihan po napupunta sa pagkain at pamasahe.", "Malaking bahagi po niyan ay para sa maintenance kong gamot.",
                                           "Bigas at ulam pa lang po malaki na ang nauubos.", "Tinitipid po namin hangga't kaya.", "Kasama na po riyan ang maliit naming utang."],
                                   L_TAG: ["Most po napupunta sa food at pamasahe.", "Malaking part po niyan yung maintenance meds ko.", "Bigas at ulam pa lang po malaki na.",
                                           "Nagtitipid po kami as much as possible.", "Kasama na po diyan yung maliit naming loan."]},
    "monthly_utility_expenses": {L_EN: ["It goes up in summer because of the electric fan.", "We try to switch off the lights early to save.", "The water bill is the smaller part of it.",
                                        "We share one meter with the family next door.", "We pay it at the payment center near our house."],
                                 L_FIL: ["Tumataas po iyan tuwing tag-init dahil sa electric fan.", "Maaga po kaming nagpapatay ng ilaw para makatipid.",
                                         "Mas maliit po ang bayad sa tubig.", "Isang metro lang po kami kasama ang kapitbahay.", "Binabayaran po namin sa malapit na payment center."],
                                 L_TAG: ["Tumataas po yan pag summer dahil sa electric fan.", "Maaga po kami nagpapatay ng ilaw para makatipid.", "Mas maliit po yung sa water.",
                                         "Shared po kami ng metro sa kapitbahay.", "Sa payment center po namin binabayaran."]},
    "cost_of_treatment": {L_EN: ["That's the amount written on the quotation from billing.", "We really can't cover that on our own.", "The doctor said it shouldn't be delayed.",
                                 "That's why we're asking for assistance today.", "We were given the quotation during my last visit."],
                          L_FIL: ["Iyan po ang nakasulat sa quotation mula sa billing.", "Hindi po talaga namin kaya iyan nang mag-isa.", "Sabi po ng doktor huwag nang patagalin.",
                                  "Kaya po kami humihingi ng tulong ngayon.", "Ibinigay po sa amin ang quotation noong huling balik ko."],
                          L_TAG: ["Yan po ang nakalagay sa quotation from billing.", "Hindi po namin kaya yan on our own.", "Sabi ng doctor po, huwag na i-delay.",
                                  "Kaya po kami nag-apply for assistance.", "Binigay po yung quotation nung last visit ko."]},
    "employment_status": {L_EN: ["My eyesight has made everyday tasks harder.", "My family helps when money is tight.", "I'd like to keep providing as much as I can.",
                                 "That's been my situation for a while now.", "I come to my check-ups whenever I can."],
                          L_FIL: ["Mas humirap po ang araw-araw dahil sa mata ko.", "Tumutulong po ang pamilya kapag kapos.", "Gusto ko pa rin pong makatulong hangga't kaya.",
                                  "Matagal-tagal na po akong ganito.", "Pumupunta po ako sa check-up kapag kaya."],
                          L_TAG: ["Mas mahirap po ang daily tasks dahil sa mata ko.", "Tumutulong po ang family pag kapos.", "Gusto ko pa rin pong makatulong as much as I can.",
                                  "Matagal na po yung ganitong situation ko.", "Pumupunta po ako sa check-up pag kaya."]},
    "housing_status": {L_EN: ["We've been living in that area for many years.", "The house is small but it keeps us safe.", "The roof leaks a little when it rains hard.",
                              "It's near the main road, so it's easy to get a ride here.", "Our neighbors are mostly relatives."],
                       L_FIL: ["Matagal na po kaming nakatira sa lugar na iyon.", "Maliit po ang bahay pero ligtas naman.", "Tumutulo po nang kaunti ang bubong kapag malakas ang ulan.",
                               "Malapit po sa kalsada kaya madaling sumakay papunta rito.", "Karamihan po ng kapitbahay namin ay kamag-anak."],
                       L_TAG: ["Matagal na po kami sa area na yun.", "Maliit lang po yung house pero safe naman.", "May tulo po yung bubong pag malakas ang ulan.",
                               "Malapit po sa main road kaya madali pumunta dito.", "Relatives po halos yung mga kapitbahay namin."]},
    "laterality": {L_EN: ["It has been blurry for a few months now.", "It was checked again during my last visit.", "I have trouble reading because of it.",
                          "It started getting cloudy last year.", "I can barely see the TV clearly anymore."],
                   L_FIL: ["Ilang buwan na pong malabo.", "Sinuri po ulit noong huling balik ko.", "Nahihirapan na po akong magbasa dahil diyan.",
                           "Nagsimula pong lumabo noong isang taon.", "Hindi ko na po masyadong makita ang TV."],
                   L_TAG: ["Ilang months na pong blurry.", "Na-check po ulit nung last visit ko.", "Hirap na po akong magbasa dahil diyan.",
                           "Nag-start po lumabo last year.", "Hindi ko na po masyado makita yung TV."]},
    "medical_procedure": {L_EN: ["My next follow-up is already scheduled.", "They explained the steps to me and my daughter.", "I just hope it can be done soon.",
                                 "I was given instructions to prepare for it.", "The doctor answered all our questions about it."],
                          L_FIL: ["Naka-schedule na po ang susunod kong balik.", "Ipinaliwanag po sa akin at sa anak ko ang mga hakbang.", "Sana po magawa na agad.",
                                  "Binigyan po ako ng mga bilin para maghanda.", "Sinagot po ng doktor lahat ng tanong namin."],
                          L_TAG: ["Naka-schedule na po yung next follow-up ko.", "Na-explain po sa amin ng anak ko yung steps.", "Sana po magawa na soon.",
                                  "Binigyan po ako ng instructions para mag-prepare.", "Sinagot po ni doc lahat ng questions namin."]},
}

# ============================================================================ partial (range) frames, >=5 per bank
PARTIAL = {
    "count": {L_EN: ["maybe {a} or {b}, it changes when my nephew stays over", "somewhere between {a} and {b}, I'm honestly not sure of the exact number",
                     "probably {a} to {b}, depending on who is home that month", "I'd say {a} or {b}, I can't give an exact count", "around {a} to {b}, it varies"],
              L_FIL: ["mga {a} o {b} po, depende kung umuuwi ang pamangkin ko", "nasa {a} hanggang {b} po siguro, hindi ko po matiyak",
                      "{a} o {b} po, nag-iiba-iba po kasi", "siguro po {a} hanggang {b}, hindi ko po alam ang eksakto", "mga {a} hanggang {b} po, depende sa buwan"],
              L_TAG: ["{a} or {b} po, depende minsan", "around {a} to {b} po, hindi ko sure yung exact", "siguro {a} hanggang {b} po, nag-iiba kasi",
                      "mga {a} or {b} po, depende sa umuuwi", "between {a} and {b} po siguro"]},
    "money": {L_EN: ["somewhere between {a} and {b}, I'm not sure of the exact amount", "probably {a} to {b}; my daughter handles it so I can't say exactly",
                     "it varies, roughly {a} up to {b}", "maybe {a} to {b}, I'd have to check the receipts", "I think between {a} and {b}, it changes every month"],
              L_FIL: ["mga {a} hanggang {b} po siguro, hindi ko po matiyak", "nasa pagitan po ng {a} at {b}, ang anak ko po kasi ang may hawak",
                      "pabago-bago po, mga {a} hanggang {b}", "siguro po {a} hanggang {b}, titingnan ko pa po ang resibo", "mga {a} o hanggang {b} po, nag-iiba bawat buwan"],
              L_TAG: ["siguro around {a} to {b} po, hindi ko sure yung exact", "between {a} and {b} po, si anak kasi ang nagha-handle",
                      "nag-iiba po, mga {a} up to {b}", "mga {a} to {b} po, check ko pa yung receipts", "around {a} hanggang {b} po, depende sa month"]},
}

# ============================================================================ hard negatives, >=5 per bank
ADJ = {
    "household_size": {L_EN: ["Our house is near the public market, about twenty minutes from here by jeep.", "My grandchildren go to the public school just behind our street.",
                              "The house is small, but it's close to the barangay hall and the health center.", "We moved to our current place after the flood a few years ago.",
                              "My wife takes care of the house while I'm here at the clinic."],
                       L_FIL: ["Malapit lang po sa palengke ang bahay namin, mga dalawampung minuto mula rito.", "Sa pampublikong paaralan po sa likod ng kalye namin nag-aaral ang mga apo ko.",
                               "Malapit po ang bahay namin sa barangay hall at health center.", "Lumipat po kami sa tinitirhan namin ngayon pagkatapos ng baha.",
                               "Ang asawa ko po ang nag-aasikaso ng bahay habang nandito ako."],
                       L_TAG: ["Malapit lang po sa market yung house namin, twenty minutes by jeep.", "Yung mga apo ko po nag-aaral sa public school sa likod ng street namin.",
                               "Malapit po yung bahay sa barangay hall at health center.", "Lumipat po kami sa current place namin after nung baha.",
                               "Si misis po ang nag-aasikaso ng bahay habang nandito ako."]},
    "number_of_dependents": {L_EN: ["My grandson is the one who brings me to my check-ups every month.", "My eldest son drove me here today because I can't commute alone anymore.",
                                    "My youngest is in college now, studying to be a nurse.", "My daughter is waiting outside with our papers.",
                                    "My niece helps me with my eye drops every night."],
                             L_FIL: ["Ang apo ko po ang naghahatid sa akin sa check-up buwan-buwan.", "Ang panganay ko po ang naghatid sa akin dahil hindi na ako makabiyahe mag-isa.",
                                     "Nasa kolehiyo na po ang bunso ko, nag-aaral ng nursing.", "Nasa labas po ang anak ko, hawak ang mga papeles namin.",
                                     "Ang pamangkin ko po ang tumutulong sa pagpatak ng gamot sa mata ko gabi-gabi."],
                             L_TAG: ["Yung apo ko po ang naghahatid sa akin sa check-up every month.", "Si panganay po ang nag-drive sa akin today kasi hindi na ako makabiyahe mag-isa.",
                                     "Nasa college na po yung bunso ko, nursing po.", "Nasa labas po yung anak ko, dala yung papers namin.",
                                     "Yung pamangkin ko po tumutulong sa eye drops ko every night."]},
    "monthly_family_income": {L_EN: ["My husband drives a tricycle and leaves before sunrise every day.", "My son gets paid every fifteenth and thirtieth of the month.",
                                     "My daughter works abroad as a caregiver and calls us every Sunday.", "My wife used to sell kakanin, but she stopped when I got sick.",
                                     "We also tend a small vegetable plot behind the house."],
                              L_FIL: ["Si mister po ay namamasada ng tricycle bago pa sumikat ang araw.", "Tuwing kinsenas at katapusan po ang sahod ng anak ko.",
                                      "Nasa abroad po ang anak ko bilang caregiver, tumatawag po siya tuwing Linggo.", "Nagtitinda po dati ng kakanin ang asawa ko pero tumigil nang magkasakit ako.",
                                      "May maliit din po kaming taniman ng gulay sa likod ng bahay."],
                              L_TAG: ["Si mister po nagta-tricycle, umaalis siya before sunrise.", "Every 15th and 30th po ang sahod ng anak ko.",
                                      "Yung anak ko po caregiver sa abroad, tumatawag every Sunday.", "Nagbebenta po dati si misis ng kakanin pero tumigil nung nagkasakit ako.",
                                      "May maliit din po kaming vegetable garden sa likod ng bahay."]},
    "monthly_household_expenses": {L_EN: ["We usually buy groceries at the wet market on Saturdays.", "My wife keeps a small notebook of everything we buy for the house.",
                                          "We cook at home most days because eating out is too expensive.", "We buy rice by the sack when there's a sale at the market.",
                                          "The jeepney fare to the clinic went up again last month."],
                                   L_FIL: ["Sa palengke po kami namimili tuwing Sabado.", "May maliit pong kuwaderno si misis ng lahat ng binibili namin para sa bahay.",
                                           "Sa bahay po kami nagluluto halos araw-araw dahil mahal kumain sa labas.", "Bumibili po kami ng bigas nang sako kapag may sale sa palengke.",
                                           "Tumaas na naman po ang pamasahe sa jeep papunta rito noong isang buwan."],
                                   L_TAG: ["Sa wet market po kami nagga-grocery every Saturday.", "May notebook po si misis ng lahat ng binibili namin sa bahay.",
                                           "Lutong-bahay po kami most days kasi mahal kumain sa labas.", "Bumibili po kami ng bigas per sako pag may sale.",
                                           "Tumaas na naman po yung pamasahe sa jeep papunta dito last month."]},
    "monthly_utility_expenses": {L_EN: ["My son pays the electric bill online using his phone.", "We had a brownout in our barangay for almost a whole day last week.",
                                        "The water gets cut off some mornings, so we store some in drums.", "The meter reader usually comes during the first week of the month.",
                                        "We switched to LED bulbs last year on my nephew's advice."],
                                 L_FIL: ["Ang anak ko po ang nagbabayad ng kuryente gamit ang cellphone niya.", "Nag-brownout po sa barangay namin nang halos buong araw noong isang linggo.",
                                         "Minsan po nawawalan ng tubig sa umaga kaya nag-iipon kami sa drum.", "Karaniwang dumadaan po ang taga-basa ng metro sa unang linggo ng buwan.",
                                         "Nagpalit po kami ng LED na bumbilya noong isang taon."],
                                 L_TAG: ["Si anak po ang nagbabayad ng Meralco through GCash.", "Nag-brownout po sa barangay namin almost whole day last week.",
                                         "Minsan po walang tubig sa umaga kaya nag-iipon kami sa drum.", "Usually po first week ng month dumadaan yung meter reader.",
                                         "Nag-switch po kami sa LED bulbs last year."]},
    "cost_of_treatment": {L_EN: ["We already went to the billing office this morning before coming here.", "The doctor explained the procedure itself takes about an hour.",
                                 "The billing staff told us to come back after the social worker's assessment.", "We were asked to bring a valid ID and the referral letter.",
                                 "The pharmacy downstairs gave us a list of the eye drops I'll need."],
                          L_FIL: ["Pumunta na po kami sa billing kaninang umaga bago rito.", "Ipinaliwanag po ng doktor na mga isang oras lang ang mismong procedure.",
                                  "Pinababalik po kami ng billing pagkatapos ng assessment ng social worker.", "Pinadala po sa amin ang valid ID at ang referral letter.",
                                  "Binigyan po kami ng botika sa baba ng listahan ng mga patak sa mata."],
                          L_TAG: ["Nag-inquire na po kami sa billing kaninang umaga.", "Sabi ng doctor po, mga one hour lang yung mismong procedure.",
                                  "Pinapabalik po kami ng billing after ng assessment ng social worker.", "Pinadala po sa amin yung valid ID at referral letter.",
                                  "Binigyan po kami ng pharmacy ng list ng eye drops na kailangan ko."]},
    "employment_status": {L_EN: ["My eyesight gets blurry when I try to read small print.", "I finished high school back in the province before moving to Manila.",
                                 "I used to love driving long distances when I was younger.", "I wake up early every day out of habit.",
                                 "I took a vocational course in electronics a long time ago."],
                          L_FIL: ["Lumalabo po ang paningin ko kapag nagbabasa ng maliliit na letra.", "Nagtapos po ako ng high school sa probinsya bago lumuwas ng Maynila.",
                                  "Mahilig po akong magmaneho nang malayo noong bata pa ako.", "Maaga po akong gumigising araw-araw, nakasanayan na.",
                                  "Kumuha po ako ng vocational course sa electronics noon."],
                          L_TAG: ["Blurry po yung vision ko pag nagbabasa ng small print.", "Grumaduate po ako ng high school sa province bago lumipat sa Manila.",
                                  "Mahilig po ako mag-drive ng malayo nung bata pa ako.", "Maaga po ako nagigising everyday, nakasanayan na.",
                                  "Nag-vocational course po ako sa electronics dati."]},
    "housing_status": {L_EN: ["Our house has two small rooms and a kitchen at the back.", "We've lived in the same barangay for over twenty years.",
                              "The roof leaks a little whenever there's a strong typhoon.", "There's a small sari-sari store right across from our house.",
                              "Our street floods during heavy rains, so we raised the floor."],
                       L_FIL: ["Dalawang maliit na kwarto at kusina sa likod po ang bahay namin.", "Mahigit dalawampung taon na po kami sa iisang barangay.",
                               "Tumutulo po nang kaunti ang bubong tuwing may malakas na bagyo.", "May maliit pong sari-sari store sa tapat ng bahay namin.",
                               "Bumabaha po sa kalye namin kaya itinaas namin ang sahig."],
                       L_TAG: ["Two small rooms at kitchen po yung house namin.", "Twenty years na po kami sa same barangay.",
                               "May tulo po yung roof pag malakas ang bagyo.", "May sari-sari store po sa tapat ng bahay namin.",
                               "Bumabaha po sa street namin kaya tinaasan namin yung floor."]},
    "laterality": {L_EN: ["The doctor said it's a cataract and it has been getting worse.", "My vision has been blurry for about six months now.",
                          "It started after I had a high fever last year.", "I see halos around the lights at night.", "My mother had the same eye problem when she was my age."],
                   L_FIL: ["Sabi po ng doktor ay katarata daw at lumalala na.", "Mga anim na buwan na pong malabo ang paningin ko.",
                           "Nagsimula po iyan pagkatapos kong magkaroon ng mataas na lagnat noong isang taon.", "May nakikita po akong bilog sa paligid ng ilaw kapag gabi.",
                           "Ganito rin po ang naging sakit sa mata ng nanay ko noon."],
                   L_TAG: ["Sabi ng doctor po, katarata daw at lumalala na.", "Mga six months na pong blurry yung vision ko.",
                           "Nag-start po yan after ako magka-high fever last year.", "May nakikita po akong halo sa ilaw pag gabi.",
                           "Ganito rin po yung eye problem ng nanay ko dati."]},
    "medical_procedure": {L_EN: ["My next check-up is in two weeks, on a Tuesday morning.", "Dr. Garcia has been handling my case since last year.",
                                 "I was told to stop my aspirin a few days before coming back.", "We had my blood pressure checked downstairs earlier.",
                                 "The nurse gave me a schedule and a list of reminders."],
                          L_FIL: ["Sa makalawang linggo po ang balik ko, Martes ng umaga.", "Si Dr. Garcia po ang may hawak sa akin mula noong isang taon.",
                                  "Pinahinto po muna sa akin ang aspirin ilang araw bago bumalik.", "Kinuhanan po ako ng blood pressure sa baba kanina.",
                                  "Binigyan po ako ng nurse ng schedule at listahan ng paalala."],
                          L_TAG: ["Next check-up ko po in two weeks, Tuesday morning.", "Si Dr. Garcia po ang doctor ko since last year.",
                                  "Pinastop po muna yung aspirin ko few days before bumalik.", "Na-check po yung BP ko sa baba kanina.",
                                  "Binigyan po ako ng nurse ng schedule at reminders."]},
}
OFFTOPIC = {L_EN: ["Sorry, is the restroom on this floor? I've been waiting since early this morning.", "My companion is still parking outside; can we wait for her before we continue?",
                   "Can I sit down for a moment first? I feel a bit dizzy from the eye drops.", "Sorry, my phone keeps ringing, it's my daughter asking where I am.",
                   "What time does the pharmacy downstairs close? I still need to buy my eye drops."],
            L_FIL: ["Pasensya na po, saan po ba ang CR dito? Kanina pa po ako naghihintay.", "Nasa labas pa po ang kasama ko, nagpaparada, puwede po bang hintayin muna natin siya?",
                    "Puwede po ba akong maupo muna? Medyo nahihilo po ako sa pinatak na gamot.", "Pasensya na po, tumatawag po ang anak ko, hinahanap po ako.",
                    "Anong oras po nagsasara ang botika sa baba? Bibili pa po ako ng patak sa mata."],
            L_TAG: ["Sorry po, saan po yung CR dito? Kanina pa po ako naghihintay.", "Nasa labas pa po yung kasama ko, nagpa-park, pwede po hintayin muna natin siya?",
                    "Pwede po bang umupo muna ako? Medyo nahihilo po ako sa eye drops.", "Sorry po, tumatawag yung anak ko, hinahanap po ako.",
                    "Anong oras po nagsasara yung pharmacy sa baba? Bibili pa po ako ng eye drops."]}
OPEN = {L_EN: ["", "", "", "Ma'am, ", "Okay, ", "Oh, ", "So, ", "Right, "],
        L_FIL: ["", "", "", "Ay, ", "Ma'am, ", "Ah, ", "Naku, ", "Opo, "],
        L_TAG: ["", "", "", "Ma'am, ", "Ah, ", "Okay po, ", "So po, ", "Ay, "]}
RELATED = {"household_size": {"number_of_dependents"}, "number_of_dependents": {"household_size"},
           "monthly_household_expenses": {"monthly_utility_expenses", "monthly_family_income"},
           "monthly_utility_expenses": {"monthly_household_expenses"}, "monthly_family_income": {"monthly_household_expenses", "employment_status"},
           "employment_status": {"monthly_family_income"}, "laterality": set(), "medical_procedure": {"cost_of_treatment"},
           "cost_of_treatment": {"medical_procedure"}, "housing_status": set()}
NUMERIC = ["household_size", "number_of_dependents", "monthly_family_income", "monthly_household_expenses", "monthly_utility_expenses", "cost_of_treatment"]


def for_split(bank: list, split: str):
    idx = [i for i in range(len(bank)) if i % 5 in SPLIT_SLOT[split]]
    i = rng.choice(idx)
    return i, bank[i]


def sentence(s: str) -> str:
    s = s.strip()
    s = s[0].upper() + s[1:]
    return s if s.endswith((".", "?", "!")) else s + "."


def with_open(L: str, s: str) -> str:
    o = rng.choice(OPEN[L])
    if o and not s.startswith(("I ", "I'm", "I'd", "I've", "Dr.", "₱")):
        s = s[0].lower() + s[1:]
    return o + s if o else s


def parse_val(cat: str, v: str):
    return int(float(v)) if cat in NUMERIC else v


def render(row: dict) -> tuple[str | None, str]:
    cat, L, scn, sp = row["question_category"], row["language"], row["scenario_type"], row["split"]
    if scn == "missing":
        return None, f"NAT_{cat}_{L}_missing_{sp}"
    if scn in ("match", "conflict", "no_evidence"):
        v = parse_val(cat, row["expected_extraction"])
        fi, frame = for_split(CORE[cat][L], sp)
        ci, ctx = for_split(CTX[cat][L], sp)
        if cat == "monthly_family_income" and v == 0 and ci in (0, 1, 2):
            ctx = {L_EN: "Relatives help us with food for now.", L_FIL: "Tumutulong po ang mga kamag-anak sa pagkain namin.",
                   L_TAG: "Tumutulong po muna yung relatives sa food namin."}[L]
        if cat == "number_of_dependents" and v == 0:
            ctx = {L_EN: "If anything, my children are the ones helping me.", L_FIL: "Ako pa nga po ang tinutulungan ng mga anak ko.",
                   L_TAG: "Ako pa nga po yung tinutulungan ng mga anak ko."}[L] if rng.random() < .5 else ctx
        text = with_open(L, sentence(frame(v, L))) + " " + ctx
        return text, f"NAT_{cat}_{L}_value_f{fi}_c{ci}"
    if scn == "partial":
        lo, hi = [int(x) for x in row["expected_extraction"].split("-")]
        kind = "count" if cat in ("household_size", "number_of_dependents") else "money"
        fi, frame = for_split(PARTIAL[kind][L], sp)
        a, b = (cnt(lo, L), cnt(hi, L)) if kind == "count" else (amt(lo, L), amt(hi, L))
        if kind == "count" and lo == 0:
            a = {L_EN: "none", L_FIL: "wala", L_TAG: "wala"}[L]
        ci, ctx = for_split(CTX[cat][L], sp)
        topic = {"household_size": {L_EN: "For the people at home, ", L_FIL: "Sa nakatira po sa bahay, ", L_TAG: "Sa household po, "},
                 "number_of_dependents": {L_EN: "For people who depend on me, ", L_FIL: "Sa mga umaasa po sa akin, ", L_TAG: "Sa dependents ko po, "},
                 "monthly_family_income": {L_EN: "For our family income, ", L_FIL: "Sa kita po ng pamilya, ", L_TAG: "Sa family income po, "},
                 "monthly_household_expenses": {L_EN: "For our monthly expenses, ", L_FIL: "Sa gastos po sa bahay, ", L_TAG: "Sa monthly gastos po, "},
                 "monthly_utility_expenses": {L_EN: "For electricity and water, ", L_FIL: "Sa kuryente at tubig po, ", L_TAG: "Sa bills po sa kuryente at tubig, "},
                 "cost_of_treatment": {L_EN: "For the treatment quotation, ", L_FIL: "Sa quotation po ng gamutan, ", L_TAG: "Sa quotation po ng treatment, "}}[cat][L]
        if cat == "number_of_dependents" and lo == 0:
            ctx = rng.choice({L_EN: ["It depends on whether my grandson is staying with us.", "Sometimes my nephew needs help, sometimes not."],
                              L_FIL: ["Depende po kung nasa amin ang apo ko.", "Minsan po tinutulungan ko ang pamangkin ko, minsan hindi."],
                              L_TAG: ["Depende po kung nasa amin yung apo ko.", "Minsan po tinutulungan ko yung pamangkin ko, minsan hindi."]}[L])
        return topic + frame.format(a=a, b=b) + ". " + ctx, f"NAT_{cat}_{L}_range_f{fi}_c{ci}"
    # irrelevant: never states the asked slot
    kind = rng.choices(["adjacent", "cross", "offtopic"], [50, 32, 18])[0]
    if kind == "adjacent":
        fi, s = for_split(ADJ[cat][L], sp)
        extra = for_split(CTX[rng.choice([c for c in CTX if c != cat and c not in RELATED[cat]])][L], sp)[1] if rng.random() < .35 else ""
        return with_open(L, s) + (" " + extra if extra else ""), f"NAT_{cat}_{L}_negadj_f{fi}"
    if kind == "cross":
        other = rng.choice([c for c in CORE if c != cat and c not in RELATED[cat] and pd.notna(row.get(c))])
        v = parse_val(other, row[other])
        fi, frame = for_split(CORE[other][L], sp)
        ci, ctx = for_split(CTX[other][L], sp)
        if other == "monthly_family_income" and v == 0 or other == "number_of_dependents" and v == 0:
            ctx = ""
        return (with_open(L, sentence(frame(v, L))) + (" " + ctx if ctx else "")), f"NAT_{cat}_{L}_negcross_{other}_f{fi}"
    fi, s = for_split(OFFTOPIC[L], sp)
    return s, f"NAT_{cat}_{L}_negoff_f{fi}"


# ============================================================================ validation of semantics
WORDNUM = {w: i for i, w in enumerate(FIL_NUM)}


def numbers_in(text: str) -> set[int]:
    t = text.replace(",", "")
    out = set()
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(k\b|thousand|libong)?", t):
        n = float(m.group(1)) * (1000 if m.group(2) else 1)
        out.add(int(round(n)))
    for w, i in WORDNUM.items():
        if re.search(rf"\b{w}\b", text.lower()) and w != "wala":
            out.add(i)
    return out


KEYS = {"laterality": {"OD": r"right|kanan", "OS": r"left|kaliwa", "OU": r"both|dalawang mata|parehong"},
        "medical_procedure": {"Surgery": r"operation|surgery|operahan|operasyon", "Outpatient": r"outpatient|clinic procedure|sa klinika|sa clinic",
                              "Diagnostic / Consultation": r"consult|test|pagsusuri|check-up"}}


def states_value(cat: str, text: str, v) -> bool:
    if cat in NUMERIC:
        if cat == "monthly_family_income" and v == 0:
            return bool(re.search(r"no regular income|no income|nothing|zero|wala", text, re.I))
        if cat == "number_of_dependents" and v == 0:
            return bool(re.search(r"nobody|no one|don't have any|zero|none|wala", text, re.I))
        if cat == "household_size" and v == 1:
            return bool(re.search(r"alone|mag-isa", text, re.I))
        return v in numbers_in(text)
    if cat in KEYS:
        return bool(re.search(KEYS[cat][v], text, re.I))
    table = EMP if cat == "employment_status" else HOUSE
    return any(p.lower() in text.lower() for L in table for p in table[L][v])


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT.name} already exists; refusing to overwrite.")
    df = pd.read_csv(SRC, dtype=str, keep_default_na=False, na_values=[""])
    before = df.copy()
    assert df.shape == (2040, 63)
    excel_fixed = 0
    for c in df.columns:
        new = df[c].map(fix_excel_range)
        excel_fixed += int((new.astype(object).fillna("") != df[c].astype(object).fillna("")).sum())
        df[c] = new

    seen = set()
    bad = 0
    for i in df.index:
        row = df.loc[i].to_dict()
        for attempt in range(80):
            text, fam = render(row)
            if text is None:
                break
            key = (row["question"], text)
            ok = key not in seen and not any(b.lower() in text.lower() for b in BANNED)
            scn, cat = row["scenario_type"], row["question_category"]
            if ok and scn in ("match", "conflict", "no_evidence"):
                ok = states_value(cat, text, parse_val(cat, row["expected_extraction"]))
            if ok and scn == "partial":
                lo, hi = [int(x) for x in row["expected_extraction"].split("-")]
                ok = {lo, hi} <= numbers_in(text) or (cat in ("household_size", "number_of_dependents") and lo == 0 and hi in numbers_in(text))
            if ok and scn == "irrelevant" and pd.notna(row["reference_information"]):
                ref = row["reference_information"]
                if cat in NUMERIC:
                    ok = int(float(ref)) not in numbers_in(text) or int(float(ref)) <= 1
                elif cat in KEYS:
                    ok = not any(re.search(p, text, re.I) for p in KEYS[cat].values())
                else:
                    table = EMP if cat == "employment_status" else HOUSE
                    ok = not any(p.lower() in text.lower() for L in table for vals in table[L].values() for p in vals)
            if ok:
                break
        else:
            bad += 1
        if text is not None:
            seen.add((row["question"], text))
        df.at[i, "encoded_response"] = text
        df.at[i, "template_family"] = fam

    df.to_csv(OUT, index=False, encoding="utf-8-sig")

    # ---------------------------------------------------------------- proof
    raw = OUT.read_bytes()
    chk = pd.read_csv(OUT, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")
    label_cols = ["language", "interview_phase", "question_category", "reference_information", "expected_extraction", "relevance_status",
                  "scenario_type", "patient_group_id", "split", "question", "case_id"]
    exp_before = before[label_cols].copy(); exp_before["expected_extraction"] = exp_before["expected_extraction"].map(fix_excel_range)
    labels_same = chk[label_cols].fillna("<NA>").equals(exp_before.fillna("<NA>"))
    r = chk.encoded_response
    excel_pat = r"^(\d{1,2}-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)-\d{1,2})$"
    nonempty = chk[r.notna()]
    wc_b, wc_a = before.encoded_response.dropna().str.split().str.len(), r.dropna().str.split().str.len()
    ans = chk[chk.scenario_type.isin(["match", "conflict", "no_evidence", "partial"])].encoded_response.str.split().str.len()
    fam_split = chk.groupby("template_family").split.nunique()
    print("=" * 76)
    print(f"rows / columns                          {len(chk)} / {chk.shape[1]}   UTF-8 BOM: {raw[:3] == b'\xef\xbb\xbf'}")
    print(f"labels/ids/questions unchanged          {labels_same}  (except the Excel range fix)")
    print(f"Excel date-ranges fixed                 {excel_fixed}   remaining: {sum(chk[c].dropna().str.match(excel_pat).sum() for c in chk.columns)}")
    print(f"robotic filler strings remaining        {sum(r.dropna().str.contains(re.escape(b), case=False).sum() for b in BANNED)}")
    print(f"mojibake 'â±' / 'Ã' in file            {raw.decode('utf-8-sig').count('â±')} / {raw.decode('utf-8-sig').count('Ã')}   (₱ occurrences: {raw.decode('utf-8-sig').count('₱')})")
    print(f"missing rows blank                      {chk[chk.scenario_type == 'missing'].encoded_response.isna().all()}  ({(chk.scenario_type == 'missing').sum()} rows)")
    print(f"rows failing semantic validation        {bad}")
    print(f"duplicate (question, response) non-empty {nonempty.duplicated(['question', 'encoded_response']).sum()}")
    print(f"cross-split patient_group_id leakage    {(chk.groupby('patient_group_id').split.nunique() > 1).sum()}")
    print(f"template_family spanning >1 split        {(fam_split > 1).sum()}  (of {len(fam_split)} families)")
    print(f"avg words per response  before {wc_b.mean():.1f}  ->  after {wc_a.mean():.1f}   (answered rows after: mean {ans.mean():.1f}, "
          f"median {ans.median():.0f}, 12-30 words: {((ans >= 12) & (ans <= 30)).mean() * 100:.0f}%)")
    print(f"distinct responses before {before.encoded_response.nunique()} -> after {r.nunique()}")
    print("language x scenario (unchanged):"); print(pd.crosstab(chk.scenario_type, chk.language).to_string())

    rng2 = random.Random(7)
    picks = []
    for scn in ["match", "conflict", "partial", "no_evidence", "irrelevant", "irrelevant", "match", "partial", "conflict", "match"]:
        cand = chk[(chk.scenario_type == scn) & (~chk.index.isin(picks))]
        cand = cand[cand.language == [L_EN, L_FIL, L_TAG][len(picks) % 3]]
        picks.append(rng2.choice(list(cand.index)))
    print("\n10 before -> after samples")
    for i in picks:
        print(f"\n[{i}] {chk.at[i, 'language']} | {chk.at[i, 'interview_phase']} | {chk.at[i, 'question_category']} | {chk.at[i, 'scenario_type']} "
              f"| ref={chk.at[i, 'reference_information']} | expected={chk.at[i, 'expected_extraction']}")
        print(f"  Q:      {chk.at[i, 'question']}")
        print(f"  BEFORE: {before.at[i, 'encoded_response']}")
        print(f"  AFTER:  {chk.at[i, 'encoded_response']}")


if __name__ == "__main__":
    main()
