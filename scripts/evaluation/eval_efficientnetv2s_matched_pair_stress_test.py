"""Independent Matched-Pair Document Manipulation Stress Test (Read-Only Evaluation).

- Evaluates the newly trained checkpoint (experiments/efficientnetv2s_revised_dataset/training_run/best_efficientnetv2s_revised.pt)
  WITHOUT retraining or modifying the checkpoint, threshold (0.50), training data, production config, or SOP 1.
- Uses the 66 unseen Authentic test documents from revised_dataset_manifest.csv to create
  66 matched Unaltered vs. Intentionally Manipulated pairs (132 images total) with IDENTICAL
  resolution, lighting, camera background, and JPEG-92 compression (zero synthetic watermarks).
- Tests whether the model detects actual localized manipulation vs. relying on synthetic-domain cues.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
import torch
import torch.nn as nn
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[2]
DS_DIR = ROOT / "experiments/efficientnetv2s_revised_dataset"
MANIFEST = DS_DIR / "revised_dataset_manifest.csv"
CKPT = DS_DIR / "training_run/best_efficientnetv2s_revised.pt"
OUT_DIR = DS_DIR / "matched_pair_stress_test"
IMG_DIR = OUT_DIR / "matched_pairs"


def apply_controlled_manipulation(img_bgr: np.ndarray, mode: str, rng: random.Random) -> Tuple[np.ndarray, str]:
    out = img_bgr.copy()
    h, w = out.shape[:2]
    # Pick a localized region inside the central document area (20%-80%)
    pw = max(32, int(w * rng.uniform(0.12, 0.22)))
    ph = max(24, int(h * rng.uniform(0.08, 0.16)))
    x1 = rng.randint(int(w * 0.20), max(int(w * 0.20) + 1, int(w * 0.78) - pw))
    y1 = rng.randint(int(h * 0.20), max(int(h * 0.20) + 1, int(h * 0.78) - ph))

    if mode == "copy_move_splice":
        sx = rng.randint(int(w * 0.15), max(int(w * 0.15) + 1, int(w * 0.80) - pw))
        sy = rng.randint(int(h * 0.15), max(int(h * 0.15) + 1, int(h * 0.80) - ph))
        out[y1:y1 + ph, x1:x1 + pw] = img_bgr[sy:sy + ph, sx:sx + pw]
        desc = f"copy_move_patch({pw}x{ph}) from ({sx},{sy}) to ({x1},{y1})"
    elif mode == "localized_field_erasure":
        patch = out[y1:y1 + ph, x1:x1 + pw]
        bg_color = np.percentile(patch.reshape(-1, 3), 85, axis=0).astype(np.uint8)
        out[y1:y1 + ph, x1:x1 + pw] = bg_color
        desc = f"localized_field_erasure({pw}x{ph}) at ({x1},{y1})"
    elif mode == "localized_blur_tamper":
        out[y1:y1 + ph, x1:x1 + pw] = cv2.GaussianBlur(out[y1:y1 + ph, x1:x1 + pw], (15, 15), 0)
        desc = f"localized_blur_tamper({pw}x{ph}) at ({x1},{y1})"
    else:  # localized_text_overlay
        patch = out[y1:y1 + ph, x1:x1 + pw]
        bg_color = np.percentile(patch.reshape(-1, 3), 85, axis=0).astype(np.uint8)
        out[y1:y1 + ph, x1:x1 + pw] = bg_color
        cv2.putText(out, "2026-01-15", (x1 + 6, y1 + int(ph * 0.65)), cv2.FONT_HERSHEY_SIMPLEX,
                    max(0.5, ph / 48.0), (25, 25, 25), 2, cv2.LINE_AA)
        desc = f"localized_text_substitution({pw}x{ph}) at ({x1},{y1})"
    return out, desc


def main() -> None:
    rng = random.Random(42)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(MANIFEST)
    auth_test = df[(df["split"] == "test") & (df["label"] == 0)].reset_index(drop=True)

    modes = ["copy_move_splice", "localized_field_erasure", "localized_blur_tamper", "localized_text_overlay"]
    pairs: List[Dict[str, Any]] = []
    for i, row in auth_test.iterrows():
        src = ROOT / row["proc_rel_path"]
        img_bgr = cv2.imread(str(src))
        if img_bgr is None:
            continue
        # Save matched unaltered copy at identical JPEG-92
        u_path = IMG_DIR / f"{row['sample_id']}_unaltered.jpg"
        cv2.imwrite(str(u_path), img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
        pairs.append({
            "pair_id": f"PAIR_{i+1:03d}",
            "sample_id": f"{row['sample_id']}_unaltered",
            "category": row["category"],
            "y_true": 0,
            "manipulation_type": "none_unaltered",
            "provenance_detail": "Unseen authentic test image re-encoded at JPEG-92",
            "img_path": u_path,
        })
        # Save matched intentionally manipulated counterpart at identical JPEG-92
        mode = modes[i % len(modes)]
        m_bgr, desc = apply_controlled_manipulation(img_bgr, mode, rng)
        m_path = IMG_DIR / f"{row['sample_id']}_manipulated.jpg"
        cv2.imwrite(str(m_path), m_bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
        pairs.append({
            "pair_id": f"PAIR_{i+1:03d}",
            "sample_id": f"{row['sample_id']}_manipulated",
            "category": row["category"],
            "y_true": 1,
            "manipulation_type": mode,
            "provenance_detail": desc,
            "img_path": m_path,
        })

    # Load frozen revised checkpoint (read-only, threshold = 0.50)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.efficientnet_v2_s(weights=None)
    in_f = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=0.4, inplace=True), nn.Linear(in_f, 2))
    model.load_state_dict(torch.load(CKPT, map_location=device, weights_only=True))
    model.to(device).eval()

    tfm = transforms.Compose([
        transforms.Resize((384, 384)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    y_true, y_prob = [], []
    with torch.inference_mode():
        for rec in pairs:
            x = tfm(Image.open(rec["img_path"]).convert("RGB")).unsqueeze(0).to(device)
            prob = float(torch.softmax(model(x), dim=1)[0, 1].item())
            rec["y_prob"] = round(prob, 5)
            rec["y_pred"] = int(prob >= 0.50)
            y_true.append(rec["y_true"])
            y_prob.append(prob)

    y_true_arr = np.array(y_true)
    y_prob_arr = np.array(y_prob)
    y_pred_arr = (y_prob_arr >= 0.50).astype(int)
    cm = confusion_matrix(y_true_arr, y_pred_arr)
    tn, fp, fn, tp = cm.ravel()

    fpr = fp / max(1, fp + tn)
    fnr = fn / max(1, fn + tp)
    res = {
        "n_pairs": len(auth_test),
        "n_total_images": len(pairs),
        "decision_threshold": 0.50,
        "accuracy": round(float(accuracy_score(y_true_arr, y_pred_arr)), 4),
        "precision": round(float(precision_score(y_true_arr, y_pred_arr, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true_arr, y_pred_arr, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true_arr, y_pred_arr, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true_arr, y_prob_arr)), 4),
        "fpr": round(float(fpr), 4),
        "fnr": round(float(fnr), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "mean_prob_unaltered": round(float(y_prob_arr[y_true_arr == 0].mean()), 5),
        "mean_prob_manipulated": round(float(y_prob_arr[y_true_arr == 1].mean()), 5),
    }

    pred_df = pd.DataFrame([{k: v for k, v in r.items() if k != "img_path"} for r in pairs])
    pred_df.to_csv(OUT_DIR / "matched_pair_predictions.csv", index=False)
    (OUT_DIR / "matched_pair_metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("MATCHED_PAIR_STRESS_TEST:", json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
