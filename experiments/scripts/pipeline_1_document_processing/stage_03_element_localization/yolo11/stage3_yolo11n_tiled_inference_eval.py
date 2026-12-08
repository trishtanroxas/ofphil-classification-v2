"""
OFPHIL — Pipeline 1 Stage 3: zero-retraining benchmark of tiled inference for YOLO11n.

Runs a YOLO11n checkpoint on the locked leak-free test split
(data/processed/pipeline1_final_v4/stage3_yolo11n, 123 images / 333 boxes, current labels) with:
  * single   — one full-page pass at IMGSZ (sanity check vs Ultralytics val())
  * tiled    — full-page pass + 2x2 overlapping full-resolution tiles (each at IMGSZ), merged by
               class-aware NMS or Weighted Boxes Fusion; tiles used for all classes, or for
               SEAL_OR_STAMP only (SIGNATURE / LOGO kept from the full-page pass).

Metrics follow Ultralytics exactly (same IoU matching `_match_iou`, same `ap_per_class`):
per-class + ALL Precision / Recall (at max mean-F1 confidence), F1, mAP@50, mAP@50-95, plus recall by
ground-truth box area (conf >= 0.25, IoU >= 0.5) and mean wall-clock ms per image (GTX 1050 Ti).

Read-only on weights and data. Output: reports/pipeline_1/stage_03_element_localization/<out_name>/
Usage (venv_cuda, from a scratch cwd):
  python stage3_yolo11n_tiled_inference_eval.py <weights.pt> <imgsz> <out_name> [label]
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torchvision
from PIL import Image
from ultralytics import YOLO
from ultralytics.engine.validator import _match_iou
from ultralytics.utils.metrics import ap_per_class

ROOT = Path(__file__).resolve().parents[5]
DS = ROOT / "data/processed/pipeline1_final_v4/stage3_yolo11n"
REP = ROOT / "reports/pipeline_1/stage_03_element_localization"
CLASSES = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
SEAL = 1
IOUV = np.linspace(0.5, 0.95, 10)
SIZE_BINS = [(0.0, 0.005, "<0.5%"), (0.005, 0.01, "0.5–1%"), (0.01, 0.03, "1–3%"), (0.03, 1.01, "≥3%")]

TILE_GRID = 2
TILE_OVERLAP = 0.20
EDGE_TOL = 2.0       # px: tile boxes touching an interior tile edge are truncated objects -> dropped
NMS_IOU = 0.5
WBF_IOU = 0.55
MAX_DET = 300


def tile_windows(w: int, h: int, grid: int = TILE_GRID, overlap: float = TILE_OVERLAP):
    tw = int(np.ceil(w / (grid - (grid - 1) * overlap)))
    th = int(np.ceil(h / (grid - (grid - 1) * overlap)))
    xs = np.linspace(0, w - tw, grid).round().astype(int)
    ys = np.linspace(0, h - th, grid).round().astype(int)
    return [(int(x), int(y), int(x + tw), int(y + th)) for y in ys for x in xs]


def to_np(res):
    b = res.boxes
    return b.xyxy.cpu().numpy(), b.conf.cpu().numpy(), b.cls.cpu().numpy().astype(int)


def predict_full_and_tiles(model, img: np.ndarray, imgsz: int, tiles: bool):
    """Return full-page predictions and (optionally) merged-coordinate tile predictions."""
    full = to_np(model.predict(img, imgsz=imgsz, conf=0.001, iou=0.7, max_det=MAX_DET, verbose=False)[0])
    if not tiles:
        return full, None
    h, w = img.shape[:2]
    wins = tile_windows(w, h)
    crops = [np.ascontiguousarray(img[y0:y1, x0:x1]) for x0, y0, x1, y1 in wins]
    outs = model.predict(crops, imgsz=imgsz, conf=0.001, iou=0.7, max_det=MAX_DET, verbose=False)
    B, C, K = [], [], []
    for (x0, y0, x1, y1), r in zip(wins, outs):
        b, c, k = to_np(r)
        if not len(b):
            continue
        # drop boxes cut by an interior tile edge (not by the page border)
        cut = np.zeros(len(b), bool)
        if x0 > 0: cut |= b[:, 0] <= EDGE_TOL
        if y0 > 0: cut |= b[:, 1] <= EDGE_TOL
        if x1 < w: cut |= b[:, 2] >= (x1 - x0) - EDGE_TOL
        if y1 < h: cut |= b[:, 3] >= (y1 - y0) - EDGE_TOL
        b, c, k = b[~cut], c[~cut], k[~cut]
        B.append(b + np.array([x0, y0, x0, y0], np.float32)); C.append(c); K.append(k)
    if not B:
        return full, (np.zeros((0, 4), np.float32), np.zeros(0, np.float32), np.zeros(0, int))
    return full, (np.concatenate(B), np.concatenate(C), np.concatenate(K))


def merge_nms(parts):
    b = np.concatenate([p[0] for p in parts]); c = np.concatenate([p[1] for p in parts]); k = np.concatenate([p[2] for p in parts])
    if not len(b):
        return b, c, k
    keep = torchvision.ops.batched_nms(torch.from_numpy(b).float(), torch.from_numpy(c).float(),
                                       torch.from_numpy(k), NMS_IOU).numpy()[:MAX_DET]
    return b[keep], c[keep], k[keep]


def merge_wbf(parts, n_sources: int = 2):
    """Weighted Boxes Fusion (Solovyev et al.), class-aware, single-image."""
    b = np.concatenate([p[0] for p in parts]); c = np.concatenate([p[1] for p in parts]); k = np.concatenate([p[2] for p in parts])
    out_b, out_c, out_k = [], [], []
    for cls in np.unique(k):
        idx = np.where(k == cls)[0]; idx = idx[np.argsort(-c[idx])]
        clusters, fused = [], []
        for i in idx:
            if fused:
                F = np.array(fused)
                xx1 = np.maximum(F[:, 0], b[i, 0]); yy1 = np.maximum(F[:, 1], b[i, 1])
                xx2 = np.minimum(F[:, 2], b[i, 2]); yy2 = np.minimum(F[:, 3], b[i, 3])
                inter = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
                ua = (F[:, 2] - F[:, 0]) * (F[:, 3] - F[:, 1]) + (b[i, 2] - b[i, 0]) * (b[i, 3] - b[i, 1]) - inter
                ious = inter / (ua + 1e-9); j = int(ious.argmax())
                if ious[j] >= WBF_IOU:
                    clusters[j].append(i)
                    m = clusters[j]; wts = c[m]
                    fused[j] = list((b[m] * wts[:, None]).sum(0) / wts.sum())
                    continue
            clusters.append([i]); fused.append(list(b[i]))
        for m, fb in zip(clusters, fused):
            out_b.append(fb); out_k.append(cls)
            out_c.append(c[m].mean() * min(len(m), n_sources) / n_sources)
    if not out_b:
        return np.zeros((0, 4), np.float32), np.zeros(0, np.float32), np.zeros(0, int)
    ob, oc, ok = np.array(out_b, np.float32), np.array(out_c, np.float32), np.array(out_k, int)
    o = np.argsort(-oc)[:MAX_DET]
    return ob[o], oc[o], ok[o]


def combine(full, tiles, mode: str):
    """mode: single | all_nms | all_wbf | seal_nms | seal_wbf"""
    if mode == "single":
        return full
    method, scope = mode.split("_")[1], mode.split("_")[0]
    merge = merge_nms if method == "nms" else merge_wbf
    if scope == "all":
        return merge([full, tiles])
    # seal-only: SIGNATURE / LOGO full-page predictions pass through untouched
    sel = lambda t, m: (t[0][m], t[1][m], t[2][m])
    seal = merge([sel(full, full[2] == SEAL), sel(tiles, tiles[2] == SEAL)])
    other = sel(full, full[2] != SEAL)
    b, c, k = (np.concatenate([x[i] for x in (other, seal)]) for i in range(3))
    o = np.argsort(-c)[:MAX_DET]
    return b[o], c[o], k[o]


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x1 = np.maximum(a[:, None, 0], b[None, :, 0]); y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2]); y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    aa = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]); ab = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (aa[:, None] + ab[None, :] - inter + 1e-9)


def load_gt(img_p: Path, w: int, h: int):
    lbl = DS / "labels" / "test" / f"{img_p.stem}.txt"
    g = np.loadtxt(lbl, ndmin=2) if lbl.stat().st_size else np.zeros((0, 5))
    xy = np.stack([(g[:, 1] - g[:, 3] / 2) * w, (g[:, 2] - g[:, 4] / 2) * h,
                   (g[:, 1] + g[:, 3] / 2) * w, (g[:, 2] + g[:, 4] / 2) * h], 1) if len(g) else np.zeros((0, 4))
    return xy, g[:, 0].astype(int), (g[:, 3] * g[:, 4]) if len(g) else np.zeros(0)


def score(per_image):
    """per_image: list of (pred_b, pred_c, pred_k, gt_b, gt_k, gt_area)."""
    TP, CONF, PC, TC, size_rows = [], [], [], [], []
    for pb, pc, pk, gb, gk, ga in per_image:
        o = np.argsort(-pc); pb, pc, pk = pb[o], pc[o], pk[o]
        if len(pb) and len(gb):
            iou = box_iou(gb, pb) * (gk[:, None] == pk[None, :])
            correct = _match_iou(iou, IOUV)
        else:
            correct = np.zeros((len(pb), len(IOUV)), bool)
        TP.append(correct); CONF.append(pc); PC.append(pk); TC.append(gk)
        # recall by size at the deployment threshold (conf >= 0.25, IoU >= 0.5, greedy by confidence)
        hit = np.zeros(len(gb), bool)
        sel = np.where(pc >= 0.25)[0]
        if len(sel) and len(gb):
            m = box_iou(pb[sel], gb) * (pk[sel][:, None] == gk[None, :])
            for r in range(len(sel)):
                cand = np.where((m[r] >= 0.5) & ~hit)[0]
                if len(cand):
                    hit[cand[np.argmax(m[r, cand])]] = True
        for j in range(len(gb)):
            size_rows.append({"class": CLASSES[gk[j]], "area_frac": float(ga[j]), "hit": bool(hit[j])})
    tp, conf, pcls, tcls = np.concatenate(TP), np.concatenate(CONF), np.concatenate(PC), np.concatenate(TC)
    _, _, p, r, f1, ap, ucls, *_ = ap_per_class(tp, conf, pcls, tcls)
    res = {"ALL": {"P": p.mean(), "R": r.mean(), "mAP50": ap[:, 0].mean(), "mAP50_95": ap.mean()}}
    for i, c in enumerate(ucls):
        res[CLASSES[c]] = {"P": p[i], "R": r[i], "mAP50": ap[i, 0], "mAP50_95": ap[i].mean()}
    for v in res.values():
        v["F1"] = 2 * v["P"] * v["R"] / (v["P"] + v["R"]) if v["P"] + v["R"] else 0.0
        for k in v:
            v[k] = round(float(v[k]), 4)
    sz = pd.DataFrame(size_rows)
    sz["size_bin"] = pd.cut(sz["area_frac"], [b[0] for b in SIZE_BINS] + [SIZE_BINS[-1][1]],
                            labels=[b[2] for b in SIZE_BINS], right=False)
    return res, sz


def main() -> None:
    weights, imgsz, out_name = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    label = sys.argv[4] if len(sys.argv) > 4 else out_name
    out = REP / out_name
    out.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(weights))
    imgs = sorted((DS / "images" / "test").glob("*.jpg"))
    warm = np.asarray(Image.open(imgs[0]).convert("RGB"))[:, :, ::-1]
    for _ in range(3):
        predict_full_and_tiles(model, warm, imgsz, tiles=True)

    cache, t_full, t_tiles = [], [], []
    for p in imgs:
        img = np.ascontiguousarray(np.asarray(Image.open(p).convert("RGB"))[:, :, ::-1])  # BGR like cv2
        h, w = img.shape[:2]
        torch.cuda.synchronize(); t0 = time.perf_counter()
        full, _ = predict_full_and_tiles(model, img, imgsz, tiles=False)
        torch.cuda.synchronize(); t1 = time.perf_counter()
        _, tiles = predict_full_and_tiles(model, img, imgsz, tiles=True)
        torch.cuda.synchronize(); t2 = time.perf_counter()
        # tiled timing = full pass + tile pass (the helper re-runs the full pass, so subtract it)
        t_full.append((t1 - t0) * 1000); t_tiles.append((t2 - t1) * 1000 - (t1 - t0) * 1000)
        gb, gk, ga = load_gt(p, w, h)
        cache.append((full, tiles, gb, gk, ga))

    ms_single = float(np.mean(t_full)); ms_tiled = float(np.mean(t_full) + np.mean(t_tiles))
    modes = ["single", "all_nms", "all_wbf", "seal_nms", "seal_wbf"]
    rows, size_tabs, summary = [], [], {}
    for mode in modes:
        per = []
        for full, tiles, gb, gk, ga in cache:
            pb, pc, pk = combine(full, tiles, mode)
            per.append((pb, pc, pk, gb, gk, ga))
        res, sz = score(per)
        ms = ms_single if mode == "single" else ms_tiled
        name = f"{label} {mode}"
        summary[name] = {"metrics": res, "ms_per_image": round(ms, 1)}
        for c, v in res.items():
            rows.append({"config": name, "class": c, **v, "ms_per_image": round(ms, 1)})
        t = sz.groupby(["class", "size_bin"], observed=False)["hit"].agg(["sum", "count"]).reset_index()
        t["recall"] = (t["sum"] / t["count"]).round(4); t.insert(0, "config", name)
        size_tabs.append(t)
        seal_small = t[(t["class"] == "SEAL_OR_STAMP") & (t["size_bin"] == "<0.5%")]["recall"].iloc[0]
        summary[name]["seal_recall_lt_0.5pct"] = float(seal_small)
        print(f"{name:28s} ALL mAP50 {res['ALL']['mAP50']:.4f} P {res['ALL']['P']:.4f} | SEAL P {res['SEAL_OR_STAMP']['P']:.4f} "
              f"R {res['SEAL_OR_STAMP']['R']:.4f} mAP50 {res['SEAL_OR_STAMP']['mAP50']:.4f} | seal<0.5% R {seal_small:.3f} | {ms:.0f} ms")

    pd.DataFrame(rows).to_csv(out / "tiled_inference_metrics.csv", index=False)
    pd.concat(size_tabs).to_csv(out / "tiled_inference_recall_by_box_size.csv", index=False)
    (out / "tiled_inference_metrics.json").write_text(json.dumps({
        "weights": weights.relative_to(ROOT).as_posix() if weights.is_relative_to(ROOT) else str(weights),
        "imgsz": imgsz, "tile_grid": TILE_GRID, "tile_overlap": TILE_OVERLAP, "nms_iou": NMS_IOU, "wbf_iou": WBF_IOU,
        "edge_tolerance_px": EDGE_TOL, "test_images": len(imgs), "results": summary}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
