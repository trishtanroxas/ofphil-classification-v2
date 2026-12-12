"""
Shared LAB-space CLAHE preprocessing for OFPHIL Stage 3 (YOLO11s-Seg V7 Boosted).

Applies Contrast Limited Adaptive Histogram Equalization strictly to the
luminance (L) channel in CIE LAB color space so faint handwritten signatures
and dry/faint institutional seals gain local contrast without distorting ink
or stamp hue. Used identically during training, validation, and inference.
"""
from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np


def apply_stage3_clahe(
    img_bgr: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: Tuple[int, int] = (8, 8),
) -> np.ndarray:
    """Apply LAB luminance-channel CLAHE to a BGR uint8 image."""
    if img_bgr is None or img_bgr.size == 0:
        return img_bgr
    if img_bgr.ndim == 2:
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
        return clahe.apply(img_bgr)
    if img_bgr.ndim == 3 and img_bgr.shape[2] == 3:
        lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
        l_eq = clahe.apply(l_ch)
        merged = cv2.merge((l_eq, a_ch, b_ch))
        return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
    return img_bgr


class CLAHELoadImageWrapper:
    """Picklable wrapper around YOLODataset.load_image for Windows multiprocessing."""

    def __init__(
        self,
        orig_load_image,
        clip_limit: float = 2.0,
        tile_grid_size: Tuple[int, int] = (8, 8),
    ) -> None:
        self.orig_load_image = orig_load_image
        self.clip_limit = float(clip_limit)
        self.tile_grid_size = tuple(tile_grid_size)

    def __call__(self, i: int, rect_mode: bool = True):
        im, hw_orig, hw_resized = self.orig_load_image(i, rect_mode=rect_mode)
        im = apply_stage3_clahe(im, clip_limit=self.clip_limit, tile_grid_size=self.tile_grid_size)
        return im, hw_orig, hw_resized

