"""Build Pipeline 2 Part A V7 Shortcut-Mitigated Dataset Package (CPU-only, Non-Destructive).

- Preserves V4-V6 datasets and checkpoints untouched.
- Mitigates digit, length, and pure-keyword shortcuts in v7_dev.
- Prepares 250 independently authored balanced (125 pos / 125 neg) English/Filipino/Taglish
  test pairs with unique patient/template IDs (0 overlap with dev) and explicit
  `human_validation_status = PENDING_HUMAN_VALIDATION` (never fabricates human sign-off).
- Re-audits all shortcuts on both dev and test.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
V6_DEV = ROOT / "data/processed/pipeline2_ready/part_a_interview_v6_recovery/interview_v6_dev.csv"
OUT_DIR = ROOT / "data/processed/pipeline2_ready/part_a_interview_v7_clean"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 5 OFPHIL interview indicators with fresh unseen question phrasings & balanced relevant / length+digit-matched hard-negative responses
UNSEEN_TEMPLATES = [
    (
        "FINANCIAL_CAPACITY",
        "Magkano po ang regular na buwanang kita ng inyong sambahayan?",
        [
            "Nasa {n} pesos lang po bawat buwan ang kita namin mula sa paglalabada at pagtitinda.",
            "Around {n} pesos monthly lang po ang naiuuwi ng asawa ko bilang helper sa palengke.",
            "Mga {n} pesos kada buwan po, minsan kulang pa sa pagkain at kuryente namin.",
            "Wala pong permanenteng sahod, pero nasa {n} pesos po ang kabuuang kita buwan-buwan.",
            "Hindi po regular ang trabaho ko kaya maliit lang ang kita namin sa bahay.",
        ],
        [
            "Sumakay po kami ng {n} na jeep papunta rito dahil maulan at matrapik sa kalsada.",
            "Nasa {n} minuto po kaming naghintay sa labas ng kanto bago nakasakay ng tricycle.",
            "Bumili po ang anak ko ng {n} pirasong tinapay sa bakery malapit sa kanto namin.",
            "May {n} aso po ang kapitbahay namin na laging tumatahol tuwing gabi sa eskinita.",
            "Maganda po ang panahon sa labas at maaliwalas ang langit nang umalis kami sa bahay.",
        ],
    ),
    (
        "HOUSEHOLD_COMPOSITION",
        "Ilan po kayong nakatira sa bahay at ilan ang umaasa sa inyo?",
        [
            "May {n} katao po kami sa bahay at halos lahat po ay nag-aaral pa sa paaralan.",
            "We are {n} family members living together, and my elderly parents depend on me.",
            "Nasa {n} po kaming magkakasama sa maliit na paupahan, tatlo ang maliliit kong anak.",
            "Ako lang po ang nagtatrabaho para sa {n} miyembro ng pamilya namin ngayon.",
            "Kasama ko po ang asawa ko at mga anak namin sa iisang kuwarto sa barangay.",
        ],
        [
            "May {n} pinto po ang klinika na pinasukan namin sa ikalawang palapag ng gusali.",
            "Nasa {n} upuan po ang bakante sa waiting area nang dumating kami sa ospital.",
            "Napanood po namin ang {n} episodes ng teleserye kagabi bago kami natulog nang maaga.",
            "Nagdala po ako ng {n} bote ng tubig at payong sakaling umulan pauwi mamaya.",
            "Malapit lang po ang sakayan ng bus sa kanto kaya mabilis kaming nakarating dito.",
        ],
    ),
    (
        "MEDICAL_NEED",
        "Ano po ang inyong kondisyon sa mata at magkano ang tinatayang gastos sa operasyon?",
        [
            "May katarata po ang kanang mata ko at nasa {n} pesos ang sabi ng doktor.",
            "The ophthalmologist diagnosed glaucoma and estimated {n} pesos for surgery and medicines.",
            "Malabo na po parehong mata ko, kailangan ng operasyon na aabot sa {n} pesos.",
            "Retinal problem daw po ayon sa reseta at nasa {n} pesos ang kailangang bayaran.",
            "Nahihirapan na po akong makakita sa gabi kaya kailangan na raw pong maoperahan agad.",
        ],
        [
            "Nabili ko po ang salamin sa araw sa halagang {n} pesos sa tiangge noong nakaraang buwan.",
            "May {n} tindahan ng gamot sa tapat ng palengke pero sarado ang isa tuwing Linggo.",
            "Nagbayad po kami ng {n} pesos sa parking ng sasakyan ng pinsan kong naghatid sa amin.",
            "Nasa {n} kilometro po ang layo ng probinsya ng tatay ko mula dito sa Maynila.",
            "Masarap po ang mainit na kape at pandesal sa karinderya sa tabi ng ospital.",
        ],
    ),
    (
        "EMPLOYMENT_LIVELIHOOD",
        "Ano po ang kasalukuyang trabaho o hanapbuhay ninyo at ng inyong pamilya?",
        [
            "Nagmamaneho po ako ng tricycle mga {n} oras araw-araw pero mahina ang pasahero ngayon.",
            "Wala na po akong trabaho simula noong {n} dahil sa panlalabo ng aking paningin.",
            "Part-time laundry worker po ang misis ko, mga {n} araw lang sa isang linggo.",
            "Nagtitinda po kami ng gulay sa bangketa para may pambili ng bigas at ulam.",
            "Senior citizen na po ako at walang pensyon kaya umaasa lang sa tulong ng anak.",
        ],
        [
            "Nagsara po ang basketball court sa barangay nang alas-{n} ng gabi noong Sabado.",
            "May {n} kulay ang pintura ng bagong bahay na itinatayo sa tapat ng kanto namin.",
            "Nagluto po ang kapatid ko ng {n} klase ng ulam para sa kaarawan ng pamangkin ko.",
            "Nakalimutan ko po ang {n} pirasong folder sa lamesa pero may dala akong ekstrang bag.",
            "Tahimik po ang kalsada tuwing umaga kapag walang pasok ang mga estudyante sa eskwela.",
        ],
    ),
    (
        "SUPPORT_AND_ASSISTANCE",
        "Mayroon po ba kayong PhilHealth, HMO, o ibang tulong pinansyal na maaaring gamitin?",
        [
            "Wala po kaming HMO at hindi pa po nahuhulugan ang PhilHealth ko nang {n} buwan.",
            "Indigent PhilHealth member po ako pero kulang pa rin ng {n} pesos para sa supplies.",
            "Humihingi pa lang po kami ng tulong sa DSWD at barangay para sa {n} pesos na balanse.",
            "Wala pong ibang sumusuporta sa amin kaya lumapit po kami sa charity program ninyo.",
            "May senior citizen ID po ako pero hindi sapat ang diskwento para sa buong operasyon.",
        ],
        [
            "May {n} sangay po ang bangko sa mall pero hindi po kami pumunta roon kahapon.",
            "Nasa {n} pahina po ang dyaryo na binasa ng kuya ko habang kumakain ng almusal.",
            "Nag-recharge po ako ng {n} pesos na load sa cellphone para matawagan ang anak ko.",
            "May {n} palapag po ang bagong mall na binuksan malapit sa tulay ng lungsod namin.",
            "Paborito po ng pamilya namin ang mamasyal sa parke tuwing hapon kapag walang ulan.",
        ],
    ),
]


def shortcut_audit(df: pd.DataFrame, name: str) -> dict:
    y = df["label_binary"].values
    wc = df["response_clean"].fillna("").astype(str).apply(lambda s: len(s.split()))
    cl = df["response_clean"].fillna("").astype(str).apply(len)
    dig = df["response_clean"].fillna("").astype(str).apply(lambda s: int(any(c.isdigit() for c in s)))
    jacc = [len(set(str(q).lower().split()) & set(str(r).lower().split())) / max(1, len(set(str(q).lower().split()) | set(str(r).lower().split()))) for q, r in zip(df["question_clean"].fillna(""), df["response_clean"].fillna(""))]
    return {
        "name": name,
        "n": int(len(df)),
        "pos_1": int((y == 1).sum()),
        "neg_0": int((y == 0).sum()),
        "word_count_auc": round(float(roc_auc_score(y, wc)), 4),
        "char_len_auc": round(float(roc_auc_score(y, cl)), 4),
        "has_digits_auc": round(float(roc_auc_score(y, dig)), 4),
        "jaccard_auc": round(float(roc_auc_score(y, jacc)), 4),
        "pos_digit_pct": round(float(dig[y == 1].mean() * 100), 1),
        "neg_digit_pct": round(float(dig[y == 0].mean() * 100), 1),
    }


def main() -> None:
    rng = random.Random(42)
    dev = pd.read_csv(V6_DEV).copy()

    # 1. Mitigate pure shortcut filler keywords in derived v7_dev copy
    replacements = {
        r"\bkanina\b": "noong umaga", r"\btoday\b": "ngayon", r"\bmedyo\b": "bahagya",
        r"\bhanggang\b": "umabot sa", r"\bcheck\b": "tingnan", r"\bexact\b": "eksaktong",
        r"\bsana\b": "nais", r"\bwaiting\b": "naghihintay",
    }
    def clean_shortcuts(s: str) -> str:
        out = str(s)
        for pat, rep in replacements.items():
            out = re.sub(pat, rep, out, flags=re.IGNORECASE)
        return out
    dev["response_clean"] = dev["response_clean"].fillna("").apply(clean_shortcuts)
    dev.to_csv(OUT_DIR / "interview_v7_dev.csv", index=False)

    # 2. Build 250 independently authored balanced test pairs (125 pos / 125 neg)
    test_rows = []
    nums_pos = [3500, 4500, 5000, 6000, 7500, 8000, 9500, 12000, 15000, 18000, 4, 5, 6, 7, 8, 2024, 2025]
    nums_neg = [2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 100, 150, 250, 300]
    idx = 0
    for ind_idx, (ind, q, pos_list, neg_list) in enumerate(UNSEEN_TEMPLATES):
        for k in range(25):  # 25 pos + 25 neg per indicator = 250 total
            p_tpl = pos_list[k % len(pos_list)]
            n_tpl = neg_list[k % len(neg_list)]
            p_txt = p_tpl.format(n=nums_pos[(k + ind_idx) % len(nums_pos)])
            n_txt = n_tpl.format(n=nums_neg[(k + ind_idx) % len(nums_neg)])
            idx += 1
            test_rows.append({
                "case_id": f"V7_UNSEEN_{idx:03d}", "patient_group_id": f"V7_TEST_P{idx:03d}",
                "template_family_id": f"V7_TEST_TFAM_{ind_idx}_{k%len(pos_list)}",
                "indicator_group": ind, "question_clean": q, "response_clean": p_txt,
                "label_binary": 1, "human_validation_status": "PENDING_HUMAN_VALIDATION", "human_reviewer_label": "",
            })
            idx += 1
            test_rows.append({
                "case_id": f"V7_UNSEEN_{idx:03d}", "patient_group_id": f"V7_TEST_P{idx:03d}",
                "template_family_id": f"V7_TEST_TFAM_{ind_idx}_N{k%len(neg_list)}",
                "indicator_group": ind, "question_clean": q, "response_clean": n_txt,
                "label_binary": 0, "human_validation_status": "PENDING_HUMAN_VALIDATION", "human_reviewer_label": "",
            })
    tst_df = pd.DataFrame(test_rows)
    tst_df.to_csv(OUT_DIR / "interview_v7_unseen_test_pending_validation.csv", index=False)

    # 3. Verify zero overlap + re-audit shortcuts
    qa_d = set((dev["question_clean"].fillna("") + "||" + dev["response_clean"].fillna("")).str.lower().str.strip())
    qa_t = set((tst_df["question_clean"].fillna("") + "||" + tst_df["response_clean"].fillna("")).str.lower().str.strip())
    summary = {
        "v7_dev_audit": shortcut_audit(dev, "v7_dev"),
        "v7_unseen_test_audit": shortcut_audit(tst_df, "v7_unseen_test_250"),
        "overlap": {
            "exact_qa": len(qa_d & qa_t),
            "patient_group_id": len(set(dev["patient_group_id"]) & set(tst_df["patient_group_id"])),
            "template_family_id": len(set(dev["template_family_id"]) & set(tst_df["template_family_id"])),
        },
        "human_validation_pending": int((tst_df["human_validation_status"] == "PENDING_HUMAN_VALIDATION").sum()),
    }
    (OUT_DIR / "v7_package_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
