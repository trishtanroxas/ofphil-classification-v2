"""
OFPHIL — Pipeline 2 Stage 1: SBERT v5 + Random Forest v5 on interview-qna-dataset-final-2040.csv

Same leak-free protocol as the archived V4 script
(experiments/archive/scripts/superseded_pipeline_2/sbert_rf/train_eval_sbert_rf_v4_contrastive.py):
- Locked group-aware split from the dataset (train 1,430 / validation 320 / test 290); asserts 0
  patient_group_id, 0 template_family and 0 case_id overlap across splits.
- Label: RELEVANT = 1; IRRELEVANT and MISSING_RESPONSE = 0.
- Empty-response rule: the 163 MISSING_RESPONSE rows have a blank response. They are excluded from
  SBERT fine-tuning and RF training (there is no text to embed) and are scored by an explicit rule
  at inference: blank response -> probability 0.0 -> IRRELEVANT. Test metrics are reported both on
  answered rows only (model alone) and on all 290 rows (model + rule = deployed behaviour).
- SBERT v5: fresh paraphrase-multilingual-MiniLM-L12-v2, embeddings + lower 8 layers frozen, top 4
  layers fine-tuned, OnlineContrastiveLoss (margin 0.50), lr 1e-5, wd 0.05, <=8 epochs, patience 2,
  FP16 AMP on CUDA.
- RF v5: 5-fold StratifiedGroupKFold OOF SBERT features on train (4 semantic features), small grid
  chosen on validation only, inner-CV Platt calibration, threshold chosen on validation.
- Compares V4 (frozen, its own locked thresholds) and V5 on the 290-row test split (overall and per
  language) and on the locked EVAL40 benchmark.

Deployment rule (fixed before evaluation): V5 replaces V4 only if the calibrated RF macro-F1 on the
290-row test split is higher than V4's AND the RF macro-F1 on EVAL40 is not lower than V4's.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score, brier_score_loss,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "interview-qna-dataset-final-2040.csv"
ST1 = "pipeline_2/stage_01_interview_semantic_analysis"
SBERT_V4 = ROOT / "models" / ST1 / "sbert_v4_contrastive"
RF_V4 = ROOT / "models" / ST1 / "rf_v4_contrastive/interview_rf_v4_contrastive.joblib"
V4_METRICS = ROOT / "reports/archive/pipeline_2/stage_01_sbert_historical/final_v4_contrastive/v4_contrastive_evaluation_metrics.json"
SBERT_CKPT = ROOT / "models" / ST1 / "sbert_v5_2040"
RF_CKPT = ROOT / "models" / ST1 / "rf_v5_2040"
OUT_DIR = ROOT / "reports" / ST1 / "final_v5_2040"
FIG_DIR = OUT_DIR / "figures"
for d in (SBERT_CKPT, RF_CKPT, OUT_DIR, FIG_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEM = ["sbert_cosine", "sbert_l2_dist", "sbert_l1_mean", "sbert_hadamard_mean"]
LANGS = ["English", "Filipino", "Taglish"]
torch.manual_seed(SEED)
np.random.seed(SEED)

# Locked EVAL40 cases, copied verbatim from the V4 script (build_and_lock_eval40).
EVAL40 = [
    ("English", "What is your family's monthly take-home pay?", "My husband drives a jeepney and brings home around 11,500 pesos every month.", 1),
    ("English", "How many people share your home right now?", "There are six of us living under one roof including my two grandchildren.", 1),
    ("English", "Are you currently working?", "I had to stop selling vegetables when my left eye became too cloudy to see.", 1),
    ("English", "What eye treatment did the doctor recommend?", "The ophthalmologist scheduled me for cataract extraction next month.", 1),
    ("English", "How much is your monthly electric and water bill?", "Electricity is about 1,400 and water is 350 pesos each month.", 1),
    ("English", "Do you own or rent the place where you live?", "We pay 3,500 pesos monthly rent for a small room near the market.", 1),
    ("English", "Which eye has the vision problem?", "Both of my eyes are affected, though the right one is much blurrier.", 1),
    ("English", "What is your family's monthly take-home pay?", "My family enjoys going to church together every Sunday morning.", 0),
    ("English", "How many people share your home right now?", "The home appliance store on the corner closed early yesterday.", 0),
    ("English", "Are you currently working?", "The elevator in the hospital building was not working this morning.", 0),
    ("English", "What eye treatment did the doctor recommend?", "My neighbor recommended a good bakery near the bus terminal.", 0),
    ("English", "How much is your monthly electric and water bill?", "Heavy rain flooded the street and caused a power outage last night.", 0),
    ("English", "Do you own or rent the place where you live?", "We waited two hours in the clinic lobby before our number was called.", 0),
    ("English", "Which eye has the vision problem?", "I forgot to bring my reading glasses when I went to the barangay hall.", 0),
    ("Filipino", "Magkano ang buwanang kita ng inyong sambahayan?", "Mga sampung libong piso po ang kita ng asawa ko sa pagkakarpintero.", 1),
    ("Filipino", "Ilan ang umaasa sa kita ng inyong pamilya?", "Tatlong anak ko po na nag-aaral pa sa elementarya ang umaasa sa amin.", 1),
    ("Filipino", "Ano ang kalagayan ng inyong tinitirhan?", "Nakikitira lang po kami sa bahay ng kapatid ko nang walang bayad.", 1),
    ("Filipino", "Anong operasyon sa mata ang sinabi ng doktor?", "Kailangan daw pong tanggalin ang katarata sa kanang mata ko.", 1),
    ("Filipino", "Magkano ang karaniwang gastos ninyo sa pagkain at bahay?", "Halos siyam na libong piso kada buwan ang nauubos sa pagkain at gamot.", 1),
    ("Filipino", "Aling mata ang kailangang operahan?", "Kaliwang mata lang po ang malabo ayon sa pagsusuri kanina.", 1),
    ("Filipino", "Magkano ang tinatayang gastos sa operasyon?", "Sabi sa klinika ay aabot daw ng dalawampu't limang libong piso.", 1),
    ("Filipino", "Magkano ang buwanang kita ng inyong sambahayan?", "Masaya ang aming pamilya tuwing nagtitipon kami sa pista ng barangay.", 0),
    ("Filipino", "Ilan ang umaasa sa kita ng inyong pamilya?", "Maganda ang panahon ngayon kaya maraming naglalakad sa parke.", 0),
    ("Filipino", "Ano ang kalagayan ng inyong tinitirhan?", "Bumili ako ng bagong payong dahil madalas umulan tuwing hapon.", 0),
    ("Filipino", "Anong operasyon sa mata ang sinabi ng doktor?", "Matagal kaming naghintay ng dyip sa kanto papunta sa ospital.", 0),
    ("Filipino", "Magkano ang karaniwang gastos ninyo sa pagkain at bahay?", "Masarap ang lugaw na binili namin sa tindahan malapit sa gate.", 0),
    ("Filipino", "Aling mata ang kailangang operahan?", "Malamig ang aircon sa loob ng opisina kaya nagsuot ako ng dyaket.", 0),
    ("Filipino", "Magkano ang tinatayang gastos sa operasyon?", "Maraming pasyente ang nakapila sa labas ng klinika kaninang umaga.", 0),
    ("Taglish", "Magkano ang total monthly income ng household ninyo?", "Around 14,000 pesos lang po from my son's delivery rider job.", 1),
    ("Taglish", "May regular work ka ba ngayon?", "Wala po akong regular work, nagla-laundry lang paminsan-minsan.", 1),
    ("Taglish", "Magkano ang monthly bills ninyo sa kuryente at tubig?", "Mga 1,800 sa Meralco tapos around 400 pesos sa Maynilad every month.", 1),
    ("Taglish", "Ilan lahat ang nakatira sa bahay ninyo?", "Lima kami lahat sa bahay—ako, asawa ko, at tatlong kids.", 1),
    ("Taglish", "Anong eye procedure ang nireseta ng doctor?", "Sabi ni doc cataract surgery daw po sa right eye ko.", 1),
    ("Taglish", "Magkano ang quoted cost ng clinic para sa surgery?", "Nasa 28k pesos daw po yung estimate nila kasama na lens.", 1),
    ("Taglish", "Magkano ang total monthly income ng household ninyo?", "Sobrang traffic sa EDSA kanina kaya na-late kami sa appointment.", 0),
    ("Taglish", "May regular work ka ba ngayon?", "Yung electric fan sa waiting area medyo maingay kanina.", 0),
    ("Taglish", "Magkano ang monthly bills ninyo sa kuryente at tubig?", "Nag-brownout sa street namin kagabi dahil sa malakas na hangin.", 0),
    ("Taglish", "Ilan lahat ang nakatira sa bahay ninyo?", "Ang bait ng nurse na nag-assist sa amin sa reception desk.", 0),
    ("Taglish", "Anong eye procedure ang nireseta ng doctor?", "Nagdala ako ng tubig at biscuit kasi baka matagalan ang pila.", 0),
    ("Taglish", "Magkano ang quoted cost ng clinic para sa surgery?", "Salamat po sa tulong ninyo, babalik na lang kami sa Lunes.", 0),
]


def build_eval40() -> tuple[pd.DataFrame, str, bool]:
    df40 = pd.DataFrame(EVAL40, columns=["language", "question", "encoded_response", "y_true"])
    df40["case_id"] = [f"EVAL40_{i+1:03d}" for i in range(len(df40))]
    df40["interview_phase"] = ["PRE" if i % 2 == 0 else "POST" for i in range(len(df40))]
    df40.to_csv(OUT_DIR / "independent_eval_40_v4_locked.csv", index=False)
    locked = json.loads(V4_METRICS.read_text(encoding="utf-8"))["eval40_locked_sha256"]
    shas = set()
    for term in ("\n", "\r\n"):  # the V4 run wrote the file with the OS line terminator
        buf = io.StringIO(); df40.to_csv(buf, index=False, lineterminator=term)
        shas.add(hashlib.sha256(buf.getvalue().encode("utf-8")).hexdigest())
    return df40, locked, locked in shas


# ----------------------------------------------------------------- metrics (same as V4)
def compute_ece(y_true, y_prob, n_bins=10):
    yt, yp = np.asarray(y_true, dtype=int), np.asarray(y_prob, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        m = (yp >= bins[i]) & (yp < bins[i + 1] if i < n_bins - 1 else yp <= bins[i + 1])
        if m.sum() > 0:
            ece += (m.sum() / max(1, len(yt))) * abs(float(yt[m].mean()) - float(yp[m].mean()))
    return round(float(ece), 5)


def calc_metrics(y_true, y_score, thr=0.5, is_prob=True) -> dict:
    yt, ys = np.asarray(y_true, dtype=int), np.asarray(y_score, dtype=float)
    pred = (ys >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt, pred, labels=[0, 1]).ravel()
    two = len(np.unique(yt)) > 1
    out = {
        "n": int(len(yt)), "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(yt, pred)), 4),
        "precision": round(float(precision_score(yt, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt, pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, pred)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
        "roc_auc": round(float(roc_auc_score(yt, ys)) if two else 0.0, 4),
        "pr_auc": round(float(average_precision_score(yt, ys)) if two else 0.0, 4),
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


def to_logit(p):
    pc = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
    return np.log(pc / (1.0 - pc)).reshape(-1, 1)


# ----------------------------------------------------------------- SBERT (same as V4)
def encode_scalars(model, df_sub):
    t0 = time.perf_counter()
    kw = dict(batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    eq = model.encode(df_sub["question"].astype(str).tolist(), **kw)
    er = model.encode(df_sub["encoded_response"].astype(str).tolist(), **kw)
    ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(df_sub))
    return pd.DataFrame({
        "sbert_cosine": np.sum(eq * er, axis=1),
        "sbert_l2_dist": np.linalg.norm(eq - er, axis=1),
        "sbert_l1_mean": np.mean(np.abs(eq - er), axis=1),
        "sbert_hadamard_mean": np.mean(eq * er, axis=1),
    }, index=df_sub.index), ms


def online_contrastive_loss(cos_sim, labels, margin=0.50):
    dist = 1.0 - cos_sim
    pos_d, neg_d = dist[labels == 1.0], dist[labels == 0.0]
    if len(pos_d) > 0 and len(neg_d) > 0:
        hard_pos = pos_d[pos_d > neg_d.min()]
        hard_pos = hard_pos if len(hard_pos) else pos_d
        hard_neg = neg_d[neg_d < pos_d.max()]
        hard_neg = hard_neg if len(hard_neg) else neg_d
    else:
        hard_pos, hard_neg = pos_d, neg_d
    zero = torch.tensor(0.0, device=cos_sim.device)
    loss_pos = hard_pos.pow(2).mean() if len(hard_pos) else zero
    loss_neg = torch.relu(margin - hard_neg).pow(2).mean() if len(hard_neg) else zero
    return 0.5 * (loss_pos + loss_neg)


def finetune_sbert(tr_df, va_df, epochs=8, patience=2, save_dir=None, tag=""):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(SEED)
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = 128
    for name, p in model.named_parameters():
        if "embeddings" in name or any(f"layer.{i}." in name for i in range(8)):
            p.requires_grad = False

    qs = tr_df["question"].astype(str).tolist()
    rs = tr_df["encoded_response"].astype(str).tolist()
    ys = tr_df["response_relevance_score"].astype(np.float32).values
    n, bs, base_lr = len(qs), 16, 1e-5
    total_steps = math.ceil(n / bs) * epochs
    warmup = int(0.10 * total_steps)
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=base_lr, weight_decay=0.05)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    rgen = np.random.default_rng(SEED)

    hist, best_f1, best_ep, best_thr, no_imp, step = [], -1.0, 0, 0.5, 0, 0
    for ep in range(1, epochs + 1):
        t_ep = time.perf_counter()
        model.train()
        perm = rgen.permutation(n)
        losses = []
        for i in range(0, n, bs):
            step += 1
            lr = base_lr * step / max(1, warmup) if step <= warmup else \
                max(1e-7, base_lr * 0.5 * (1 + math.cos(math.pi * (step - warmup) / max(1, total_steps - warmup))))
            for g in opt.param_groups:
                g["lr"] = lr
            idx = perm[i:i + bs]
            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([qs[j] for j in idx]).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([rs[j] for j in idx]).items()}
            by = torch.tensor(ys[idx], dtype=torch.float32, device=device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                eq = torch.nn.functional.normalize(model(fq)["sentence_embedding"], p=2, dim=1)
                er = torch.nn.functional.normalize(model(fr)["sentence_embedding"], p=2, dim=1)
                loss = online_contrastive_loss((eq * er).sum(dim=1), by, 0.50)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            scaler.step(opt)
            scaler.update()
            losses.append(float(loss.item()))

        model.eval()
        tr_sc, _ = encode_scalars(model, tr_df)
        va_sc, _ = encode_scalars(model, va_df)
        y_va = va_df["response_relevance_score"].astype(int).values
        thr = best_val_threshold(y_va, va_sc["sbert_cosine"].values)
        vm = calc_metrics(y_va, va_sc["sbert_cosine"].values, thr, is_prob=False)
        tm = calc_metrics(ys.astype(int), tr_sc["sbert_cosine"].values, thr, is_prob=False)
        va_loss = float(online_contrastive_loss(torch.tensor(va_sc["sbert_cosine"].values),
                                                torch.tensor(y_va, dtype=torch.float32), 0.50).item())
        hist.append({"epoch": ep, "train_contrastive_loss": round(float(np.mean(losses)), 5), "val_contrastive_loss": round(va_loss, 5),
                     "train_macro_f1": tm["macro_f1"], "val_macro_f1": vm["macro_f1"], "val_acc": vm["accuracy"],
                     "val_roc_auc": vm["roc_auc"], "val_thr": round(thr, 4), "dur_s": round(time.perf_counter() - t_ep, 2)})
        print(f"  [{tag}] ep{ep} loss {hist[-1]['train_contrastive_loss']:.4f} val_f1 {vm['macro_f1']:.4f} auc {vm['roc_auc']:.4f} ({hist[-1]['dur_s']}s)", flush=True)
        if vm["macro_f1"] > best_f1 + 1e-4:
            best_f1, best_ep, best_thr, no_imp = vm["macro_f1"], ep, thr, 0
            if save_dir is not None:
                model.save(str(save_dir))
            else:
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            no_imp += 1
            if no_imp >= patience:
                break
    if save_dir is not None:
        model = SentenceTransformer(str(save_dir), device=device)
    else:
        model.load_state_dict(best_state)
    return model, hist, best_ep, best_thr


# ----------------------------------------------------------------- scoring
class Scorer:
    """SBERT + calibrated RF with the empty-response rule."""

    def __init__(self, name, sbert, rf_bundle, sbert_thr):
        self.name, self.sbert, self.b, self.sbert_thr = name, sbert, rf_bundle, sbert_thr

    def score(self, df):
        blank = df["encoded_response"].isna() | (df["encoded_response"].astype(str).str.strip() == "")
        cos = np.zeros(len(df)); rf = np.zeros(len(df)); ms = float("nan")
        if (~blank).any():
            sc, ms = encode_scalars(self.sbert, df[~blank])
            cos[~blank.values] = sc["sbert_cosine"].values
            raw = self.b["rf_model"].predict_proba(sc[self.b["feature_names"]])[:, 1]
            rf[~blank.values] = self.b["calibrator"].predict_proba(to_logit(raw))[:, 1]
        cos[blank.values] = -1.0  # rule: blank -> below any threshold
        return cos, rf, blank.values, ms


def paired_bootstrap(y, pa, ta, pb, tb, n=2000, seed=SEED):
    """95% CI of macro-F1(B) - macro-F1(A) on the same rows."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y); da, db = (pa >= ta).astype(int), (pb >= tb).astype(int)
    diffs = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        diffs.append(f1_score(y[i], db[i], average="macro", zero_division=0) - f1_score(y[i], da[i], average="macro", zero_division=0))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"delta_macro_f1": round(float(f1_score(y, db, average="macro") - f1_score(y, da, average="macro")), 4),
            "ci95": [round(float(lo), 4), round(float(hi), 4)], "p_b_not_better": round(float(np.mean(np.array(diffs) <= 0)), 4)}


