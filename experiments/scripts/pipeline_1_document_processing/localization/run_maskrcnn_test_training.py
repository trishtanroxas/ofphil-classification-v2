"""
OFPHIL Pipeline 1 — Mask R-CNN (ResNet-50-FPN) Short Experimental Detection Test Run.
Outputs strictly to: experiments/checkpoints/pipeline_1/test_training/maskrcnn/

IMPORTANT DISCLOSURE:
- Only bounding-box annotations exist in text_detection_annotations.csv (no pixel-accurate polygons).
- Therefore, this is a SHORT EXPERIMENTAL DETECTION RUN (5 epochs vs. 30-epoch full reference config)
  with weak rectangular box-derived masks; instance segmentation (Mask AP) is NOT claimed.
- Held-out test split (77 images) is NEVER used for training or checkpoint selection.
"""
import csv
import datetime
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageFile, ImageOps
ImageFile.LOAD_TRUNCATED_IMAGES = True
import torch
from torch.utils.data import Dataset, DataLoader
import torchvision
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[4]
YAML_CFG_PATH = PROJECT_ROOT / "experiments" / "configs" / "pipeline_1_document_processing" / "maskrcnn.yaml"
_YCFG = yaml.safe_load(YAML_CFG_PATH.read_text(encoding="utf-8")) if YAML_CFG_PATH.exists() else {}
GT_CSV = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "text_detection_annotations.csv"
MANIFEST_PATH = PROJECT_ROOT / _YCFG.get("dataset", {}).get("manifest_csv", "experiments/reports/pipeline_1_document_processing/maskrcnn_remediation/mask_rcnn_grouped_split_manifest.csv")
OUT_DIR = PROJECT_ROOT / _YCFG.get("outputs", {}).get("checkpoint_dir", "experiments/checkpoints/pipeline_1/stage3_maskrcnn")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_MAP = {"SIGNATURE": 1, "SEAL": 2, "STAMP": 2, "STAMP_OR_SEAL": 2, "LOGO": 3}
INV_CLASS_MAP = {1: "SIGNATURE", 2: "SEAL_OR_STAMP", 3: "LOGO"}

