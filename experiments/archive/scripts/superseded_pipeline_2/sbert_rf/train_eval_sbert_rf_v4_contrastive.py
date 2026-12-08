"""
OFPHIL — V4 SBERT OnlineContrastiveLoss & Interview Random Forest Optimization
- Retains exact V2 generalized 1,500-record dataset (0 group overlap, 0 template overlap)
- Preserves V1, V2, V3 datasets and checkpoints untouched
- Generates and locks new independent 40-case evaluation set BEFORE training
- SBERT V4: fresh MiniLM-L12-v2, freeze embeddings + lower 8 layers, fine-tune top 4 layers,
            OnlineContrastiveLoss (margin=0.50) with verified training-only hard-negative mining,
            lr=1e-5, wd=0.05, epochs=8, patience=2, FP16 AMP
- RF V4: 5-fold group-aware OOF SBERT features, dev-only comparison of Semantic-Only vs Semantic+Ling,
         independent inner-CV Platt calibration (Brier & ECE before/after)
- Packages into OFPHIL_SBERT_RANDOM_FOREST_FINAL_V4_PACKAGE.zip
"""
from __future__ import annotations

import hashlib
import json
import math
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
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[3]
V2_DATA = ROOT / "data/processed/pipeline_2_sbert_v2/interview-qna-dataset-v2-generalized.csv"
STRESS60_PATH = ROOT / "data/processed/pipeline_2_sbert_v2/stress_test_60_v2.csv"
OOD24_PATH = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/overfitting_audit/ood_robustness_stress_test.csv"
EVAL40_PATH = ROOT / "data/processed/pipeline_2_sbert_v2/independent_eval_40_v4.csv"
SBERT_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v4_contrastive"
RF_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/rf_v4_contrastive"
OUT_DIR = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/final_v4_contrastive"
FIG_DIR = OUT_DIR / "figures"
ZIP_PATH = OUT_DIR / "OFPHIL_SBERT_RANDOM_FOREST_FINAL_V4_PACKAGE.zip"