def main() -> None:
    t0 = time.perf_counter()
    df = pd.read_csv(DATA, encoding="utf-8-sig")
    assert df.shape == (2040, 63), df.shape
    assert df.split.value_counts().to_dict() == {"train": 1430, "validation": 320, "test": 290}
    overlaps = {}
    for col in ("patient_group_id", "template_family", "case_id"):
        s = {k: set(df.loc[df.split == k, col].dropna()) for k in ("train", "validation", "test")}
        overlaps[col] = {"train_val": len(s["train"] & s["validation"]), "train_test": len(s["train"] & s["test"]),
                         "val_test": len(s["validation"] & s["test"])}
        assert sum(overlaps[col].values()) == 0, (col, overlaps[col])
    y_map = df.relevance_status.map({"RELEVANT": 1, "IRRELEVANT": 0, "MISSING_RESPONSE": 0})
    assert (y_map == df.response_relevance_score).all()
    blank_all = df.encoded_response.isna()
    assert (blank_all == (df.relevance_status == "MISSING_RESPONSE")).all()

    eval40, eval40_sha, sha_ok = build_eval40()
    print(f"EVAL40 rebuilt; matches V4 locked sha256: {sha_ok}", flush=True)

    nb = df[~blank_all]
    tr, va, te_nb = nb[nb.split == "train"], nb[nb.split == "validation"], nb[nb.split == "test"]
    te_all = df[df.split == "test"]
    data_summary = {"rows": len(df), "split_rows": df.split.value_counts().to_dict(),
                    "answered_rows_used_for_training": {"train": len(tr), "validation": len(va), "test": len(te_nb)},
                    "missing_response_rows_by_split": df[blank_all].split.value_counts().to_dict(),
                    "split_overlaps": overlaps, "eval40_sha256_matches_v4_lock": sha_ok}

    # 1. SBERT v5
    print("SBERT v5 fine-tune", flush=True)
    sbert_v5, hist, best_ep, sbert_v5_thr = finetune_sbert(tr, va, 8, 2, SBERT_CKPT, "main")
    pd.DataFrame(hist).to_csv(OUT_DIR / "sbert_v5_training_history.csv", index=False)

    # 2. OOF SBERT features on train (5-fold group-aware)
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    oof = pd.DataFrame(index=tr.index, columns=SEM, dtype=float)
    for k, (itr, iva) in enumerate(sgkf.split(tr, tr.response_relevance_score, tr.patient_group_id)):
        assert not set(tr.iloc[itr].patient_group_id) & set(tr.iloc[iva].patient_group_id)
        fm, _, _, _ = finetune_sbert(tr.iloc[itr], tr.iloc[iva], 5, 2, None, f"oof{k+1}")
        oof.loc[tr.iloc[iva].index] = encode_scalars(fm, tr.iloc[iva])[0]
        del fm; torch.cuda.empty_cache()

    y_tr, y_va = tr.response_relevance_score.astype(int).values, va.response_relevance_score.astype(int).values
    va_sc, _ = encode_scalars(sbert_v5, va)

    # 3. RF v5: grid on validation, inner-CV Platt, threshold on validation
    grid = []
    for md in (4, 6, 8):
        for msl in (5, 10, 20):
            rf_c = RandomForestClassifier(n_estimators=400, max_depth=md, min_samples_leaf=msl, max_features="sqrt",
                                          class_weight="balanced", random_state=SEED, n_jobs=-1).fit(oof[SEM], y_tr)
            p = rf_c.predict_proba(va_sc[SEM])[:, 1]
            t = best_val_threshold(y_va, p)
            grid.append({"max_depth": md, "min_samples_leaf": msl, "val_macro_f1": round(float(f1_score(y_va, (p >= t).astype(int), average="macro")), 4)})
    best = max(grid, key=lambda g: g["val_macro_f1"])
    cfg = {"feature_set": "semantic_only", "max_depth": best["max_depth"], "min_samples_leaf": best["min_samples_leaf"]}
    rf_params = dict(n_estimators=400, max_depth=cfg["max_depth"], min_samples_leaf=cfg["min_samples_leaf"], max_features="sqrt",
                     class_weight="balanced", random_state=SEED, n_jobs=-1)
    in_oof = np.zeros(len(y_tr))
    for itr, iva in sgkf.split(oof, y_tr, tr.patient_group_id):
        in_oof[iva] = RandomForestClassifier(**rf_params).fit(oof[SEM].iloc[itr], y_tr[itr]).predict_proba(oof[SEM].iloc[iva])[:, 1]
    cal = LogisticRegression(C=1.0, max_iter=1000).fit(to_logit(in_oof), y_tr)
    rf_v5 = RandomForestClassifier(**rf_params).fit(oof[SEM], y_tr)
    p_va_cal = cal.predict_proba(to_logit(rf_v5.predict_proba(va_sc[SEM])[:, 1]))[:, 1]
    rf_v5_thr = best_val_threshold(y_va, p_va_cal)
    bundle_v5 = {"rf_model": rf_v5, "calibrator": cal, "config": cfg, "feature_names": SEM, "threshold": rf_v5_thr}
    joblib.dump(bundle_v5, RF_CKPT / "interview_rf_v5_2040.joblib")
    (SBERT_CKPT / "ofphil_v5_2040_meta.json").write_text(json.dumps(
        {"sbert_cosine_threshold": round(sbert_v5_thr, 4), "best_epoch": best_ep, "base_model": MODEL_NAME,
         "dataset": DATA.name, "empty_response_rule": "blank response -> IRRELEVANT (probability 0.0)"}, indent=2), encoding="utf-8")

    # 4. Evaluate V4 vs V5
    v4m = json.loads(V4_METRICS.read_text(encoding="utf-8"))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    scorers = {
        "v4": Scorer("V4", SentenceTransformer(str(SBERT_V4), device=device), joblib.load(RF_V4), v4m["sbert_v4_test_historical"]["threshold"]),
        "v5": Scorer("V5", sbert_v5, bundle_v5, sbert_v5_thr),
    }
    res, cache = {}, {}
    y_all = te_all.response_relevance_score.astype(int).values
    for key, s in scorers.items():
        cos, rf, blank, ms = s.score(te_all)
        e_cos, e_rf, _, _ = s.score(eval40)
        cache[key] = {"cos": cos, "rf": rf, "blank": blank, "e_rf": e_rf}
        thr_rf, thr_sb = s.b["threshold"], s.sbert_thr
        a = ~blank
        r = {"rf_threshold": thr_rf, "sbert_threshold": round(float(thr_sb), 4), "rf_config": s.b["config"],
             "test_full_290": {"sbert": calc_metrics(y_all, cos, thr_sb, False), "rf": calc_metrics(y_all, rf, thr_rf)},
             "test_answered": {"sbert": calc_metrics(y_all[a], cos[a], thr_sb, False), "rf": calc_metrics(y_all[a], rf[a], thr_rf)},
             "test_per_language_full": {}, "eval40": {"sbert": calc_metrics(eval40.y_true, e_cos, thr_sb, False),
                                                      "rf": calc_metrics(eval40.y_true, e_rf, thr_rf)},
             "inference_ms_per_pair": round(ms, 2)}
        for lang in LANGS:
            m = (te_all.language == lang).values
            r["test_per_language_full"][lang] = {"sbert": calc_metrics(y_all[m], cos[m], thr_sb, False), "rf": calc_metrics(y_all[m], rf[m], thr_rf)}
        r["eval40_per_language"] = {lang: calc_metrics(eval40.y_true[eval40.language == lang], e_rf[(eval40.language == lang).values], thr_rf)
                                    for lang in LANGS}
        res[key] = r

    # Same V4 model, threshold re-tuned on the new validation split (sensitivity check only)
    v4_va_cos, v4_va_rf, _, _ = scorers["v4"].score(va)
    v4_retuned_thr = best_val_threshold(y_va, v4_va_rf)
    res["v4"]["test_full_290_rf_with_threshold_retuned_on_new_val"] = calc_metrics(y_all, cache["v4"]["rf"], v4_retuned_thr)

    comp = {
        "test_full_290_rf": paired_bootstrap(y_all, cache["v4"]["rf"], res["v4"]["rf_threshold"], cache["v5"]["rf"], res["v5"]["rf_threshold"]),
        "eval40_rf": paired_bootstrap(eval40.y_true.values, cache["v4"]["e_rf"], res["v4"]["rf_threshold"], cache["v5"]["e_rf"], res["v5"]["rf_threshold"]),
    }
    v5_beats = (res["v5"]["test_full_290"]["rf"]["macro_f1"] > res["v4"]["test_full_290"]["rf"]["macro_f1"]
                and res["v5"]["eval40"]["rf"]["macro_f1"] >= res["v4"]["eval40"]["rf"]["macro_f1"])

    # 5. Figures
    def save(fig, fn):
        fig.tight_layout(); fig.savefig(FIG_DIR / fn, dpi=300, facecolor="white"); plt.close(fig)

    C4, C5 = "#6b7280", "#2563eb"
    hdf = pd.DataFrame(hist)
    fig, ax = plt.subplots(figsize=(7, 4), dpi=300)
    ax.plot(hdf.epoch, hdf.train_contrastive_loss, "o-", color=C5, label="Train")
    ax.plot(hdf.epoch, hdf.val_contrastive_loss, "s--", color="#dc2626", label="Validation")
    ax.axvline(best_ep, color="#16a34a", ls=":", label=f"Best epoch ({best_ep})")
    ax.set_xlabel("Epoch"); ax.set_ylabel("OnlineContrastiveLoss"); ax.set_title("SBERT v5 fine-tuning loss"); ax.legend(); ax.grid(alpha=0.3)
    save(fig, "01_sbert_v5_training_loss.png")

    fig, axes = plt.subplots(1, 2, figsize=(8, 3.8), dpi=300)
    for ax, key in zip(axes, ("v4", "v5")):
        m = res[key]["test_full_290"]["rf"]
        cm = np.array([[m["tn"], m["fp"]], [m["fn"], m["tp"]]])
        ax.imshow(cm, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=13)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Irrelevant", "Relevant"]); ax.set_yticks([0, 1]); ax.set_yticklabels(["Irrelevant", "Relevant"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
        ax.set_title(f"{key.upper()} RF (test, n=290)\nacc {m['accuracy']:.3f} · macro-F1 {m['macro_f1']:.3f}")
    save(fig, "02_confusion_matrices_v4_vs_v5_test290.png")

    fig, ax = plt.subplots(figsize=(5.5, 5), dpi=300)
    for key, col in (("v4", C4), ("v5", C5)):
        fpr, tpr, _ = roc_curve(y_all, cache[key]["rf"])
        ax.plot(fpr, tpr, color=col, lw=2, label=f"{key.upper()} RF (AUC {res[key]['test_full_290']['rf']['roc_auc']:.3f})")
    ax.plot([0, 1], [0, 1], color="#9ca3af", ls=":", lw=1)
    ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate"); ax.set_title("ROC — test split (n=290)"); ax.legend(loc="lower right"); ax.grid(alpha=0.3)
    save(fig, "03_roc_v4_vs_v5_test290.png")

    fig, ax = plt.subplots(figsize=(5.5, 5), dpi=300)
    ax.plot([0, 1], [0, 1], color="#9ca3af", ls=":", lw=1, label="Perfect calibration")
    for key, col in (("v4", C4), ("v5", C5)):
        a = ~cache[key]["blank"]
        pt, pp = calibration_curve(y_all[a], cache[key]["rf"][a], n_bins=8, strategy="quantile")
        ax.plot(pp, pt, "o-", color=col, lw=2, ms=6,
                label=f"{key.upper()} RF (ECE {res[key]['test_answered']['rf']['ece']:.3f})")
    ax.set_xlabel("Mean predicted probability"); ax.set_ylabel("Observed fraction relevant")
    ax.set_title(f"Calibration — answered test rows (n={int((~cache['v5']['blank']).sum())})"); ax.legend(loc="upper left"); ax.grid(alpha=0.3)
    save(fig, "04_calibration_v4_vs_v5_test.png")

    fig, ax = plt.subplots(figsize=(8, 4), dpi=300)
    groups = ["Test overall"] + [f"Test {l}" for l in LANGS] + ["EVAL40"]
    v4v = [res["v4"]["test_full_290"]["rf"]["macro_f1"]] + [res["v4"]["test_per_language_full"][l]["rf"]["macro_f1"] for l in LANGS] + [res["v4"]["eval40"]["rf"]["macro_f1"]]
    v5v = [res["v5"]["test_full_290"]["rf"]["macro_f1"]] + [res["v5"]["test_per_language_full"][l]["rf"]["macro_f1"] for l in LANGS] + [res["v5"]["eval40"]["rf"]["macro_f1"]]
    x = np.arange(len(groups))
    b4 = ax.bar(x - 0.19, v4v, 0.36, color=C4, label="V4 RF")
    b5 = ax.bar(x + 0.19, v5v, 0.36, color=C5, label="V5 RF")
    for bars in (b4, b5):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f"{b.get_height():.2f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(groups); ax.set_ylim(0, 1.08); ax.set_ylabel("Macro-F1")
    ax.set_title("V4 vs V5 Random Forest — macro-F1"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    save(fig, "05_macro_f1_v4_vs_v5_by_benchmark.png")

    summary = {"dataset": data_summary, "protocol": {
        "label_map": {"RELEVANT": 1, "IRRELEVANT": 0, "MISSING_RESPONSE": 0},
        "empty_response_rule": "MISSING_RESPONSE rows (blank text) excluded from SBERT and RF training; at inference a blank response is scored 0.0 (IRRELEVANT).",
        "deployment_rule": "V5 replaces V4 only if V5 RF macro-F1 on test_full_290 > V4 AND V5 RF macro-F1 on EVAL40 >= V4.",
        "v4_thresholds": "locked from V4 training (not re-tuned)"},
        "sbert_v5_best_epoch": best_ep, "sbert_v5_history": hist, "rf_v5_grid": grid, "rf_v5_config": cfg,
        "v4": res["v4"], "v5": res["v5"], "v5_minus_v4": comp, "v5_beats_v4": v5_beats,
        "v4_original_report": {"historical_test_192": {k: v4m["rf_v4_test_cal"][k] for k in ("accuracy", "macro_f1", "roc_auc")},
                               "eval40": {k: v4m["new_locked_eval40_rf"][k] for k in ("accuracy", "macro_f1", "roc_auc")}},
        "elapsed_s": round(time.perf_counter() - t0, 1)}
    (OUT_DIR / "v5_2040_evaluation_metrics.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    print("=" * 70)
    for key in ("v4", "v5"):
        r = res[key]
        print(f"{key.upper()} RF  test290 acc {r['test_full_290']['rf']['accuracy']} F1 {r['test_full_290']['rf']['macro_f1']} AUC {r['test_full_290']['rf']['roc_auc']}"
              f" | EVAL40 acc {r['eval40']['rf']['accuracy']} F1 {r['eval40']['rf']['macro_f1']} AUC {r['eval40']['rf']['roc_auc']}")
    print("V5 - V4:", comp)
    print("V5 beats V4 (deployment rule):", v5_beats, "| elapsed", summary["elapsed_s"], "s")


if __name__ == "__main__":
    main()
