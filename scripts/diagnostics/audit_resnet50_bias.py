"""CPU-only ResNet-50 Acquisition Bias, dHash Contact Sheet & Misclassified Grad-CAM Audit (train + val ONLY)."""
import csv
import pathlib
from collections import Counter, defaultdict

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageDraw
from torchvision import models, transforms

ROOT = pathlib.Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v1_locked.csv"
CKPT = ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v4_jpeg95/best_model.pt"
OUT_DIR = ROOT / "reports/pipeline_1/resnet50_comprehensive_audit"
GCAM_DIR = OUT_DIR / "gradcam_val"
GCAM_DIR.mkdir(parents=True, exist_ok=True)


def dhash64(p: pathlib.Path) -> int:
    with Image.open(p) as im:
        g = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        px = list(g.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def main():
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    tr = [r for r in rows if r["split"] == "train"]
    va_cons = [r for r in rows if r["split"] == "val" and str(r.get("conservative_val_eligible")).lower() == "true"]

    tr_dhs = [(r, dhash64(ROOT / r["file_path"])) for r in tr]
    va_dhs = [(r, dhash64(ROOT / r["file_path"])) for r in va_cons]

    pairs_le4 = []
    pairs_le10 = Counter()
    for vr, vd in va_dhs:
        for trr, td in tr_dhs:
            dist = (vd ^ td).bit_count()
            if dist <= 10:
                prov = f"{trr.get('authenticity_label', '?')}_vs_{vr.get('authenticity_label', '?')}"
                pairs_le10[(vr["document_category"], prov)] += 1
            if dist <= 4:
                pairs_le4.append((dist, trr, vr))

    print("PAIRS_LE4_COUNT:", len(pairs_le4))
    for dist, trr, vr in pairs_le4:
        print(f"  H={dist} | TR: {trr['filename']} ({trr['document_category']}, {trr['authenticity_label']}, {trr['source_document_id']}) <-> VA: {vr['filename']} ({vr['document_category']}, {vr['authenticity_label']}, {vr['source_document_id']})")

    print("PAIRS_LE10_BREAKDOWN:")
    for k, v in sorted(pairs_le10.items()):
        print(" ", k, v)

    if pairs_le4:
        cell_w, cell_h = 360, 260
        sheet = Image.new("RGB", (cell_w * 2 + 30, len(pairs_le4) * (cell_h + 36) + 20), (245, 245, 245))
        draw = ImageDraw.Draw(sheet)
        for idx, (dist, trr, vr) in enumerate(pairs_le4):
            y0 = 10 + idx * (cell_h + 36)
            im_tr = Image.open(ROOT / trr["file_path"]).convert("RGB").resize((cell_w, cell_h))
            im_va = Image.open(ROOT / vr["file_path"]).convert("RGB").resize((cell_w, cell_h))
            sheet.paste(im_tr, (10, y0 + 24))
            sheet.paste(im_va, (cell_w + 20, y0 + 24))
            draw.text((10, y0 + 4), f"Pair {idx+1} (dHash={dist}) | TRAIN: {trr['filename']} ({trr['authenticity_label']}) | VAL: {vr['filename']} ({vr['authenticity_label']})", fill=(20, 20, 20))
        sheet_path = OUT_DIR / "contact_sheet_dhash_le4_pairs.jpg"
        sheet.save(sheet_path, format="JPEG", quality=90)
        print("CONTACT_SHEET_SAVED:", sheet_path)

    print("ACQUISITION_AUDIT (train + val_cons):")
    by_cat = defaultdict(list)
    for r in tr + va_cons:
        by_cat[r["document_category"]].append(r)
    for cat, items in sorted(by_cat.items()):
        orig_ext = Counter(pathlib.Path(r.get("original_file_path") or r["file_path"]).suffix.lower() for r in items)
        auth_cnt = Counter(r.get("authenticity_label") for r in items)
        cap_cnt = Counter(r.get("capture_type") for r in items)
        tmpls = len({r.get("template_id") for r in items if r.get("template_id")})
        srcs = len({r.get("source_document_id") for r in items if r.get("source_document_id")})
        ar = float(np.median([int(r["width_px"]) / max(1, int(r["height_px"])) for r in items if r.get("width_px")]))
        print(f"  {cat:24s} | n={len(items):3d} | srcs={srcs:3d} | tmpls={tmpls} | med_AR={ar:.2f} | orig_ext={dict(orig_ext)} | auth={dict(auth_cnt)} | cap={dict(cap_cnt)}")

    ckpt = torch.load(CKPT, map_location="cpu", weights_only=False)
    model = models.resnet50(weights=None)
    model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.fc.in_features, 5))
    model.load_state_dict(ckpt.get("model_state_dict") or ckpt.get("state_dict"))
    model.eval()
    tf = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(), transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    acts, grads = [], []
    model.layer4[-1].register_forward_hook(lambda m, i, o: acts.append(o.detach()))
    model.layer4[-1].register_full_backward_hook(lambda m, gi, go: grads.append(go[0].detach()))
    for fname in ("water_a_002.jpg", "water_a_026.jpg"):
        r = next((x for x in va_cons if x["filename"] == fname), None)
        if not r:
            continue
        acts.clear()
        grads.clear()
        orig = Image.open(ROOT / r["file_path"]).convert("RGB").resize((224, 224))
        x = tf(orig).unsqueeze(0)
        logits = model(x)
        pred = int(logits.argmax(dim=1).item())
        model.zero_grad()
        logits[0, pred].backward()
        w = grads[0].mean(dim=(2, 3), keepdim=True)
        cam = cv2.resize(torch.relu((w * acts[0]).sum(dim=1)).squeeze().numpy(), (224, 224))
        cam_n = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        heat = cv2.applyColorMap(np.uint8(255 * cam_n), cv2.COLORMAP_JET)
        ov = cv2.addWeighted(cv2.cvtColor(np.array(orig), cv2.COLOR_RGB2BGR), 0.6, heat, 0.4, 0)
        cv2.imwrite(str(GCAM_DIR / f"gradcam_miscls_{fname}"), ov)
    print("MISCLS_GRADCAM_SAVED: 2")


if __name__ == "__main__":
    main()
