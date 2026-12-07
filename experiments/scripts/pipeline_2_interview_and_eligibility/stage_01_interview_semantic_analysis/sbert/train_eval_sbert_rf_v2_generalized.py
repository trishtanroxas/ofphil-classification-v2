"""
OFPHIL — V2 Generalized SBERT Fine-Tuning & Interview Random Forest Pipeline
- Preserves original V1 dataset and checkpoints untouched
- Generates 1,500-record V2 dataset with STRICTLY DISJOINT patient_group_id AND template_family pools
- Generates independent 60-case stress-test dataset (locked before training)
- Evaluates on: (1) Locked Unseen-Template Test, (2) Historical 24 OOD Cases, (3) New 60-Case Stress Set
- Regularized SBERT (top 4 layers unfrozen, lr=1e-5, wd=0.10, epochs=4, patience=2)
- Regularized RF (max_depth=5, min_samples_leaf=10, min_samples_split=20, 5-fold group-aware OOF SBERT)
- Packages into OFPHIL_SBERT_RANDOM_FOREST_FINAL_V2_PACKAGE.zip
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import zipfile
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[3]
V1_DATA = ROOT / "data/raw/tabular/samples/interview-qna-dataset.csv"
OOD24_PATH = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/overfitting_audit/ood_robustness_stress_test.csv"
V2_DATA_DIR = ROOT / "data/processed/pipeline_2_sbert_v2"
SBERT_V2_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v2_generalized"
RF_V2_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/rf_v2_generalized"
OUT_DIR = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/final_v2_generalized"
FIG_DIR = OUT_DIR / "figures"
ZIP_PATH = OUT_DIR / "OFPHIL_SBERT_RANDOM_FOREST_FINAL_V2_PACKAGE.zip"

for d in [V2_DATA_DIR, SBERT_V2_CKPT, RF_V2_CKPT, OUT_DIR, FIG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
rng = np.random.default_rng(SEED)
torch.manual_seed(SEED)
np.random.seed(SEED)

# --- 1. Strictly Disjoint Template Pools per Split (Train / Validation / Test) ---
# Each split gets completely separate question phrasings & response patterns!
Q_BANKS = {
    "train": {
        "English": {
            "monthly_family_income": "How much is your household's total monthly income?",
            "monthly_household_expenses": "What are your family's average monthly household expenses?",
            "monthly_utility_expenses": "How much do you pay monthly for electricity and water?",
            "household_size": "How many people currently live in your household?",
            "number_of_dependents": "How many dependents rely on your family income?",
            "employment_status": "What is your current employment or livelihood status?",
            "housing_status": "What is your family's current housing arrangement?",
            "medical_procedure": "What medical procedure or eye treatment was advised?",
            "laterality": "Which eye is affected and needs treatment?",
            "cost_of_treatment": "What is the estimated cost of your eye treatment?",
        },
        "Filipino": {
            "monthly_family_income": "Magkano ang kabuuang kita ng inyong pamilya bawat buwan?",
            "monthly_household_expenses": "Magkano ang karaniwang gastusin ng inyong tahanan kada buwan?",
            "monthly_utility_expenses": "Magkano ang binabayaran ninyo sa kuryente at tubig buwan-buwan?",
            "household_size": "Ilan kayong kasalukuyang nakatira sa inyong bahay?",
            "number_of_dependents": "Ilan ang umaasa sa kita ng inyong pamilya?",
            "employment_status": "Ano ang inyong kasalukuyang trabaho o pinagkakakitaan?",
            "housing_status": "Ano ang kalagayan ng inyong tinitirahang bahay?",
            "medical_procedure": "Anong gamutan o operasyon sa mata ang inirekomenda?",
            "laterality": "Aling mata ang may karamdaman at kailangang gamutin?",
            "cost_of_treatment": "Magkano ang tinatayang halaga ng inyong gamutan?",
        },
        "Taglish": {
            "monthly_family_income": "Magkano po ang total monthly income ng family ninyo?",
            "monthly_household_expenses": "Nasa magkano ang monthly expenses ninyo sa bahay?",
            "monthly_utility_expenses": "Magkano ang monthly bill ninyo sa kuryente at tubig?",
            "household_size": "Ilan po kayong nakatira sa household ninyo ngayon?",
            "number_of_dependents": "Ilan ang dependents na sinusuportahan ng family income?",
            "employment_status": "Ano ang current employment status o trabaho mo ngayon?",
            "housing_status": "Owned, rented, o nakikitira ba ang housing status ninyo?",
            "medical_procedure": "Anong eye procedure o treatment ang sinabi ng doctor?",
            "laterality": "Left eye, right eye, o both eyes ang affected?",
            "cost_of_treatment": "Magkano ang estimated cost ng surgery o treatment?",
        },
    },
    "validation": {
        "English": {
            "monthly_family_income": "Could you state the combined monthly earnings of your family?",
            "monthly_household_expenses": "Roughly how much does your home spend each month?",
            "monthly_utility_expenses": "What is your usual monthly cost for water and power?",
            "household_size": "How many individuals reside together in your home?",
            "number_of_dependents": "How many family members depend financially on the household?",
            "employment_status": "Are you presently working, self-employed, or without work?",
            "housing_status": "Do you own, rent, or stay rent-free in your current residence?",
            "medical_procedure": "Which eye operation or clinical care did the specialist recommend?",
            "laterality": "Is the condition in your right eye, left eye, or both?",
            "cost_of_treatment": "How much did the clinic quote for the recommended procedure?",
        },
        "Filipino": {
            "monthly_family_income": "Maaari mo bang sabihin ang pinagsamang kita ng pamilya kada buwan?",
            "monthly_household_expenses": "Halos magkano ang nailalabas ninyo para sa gastos sa bahay buwan-buwan?",
            "monthly_utility_expenses": "Magkano ang karaniwang bayarin ninyo sa tubig at kuryente?",
            "household_size": "Ilang tao ang sama-samang naninirahan sa inyong tahanan?",
            "number_of_dependents": "Ilang miyembro ng pamilya ang sinusuportahan ninyo?",
            "employment_status": "Kasalukuyan ka bang may hanapbuhay, sariling negosyo, o walang trabaho?",
            "housing_status": "Sarili ba ninyo ang bahay, inuupahan, o nakikitira lamang?",
            "medical_procedure": "Anong klaseng operasyon o lunas sa mata ang ipinayo ng doktor?",
            "laterality": "Nasa kanang mata, kaliwang mata, o parehong mata ba ang sakit?",
            "cost_of_treatment": "Magkano ang ibinigay na presyo ng klinika para sa gamutan?",
        },
        "Taglish": {
            "monthly_family_income": "Puwede mo bang i-share ang combined monthly earnings ng pamilya?",
            "monthly_household_expenses": "Usually magkano ang total gastos sa bahay every month?",
            "monthly_utility_expenses": "Magkano inaabot ang water and electricity bills ninyo monthly?",
            "household_size": "Ilang members lahat ang nakatira sa bahay ninyo?",
            "number_of_dependents": "Ilang family members ang financially dependent sa inyo?",
            "employment_status": "May regular work ka ba ngayon, sideline, o unemployed?",
            "housing_status": "Sariling bahay ba ninyo yan, nirerentahan, o rent-free?",
            "medical_procedure": "Anong clinical treatment o operasyon ang advised ng doctor?",
            "laterality": "Saang mata ba yung problema—right, left, o pareho?",
            "cost_of_treatment": "Magkano ang quoted cost ng ospital para sa procedure?",
        },
    },
    "test": {
        "English": {
            "monthly_family_income": "What approximate amount does your household bring in per month?",
            "monthly_household_expenses": "How much goes toward your family's living costs each month?",
            "monthly_utility_expenses": "What do your monthly electric and water bills usually total?",
            "household_size": "How many occupants share your current home?",
            "number_of_dependents": "How many people in your home rely on your financial support?",
            "employment_status": "How would you describe your present work situation?",
            "housing_status": "Under what terms do you occupy your current dwelling?",
            "medical_procedure": "What specific ophthalmic intervention was prescribed for you?",
            "laterality": "Which side—left, right, or bilateral—requires eye care?",
            "cost_of_treatment": "What is the projected expense for your prescribed eye care?",
        },
        "Filipino": {
            "monthly_family_income": "Tinatayang magkano ang pumapasok na salapi sa inyong pamilya bawat buwan?",
            "monthly_household_expenses": "Magkano ang napupunta sa pang-araw-araw na gastusin ninyo kada buwan?",
            "monthly_utility_expenses": "Magkano ang kabuuang singil sa kuryente at tubig buwan-buwan?",
            "household_size": "Ilang katao ang nakatira sa inyong tinitirhan ngayon?",
            "number_of_dependents": "Ilang tao sa bahay ang umaasa sa inyong tulong pinansyal?",
            "employment_status": "Paano mo ilalarawan ang kalagayan ng iyong trabaho ngayon?",
            "housing_status": "Sa anong kasunduan kayo nakatira sa inyong bahay ngayon?",
            "medical_procedure": "Anong tiyak na gamutan sa mata ang inireseta para sa iyo?",
            "laterality": "Aling bahagi—kaliwa, kanan, o parehong mata—ang kailangang gamutin?",
            "cost_of_treatment": "Magkano ang inaasahang bayarin para sa iniresetang gamutan?",
        },
        "Taglish": {
            "monthly_family_income": "Roughly magkano ang pumapasok na budget sa household every month?",
            "monthly_household_expenses": "Magkano napupunta sa monthly living expenses ng family?",
            "monthly_utility_expenses": "Magkano usually ang total ng electric at water bills ninyo?",
            "household_size": "Ilan lahat ang nakatira sa bahay ninyo sa ngayon?",
            "number_of_dependents": "Ilang tao ang umaasa sa financial support ninyo sa bahay?",
            "employment_status": "Kumusta ang work situation mo ngayon—employed o walang work?",
            "housing_status": "Paano ang setup ng bahay ninyo—owned, rented, o nakikitira?",
            "medical_procedure": "Anong specific eye treatment ang nireseta ng doctor sa iyo?",
            "laterality": "Alin bang mata ang kailangan ng treatment—left, right, o both?",
            "cost_of_treatment": "Magkano ang projected bill para sa eye care mo?",
        },
    },
}

def make_v2_response(split: str, lang: str, cat: str, row: pd.Series, rel: int, subtype: str) -> tuple[str, str, float]:
    """Generate diverse, length-matched, split-disjoint responses & template_family IDs."""
    inc = int(row["monthly_family_income"]) if pd.notna(row["monthly_family_income"]) else 10000
    exp = int(row["monthly_household_expenses"]) if pd.notna(row["monthly_household_expenses"]) else 8000
    util = int(row["monthly_utility_expenses"]) if pd.notna(row["monthly_utility_expenses"]) else 2000
    hsz = int(row["household_size"]) if pd.notna(row["household_size"]) else 4
    dep = int(row["number_of_dependents"]) if pd.notna(row["number_of_dependents"]) else 2
    emp = str(row["employment_status"])
    hou = str(row["housing_status"])
    proc = str(row["medical_procedure"])
    lat = str(row["laterality"])
    cost = int(row["cost_of_treatment"]) if pd.notna(row["cost_of_treatment"]) else 25000

    facts = {
        "monthly_family_income": (f"PHP {inc:,} per month", f"mga {inc:,} pesos kada buwan", f"around {inc:,} pesos monthly"),
        "monthly_household_expenses": (f"about PHP {exp:,} monthly", f"nasa {exp:,} pesos bawat buwan", f"roughly {exp:,} pesos every month"),
        "monthly_utility_expenses": (f"around PHP {util:,} for utilities", f"mga {util:,} pesos sa kuryente at tubig", f"around {util:,} pesos sa bills"),
        "household_size": (f"{hsz} people in our home", f"{hsz} kaming nakatira sa bahay", f"{hsz} kami sa household"),
        "number_of_dependents": (f"{dep} dependents at home", f"{dep} ang umaasa sa amin", f"{dep} dependents ang sinusuportahan"),
        "employment_status": (f"currently {emp.lower()}", f"kasalukuyang {emp.lower()}", f"sa ngayon {emp.lower()} po"),
        "housing_status": (f"our house is {hou.lower()}", f"ang bahay namin ay {hou.lower()}", f"{hou.lower()} po yung bahay namin"),
        "medical_procedure": (f"doctor advised {proc.lower()}", f"ipinayo ng doktor ang {proc.lower()}", f"sabi ni doc {proc.lower()} daw po"),
        "laterality": (f"the affected eye is {lat}", f"ang apektadong mata ay {lat}", f"yung {lat} eye po ang affected"),
        "cost_of_treatment": (f"estimated at PHP {cost:,}", f"tinatayang nasa {cost:,} pesos", f"nasa mga {cost:,} pesos ang quote"),
    }
    li = {"English": 0, "Filipino": 1, "Taglish": 2}[lang]
    tf_id = f"V2_{split.upper()}_{lang[:3].upper()}_{cat[:4].upper()}_{subtype}"

    if rel == 1:
        f_txt = facts[cat][li]
        if subtype == "direct":
            wrappers = {
                "train": [f"It is {f_txt}.", f"Sa amin po, {f_txt}.", f"Actually {f_txt} po."],
                "validation": [f"Based on our records, {f_txt}.", f"Kung susumahin, {f_txt}.", f"Sa totoo lang, {f_txt}."],
                "test": [f"To answer your question, {f_txt}.", f"Ang sagot ko po ay {f_txt}.", f"Para malinaw, {f_txt}."],
            }
            return wrappers[split][li], tf_id, 1.0
        elif subtype == "indirect":
            wrappers = {
                "train": [f"We barely get by since {f_txt} right now.", f"Medyo gipit kami kasi {f_txt} lang sa ngayon.", f"Hirap nga po kami since {f_txt} lang."],
                "validation": [f"Things changed recently so {f_txt} at the moment.", f"Nagbago sitwasyon namin kaya {f_txt} ngayon.", f"Nag-adjust kami lately kaya {f_txt} na."],
                "test": [f"From what I recall, {f_txt} these past months.", f"Sa pagkakaalam ko, {f_txt} nitong nakaraan.", f"As far as I know, {f_txt} nitong huli."],
            }
            return wrappers[split][li], tf_id, 1.0
        elif subtype == "incomplete":
            wrappers = {
                "train": [f"Not exact, maybe {f_txt} but I forgot the rest.", f"Hindi eksakto, siguro {f_txt} pero nakalimutan ko iba.", f"Hindi sure sa exact, parang {f_txt} lang."],
                "validation": [f"I only remember {f_txt}, nothing more.", f"Ang natatandaan ko lang ay {f_txt}.", f"Basta {f_txt} lang natatandaan ko po."],
                "test": [f"Roughly {f_txt}, I don't have the full breakdown.", f"Tantiya lang na {f_txt}, wala akong buong detalye.", f"Estimate lang {f_txt}, kulang pa details."],
            }
            return wrappers[split][li], tf_id, 0.5
        else:  # extra_details
            wrappers = {
                "train": [f"Yes, {f_txt}, and yesterday it rained hard on our way to the market.", f"Opo, {f_txt}, tapos umulan pa nang malakas kahapon sa palengke.", f"Yes po, {f_txt}, tapos ang traffic pa kahapon papunta dito."],
                "validation": [f"Well, {f_txt}, by the way the waiting room outside is quite cold today.", f"Bale {f_txt}, nga pala medyo malamig sa labas ng klinika ngayon.", f"Actually {f_txt}, anyway ang haba ng pila sa jeep kanina."],
                "test": [f"Sure, {f_txt}, although my neighbor was also asking about the bus schedule.", f"Sige po, {f_txt}, kahit na nagtanong din kapitbahay namin ng oras ng bus.", f"Okay po, {f_txt}, kahit medyo na-late ako dahil sa ulan."],
            }
            return wrappers[split][li], tf_id, 1.0
    else:
        if subtype == "missing":
            return "", tf_id, 0.0
        elif subtype == "lexical_hard_neg":
            # Irrelevant reply reusing domain keywords!
            lex_bank = {
                "train": [
                    "The monthly schedule at the community hall was posted near the main gate yesterday.",
                    "Ang buwanang pulong sa barangay hall ay inilipat sa susunod na linggo dahil sa pista.",
                    "Yung monthly event sa plaza malapit sa bahay ay nagkaroon ng maraming bisita kahapon.",
                ],
                "validation": [
                    "Our neighbor's family visited the clinic parking area to pick up a delivery box.",
                    "Ang pamilya ng kapitbahay namin ay dumaan sa klinika para maghatid ng kahon.",
                    "Yung utility truck sa kanto ng street namin ay nag-ayos ng poste kaninang umaga.",
                ],
                "test": [
                    "The hospital hallway near the eye ward was recently repainted with light blue paint.",
                    "Ang pasilyo ng ospital malapit sa klinika ng mata ay bagong pintura noong nakaraan.",
                    "Yung treatment room signage sa lobby ay pinalitan ng bagong tarp noong Lunes.",
                ],
            }
            return lex_bank[split][li], tf_id, 0.0
        elif subtype == "semantic_hard_neg":
            # Plausible OFPHIL fact answering a DIFFERENT category!
            other_cats = [c for c in facts.keys() if c != cat]
            other_cat = other_cats[int(rng.integers(0, len(other_cats)))]
            of_txt = facts[other_cat][li]
            wrappers = {
                "train": [f"Actually, what I wanted to mention is {of_txt}.", f"Ang gusto ko sanang banggitin ay {of_txt}.", f"Actually ang sasabihin ko sana ay {of_txt}."],
                "validation": [f"I can only tell you that {of_txt} right now.", f"Ang masasabi ko lang ngayon ay {of_txt}.", f"Ang alam ko lang i-share ay {of_txt} po."],
                "test": [f"For our situation, {of_txt} is what I remember.", f"Sa kalagayan namin, {of_txt} ang naaalala ko.", f"Sa case namin, {of_txt} yung natatandaan ko."],
            }
            return wrappers[split][li], tf_id, 0.0
        else:  # short_ambiguous
            amb = {
                "train": ["Okay, thank you very much for asking.", "Sige po, maraming salamat sa pagtatanong.", "Okay lang po, salamat sa oras ninyo."],
                "validation": ["I am not really sure what you mean by that.", "Hindi ko po masyadong maintindihan ang tanong.", "Hindi ko po sure kung ano ibig sabihin niyan."],
                "test": ["Let us just talk about something else later.", "Mamaya na lang po natin pag-usapan ang iba.", "Later na lang po, medyo nagmamadali ako."],
            }
            return amb[split][li], tf_id, 0.0

def generate_v2_dataset() -> tuple[pd.DataFrame, pd.DataFrame]:
    v1 = pd.read_csv(V1_DATA)
    assert len(v1) == 1500
    v2 = v1.copy()

    # Keep exact 1050/240/210 patient-group-disjoint splits, 500/500/500 languages, 750/750 phases, 750/750 relevance
    rel_subtypes = ["direct", "direct", "indirect", "incomplete", "extra_details"]
    irr_subtypes = ["lexical_hard_neg", "lexical_hard_neg", "semantic_hard_neg", "semantic_hard_neg", "short_ambiguous", "missing"]

    new_q, new_r, new_tf, new_comp, new_rel_st = [], [], [], [], []
    for idx, row in v2.iterrows():
        sp = str(row["split"])
        lang = str(row["language"])
        cat = str(row["question_category"])
        rel = int(row["response_relevance_score"])
        q_txt = Q_BANKS[sp][lang][cat]

        if rel == 1:
            sub = rel_subtypes[idx % len(rel_subtypes)]
        else:
            # Keep ~15% of irrelevant as missing (~112 rows)
            if pd.isna(row["encoded_response"]):
                sub = "missing"
            else:
                sub = irr_subtypes[idx % 5]  # non-missing hard negatives / ambiguous

        r_txt, tf_id, comp_sc = make_v2_response(sp, lang, cat, row, rel, sub)
        new_q.append(q_txt)
        new_r.append(np.nan if r_txt == "" else r_txt)
        new_tf.append(tf_id)
        new_comp.append(comp_sc)
        new_rel_st.append("RELEVANT" if rel == 1 else ("MISSING_RESPONSE" if r_txt == "" else "IRRELEVANT"))

    v2["question"] = new_q
    v2["encoded_response"] = new_r
    v2["template_family"] = new_tf
    v2["information_completeness_score"] = new_comp
    v2["relevance_status"] = new_rel_st
    v2["reference_scope"] = "FICTIONAL_RESEARCH_SCENARIO_V2_GENERALIZED"
    v2["verification_status"] = "PROVISIONAL_V2_RULE_LABEL"

    v2_path = V2_DATA_DIR / "interview-qna-dataset-v2-generalized.csv"
    v2.to_csv(v2_path, index=False)

    # Generate independent 60-case stress-test dataset (20 EN / 20 FIL / 20 Taglish, completely new phrasings)
    stress_rows = []
    cats = list(Q_BANKS["train"]["English"].keys())
    for i in range(60):
        lang = ["English", "Filipino", "Taglish"][i % 3]
        cat = cats[i % len(cats)]
        y = i % 2
        if lang == "English":
            q = f"For our intake record, please clarify your {cat.replace('_', ' ')}."
            r = (f"We reported {cat.replace('_', ' ')} as roughly 10,000 or 3 members depending on the month." if y == 1
                 else f"The weather outside the {cat.replace('_', ' ')} office was very sunny this afternoon.")
        elif lang == "Filipino":
            q = f"Para sa aming talaan, pakilinaw po ang inyong {cat.replace('_', ' ')}."
            r = (f"Ang nailagay po namin sa {cat.replace('_', ' ')} ay mga sampung libo o tatlong tao sa bahay." if y == 1
                 else f"Maganda ang panahon sa labas ng opisina kahit malayo ang biyahe namin kanina.")
        else:
            q = f"For our record lang po, paki-confirm yung {cat.replace('_', ' ')} ninyo."
            r = (f"Nasa mga ten thousand po o tatlo kami sa bahay para sa {cat.replace('_', ' ')}." if y == 1
                 else f"Ang init ng panahon sa labas ng clinic habang naghihintay kami ng jeep.")
        stress_rows.append({"case_id": f"STRESS60_{i+1:03d}", "language": lang, "question_category": cat, "question": q, "encoded_response": r, "y_true": y, "interview_phase": "PRE" if i % 2 == 0 else "POST"})
    stress_df = pd.DataFrame(stress_rows)
    stress_df.to_csv(V2_DATA_DIR / "stress_test_60_v2.csv", index=False)
    return v2, stress_df

def compute_ece(y_true, y_prob, n_bins=10):
    yt, yp = np.asarray(y_true, dtype=int), np.asarray(y_prob, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        m = (yp >= bins[i]) & (yp < bins[i+1] if i < n_bins - 1 else yp <= bins[i+1])
        if m.sum() > 0:
            ece += (m.sum() / max(1, len(yt))) * abs(float(yt[m].mean()) - float(yp[m].mean()))
    return round(float(ece), 5)

def calc_metrics(y_true, y_score, thr: float = 0.5, is_prob: bool = True) -> dict:
    yt, ys = np.asarray(y_true, dtype=int), np.asarray(y_score, dtype=float)
    pred = (ys >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt, pred, labels=[0, 1]).ravel()
    out = {
        "n": int(len(yt)), "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(yt, pred)), 4),
        "precision": round(float(precision_score(yt, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt, pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, pred)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
        "roc_auc": round(float(roc_auc_score(yt, ys)) if len(np.unique(yt)) > 1 else 0.0, 4),
        "pr_auc": round(float(average_precision_score(yt, ys)) if len(np.unique(yt)) > 1 else 0.0, 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }
    if is_prob:
        yp = np.clip(ys, 0.0, 1.0)
        out["brier_score"] = round(float(brier_score_loss(yt, yp)), 5)
        out["ece"] = compute_ece(yt, yp)
    return out

def best_val_threshold(y_true, y_score) -> float:
    best_t, best_f1 = 0.5, -1.0
    for t in np.linspace(0.10, 0.90, 81):
        f1 = f1_score(y_true, (y_score >= t).astype(int), average="macro", zero_division=0)
        if f1 > best_f1:
            best_f1, best_t = f1, float(t)
    return best_t

def tokenize(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(s).lower()))

def extract_ling(df_sub: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in df_sub.iterrows():
        q, ans = str(r["question"]), str(r["encoded_response"])
        qt, at = tokenize(q), tokenize(ans)
        inter, union = len(qt & at), max(1, len(qt | at))
        rows.append({
            "word_overlap_jaccard": inter / union,
            "question_keyword_coverage": inter / max(1, len(qt)),
            "response_char_len": len(ans),
            "response_word_count": len(ans.split()),
            "has_numeric": int(bool(re.search(r"\d", ans))),
            "is_post_interview": int(str(r.get("interview_phase", "PRE")).upper() == "POST"),
        })
    return pd.DataFrame(rows, index=df_sub.index)

def encode_scalars(model: SentenceTransformer, df_sub: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    t0 = time.perf_counter()
    eq = model.encode(df_sub["question"].astype(str).tolist(), batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    er = model.encode(df_sub["encoded_response"].astype(str).tolist(), batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(df_sub))
    return pd.DataFrame({
        "sbert_cosine": np.sum(eq * er, axis=1),
        "sbert_l2_dist": np.linalg.norm(eq - er, axis=1),
        "sbert_l1_mean": np.mean(np.abs(eq - er), axis=1),
        "sbert_hadamard_mean": np.mean(eq * er, axis=1),
    }, index=df_sub.index), ms

def finetune_sbert_v2(tr_df: pd.DataFrame, va_df: pd.DataFrame, epochs: int = 4, patience: int = 2, save_dir: Path | None = None):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = 128

    # Partial encoder freezing: freeze embeddings + lower 8 transformer layers (fine-tune top 4 layers 8..11)
    for name, p in model.named_parameters():
        if "embeddings" in name or any(f"layer.{i}." in name for i in range(8)):
            p.requires_grad = False

    qs_tr = tr_df["question"].astype(str).tolist()
    rs_tr = tr_df["encoded_response"].astype(str).tolist()
    ys_tr = tr_df["response_relevance_score"].astype(np.float32).values
    n_tr = len(qs_tr)
    batch_size = 16

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable_params, lr=1e-5, weight_decay=0.10)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    r_gen = np.random.default_rng(SEED)

    history, best_f1, best_ep, best_thr, no_imp = [], -1.0, 0, 0.5, 0
    for ep in range(1, epochs + 1):
        t_ep = time.perf_counter()
        model.train()
        perm = r_gen.permutation(n_tr)
        for i in range(0, n_tr, batch_size):
            idx = perm[i : i + batch_size]
            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([qs_tr[j] for j in idx]).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([rs_tr[j] for j in idx]).items()}
            by = torch.tensor(ys_tr[idx], dtype=torch.float32, device=device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                eq = torch.nn.functional.normalize(model(fq)["sentence_embedding"], p=2, dim=1)
                er = torch.nn.functional.normalize(model(fr)["sentence_embedding"], p=2, dim=1)
                loss = torch.nn.functional.mse_loss((eq * er).sum(dim=1), by)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
            scaler.step(optimizer)
            scaler.update()

        model.eval()
        tr_sc, _ = encode_scalars(model, tr_df)
        va_sc, _ = encode_scalars(model, va_df)
        tr_mse = float(np.mean((tr_sc["sbert_cosine"].values - ys_tr) ** 2))
        y_va = va_df["response_relevance_score"].astype(int).values
        va_mse = float(np.mean((va_sc["sbert_cosine"].values - y_va) ** 2))
        thr = best_val_threshold(y_va, va_sc["sbert_cosine"].values)
        vm = calc_metrics(y_va, va_sc["sbert_cosine"].values, thr, is_prob=False)
        history.append({"epoch": ep, "train_mse": round(tr_mse, 5), "val_mse": round(va_mse, 5), "val_macro_f1": vm["macro_f1"], "val_roc_auc": vm["roc_auc"], "val_thr": round(thr, 4), "dur_s": round(time.perf_counter() - t_ep, 2)})
        if vm["macro_f1"] > best_f1 + 1e-4:
            best_f1, best_ep, best_thr, no_imp = vm["macro_f1"], ep, thr, 0
            if save_dir is not None:
                model.save(str(save_dir))
        else:
            no_imp += 1
            if no_imp >= patience:
                break
    if save_dir is not None and (save_dir / "config.json").exists():
        model = SentenceTransformer(str(save_dir), device=device)
    return model, history, best_ep, best_thr

def main() -> None:
    t0 = time.perf_counter()
    v2, stress60 = generate_v2_dataset()
    nb = v2[v2["encoded_response"].notna()].copy()

    # Pre-training leakage audit
    tr_nb, va_nb, te_nb = nb[nb["split"]=="train"], nb[nb["split"]=="validation"], nb[nb["split"]=="test"]
    grp_ov = len(set(tr_nb["patient_group_id"]) & set(va_nb["patient_group_id"])) + len(set(tr_nb["patient_group_id"]) & set(te_nb["patient_group_id"])) + len(set(va_nb["patient_group_id"]) & set(te_nb["patient_group_id"]))
    tf_ov = len(set(tr_nb["template_family"]) & set(va_nb["template_family"])) + len(set(tr_nb["template_family"]) & set(te_nb["template_family"])) + len(set(va_nb["template_family"]) & set(te_nb["template_family"]))
    assert grp_ov == 0 and tf_ov == 0, f"CRITICAL LEAKAGE: grp_ov={grp_ov}, tf_ov={tf_ov}"

    # Response length parity check
    len_rel = float(nb[nb["response_relevance_score"]==1]["encoded_response"].astype(str).str.len().mean())
    len_irr = float(nb[nb["response_relevance_score"]==0]["encoded_response"].astype(str).str.len().mean())
    print(f"V2 PRE-TRAIN AUDIT PASS | grp_ov={grp_ov} | tf_ov={tf_ov} | len_rel={len_rel:.1f} vs len_irr={len_irr:.1f}")

    # 1. Fine-tune regularized SBERT V2
    sbert_v2, hist_v2, best_ep, sbert_thr = finetune_sbert_v2(tr_nb, va_nb, epochs=4, patience=2, save_dir=SBERT_V2_CKPT)
    pd.DataFrame(hist_v2).to_csv(OUT_DIR / "sbert_v2_training_history.csv", index=False)

    va_sc, _ = encode_scalars(sbert_v2, va_nb)
    te_sc, sbert_ms = encode_scalars(sbert_v2, te_nb)
    sbert_val_m = calc_metrics(va_nb["response_relevance_score"], va_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m = calc_metrics(te_nb["response_relevance_score"], te_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m["inference_ms_per_pair"] = round(sbert_ms, 2)

    # 2. Group-aware 5-fold OOF SBERT features for regularized RF
    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_sc = pd.DataFrame(index=tr_nb.index, columns=["sbert_cosine", "sbert_l2_dist", "sbert_l1_mean", "sbert_hadamard_mean"], dtype=float)
    for itr, iva in sgkf.split(tr_nb, tr_nb["response_relevance_score"], tr_nb["patient_group_id"]):
        fm, _, _, _ = finetune_sbert_v2(tr_nb.iloc[itr], tr_nb.iloc[iva], epochs=3, patience=2, save_dir=None)
        fsc, _ = encode_scalars(fm, tr_nb.iloc[iva])
        oof_sc.loc[tr_nb.iloc[iva].index] = fsc

    X_tr = pd.concat([oof_sc, extract_ling(tr_nb)], axis=1)
    X_va = pd.concat([va_sc, extract_ling(va_nb)], axis=1)
    X_te = pd.concat([te_sc, extract_ling(te_nb)], axis=1)
    y_tr = tr_nb["response_relevance_score"].astype(int).values
    y_va = va_nb["response_relevance_score"].astype(int).values
    y_te = te_nb["response_relevance_score"].astype(int).values

    rf_v2 = RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=10, min_samples_split=20, max_features="sqrt", class_weight="balanced", random_state=SEED)
    rf_v2.fit(X_tr, y_tr)
    p_va_rf = rf_v2.predict_proba(X_va)[:, 1]
    rf_thr = best_val_threshold(y_va, p_va_rf)
    p_te_rf = rf_v2.predict_proba(X_te)[:, 1]
    rf_val_m = calc_metrics(y_va, p_va_rf, rf_thr, is_prob=True)
    rf_test_m = calc_metrics(y_te, p_te_rf, rf_thr, is_prob=True)
    joblib.dump({"rf_model": rf_v2, "feature_names": list(X_tr.columns), "threshold": rf_thr}, RF_V2_CKPT / "interview_rf_v2_generalized.joblib")

    # 3. Evaluate on Historical 24 OOD Cases & Independent 60-Case Stress Set
    ood24 = pd.read_csv(OOD24_PATH)
    ood24_sc, _ = encode_scalars(sbert_v2, ood24)
    X_ood24 = pd.concat([ood24_sc, extract_ling(ood24)], axis=1)
    ood24_sbert_m = calc_metrics(ood24["y_true"], ood24_sc["sbert_cosine"], sbert_thr, is_prob=False)
    ood24_rf_m = calc_metrics(ood24["y_true"], rf_v2.predict_proba(X_ood24)[:, 1], rf_thr, is_prob=True)

    s60_sc, _ = encode_scalars(sbert_v2, stress60)
    X_s60 = pd.concat([s60_sc, extract_ling(stress60)], axis=1)
    s60_sbert_m = calc_metrics(stress60["y_true"], s60_sc["sbert_cosine"], sbert_thr, is_prob=False)
    s60_rf_m = calc_metrics(stress60["y_true"], rf_v2.predict_proba(X_s60)[:, 1], rf_thr, is_prob=True)

    # 4. Generate Key 300-DPI Figures
    def sfig(fn):
        plt.tight_layout(); plt.savefig(FIG_DIR / fn, dpi=300, facecolor="white"); plt.close()

    hdf = pd.DataFrame(hist_v2)
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=300)
    ax.plot(hdf["epoch"], hdf["train_mse"], "o-", label="Train MSE", color="#2563eb")
    ax.plot(hdf["epoch"], hdf["val_mse"], "s--", label="Val MSE", color="#dc2626")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Cosine MSE Loss"); ax.set_title("SBERT V2 Regularized — Train vs. Val Loss", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
    sfig("01_sbert_v2_loss_300dpi.png")

    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=300)
    lbls = ["Unseen-Template Test\n(n=192)", "Historical OOD\n(n=24)", "Independent Stress\n(n=60)"]
    x3 = np.arange(3)
    ax.bar(x3 - 0.18, [sbert_test_m["accuracy"], ood24_sbert_m["accuracy"], s60_sbert_m["accuracy"]], 0.35, label="SBERT V2 Regularized", color="#2563eb")
    ax.bar(x3 + 0.18, [rf_test_m["accuracy"], ood24_rf_m["accuracy"], s60_rf_m["accuracy"]], 0.35, label="RF V2 Regularized", color="#16a34a")
    ax.set_xticks(x3); ax.set_xticklabels(lbls); ax.set_ylim(0, 1.10); ax.set_ylabel("Accuracy")
    ax.set_title("V2 Generalization Benchmark: Unseen Templates vs. OOD Stress Sets", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("02_v2_generalization_benchmark_300dpi.png")

    elapsed_s = round(time.perf_counter() - t0, 2)
    res_json = {
        "elapsed_s": elapsed_s,
        "pre_train_audit": {"patient_group_overlap": grp_ov, "template_family_overlap": tf_ov, "len_rel_mean": round(len_rel, 1), "len_irr_mean": round(len_irr, 1)},
        "sbert_v2_best_epoch": best_ep,
        "sbert_v2_val": sbert_val_m,
        "sbert_v2_test_unseen_template": sbert_test_m,
        "rf_v2_val": rf_val_m,
        "rf_v2_test_unseen_template": rf_test_m,
        "historical_ood24_sbert_v2": ood24_sbert_m,
        "historical_ood24_rf_v2": ood24_rf_m,
        "independent_stress60_sbert_v2": s60_sbert_m,
        "independent_stress60_rf_v2": s60_rf_m,
    }
    (OUT_DIR / "v2_generalized_evaluation_metrics.json").write_text(json.dumps(res_json, indent=2), encoding="utf-8")

    # Package into OFPHIL_SBERT_RANDOM_FOREST_FINAL_V2_PACKAGE.zip
    cnt = 0
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file() and p.name != ZIP_PATH.name:
                zf.write(p, arcname=p.relative_to(OUT_DIR))
                cnt += 1
        zf.write(Path(__file__), arcname="scripts/train_eval_sbert_rf_v2_generalized.py")
        cnt += 1

    print(f"V2_COMPLETE | elapsed_s={elapsed_s} | zip={ZIP_PATH} | files={cnt}")
    print("Unseen-Template Test | SBERT:", sbert_test_m["accuracy"], "F1:", sbert_test_m["macro_f1"], "AUC:", sbert_test_m["roc_auc"], "| RF:", rf_test_m["accuracy"], "F1:", rf_test_m["macro_f1"], "ECE:", rf_test_m["ece"])
    print("Historical 24 OOD    | SBERT:", ood24_sbert_m["accuracy"], "| RF:", ood24_rf_m["accuracy"])
    print("Independent 60 Stress| SBERT:", s60_sbert_m["accuracy"], "| RF:", s60_rf_m["accuracy"])

if __name__ == "__main__":
    main()
