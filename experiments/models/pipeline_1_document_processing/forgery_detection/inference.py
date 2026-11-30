"""
Pipeline 1 — Stage 2 & Stage 3 -> Stage 4B Region Extraction & Inference Interface.

Generates:
  - Full-document input (primary classification context)
  - Selected OCR text-region crops (from Stage 2 PaddleOCR)
  - Signature-region crops (from Stage 3 Mask R-CNN)
  - Stamp/seal-region crops (from Stage 3 Mask R-CNN)

IMPORTANT TRAINING RESTRICTION:
  - Full-document classification is the primary training objective.
  - Region-level crops are an inference-time supporting workflow only; document-level
    synthetic labels must NEVER be blindly propagated to every crop as training ground truth.
  - Works gracefully even when Stage 2 OCR or Stage 3 detections are unavailable.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageFile, ImageOps

ImageFile.LOAD_TRUNCATED_IMAGES = True


@dataclass
class ExtractedRegionCrop:
    region_id: str
    source_stage: str  # "FULL_DOCUMENT", "STAGE_2_OCR", "STAGE_3_SIGNATURE", "STAGE_3_STAMP_OR_SEAL"
    label: str
    bbox_xyxy: List[float]
    original_doc_size: List[int]
    crop_size: List[int]
    provenance: str
    image: Image.Image

    def to_metadata_dict(self) -> Dict[str, object]:
        """PII-safe metadata dictionary (never includes raw OCR text)."""
        return {
            "region_id": self.region_id,
            "source_stage": self.source_stage,
            "label": self.label,
            "bbox_xyxy": self.bbox_xyxy,
            "original_doc_size": self.original_doc_size,
            "crop_size": self.crop_size,
            "provenance": self.provenance,
        }


def _safe_crop_bbox(
    bbox: List[float],
    width: int,
    height: int,
    pad: int = 4,
    min_size: int = 8,
) -> Optional[Tuple[int, int, int, int]]:
    if not bbox or len(bbox) != 4:
        return None
    x1, y1, x2, y2 = [float(v) for v in bbox]
    if x2 <= x1 or y2 <= y1:
        return None
    ix1 = max(0, int(round(x1)) - pad)
    iy1 = max(0, int(round(y1)) - pad)
    ix2 = min(width, int(round(x2)) + pad)
    iy2 = min(height, int(round(y2)) + pad)
    if (ix2 - ix1) < min_size or (iy2 - iy1) < min_size:
        return None
    return ix1, iy1, ix2, iy2


def extract_stage4b_regions(
    image_path: str | Path,
    ocr_boxes: Optional[List[List[float]]] = None,
    stage3_detections: Optional[List[Dict[str, object]]] = None,
    max_ocr_crops: int = 8,
) -> Dict[str, object]:
    """
    Extract EXIF-aligned full-document image and safe Stage 2/3 region crops.
    Preserves exact coordinate mapping to the original document and omits raw OCR text (PII-safe).
    """
    p = Path(image_path)
    with Image.open(p) as raw:
        img = ImageOps.exif_transpose(raw).convert("RGB")
    w, h = img.size

    full_doc = ExtractedRegionCrop(
        region_id="full_doc",
        source_stage="FULL_DOCUMENT",
        label="FULL_DOCUMENT",
        bbox_xyxy=[0.0, 0.0, float(w), float(h)],
        original_doc_size=[w, h],
        crop_size=[w, h],
        provenance=f"full_document:{p.name}",
        image=img,
    )

    ocr_crops: List[ExtractedRegionCrop] = []
    if ocr_boxes:
        for idx, box in enumerate(ocr_boxes[:max_ocr_crops]):
            safe = _safe_crop_bbox(box, w, h)
            if safe is None:
                continue
            crop_img = img.crop(safe)
            ocr_crops.append(
                ExtractedRegionCrop(
                    region_id=f"ocr_{idx:03d}",
                    source_stage="STAGE_2_OCR",
                    label="TEXT_REGION",
                    bbox_xyxy=[float(v) for v in safe],
                    original_doc_size=[w, h],
                    crop_size=[crop_img.width, crop_img.height],
                    provenance=f"stage2_ocr:{p.name}:box_{idx}",
                    image=crop_img,
                )
            )

    sig_crops: List[ExtractedRegionCrop] = []
    stamp_crops: List[ExtractedRegionCrop] = []
    if stage3_detections:
        for idx, det in enumerate(stage3_detections):
            bbox = det.get("bbox_xyxy")
            lbl = str(det.get("label", "")).upper()
            safe = _safe_crop_bbox(bbox, w, h) if isinstance(bbox, list) else None
            if safe is None:
                continue
            crop_img = img.crop(safe)
            is_sig = "SIG" in lbl
            region = ExtractedRegionCrop(
                region_id=f"stage3_{idx:03d}",
                source_stage="STAGE_3_SIGNATURE" if is_sig else "STAGE_3_STAMP_OR_SEAL",
                label="SIGNATURE" if is_sig else "STAMP_OR_SEAL",
                bbox_xyxy=[float(v) for v in safe],
                original_doc_size=[w, h],
                crop_size=[crop_img.width, crop_img.height],
                provenance=f"stage3_maskrcnn:{p.name}:det_{idx}",
                image=crop_img,
            )
            if is_sig:
                sig_crops.append(region)
            else:
                stamp_crops.append(region)

    return {
        "full_document": full_doc,
        "ocr_text_crops": ocr_crops,
        "signature_crops": sig_crops,
        "stamp_seal_crops": stamp_crops,
        "summary": {
            "original_doc_size": [w, h],
            "ocr_crop_count": len(ocr_crops),
            "signature_crop_count": len(sig_crops),
            "stamp_seal_crop_count": len(stamp_crops),
        },
    }