CONFIG = {
    "model": "Mask R-CNN + ResNet-50-FPN",
    "run_type": "STAGE3_DETECTION_RUN",
    "architecture": "torchvision.models.detection.maskrcnn_resnet50_fpn",
    "pretrained_source": "MaskRCNN_ResNet50_FPN_Weights.DEFAULT",
    "manifest": str(MANIFEST_PATH.relative_to(PROJECT_ROOT)).replace("\\", "/"),
    "epochs": int(_YCFG.get("training", {}).get("epochs", 20)),
    "reference_full_epochs": 20,
    "batch_size": int(_YCFG.get("training", {}).get("batch_size", 2)),
    "optimizer": "SGD",
    "learning_rate": float(_YCFG.get("training", {}).get("learning_rate", 0.005)),
    "momentum": float(_YCFG.get("training", {}).get("momentum", 0.9)),
    "weight_decay": float(_YCFG.get("training", {}).get("weight_decay", 0.0001)),
    "max_dim": int(_YCFG.get("preprocessing", {}).get("max_dim", 800)),
    "seed": int(_YCFG.get("training", {}).get("seed", 42)),
    "supervision_note": "Bounding-box detection experiment with weak rectangular masks; pixel-accurate Mask AP not evaluated.",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _bbox_iou(a: List[float], b: List[float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(1.0, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1.0, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / (area_a + area_b - inter)


class SigStampDataset(Dataset):
    def __init__(self, records: List[Dict[str, Any]], max_dim: int = 800):
        self.records = records
        self.max_dim = max_dim

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, idx: int):
        rec = self.records[idx]
        try:
            with Image.open(rec["path"]) as raw:
                pil_img = ImageOps.exif_transpose(raw).convert("RGB")
            img = np.array(pil_img)
        except Exception:
            bgr = cv2.imread(str(rec["path"]))
            img = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]
        scale = min(1.0, self.max_dim / float(max(h, w)))
        if scale < 1.0:
            nh, nw = int(h * scale), int(w * scale)
            img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
        else:
            nh, nw = h, w

        img_t = torch.as_tensor(img, dtype=torch.float32).permute(2, 0, 1) / 255.0
        boxes, labels, masks = [], [], []
        for b in rec["boxes"]:
            x1 = max(0.0, b["x1"] * scale)
            y1 = max(0.0, b["y1"] * scale)
            x2 = min(float(nw), b["x2"] * scale)
            y2 = min(float(nh), b["y2"] * scale)
            if x2 - x1 >= 2 and y2 - y1 >= 2:
                boxes.append([x1, y1, x2, y2])
                labels.append(b["label"])
                m = np.zeros((nh, nw), dtype=np.uint8)
                m[int(y1) : int(y2), int(x1) : int(x2)] = 1
                masks.append(m)

        if boxes:
            target = {
                "boxes": torch.as_tensor(boxes, dtype=torch.float32),
                "labels": torch.as_tensor(labels, dtype=torch.int64),
                "masks": torch.as_tensor(np.stack(masks, axis=0), dtype=torch.uint8),
                "image_id": torch.tensor([idx]),
            }
        else:
            target = {
                "boxes": torch.zeros((0, 4), dtype=torch.float32),
                "labels": torch.zeros((0,), dtype=torch.int64),
                "masks": torch.zeros((0, nh, nw), dtype=torch.uint8),
                "image_id": torch.tensor([idx]),
            }
        return img_t, target


def build_model():
    model = torchvision.models.detection.maskrcnn_resnet50_fpn(
        weights=torchvision.models.detection.MaskRCNN_ResNet50_FPN_Weights.DEFAULT
    )
    num_classes = len(INV_CLASS_MAP) + 1
    in_f = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_f, num_classes)
    in_m = model.roi_heads.mask_predictor.conv5_mask.in_channels
    model.roi_heads.mask_predictor = MaskRCNNPredictor(in_m, 256, num_classes)
    return model


def eval_val(model, ds, device, score_thresh=0.5, iou_thresh=0.5):
    model.eval()
    stats = {cid: {"tp": 0, "fp": 0, "fn": 0, "ious": []} for cid in INV_CLASS_MAP}
    with torch.no_grad():
        for i in range(len(ds)):
            img_t, tgt = ds[i]
            out = model([img_t.to(device)])[0]
            pb = out["boxes"].cpu().numpy().tolist()
            pl = out["labels"].cpu().numpy().tolist()
            ps = out["scores"].cpu().numpy().tolist()
            gb = tgt["boxes"].numpy().tolist()
            gl = tgt["labels"].numpy().tolist()
            for cid in INV_CLASS_MAP:
                preds = [b for b, l, s in zip(pb, pl, ps) if l == cid and s >= score_thresh]
                gts = [b for b, l in zip(gb, gl) if l == cid]
                matched = set()
                for pbox in preds:
                    bi, bj = 0.0, -1
                    for j, gbox in enumerate(gts):
                        if j in matched:
                            continue
                        iou = _bbox_iou(pbox, gbox)
                        if iou > bi:
                            bi, bj = iou, j
                    if bj >= 0 and bi >= iou_thresh:
                        stats[cid]["tp"] += 1
                        matched.add(bj)
                        stats[cid]["ious"].append(bi)
                    else:
                        stats[cid]["fp"] += 1
                stats[cid]["fn"] += len(gts) - len(matched)

    rep = {}
    for cid, name in INV_CLASS_MAP.items():
        tp, fp, fn = stats[cid]["tp"], stats[cid]["fp"], stats[cid]["fn"]
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r) / (p + r) if (p + r) else 0.0
        miou = float(np.mean(stats[cid]["ious"])) if stats[cid]["ious"] else 0.0
        rep[name] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4), "mean_iou": round(miou, 4)}
    return rep


