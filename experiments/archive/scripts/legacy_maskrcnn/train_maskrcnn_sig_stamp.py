"""
OFPHIL Pipeline 1 — Mask R-CNN (ResNet-50-FPN) Training Script for Signature & Stamp/Seal Localization.

Approved Architecture (pin#arch):
- torchvision.models.detection.maskrcnn_resnet50_fpn
- Classes: 0 = background, 1 = SIGNATURE, 2 = STAMP_OR_SEAL
- Document-level split (seed=42): Train=156, Val=33, Held-out Test=35 (zero leakage).

IMPORTANT SUPERVISION DISCLOSURE:
- text_detection_annotations.csv contains bounding-box annotations (392 SIGNATURE, 59 STAMP_OR_SEAL),
  not pixel-level polygon masks. Rectangular weak-supervision masks derived from ground-truth boxes
  are used to train the Mask R-CNN mask head. This weak-supervision methodology is explicitly recorded
  in training_metrics.json and must NOT be misrepresented as pixel-annotated segmentation ground truth.
"""
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
from torch.utils.data import Dataset, DataLoader
import torchvision
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor

def _find_project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "data").is_dir() and (parent / "models").is_dir():
            return parent
    return Path(__file__).resolve().parents[4]


PROJECT_ROOT = _find_project_root()
GT_CSV = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "text_detection_annotations.csv"
MANIFEST_PATH = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "group_split_manifest_maskrcnn.csv"
DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document" / "supporting_docu"
OUT_DIR = PROJECT_ROOT / "models" / "phase_04" / "maskrcnn"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_MAP = {"SIGNATURE": 1, "STAMP_OR_SEAL": 2}
INV_CLASS_MAP = {1: "SIGNATURE", 2: "STAMP_OR_SEAL"}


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
        # EXIF-aware loading: browser/annotator records coordinates in EXIF-transposed orientation
        with Image.open(rec["path"]) as raw_img:
            pil_img = ImageOps.exif_transpose(raw_img).convert("RGB")
        img = np.array(pil_img)
        h, w = img.shape[:2]
        scale = min(1.0, self.max_dim / float(max(h, w)))
        if scale < 1.0:
            nh, nw = int(h * scale), int(w * scale)
            img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
        else:
            nh, nw = h, w

        img_tensor = torch.as_tensor(img, dtype=torch.float32).permute(2, 0, 1) / 255.0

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
            boxes_t = torch.as_tensor(boxes, dtype=torch.float32)
            labels_t = torch.as_tensor(labels, dtype=torch.int64)
            masks_t = torch.as_tensor(np.stack(masks, axis=0), dtype=torch.uint8)
        else:
            boxes_t = torch.zeros((0, 4), dtype=torch.float32)
            labels_t = torch.zeros((0,), dtype=torch.int64)
            masks_t = torch.zeros((0, nh, nw), dtype=torch.uint8)

        target = {"boxes": boxes_t, "labels": labels_t, "masks": masks_t, "image_id": torch.tensor([idx])}
        return img_tensor, target


def build_model(num_classes: int = 3):
    model = torchvision.models.detection.maskrcnn_resnet50_fpn(
        weights=torchvision.models.detection.MaskRCNN_ResNet50_FPN_Weights.DEFAULT
    )
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    in_features_mask = model.roi_heads.mask_predictor.conv5_mask.in_channels
    model.roi_heads.mask_predictor = MaskRCNNPredictor(in_features_mask, 256, num_classes)
    return model


def evaluate_split(model, dataset: SigStampDataset, device, score_thresh: float = 0.5, iou_thresh: float = 0.15) -> Dict[str, Any]:
    model.eval()
    stats = {1: {"tp": 0, "fp": 0, "fn": 0, "ious": []}, 2: {"tp": 0, "fp": 0, "fn": 0, "ious": []}}
    with torch.no_grad():
        for i in range(len(dataset)):
            img_t, target = dataset[i]
            out = model([img_t.to(device)])[0]
            p_boxes = out["boxes"].cpu().numpy().tolist()
            p_labels = out["labels"].cpu().numpy().tolist()
            p_scores = out["scores"].cpu().numpy().tolist()

            g_boxes = target["boxes"].numpy().tolist()
            g_labels = target["labels"].numpy().tolist()

            for cls_id in (1, 2):
                preds = [b for b, l, s in zip(p_boxes, p_labels, p_scores) if l == cls_id and s >= score_thresh]
                gts = [b for b, l in zip(g_boxes, g_labels) if l == cls_id]
                matched = set()
                for pb in preds:
                    best_iou, best_j = 0.0, -1
                    for j, gb in enumerate(gts):
                        if j in matched:
                            continue
                        iou = _bbox_iou(pb, gb)
                        if iou > best_iou:
                            best_iou, best_j = iou, j
                    if best_j >= 0 and best_iou >= iou_thresh:
                        stats[cls_id]["tp"] += 1
                        matched.add(best_j)
                        stats[cls_id]["ious"].append(best_iou)
                    else:
                        stats[cls_id]["fp"] += 1
                stats[cls_id]["fn"] += len(gts) - len(matched)

    report = {}
    for cls_id, name in INV_CLASS_MAP.items():
        tp, fp, fn = stats[cls_id]["tp"], stats[cls_id]["fp"], stats[cls_id]["fn"]
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r) / (p + r) if (p + r) > 0 else 0.0
        miou = float(np.mean(stats[cls_id]["ious"])) if stats[cls_id]["ious"] else 0.0
        report[name] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4), "mean_iou": round(miou, 4),
        }
    return report


