"""Pipeline 1 — Stage 4 Grad-CAM Explainability CLI (non-localization visualization)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))
from experiments.models.pipeline_1_document_processing.forgery_detection.efficientnetv2s_classifier import build_stage4a_id_model, build_stage4b_document_model
from experiments.models.pipeline_1_document_processing.forgery_detection.forensic_preprocessing import preprocess_forensic_tensor, load_exif_aware_image
from experiments.models.pipeline_1_document_processing.forgery_detection.gradcam import EfficientNetV2SGradCAM

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--stage", choices=["4A", "4B"], default="4B")
    args = ap.parse_args()
    model = build_stage4a_id_model(pretrained=False) if args.stage == "4A" else build_stage4b_document_model(pretrained=False)
    x, _ = preprocess_forensic_tensor(args.image, mode="rgb", image_size=384)
    img, _ = load_exif_aware_image(args.image)
    cam = EfficientNetV2SGradCAM(model)
    res = cam.generate(x.unsqueeze(0), original_rgb=np.asarray(img))
    cam.remove_hooks()
    print(json.dumps({k: v for k, v in res.items() if k not in ("heatmap", "overlay")}, indent=2))

if __name__ == "__main__":
    main()
