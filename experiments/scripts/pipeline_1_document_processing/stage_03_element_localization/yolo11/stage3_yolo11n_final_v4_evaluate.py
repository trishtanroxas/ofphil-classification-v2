"""
OFPHIL — Pipeline 1 Stage 3: evaluate YOLO11n final V4 against the V2/V3 baselines.

Two test sets (both built by dataset_preparation/prepare_yolo11n_final_v4.py):
  * test_hist — the historical V2/V3 test split (104 images, ca9b019 labels). Same images and ground
                truth as the published V2/V3 numbers, so V4 can be compared with them directly.
  * test      — the locked test split with the current master labels (123 images, 333 boxes).
                V3 and V4 are evaluated head to head here (V2 weights are not in the repo).

Writes to reports/pipeline_1/stage_03_element_localization/yolo11n_final_v4/:
  metrics JSON/CSV, recall by box size, figures. Read-only on all weights.
Run with venv_cuda from a scratch cwd.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[5]
DS = ROOT / "data/processed/pipeline1_final_v4/stage3_yolo11n"
W_V3 = ROOT / "models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v3/weights/best.pt"
RUN_V4 = ROOT / "models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v4"
W_V4 = RUN_V4 / "weights/best.pt"
REP = ROOT / "reports/pipeline_1/stage_03_element_localization"
OUT = REP / "yolo11n_final_v4"
CLASSES = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
SIZE_BINS = [(0.0, 0.005, "<0.5%"), (0.005, 0.01, "0.5–1%"), (0.01, 0.03, "1–3%"), (0.03, 1.01, "≥3%")]

# reference palette, first three categorical slots (validated all-pairs) — one per model
COL = {"V2": "#257de0", "V3": "#f47230", "V4": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def load_v2() -> dict:
    df = pd.read_csv(REP / "yolo11n_final_v2_evaluation_metrics.csv")
    return {r["class"]: {"P": r["precision"], "R": r["recall"], "F1": r["f1"], "mAP50": r["mAP50"],
                         "mAP75": (None if pd.isna(r["mAP75"]) else r["mAP75"]), "mAP50_95": r["mAP50_95"]}
            for _, r in df.iterrows()}


def run_val(weights: Path, yaml: str, imgsz: int, name: str, plots: bool = False) -> dict:
    r = YOLO(str(weights)).val(data=str(DS / yaml), split="test", imgsz=imgsz, batch=4, workers=0, device=0,
                               project=str(OUT / "val_runs"), name=name, exist_ok=True, plots=plots, verbose=False)
    b = r.box
    d = {"ALL": {"P": b.mp, "R": b.mr, "mAP50": b.map50, "mAP75": b.map75, "mAP50_95": b.map}}
    for i, n in r.names.items():
        d[n] = {"P": b.p[i], "R": b.r[i], "mAP50": b.ap50[i], "mAP75": None, "mAP50_95": b.ap[i]}
    for v in d.values():
        p, rr = float(v["P"]), float(v["R"])
        v["F1"] = 2 * p * rr / (p + rr) if p + rr else 0.0
        for k in list(v):
            v[k] = None if v[k] is None else round(float(v[k]), 4)
    return d


def iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x1 = np.maximum(a[:, None, 0], b[None, :, 0]); y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2]); y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    aa = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]); ab = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (aa[:, None] + ab[None, :] - inter + 1e-9)


def recall_by_size(weights: Path, split: str, imgsz: int, conf: float = 0.25) -> pd.DataFrame:
    """Per-GT-box hit (IoU>=0.5, same class, greedy by confidence) at a fixed operating threshold."""
    model = YOLO(str(weights))
    rows = []
    for img in sorted((DS / "images" / split).glob("*.jpg")):
        lbl = DS / "labels" / split / f"{img.stem}.txt"
        gt = np.loadtxt(lbl, ndmin=2) if lbl.stat().st_size else np.zeros((0, 5))
        res = model.predict(str(img), imgsz=imgsz, conf=conf, device=0, verbose=False)[0]
        h, w = res.orig_shape
        pb = res.boxes.xyxy.cpu().numpy(); pc = res.boxes.cls.cpu().numpy().astype(int); ps = res.boxes.conf.cpu().numpy()
        for c in range(3):
            g = gt[gt[:, 0] == c]
            if not len(g):
                continue
            gx = np.stack([(g[:, 1] - g[:, 3] / 2) * w, (g[:, 2] - g[:, 4] / 2) * h,
                           (g[:, 1] + g[:, 3] / 2) * w, (g[:, 2] + g[:, 4] / 2) * h], 1)
            sel = np.where(pc == c)[0]; sel = sel[np.argsort(-ps[sel])]
            hit = np.zeros(len(g), bool)
            if len(sel):
                m = iou(pb[sel], gx)
                for k in range(len(sel)):
                    cand = np.where((m[k] >= 0.5) & ~hit)[0]
                    if len(cand):
                        hit[cand[np.argmax(m[k, cand])]] = True
            for j in range(len(g)):
                rows.append({"image": img.name, "class": CLASSES[c], "area_frac": float(g[j, 3] * g[j, 4]), "hit": bool(hit[j])})
    return pd.DataFrame(rows)


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)


def grouped(ax, groups, series, values, ylim=(0, 1.08)):
    n = len(series); width = 0.8 / n
    x = np.arange(len(groups))
    for i, s in enumerate(series):
        vals = [values[s].get(g) for g in groups]
        pos = x - 0.4 + width * (i + 0.5)
        ax.bar(pos, [v or 0 for v in vals], width - 0.03, color=COL[s], label=s, linewidth=0)
        for p_, v in zip(pos, vals):
            if v is not None:
                ax.text(p_, v + 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=6.5, color=INK2)
    ax.set_xticks(x, [g.replace("SEAL_OR_STAMP", "SEAL/STAMP") for g in groups])
    ax.set_ylim(*ylim)


def metric_panels(path, title, data: dict, series: list):
    mets = [("P", "Precision"), ("R", "Recall"), ("F1", "F1"), ("mAP50", "mAP@50"), ("mAP50_95", "mAP@50-95")]
    groups = ["ALL"] + CLASSES
    fig, axes = plt.subplots(1, 5, figsize=(17, 3.6), sharey=True)
    for ax, (k, lab) in zip(axes, mets):
        grouped(ax, groups, series, {s: {g: data[s][g][k] for g in groups} for s in series})
        style(ax, lab)
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc="upper right", ncol=len(series))
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_dir = OUT / "figures"; fig_dir.mkdir(exist_ok=True)
    args_v4 = YOLO(str(W_V4)).ckpt.get("train_args", {})
    imgsz_v4 = int(args_v4.get("imgsz", 1024))
    if "--figures-only" in sys.argv:
        res = json.loads((OUT / "yolo11n_final_v4_evaluation_metrics.json").read_text(encoding="utf-8"))["results"]
        tab = pd.read_csv(OUT / "recall_by_box_size_test.csv")
        make_figures(res, tab, fig_dir)
        return

    res = {
        "test_hist": {"V2": load_v2(),
                      "V3": run_val(W_V3, "yolo11n_final_v4_test_hist.yaml", 960, "v3_test_hist"),
                      "V4": run_val(W_V4, "yolo11n_final_v4_test_hist.yaml", imgsz_v4, "v4_test_hist")},
        "test": {"V3": run_val(W_V3, "yolo11n_final_v4.yaml", 960, "v3_test"),
                 "V4": run_val(W_V4, "yolo11n_final_v4.yaml", imgsz_v4, "v4_test", plots=True)},
    }
    (OUT / "yolo11n_final_v4_evaluation_metrics.json").write_text(json.dumps(
        {"v4_train_args": {k: args_v4.get(k) for k in ("imgsz", "batch", "epochs", "patience", "mosaic", "close_mosaic", "scale",
                                                       "hsv_h", "hsv_s", "hsv_v", "degrees", "translate", "optimizer", "lr0")},
         "results": res}, indent=2), encoding="utf-8")
    rows = [{"test_set": ts, "model": m, "class": c, **{k: v[k] for k in ("P", "R", "F1", "mAP50", "mAP75", "mAP50_95")}}
            for ts, d in res.items() for m, per in d.items() for c, v in per.items()]
    pd.DataFrame(rows).rename(columns={"P": "precision", "R": "recall", "F1": "f1"}).to_csv(
        OUT / "yolo11n_final_v4_evaluation_metrics.csv", index=False)
    # V4-only file in the same layout as the V2/V3 metric files (locked test, current labels)
    pd.DataFrame([{"class": c, "precision": v["P"], "recall": v["R"], "f1": v["F1"], "mAP50": v["mAP50"],
                   "mAP75": v["mAP75"], "mAP50_95": v["mAP50_95"]} for c, v in res["test"]["V4"].items()]).to_csv(
        OUT / "yolo11n_final_v4_test_metrics.csv", index=False)

    # recall by GT box size (current locked test, conf 0.25)
    sz = []
    for m, w, s in (("V3", W_V3, 960), ("V4", W_V4, imgsz_v4)):
        d = recall_by_size(w, "test", s); d["model"] = m; sz.append(d)
    sz = pd.concat(sz)
    sz["size_bin"] = pd.cut(sz["area_frac"], [b[0] for b in SIZE_BINS] + [SIZE_BINS[-1][1]], labels=[b[2] for b in SIZE_BINS], right=False)
    tab = sz.groupby(["model", "class", "size_bin"], observed=False)["hit"].agg(["sum", "count"]).reset_index()
    tab["recall"] = (tab["sum"] / tab["count"]).round(4)
    tab.to_csv(OUT / "recall_by_box_size_test.csv", index=False)
    make_figures(res, tab, fig_dir)
    print(json.dumps(res, indent=1))
    print(tab.to_string())


def make_figures(res: dict, tab: pd.DataFrame, fig_dir: Path) -> None:
    metric_panels(fig_dir / "fig1_test_hist_v2_v3_v4.png",
                  "Historical test split (104 images, 276 boxes) — V2 vs V3 vs V4", res["test_hist"], ["V2", "V3", "V4"])
    metric_panels(fig_dir / "fig2_locked_test_v3_v4.png",
                  "Locked test split, current labels (123 images, 333 boxes) — V3 vs V4", res["test"], ["V3", "V4"])

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
    for ax, c in zip(axes, CLASSES):
        t = tab[tab["class"] == c]
        bins = [b[2] for b in SIZE_BINS]
        vals = {m: {b: (None if t[(t.model == m) & (t.size_bin == b)]["count"].iloc[0] == 0 else
                        float(t[(t.model == m) & (t.size_bin == b)]["recall"].iloc[0])) for b in bins} for m in ("V3", "V4")}
        grouped(ax, bins, ["V3", "V4"], vals)
        n = {b: int(t[(t.model == "V4") & (t.size_bin == b)]["count"].iloc[0]) for b in bins}
        ax.set_xticks(range(len(bins)), [f"{b}\nn={n[b]}" for b in bins])
        style(ax, c.replace("SEAL_OR_STAMP", "SEAL/STAMP"))
    axes[0].set_ylabel("Recall @ conf 0.25, IoU 0.5", fontsize=8, color=INK2)
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc="upper right", ncol=2)
    fig.suptitle("Recall by ground-truth box area (% of page), locked test", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(fig_dir / "fig3_recall_by_box_size.png", dpi=160); plt.close(fig)

    rc = pd.read_csv(RUN_V4 / "results.csv"); rc.columns = [c.strip() for c in rc.columns]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    for ax, (col, lab) in zip(axes, [("metrics/mAP50(B)", "Validation mAP@50"), ("metrics/mAP50-95(B)", "Validation mAP@50-95")]):
        ax.plot(rc["epoch"], rc[col], color=COL["V4"], lw=2)
        # best.pt = epoch with the highest Ultralytics fitness (0.1*mAP50 + 0.9*mAP50-95)
        best = (0.1 * rc["metrics/mAP50(B)"] + 0.9 * rc["metrics/mAP50-95(B)"]).idxmax()
        ax.plot(rc["epoch"][best], rc[col][best], "o", ms=8, color=COL["V4"], mec="white", mew=2)
        ax.annotate(f"best.pt: {rc[col][best]:.3f} (epoch {int(rc['epoch'][best])})", (rc["epoch"][best], rc[col][best]),
                    textcoords="offset points", xytext=(0, -26), ha="center", fontsize=8, color=INK2)
        style(ax, lab); ax.set_xlabel("epoch", fontsize=8, color=INK2)
    fig.suptitle("YOLO11n V4 training (validation split)", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(fig_dir / "fig4_v4_training_curves.png", dpi=160); plt.close(fig)

    cm = OUT / "val_runs/v4_test/confusion_matrix_normalized.png"
    if cm.exists():
        shutil.copy(cm, fig_dir / "fig5_v4_test_confusion_matrix_normalized.png")


if __name__ == "__main__":
    main()