def load_manifest_splits(
    manifest_path: Path = MANIFEST_PATH,
    gt_csv: Path = GT_CSV,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Load explicit leakage-safe group splits from group_split_manifest_maskrcnn.csv."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Mask R-CNN group split manifest not found: {manifest_path}")
    m_df = pd.read_csv(manifest_path)
    df = pd.read_csv(gt_csv)

    splits: Dict[str, List[Dict[str, Any]]] = {"train": [], "val": [], "test": []}
    missing: List[str] = []

    for _, mrow in m_df.iterrows():
        rel_p = str(mrow["relative_path"]).strip()
        fname = str(mrow["file_name"]).strip()
        sp = str(mrow["split"]).strip().lower()
        abs_p = PROJECT_ROOT / rel_p
        if not abs_p.is_file():
            missing.append(rel_p)
            continue
        grp = df[(df["file_name"] == fname) & (df["box_type"].isin(["SIGNATURE", "STAMP_OR_SEAL"]))]
        boxes = [
            {
                "x1": float(r["bbox_x"]),
                "y1": float(r["bbox_y"]),
                "x2": float(r["bbox_x"] + r["bbox_width"]),
                "y2": float(r["bbox_y"] + r["bbox_height"]),
                "label": CLASS_MAP[r["box_type"]],
            }
            for _, r in grp.iterrows()
        ]
        rec = {"file_name": fname, "path": abs_p, "boxes": boxes}
        if sp == "train" and not boxes:
            continue
        splits[sp].append(rec)

    if missing:
        raise FileNotFoundError(f"{len(missing)} Mask R-CNN manifest image(s) missing on disk: {missing[:5]}")
    return splits["train"], splits["val"], splits["test"]


def main():
    t0 = time.time()
    torch.manual_seed(42)
    np.random.seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[Mask R-CNN] Using device: {device}")

    train_recs, val_recs, test_recs = load_manifest_splits(MANIFEST_PATH, GT_CSV)
    print(f"[Mask R-CNN] Manifest={MANIFEST_PATH.name} | Train(annotated)={len(train_recs)} | Val={len(val_recs)} | Held-out Test={len(test_recs)}")

    train_ds = SigStampDataset(train_recs, max_dim=800)
    val_ds = SigStampDataset(val_recs, max_dim=800)
    test_ds = SigStampDataset(test_recs, max_dim=800)
    train_loader = DataLoader(train_ds, batch_size=2, shuffle=True, collate_fn=lambda b: tuple(zip(*b)))

    model = build_model(num_classes=3).to(device)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4, weight_decay=1e-4)

    best_val_f1 = -1.0
    best_path = OUT_DIR / "maskrcnn_sig_stamp_best.pt"
    epochs = 6

    for epoch in range(1, epochs + 1):
        model.train()
        ep_loss = 0.0
        for imgs, targets in train_loader:
            imgs = [im.to(device) for im in imgs]
            targets = [{k: v.to(device) for k, v in t.items()} for t in targets]
            loss_dict = model(imgs, targets)
            loss = sum(loss_dict.values())
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            ep_loss += float(loss.item())

        val_rep = evaluate_split(model, val_ds, device, score_thresh=0.5)
        mean_val_f1 = (val_rep["SIGNATURE"]["f1"] + val_rep["STAMP_OR_SEAL"]["f1"]) / 2.0
        print(f"Epoch {epoch}/{epochs} | Loss: {ep_loss/max(1,len(train_loader)):.4f} | Val SIG F1: {val_rep['SIGNATURE']['f1']:.4f} | Val STAMP F1: {val_rep['STAMP_OR_SEAL']['f1']:.4f}")
        if mean_val_f1 > best_val_f1:
            best_val_f1 = mean_val_f1
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "classes": INV_CLASS_MAP,
                    "epoch": epoch,
                    "val_report": val_rep,
                    "supervision_note": "Weak box-derived rectangular masks from bounding-box annotations.",
                },
                best_path,
            )
        if device.type == "cuda":
            torch.cuda.empty_cache()

    ckpt = torch.load(str(best_path), map_location=device)
    model.load_state_dict(ckpt["model_state_dict"])
    test_rep = evaluate_split(model, test_ds, device, score_thresh=0.5)

    metrics = {
        "architecture": "Mask R-CNN (ResNet-50-FPN)",
        "supervision": "Weak rectangular box-derived masks (not pixel-annotated polygons)",
        "split": {"train_annotated": len(train_recs), "val": len(val_recs), "held_out_test": len(test_recs), "seed": 42},
        "held_out_test_metrics": test_rep,
        "checkpoint_path": str(best_path),
        "elapsed_seconds": round(time.time() - t0, 2),
    }
    (OUT_DIR / "training_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\n[Mask R-CNN DONE] Held-out Test: {json.dumps(test_rep, indent=2)} | Saved: {best_path}")


if __name__ == "__main__":
    main()
