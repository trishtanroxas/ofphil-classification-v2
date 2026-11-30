"""
Pipeline 1 — Stage 4 Forensic Preprocessing Utilities.

Supports controlled ablation experiments:
  - rgb: Standard RGB baseline (3 channels)
  - rgb_ela: RGB + Error Level Analysis map (4 channels)
  - rgb_noiseprint: RGB + NoisePrint++ residual map (4 channels)
  - rgb_combined: RGB + ELA + NoisePrint++ (5 channels)

Always applies EXIF-aware orientation correction and records source format metadata.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import torch
from PIL import Image, ImageChops, ImageEnhance, ImageFile, ImageOps
from torchvision import transforms

ImageFile.LOAD_TRUNCATED_IMAGES = True

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def load_exif_aware_image(image_path: str | Path) -> Tuple[Image.Image, Dict[str, object]]:
    """Load an image with EXIF orientation transposed and return format/EXIF metadata."""
    p = Path(image_path)
    with Image.open(p) as raw:
        src_format = (raw.format or p.suffix.lstrip(".")).upper()
        exif = raw.getexif()
        orientation = int(exif.get(274, 1)) if exif else 1
        img = ImageOps.exif_transpose(raw).convert("RGB")
    meta = {
        "source_format": src_format,
        "exif_orientation": orientation,
        "exif_transposed": orientation != 1,
        "original_size": [img.width, img.height],
    }
    return img, meta


def compute_ela_map(
    img: Image.Image,
    source_format: str = "JPEG",
    jpeg_quality: int = 90,
    scale_factor: float = 15.0,
) -> Tuple[np.ndarray, Dict[str, object]]:
    """Compute single-channel normalized ELA map [0, 1] and document PNG recompression."""
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=jpeg_quality)
    buf.seek(0)
    recompressed = Image.open(buf).convert("RGB")
    diff = ImageChops.difference(img, recompressed)
    diff_arr = np.asarray(diff, dtype=np.float32) * scale_factor
    ela_gray = np.clip(diff_arr.mean(axis=2) / 255.0, 0.0, 1.0)
    is_lossless = source_format.upper() in ("PNG", "BMP", "TIFF", "TIF")
    info = {
        "source_format": source_format.upper(),
        "recompressed_from_lossless": is_lossless,
        "ela_reliability": "CAVEAT_LOSSLESS_RECOMPRESSED" if is_lossless else "STANDARD_JPEG",
        "jpeg_quality": jpeg_quality,
    }
    return ela_gray, info


def compute_noiseprint_proxy_or_residual(
    img: Image.Image,
    noiseprint_extractor: Optional[object] = None,
) -> Tuple[np.ndarray, Dict[str, object]]:
    """Extract NoisePrint++ residual if extractor is provided; otherwise high-pass forensic residual."""
    arr = np.asarray(img, dtype=np.float32) / 255.0
    if noiseprint_extractor is not None:
        rgb_t = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).contiguous()
        res = noiseprint_extractor.extract(rgb_t).squeeze().detach().cpu().numpy()
        res_abs = np.abs(res)
        norm = (res_abs - res_abs.min()) / (res_abs.max() - res_abs.min() + 1e-8)
        return norm.astype(np.float32), {"noiseprint_mode": "NOISEPRINT_PP_DNCNN"}

    # Lightweight deterministic high-pass residual fallback for CPU unit tests
    gray = arr.mean(axis=2)
    padded = np.pad(gray, 1, mode="reflect")
    blur = (
        padded[:-2, :-2] + padded[:-2, 1:-1] + padded[:-2, 2:]
        + padded[1:-1, :-2] + padded[1:-1, 1:-1] + padded[1:-1, 2:]
        + padded[2:, :-2] + padded[2:, 1:-1] + padded[2:, 2:]
    ) / 9.0
    hp = np.abs(gray - blur)
    norm = (hp - hp.min()) / (hp.max() - hp.min() + 1e-8)
    return norm.astype(np.float32), {"noiseprint_mode": "HIGHPASS_FALLBACK"}


def preprocess_forensic_tensor(
    image_path: str | Path,
    mode: str = "rgb",
    image_size: int = 384,
    noiseprint_extractor: Optional[object] = None,
) -> Tuple[torch.Tensor, Dict[str, object]]:
    """Build a model-ready tensor for 'rgb', 'rgb_ela', 'rgb_noiseprint', or 'rgb_combined'."""
    img, meta = load_exif_aware_image(image_path)
    img_resized = img.resize((image_size, image_size), Image.Resampling.BILINEAR)

    rgb_tf = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])
    rgb_tensor = rgb_tf(img_resized)
    channels = [rgb_tensor]
    extra_meta: Dict[str, object] = {"mode": mode, "image_size": image_size}

    if mode in ("rgb_ela", "rgb_combined"):
        ela_map, ela_info = compute_ela_map(img_resized, source_format=str(meta["source_format"]))
        channels.append(torch.from_numpy(ela_map).unsqueeze(0))
        extra_meta["ela"] = ela_info

    if mode in ("rgb_noiseprint", "rgb_combined"):
        np_map, np_info = compute_noiseprint_proxy_or_residual(img_resized, noiseprint_extractor=noiseprint_extractor)
        channels.append(torch.from_numpy(np_map).unsqueeze(0))
        extra_meta["noiseprint"] = np_info

    out = torch.cat(channels, dim=0)
    meta.update(extra_meta)
    meta["output_channels"] = int(out.shape[0])
    return out, meta