def main():
    t0 = time.time()
    torch.manual_seed(CONFIG["seed"])
    np.random.seed(CONFIG["seed"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    m_df = pd.read_csv(MANIFEST_PATH)
    df = pd.read_csv(GT_CSV)
    train_recs, val_recs = [], []
    for _, mrow in m_df.iterrows():
        sp = str(mrow["split"]).strip().lower()
        if sp not in ("train", "val"):
            continue
        fn = str(mrow["file_name"]).strip()
        abs_p = PROJECT_ROOT / str(mrow["relative_path"]).strip()
        grp = df[(df["file_name"] == fn) & (df["box_type"].isin(["SIGNATURE", "STAMP_OR_SEAL"]))]
        boxes = [
            {"x1": float(r["bbox_x"]), "y1": float(r["bbox_y"]), "x2": float(r["bbox_x"] + r["bbox_width"]), "y2": float(r["bbox_y"] + r["bbox_height"]), "label": CLASS_MAP[r["box_type"]]}
            for _, r in grp.iterrows()
        ]
        if sp == "train" and boxes:
            train_recs.append({"file_name": fn, "path": abs_p, "boxes": boxes})
        elif sp == "val":
            val_recs.append({"file_name": fn, "path": abs_p, "boxes": boxes})

    train_ds = SigStampDataset(train_recs, max_dim=CONFIG["max_dim"])
    val_ds = SigStampDataset(val_recs, max_dim=CONFIG["max_dim"])
    train_loader = DataLoader(train_ds, batch_size=CONFIG["batch_size"], shuffle=True, collate_fn=lambda b: tuple(zip(*b)))

    model = build_model().to(device)
    optimizer = torch.optim.SGD(
        [p for p in model.parameters() if p.requires_grad],
        lr=CONFIG["learning_rate"],
        momentum=CONFIG["momentum"],
        weight_decay=CONFIG["weight_decay"],
    )

    best_f1 = -1.0
    best_ep = 0
    best_rep = {}
    history = []
    best_path = OUT_DIR / "best_model.pth"
    last_path = OUT_DIR / "last_model.pth"

    print(f"[Mask R-CNN] Starting | device={device} | train={len(train_ds)} | val={len(val_ds)} | epochs={CONFIG['epochs']} | bs={CONFIG['batch_size']}", flush=True)
    log_every = max(1, len(train_loader) // 8)
    for ep in range(1, CONFIG["epochs"] + 1):
        ep_t0 = time.time()
        model.train()
        ep_loss = 0.0
        for step, (imgs, targets) in enumerate(train_loader, 1):
            imgs = [im.to(device) for im in imgs]
            targets = [{k: v.to(device) for k, v in t.items()} for t in targets]
            loss_dict = model(imgs, targets)
            loss = sum(loss_dict.values())
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            ep_loss += float(loss.item())
            if step % log_every == 0 or step == len(train_loader):
                print(f"  [Ep {ep:02d}/{CONFIG['epochs']:02d} | step {step}/{len(train_loader)}] running_loss={ep_loss/step:.4f}", flush=True)
        ep_loss /= max(1, len(train_loader))

        val_rep = eval_val(model, val_ds, device, score_thresh=0.5, iou_thresh=0.5)
        sig_f1 = val_rep["SIGNATURE"]["f1"]
        seal_f1 = val_rep["SEAL_OR_STAMP"]["f1"]
        logo_f1 = val_rep["LOGO"]["f1"]
        macro_f1 = round((sig_f1 + seal_f1 + logo_f1) / 3.0, 4)
        ep_sec = round(time.time() - ep_t0, 2)
        history.append({
            "epoch": ep,
            "train_loss": round(ep_loss, 4),
            "val_sig_f1_iou50": sig_f1,
            "val_seal_stamp_f1_iou50": seal_f1,
            "val_logo_f1_iou50": logo_f1,
            "val_macro_f1_iou50": macro_f1,
            "epoch_seconds": ep_sec,
        })
        print(
            f"[Mask R-CNN] Ep {ep:02d}/{CONFIG['epochs']:02d} | train_loss={ep_loss:.4f} | "
            f"sig_f1={sig_f1:.4f} | seal_stamp_f1={seal_f1:.4f} | logo_f1={logo_f1:.4f} | "
            f"macro_f1={macro_f1:.4f} ({ep_sec}s)",
            flush=True,
        )

        ckpt_obj = {"model_state_dict": model.state_dict(), "classes": INV_CLASS_MAP, "epoch": ep, "val_report_iou50": val_rep}
        torch.save(ckpt_obj, last_path)
        if macro_f1 > best_f1:
            best_f1 = macro_f1
            best_ep = ep
            best_rep = val_rep
            torch.save(ckpt_obj, best_path)
        if device.type == "cuda":
            torch.cuda.empty_cache()

    (OUT_DIR / "training_config.yaml").write_text(yaml.safe_dump(CONFIG, sort_keys=False), encoding="utf-8")
    with open(OUT_DIR / "training_history.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0].keys()))
        w.writeheader()
        w.writerows(history)

    # Checkpoint verification
    v_model = build_model()
    loaded = torch.load(str(best_path), map_location=device, weights_only=False)
    incompat = v_model.load_state_dict(loaded["model_state_dict"], strict=True)
    v_model = v_model.to(device).eval()
    sample_t, _ = val_ds[0]
    with torch.no_grad():
        out0 = v_model([sample_t.to(device)])[0]
        n_det = int((out0["scores"] >= 0.5).sum().item())

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2) if device.type == "cuda" else 0.0
    total_sec = round(time.time() - t0, 2)

    (OUT_DIR / "validation_metrics.json").write_text(json.dumps({
        "run_type": CONFIG["run_type"],
        "best_epoch": best_ep,
        "completed_epochs": len(history),
        "best_val_macro_f1_iou50": best_f1,
        "per_class_val_iou50": best_rep,
        "mask_ap": "N/A (weak rectangular masks only; pixel-accurate masks unavailable)",
        "runtime_seconds": total_sec,
        "peak_vram_mb": peak_vram_mb,
    }, indent=2), encoding="utf-8")

    meta = {
        "model": CONFIG["model"],
        "architecture": CONFIG["architecture"],
        "framework_version": f"torch=={torch.__version__}, torchvision=={torchvision.__version__}",
        "pretrained_source": CONFIG["pretrained_source"],
        "dataset_manifest": CONFIG["manifest"],
        "split_counts": {"train_annotated": len(train_recs), "val": len(val_recs), "held_out_test_untouched": True},
        "seed": CONFIG["seed"],
        "optimizer": CONFIG["optimizer"],
        "learning_rate": CONFIG["learning_rate"],
        "weight_decay": CONFIG["weight_decay"],
        "batch_size": CONFIG["batch_size"],
        "configured_epochs": CONFIG["epochs"],
        "completed_epochs": len(history),
        "best_validation_epoch": best_ep,
        "best_validation_metric": best_f1,
        "training_script": "experiments/scripts/pipeline_1_document_processing/localization/run_maskrcnn_test_training.py",
        "config_path": str((OUT_DIR / "training_config.yaml").relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "best_checkpoint_path": str(best_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "best_checkpoint_size_bytes": best_path.stat().st_size,
        "best_checkpoint_sha256": sha256_file(best_path),
        "last_checkpoint_sha256": sha256_file(last_path),
        "verification": {
            "missing_keys": list(incompat.missing_keys),
            "unexpected_keys": list(incompat.unexpected_keys),
            "cuda_executed": device.type == "cuda",
            "peak_vram_mb": peak_vram_mb,
            "sample_detections_gt_05": n_det,
        },
    }
    (OUT_DIR / "checkpoint_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[Mask R-CNN VERIFIED] best_ep={best_ep} | best_val_f1_iou50={best_f1:.4f} | peak_vram={peak_vram_mb}MB | sha256={meta['best_checkpoint_sha256'][:16]}...")


if __name__ == "__main__":
    main()