for d in [SBERT_CKPT, RF_CKPT, OUT_DIR, FIG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
torch.manual_seed(SEED)
np.random.seed(SEED)

def build_and_lock_eval40() -> tuple[pd.DataFrame, str]:
    """Generate and lock 40 independent, template-free evaluation cases BEFORE training."""
    cases = [
        # English Relevant (7)
        ("English", "What is your family's monthly take-home pay?", "My husband drives a jeepney and brings home around 11,500 pesos every month.", 1),
        ("English", "How many people share your home right now?", "There are six of us living under one roof including my two grandchildren.", 1),
        ("English", "Are you currently working?", "I had to stop selling vegetables when my left eye became too cloudy to see.", 1),
        ("English", "What eye treatment did the doctor recommend?", "The ophthalmologist scheduled me for cataract extraction next month.", 1),
        ("English", "How much is your monthly electric and water bill?", "Electricity is about 1,400 and water is 350 pesos each month.", 1),
        ("English", "Do you own or rent the place where you live?", "We pay 3,500 pesos monthly rent for a small room near the market.", 1),
        ("English", "Which eye has the vision problem?", "Both of my eyes are affected, though the right one is much blurrier.", 1),
        # English Irrelevant / Hard Negatives (7)
        ("English", "What is your family's monthly take-home pay?", "My family enjoys going to church together every Sunday morning.", 0),
        ("English", "How many people share your home right now?", "The home appliance store on the corner closed early yesterday.", 0),
        ("English", "Are you currently working?", "The elevator in the hospital building was not working this morning.", 0),
        ("English", "What eye treatment did the doctor recommend?", "My neighbor recommended a good bakery near the bus terminal.", 0),
        ("English", "How much is your monthly electric and water bill?", "Heavy rain flooded the street and caused a power outage last night.", 0),
        ("English", "Do you own or rent the place where you live?", "We waited two hours in the clinic lobby before our number was called.", 0),
        ("English", "Which eye has the vision problem?", "I forgot to bring my reading glasses when I went to the barangay hall.", 0),
        # Filipino Relevant (7)
        ("Filipino", "Magkano ang buwanang kita ng inyong sambahayan?", "Mga sampung libong piso po ang kita ng asawa ko sa pagkakarpintero.", 1),
        ("Filipino", "Ilan ang umaasa sa kita ng inyong pamilya?", "Tatlong anak ko po na nag-aaral pa sa elementarya ang umaasa sa amin.", 1),
        ("Filipino", "Ano ang kalagayan ng inyong tinitirhan?", "Nakikitira lang po kami sa bahay ng kapatid ko nang walang bayad.", 1),
        ("Filipino", "Anong operasyon sa mata ang sinabi ng doktor?", "Kailangan daw pong tanggalin ang katarata sa kanang mata ko.", 1),
        ("Filipino", "Magkano ang karaniwang gastos ninyo sa pagkain at bahay?", "Halos siyam na libong piso kada buwan ang nauubos sa pagkain at gamot.", 1),
        ("Filipino", "Aling mata ang kailangang operahan?", "Kaliwang mata lang po ang malabo ayon sa pagsusuri kanina.", 1),
        ("Filipino", "Magkano ang tinatayang gastos sa operasyon?", "Sabi sa klinika ay aabot daw ng dalawampu't limang libong piso.", 1),
        # Filipino Irrelevant / Hard Negatives (7)
        ("Filipino", "Magkano ang buwanang kita ng inyong sambahayan?", "Masaya ang aming pamilya tuwing nagtitipon kami sa pista ng barangay.", 0),
        ("Filipino", "Ilan ang umaasa sa kita ng inyong pamilya?", "Maganda ang panahon ngayon kaya maraming naglalakad sa parke.", 0),
        ("Filipino", "Ano ang kalagayan ng inyong tinitirhan?", "Bumili ako ng bagong payong dahil madalas umulan tuwing hapon.", 0),
        ("Filipino", "Anong operasyon sa mata ang sinabi ng doktor?", "Matagal kaming naghintay ng dyip sa kanto papunta sa ospital.", 0),
        ("Filipino", "Magkano ang karaniwang gastos ninyo sa pagkain at bahay?", "Masarap ang lugaw na binili namin sa tindahan malapit sa gate.", 0),
        ("Filipino", "Aling mata ang kailangang operahan?", "Malamig ang aircon sa loob ng opisina kaya nagsuot ako ng dyaket.", 0),
        ("Filipino", "Magkano ang tinatayang gastos sa operasyon?", "Maraming pasyente ang nakapila sa labas ng klinika kaninang umaga.", 0),
        # Taglish Relevant (6)
        ("Taglish", "Magkano ang total monthly income ng household ninyo?", "Around 14,000 pesos lang po from my son's delivery rider job.", 1),
        ("Taglish", "May regular work ka ba ngayon?", "Wala po akong regular work, nagla-laundry lang paminsan-minsan.", 1),
        ("Taglish", "Magkano ang monthly bills ninyo sa kuryente at tubig?", "Mga 1,800 sa Meralco tapos around 400 pesos sa Maynilad every month.", 1),
        ("Taglish", "Ilan lahat ang nakatira sa bahay ninyo?", "Lima kami lahat sa bahay—ako, asawa ko, at tatlong kids.", 1),
        ("Taglish", "Anong eye procedure ang nireseta ng doctor?", "Sabi ni doc cataract surgery daw po sa right eye ko.", 1),
        ("Taglish", "Magkano ang quoted cost ng clinic para sa surgery?", "Nasa 28k pesos daw po yung estimate nila kasama na lens.", 1),
        # Taglish Irrelevant / Hard Negatives (6)
        ("Taglish", "Magkano ang total monthly income ng household ninyo?", "Sobrang traffic sa EDSA kanina kaya na-late kami sa appointment.", 0),
        ("Taglish", "May regular work ka ba ngayon?", "Yung electric fan sa waiting area medyo maingay kanina.", 0),
        ("Taglish", "Magkano ang monthly bills ninyo sa kuryente at tubig?", "Nag-brownout sa street namin kagabi dahil sa malakas na hangin.", 0),
        ("Taglish", "Ilan lahat ang nakatira sa bahay ninyo?", "Ang bait ng nurse na nag-assist sa amin sa reception desk.", 0),
        ("Taglish", "Anong eye procedure ang nireseta ng doctor?", "Nagdala ako ng tubig at biscuit kasi baka matagalan ang pila.", 0),
        ("Taglish", "Magkano ang quoted cost ng clinic para sa surgery?", "Salamat po sa tulong ninyo, babalik na lang kami sa Lunes.", 0),
    ]
    df40 = pd.DataFrame(cases, columns=["language", "question", "encoded_response", "y_true"])
    df40["case_id"] = [f"EVAL40_{i+1:03d}" for i in range(len(df40))]
    df40["interview_phase"] = ["PRE" if i % 2 == 0 else "POST" for i in range(len(df40))]
    df40.to_csv(EVAL40_PATH, index=False)
    sha = hashlib.sha256(EVAL40_PATH.read_bytes()).hexdigest()
    return df40, sha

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

def online_contrastive_loss(cos_sim: torch.Tensor, labels: torch.Tensor, margin: float = 0.50) -> torch.Tensor:
    """OnlineContrastiveLoss on cosine distance (1 - cos_sim) using verified ground-truth labels only."""
    dist = 1.0 - cos_sim
    pos_mask = labels == 1.0
    neg_mask = labels == 0.0
    pos_d = dist[pos_mask]
    neg_d = dist[neg_mask]
    # Hard positives: above min negative distance (or all positives if no negatives)
    if len(pos_d) > 0 and len(neg_d) > 0:
        hard_pos = pos_d[pos_d > neg_d.min()]
        if len(hard_pos) == 0:
            hard_pos = pos_d
        hard_neg = neg_d[neg_d < pos_d.max()]
        if len(hard_neg) == 0:
            hard_neg = neg_d
    else:
        hard_pos, hard_neg = pos_d, neg_d
    loss_pos = (hard_pos.pow(2).mean()) if len(hard_pos) > 0 else torch.tensor(0.0, device=cos_sim.device)
    loss_neg = (torch.relu(margin - hard_neg).pow(2).mean()) if len(hard_neg) > 0 else torch.tensor(0.0, device=cos_sim.device)
    return 0.5 * (loss_pos + loss_neg)

def finetune_sbert_v4(tr_df: pd.DataFrame, va_df: pd.DataFrame, epochs: int = 8, patience: int = 2, save_dir: Path | None = None):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = 128

    # Freeze embeddings + lower 8 layers (fine-tune upper 4 layers 8..11)
    for name, p in model.named_parameters():
        if "embeddings" in name or any(f"layer.{i}." in name for i in range(8)):
            p.requires_grad = False

    qs_tr = tr_df["question"].astype(str).tolist()
    rs_tr = tr_df["encoded_response"].astype(str).tolist()
    ys_tr = tr_df["response_relevance_score"].astype(np.float32).values
    n_tr = len(qs_tr)
    batch_size = 16
    total_steps = math.ceil(n_tr / batch_size) * epochs
    warmup_steps = int(0.10 * total_steps)
    base_lr = 1e-5

    trainable = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=base_lr, weight_decay=0.05)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    r_gen = np.random.default_rng(SEED)

    history, best_f1, best_ep, best_thr, no_imp = [], -1.0, 0, 0.5, 0
    g_step = 0
    for ep in range(1, epochs + 1):
        t_ep = time.perf_counter()
        model.train()
        perm = r_gen.permutation(n_tr)
        tr_losses = []
        for i in range(0, n_tr, batch_size):
            g_step += 1
            lr_now = base_lr * (g_step / max(1, warmup_steps)) if g_step <= warmup_steps else max(1e-7, base_lr * 0.5 * (1.0 + math.cos(math.pi * (g_step - warmup_steps) / max(1, total_steps - warmup_steps))))
            for pg in optimizer.param_groups:
                pg["lr"] = lr_now

            idx = perm[i : i + batch_size]
            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([qs_tr[j] for j in idx]).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([rs_tr[j] for j in idx]).items()}
            by = torch.tensor(ys_tr[idx], dtype=torch.float32, device=device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                eq = torch.nn.functional.normalize(model(fq)["sentence_embedding"], p=2, dim=1)
                er = torch.nn.functional.normalize(model(fr)["sentence_embedding"], p=2, dim=1)
                loss = online_contrastive_loss((eq * er).sum(dim=1), by, margin=0.50)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            scaler.step(optimizer)
            scaler.update()
            tr_losses.append(float(loss.item()))

        model.eval()
        tr_sc, _ = encode_scalars(model, tr_df)
        va_sc, _ = encode_scalars(model, va_df)
        y_va = va_df["response_relevance_score"].astype(int).values
        thr = best_val_threshold(y_va, va_sc["sbert_cosine"].values)
        vm = calc_metrics(y_va, va_sc["sbert_cosine"].values, thr, is_prob=False)
        tm = calc_metrics(ys_tr.astype(int), tr_sc["sbert_cosine"].values, thr, is_prob=False)
        va_loss = float(online_contrastive_loss(torch.tensor(va_sc["sbert_cosine"].values), torch.tensor(y_va, dtype=torch.float32), 0.50).item())
        history.append({
            "epoch": ep, "train_contrastive_loss": round(float(np.mean(tr_losses)), 5), "val_contrastive_loss": round(va_loss, 5),
            "train_macro_f1": tm["macro_f1"], "val_macro_f1": vm["macro_f1"],
            "val_acc": vm["accuracy"], "val_roc_auc": vm["roc_auc"], "val_thr": round(thr, 4),
            "dur_s": round(time.perf_counter() - t_ep, 2),
        })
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

def to_logit(p):
    pc = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
    return np.log(pc / (1.0 - pc)).reshape(-1, 1)

def main() -> None:
    t0 = time.perf_counter()
    # 1. Lock new 40-case independent eval dataset BEFORE training
    eval40, eval40_sha = build_and_lock_eval40()

    v2 = pd.read_csv(V2_DATA)
    nb = v2[v2["encoded_response"].notna()].copy()
    tr_nb, va_nb, te_nb = nb[nb["split"]=="train"], nb[nb["split"]=="validation"], nb[nb["split"]=="test"]

    # 2. Fine-tune SBERT V4 (OnlineContrastiveLoss)
    sbert_v4, hist_v4, best_ep, sbert_thr = finetune_sbert_v4(tr_nb, va_nb, epochs=8, patience=2, save_dir=SBERT_CKPT)
    pd.DataFrame(hist_v4).to_csv(OUT_DIR / "sbert_v4_training_history.csv", index=False)

    va_sc, _ = encode_scalars(sbert_v4, va_nb)
    te_sc, sbert_ms = encode_scalars(sbert_v4, te_nb)
    sbert_val_m = calc_metrics(va_nb["response_relevance_score"], va_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m = calc_metrics(te_nb["response_relevance_score"], te_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m["inference_ms_per_pair"] = round(sbert_ms, 2)

    # 3. Group-aware 5-fold OOF SBERT V4 features for RF
    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_sc = pd.DataFrame(index=tr_nb.index, columns=["sbert_cosine", "sbert_l2_dist", "sbert_l1_mean", "sbert_hadamard_mean"], dtype=float)
    for itr, iva in sgkf.split(tr_nb, tr_nb["response_relevance_score"], tr_nb["patient_group_id"]):
        fm, _, _, _ = finetune_sbert_v4(tr_nb.iloc[itr], tr_nb.iloc[iva], epochs=5, patience=2, save_dir=None)
        fsc, _ = encode_scalars(fm, tr_nb.iloc[iva])
        oof_sc.loc[tr_nb.iloc[iva].index] = fsc

    y_tr = tr_nb["response_relevance_score"].astype(int).values
    y_va = va_nb["response_relevance_score"].astype(int).values
    y_te = te_nb["response_relevance_score"].astype(int).values

    # Dev-only comparison: Semantic-Only (4) vs Semantic+Ling (10) & compact grid
    X_tr_sem, X_va_sem, X_te_sem = oof_sc, va_sc, te_sc
    X_tr_all = pd.concat([oof_sc, extract_ling(tr_nb)], axis=1)
    X_va_all = pd.concat([va_sc, extract_ling(va_nb)], axis=1)
    X_te_all = pd.concat([te_sc, extract_ling(te_nb)], axis=1)

    best_cfg, best_rf_val_f1 = None, -1.0
    for fset_name, Xtr_c, Xva_c in [("semantic_only", X_tr_sem, X_va_sem), ("semantic_plus_ling", X_tr_all, X_va_all)]:
        for md in [4, 6]:
            for msl in [5, 10]:
                rf_c = RandomForestClassifier(n_estimators=400, max_depth=md, min_samples_leaf=msl, max_features="sqrt", class_weight="balanced", random_state=SEED).fit(Xtr_c, y_tr)
                p_va_c = rf_c.predict_proba(Xva_c)[:, 1]
                t_c = best_val_threshold(y_va, p_va_c)
                f1_c = f1_score(y_va, (p_va_c >= t_c).astype(int), average="macro")
                if f1_c > best_rf_val_f1:
                    best_rf_val_f1 = f1_c
                    best_cfg = {"feature_set": fset_name, "max_depth": md, "min_samples_leaf": msl}

    use_all = best_cfg["feature_set"] == "semantic_plus_ling"
    X_tr_sel, X_va_sel, X_te_sel = (X_tr_all, X_va_all, X_te_all) if use_all else (X_tr_sem, X_va_sem, X_te_sem)
    rf_params = dict(n_estimators=400, max_depth=best_cfg["max_depth"], min_samples_leaf=best_cfg["min_samples_leaf"], max_features="sqrt", class_weight="balanced", random_state=SEED)

    # Independent inner-CV Platt calibration
    in_oof = np.zeros(len(y_tr))
    for itr, iva in sgkf.split(X_tr_sel, y_tr, tr_nb["patient_group_id"]):
        irf = RandomForestClassifier(**rf_params).fit(X_tr_sel.iloc[itr], y_tr[itr])
        in_oof[iva] = irf.predict_proba(X_tr_sel.iloc[iva])[:, 1]
    cal_rf = LogisticRegression(C=1.0, max_iter=1000).fit(to_logit(in_oof), y_tr)

    rf_v4 = RandomForestClassifier(**rf_params).fit(X_tr_sel, y_tr)
    p_va_raw = rf_v4.predict_proba(X_va_sel)[:, 1]
    p_va_cal = cal_rf.predict_proba(to_logit(p_va_raw))[:, 1]
    rf_thr = best_val_threshold(y_va, p_va_cal)

    p_te_raw = rf_v4.predict_proba(X_te_sel)[:, 1]
    p_te_cal = cal_rf.predict_proba(to_logit(p_te_raw))[:, 1]
    rf_val_m = calc_metrics(y_va, p_va_cal, rf_thr, is_prob=True)
    rf_test_raw_m = calc_metrics(y_te, p_te_raw, rf_thr, is_prob=True)
    rf_test_cal_m = calc_metrics(y_te, p_te_cal, rf_thr, is_prob=True)
    joblib.dump({"rf_model": rf_v4, "calibrator": cal_rf, "config": best_cfg, "feature_names": list(X_tr_sel.columns), "threshold": rf_thr}, RF_CKPT / "interview_rf_v4_contrastive.joblib")

    # 4. Evaluate on Historical 24 OOD, Historical 60 Stress, and NEW Locked 40-Case Independent Eval
    def eval_external(ext_df: pd.DataFrame):
        sc, _ = encode_scalars(sbert_v4, ext_df)
        X_ext = pd.concat([sc, extract_ling(ext_df)], axis=1) if use_all else sc
        sm = calc_metrics(ext_df["y_true"], sc["sbert_cosine"], sbert_thr, is_prob=False)
        pr = cal_rf.predict_proba(to_logit(rf_v4.predict_proba(X_ext)[:, 1]))[:, 1]
        rm = calc_metrics(ext_df["y_true"], pr, rf_thr, is_prob=True)
        return sm, rm

    ood24_sb, ood24_rf = eval_external(pd.read_csv(OOD24_PATH))
    str60_sb, str60_rf = eval_external(pd.read_csv(STRESS60_PATH))
    eval40_sb, eval40_rf = eval_external(eval40)

    # 5. Generate Key 300-DPI Figures
    def sfig(fn):
        plt.tight_layout(); plt.savefig(FIG_DIR / fn, dpi=300, facecolor="white"); plt.close()

    hdf = pd.DataFrame(hist_v4)
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=300)
    ax.plot(hdf["epoch"], hdf["train_contrastive_loss"], "o-", label="Train Contrastive Loss", color="#2563eb")
    ax.plot(hdf["epoch"], hdf["val_contrastive_loss"], "s--", label="Val Contrastive Loss", color="#dc2626")
    ax.axvline(best_ep, color="#16a34a", linestyle=":", label=f"Best Epoch ({best_ep})")
    ax.set_xlabel("Epoch"); ax.set_ylabel("OnlineContrastiveLoss"); ax.set_title("SBERT V4 — Train vs. Val Contrastive Loss", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
    sfig("01_sbert_v4_contrastive_loss_300dpi.png")

    fig, ax = plt.subplots(figsize=(8.8, 4.5), dpi=300)
    lbls = ["Unseen-Template\nTest (n=192)", "Historical OOD\n(n=24)", "Historical Stress\n(n=60)", "NEW Locked Eval\n(n=40)"]
    x4 = np.arange(4)
    ax.bar(x4 - 0.18, [sbert_test_m["accuracy"], ood24_sb["accuracy"], str60_sb["accuracy"], eval40_sb["accuracy"]], 0.35, label="SBERT V4 Contrastive", color="#2563eb")
    ax.bar(x4 + 0.18, [rf_test_cal_m["accuracy"], ood24_rf["accuracy"], str60_rf["accuracy"], eval40_rf["accuracy"]], 0.35, label="RF V4 Calibrated", color="#16a34a")
    ax.set_xticks(x4); ax.set_xticklabels(lbls); ax.set_ylim(0, 1.12); ax.set_ylabel("Accuracy")
    ax.set_title("V4 OnlineContrastiveLoss — Generalization Across All Benchmarks", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("02_v4_generalization_benchmark_300dpi.png")

    elapsed_s = round(time.perf_counter() - t0, 2)
    summary = {
        "elapsed_s": elapsed_s,
        "eval40_locked_sha256": eval40_sha,
        "sbert_v4_best_epoch": best_ep,
        "rf_v4_selected_config": best_cfg,
        "sbert_v4_val": sbert_val_m,
        "sbert_v4_test_historical": sbert_test_m,
        "rf_v4_val": rf_val_m,
        "rf_v4_test_raw": rf_test_raw_m,
        "rf_v4_test_cal": rf_test_cal_m,
        "historical_ood24_sbert": ood24_sb,
        "historical_ood24_rf": ood24_rf,
        "historical_stress60_sbert": str60_sb,
        "historical_stress60_rf": str60_rf,
        "new_locked_eval40_sbert": eval40_sb,
        "new_locked_eval40_rf": eval40_rf,
    }
    (OUT_DIR / "v4_contrastive_evaluation_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Package into OFPHIL_SBERT_RANDOM_FOREST_FINAL_V4_PACKAGE.zip
    cnt = 0
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file() and p.name != ZIP_PATH.name:
                zf.write(p, arcname=p.relative_to(OUT_DIR))
                cnt += 1
        zf.write(Path(__file__), arcname="scripts/train_eval_sbert_rf_v4_contrastive.py")
        zf.write(EVAL40_PATH, arcname="data/independent_eval_40_v4.csv")
        cnt += 2

    print(f"V4_COMPLETE | elapsed_s={elapsed_s} | best_ep={best_ep} | rf_cfg={best_cfg} | zip={ZIP_PATH} | files={cnt}")
    print("Val   | SBERT:", sbert_val_m["accuracy"], "F1:", sbert_val_m["macro_f1"], "| RF:", rf_val_m["accuracy"], "F1:", rf_val_m["macro_f1"])
    print("Test  | SBERT:", sbert_test_m["accuracy"], "F1:", sbert_test_m["macro_f1"], "AUC:", sbert_test_m["roc_auc"], "| RF_Cal:", rf_test_cal_m["accuracy"], "F1:", rf_test_cal_m["macro_f1"], "Brier(raw->cal):", rf_test_raw_m["brier_score"], "->", rf_test_cal_m["brier_score"], "ECE(raw->cal):", rf_test_raw_m["ece"], "->", rf_test_cal_m["ece"])
    print("OOD24 | SBERT:", ood24_sb["accuracy"], "| RF:", ood24_rf["accuracy"])
    print("STR60 | SBERT:", str60_sb["accuracy"], "| RF:", str60_rf["accuracy"])
    print("NEW40 | SBERT:", eval40_sb["accuracy"], "F1:", eval40_sb["macro_f1"], "AUC:", eval40_sb["roc_auc"], "| RF:", eval40_rf["accuracy"], "F1:", eval40_rf["macro_f1"])

if __name__ == "__main__":
    main()
