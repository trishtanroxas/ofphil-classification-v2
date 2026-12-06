"""
Stage 4A & Stage 4B EfficientNetV2-S Document Forgery & Manipulation Service.

Routes:
- government_id (excluding PhilHealth ID per domain rules) -> Stage 4A (EfficientNetV2-S ID Forgery)
- Non-ID supporting documents (certificate_of_indigency, electricity_bill, water_bill,
  medical_certificate, etc.) -> Stage 4B (EfficientNetV2-S Document Manipulation)

Preserves honest fallback behavior: when trained `.pth` weights are absent locally,
returns `MODEL_NOT_CONFIGURED` with exact expected checkpoint paths and zero fabricated scores.
"""
from __future__ import annotations

import io
import time
from pathlib import Path
from typing import Any, Dict, Optional

from PIL import Image, ImageOps

from app.services.document_screening.checkpoints import (
    resolve_stage4a_checkpoint,
    resolve_stage4b_checkpoint,
)
from app.services.document_screening.forgery_detection.edgedoc_service import (
    EXCLUDED_ID_CATEGORIES,
    is_supported_id_document,
)
from app.shared.logging.logger import get_logger

logger = get_logger("Stage4ForgeryService")

STAGE4_CLASS_LABELS = ("AUTHENTIC", "SYNTHETIC_MANIPULATED")
STAGE4A_THRESHOLD = 0.81
STAGE4B_THRESHOLD = 0.50


class Stage4ForgeryService:
    """Lazy-loading runtime wrapper for Stage 4A (ID) and Stage 4B (Documents) EfficientNetV2-S."""

    def __init__(
        self,
        stage4a_path: Optional[Path] = None,
        stage4b_path: Optional[Path] = None,
    ) -> None:
        self._explicit_paths: Dict[str, Optional[Path]] = {
            "4A": Path(stage4a_path) if stage4a_path else None,
            "4B": Path(stage4b_path) if stage4b_path else None,
        }
        self._models: Dict[str, Any] = {"4A": None, "4B": None}
        self._loaded_paths: Dict[str, Optional[Path]] = {"4A": None, "4B": None}
        self._load_errors: Dict[str, Optional[str]] = {"4A": None, "4B": None}
        self._thresholds: Dict[str, float] = {
            "4A": STAGE4A_THRESHOLD,
            "4B": STAGE4B_THRESHOLD,
        }
        self._device: str = "cpu"
        self._transform = None

    def _resolve_stage_checkpoint(self, stage: str):
        resolver = resolve_stage4a_checkpoint if stage == "4A" else resolve_stage4b_checkpoint
        return resolver(self._explicit_paths.get(stage))

    def _ensure_model(self, stage: str) -> str:
        if self._models.get(stage) is not None:
            return "LOADED"

        resolved, candidates = self._resolve_stage_checkpoint(stage)
        if resolved is None:
            self._loaded_paths[stage] = candidates[0] if candidates else None
            self._load_errors[stage] = (
                f"Trained Stage {stage} EfficientNetV2-S checkpoint not found "
                f"(primary path: '{candidates[0]}')."
            )
            return "MODEL_NOT_CONFIGURED"

        try:
            import torch
            import torch.nn as nn
            import torchvision.models as tv_models
            import torchvision.transforms as transforms

            self._device = "cuda" if torch.cuda.is_available() else "cpu"
            if self._transform is None:
                self._transform = transforms.Compose([
                    transforms.Resize((384, 384)),
                    transforms.ToTensor(),
                    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
                ])

            ckpt = torch.load(str(resolved), map_location=self._device, weights_only=False)
            sd = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
            in_channels = int(ckpt.get("in_channels", 3)) if isinstance(ckpt, dict) else 3

            if isinstance(sd, dict) and any(k.startswith("features.") for k in sd.keys()):
                model = tv_models.efficientnet_v2_s(weights=None)
                if "classifier.1.weight" in sd:
                    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2)
                else:
                    model.classifier = nn.Sequential(
                        nn.Dropout(p=0.3, inplace=True),
                        nn.Linear(model.classifier[1].in_features, 2),
                    )
                model.load_state_dict(sd, strict=True)
            else:
                # Compatible with checkpoints saved by save_stage4_checkpoint (`net.*` prefix)
                model = tv_models.efficientnet_v2_s(weights=None)
                if in_channels != 3:
                    first_conv = model.features[0][0]
                    model.features[0][0] = nn.Conv2d(
                        in_channels=in_channels,
                        out_channels=first_conv.out_channels,
                        kernel_size=first_conv.kernel_size,
                        stride=first_conv.stride,
                        padding=first_conv.padding,
                        bias=first_conv.bias is not None,
                    )
                model.classifier = nn.Sequential(
                    nn.Dropout(p=0.3, inplace=True),
                    nn.Linear(model.classifier[1].in_features, 2),
                )
                clean_sd = {
                    (k[4:] if isinstance(sd, dict) and k.startswith("net.") else k): v
                    for k, v in sd.items()
                }
                model.load_state_dict(clean_sd, strict=True)

            model.to(self._device).eval()
            self._models[stage] = model
            self._loaded_paths[stage] = resolved
            self._load_errors[stage] = None

            if isinstance(ckpt, dict):
                meta = ckpt.get("metadata") or {}
                opt_thr = ckpt.get("threshold") or ckpt.get("optimal_threshold") or meta.get("optimal_threshold")
                if isinstance(opt_thr, (int, float)) and 0.05 < float(opt_thr) < 0.99:
                    self._thresholds[stage] = float(opt_thr)

            logger.info(f"Stage {stage} EfficientNetV2-S weights loaded from '{resolved}' on {self._device}.")
            return "LOADED"
        except Exception as exc:
            self._models[stage] = None
            self._loaded_paths[stage] = resolved
            self._load_errors[stage] = f"Failed to load Stage {stage} checkpoint ({type(exc).__name__}): {exc}"
            logger.error(self._load_errors[stage])
            return "MODEL_LOADING_FAILED"

    @staticmethod
    def _is_philhealth_excluded(claimed_document_type: str, predicted_category: str) -> bool:
        combined = f"{claimed_document_type or ''} {predicted_category or ''}".strip().lower()
        if "philhealth" in combined:
            return True
        return any(cat.lower() in combined for cat in EXCLUDED_ID_CATEGORIES)

    def analyze_document(
        self,
        raw_bytes: bytes,
        claimed_document_type: str,
        predicted_category: str,
        is_pdf: bool = False,
        fallback_bgr: Any = None,
    ) -> Dict[str, Any]:
        """Run Stage 4A (Government ID) or Stage 4B (Supporting Document) EfficientNetV2-S inference."""
        t0 = time.perf_counter()

        if self._is_philhealth_excluded(claimed_document_type, predicted_category):
            return {
                "status": "SKIPPED",
                "is_applicable": False,
                "model_stage": "STAGE_4A_ID_FORGERY",
                "model_name": "EfficientNetV2-S (Stage 4A — ID Forgery)",
                "model_loading_status": "NOT_APPLICABLE",
                "details": "PhilHealth IDs are excluded from ID forgery classification per project domain rules.",
                "disclaimer": "PhilHealth ID exclusion policy enforced.",
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        cat_norm = (predicted_category or claimed_document_type or "").strip().lower()
        cat_tokens = set(cat_norm.replace("-", "_").replace(" ", "_").split("_"))
        is_id = (
            cat_norm == "government_id"
            or is_supported_id_document(claimed_document_type, predicted_category)
            or ("id" in cat_tokens and "indigency" not in cat_tokens)
        )
        stage = "4A" if is_id else "4B"
        stage_code = "STAGE_4A_ID_FORGERY" if is_id else "STAGE_4B_DOCUMENT_MANIPULATION"
        model_label = (
            "EfficientNetV2-S (Stage 4A — ID Forgery)"
            if is_id
            else "EfficientNetV2-S (Stage 4B — Document Manipulation)"
        )

        load_status = self._ensure_model(stage)
        _, candidates = self._resolve_stage_checkpoint(stage)
        expected_path = str(self._loaded_paths.get(stage) or (candidates[0] if candidates else ""))

        if load_status != "LOADED":
            return {
                "status": "MODEL_NOT_CONFIGURED" if load_status == "MODEL_NOT_CONFIGURED" else "MODEL_LOADING_FAILED",
                "is_applicable": True,
                "model_stage": stage_code,
                "model_name": model_label,
                "model_loading_status": load_status,
                "weights_path": expected_path,
                "checked_paths": [str(c) for c in candidates],
                "threshold": self._thresholds[stage],
                "forgery_score": None,
                "manipulation_probability": None,
                "authentic_probability": None,
                "predicted_label": None,
                "localization_artifact": None,
                "details": (
                    f"{self._load_errors.get(stage)} "
                    f"Download/place trained Stage {stage} weights at '{expected_path}' to enable ML forgery inference."
                ),
                "disclaimer": "Trained checkpoint required; no synthetic forgery prediction fabricated.",
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        if is_pdf and fallback_bgr is None:
            return {
                "status": "SKIPPED",
                "is_applicable": False,
                "model_stage": stage_code,
                "model_name": model_label,
                "model_loading_status": "LOADED",
                "weights_path": expected_path,
                "details": f"Stage {stage} raster inference skipped for raw PDF without rendered raster page.",
                "disclaimer": "PDF evaluated via metadata and structural inspection.",
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        try:
            import torch

            if fallback_bgr is not None:
                import cv2
                rgb_arr = cv2.cvtColor(fallback_bgr, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(rgb_arr)
            else:
                pil_img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_bytes))).convert("RGB")

            x = self._transform(pil_img).unsqueeze(0).to(self._device)
            with torch.no_grad():
                logits = self._models[stage](x)
                probs = torch.softmax(logits, dim=1)[0].detach().cpu().numpy()

            p_auth = float(probs[0])
            p_manip = float(probs[1])
            threshold = self._thresholds[stage]
            is_suspicious = p_manip >= threshold
            predicted_label = "SYNTHETIC_MANIPULATED" if is_suspicious else "AUTHENTIC"

            return {
                "status": "SUSPICIOUS" if is_suspicious else "PASSED",
                "is_applicable": True,
                "model_stage": stage_code,
                "model_name": model_label,
                "model_loading_status": "LOADED",
                "weights_path": expected_path,
                "threshold": round(threshold, 4),
                "forgery_score": round(p_manip, 4),
                "manipulation_probability": round(p_manip, 4),
                "authentic_probability": round(p_auth, 4),
                "confidence": round(max(p_auth, p_manip), 4),
                "predicted_label": predicted_label,
                "forgery_status": "SUSPICIOUS" if is_suspicious else "NO_FORGERY_INDICATORS",
                "localization_artifact": None,
                "details": (
                    f"{model_label}: {predicted_label} "
                    f"(manipulation_prob={p_manip:.3f}, threshold={threshold:.2f})."
                ),
                "disclaimer": (
                    "Stage 4 EfficientNetV2-S visual forgery probability is a decision-support indicator "
                    "and does not establish legal authenticity."
                ),
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        except Exception as exc:
            logger.error(f"Stage {stage} inference failed: {exc}")
            return {
                "status": "MODEL_LOADING_FAILED",
                "is_applicable": True,
                "model_stage": stage_code,
                "model_name": model_label,
                "model_loading_status": "INFERENCE_ERROR",
                "weights_path": expected_path,
                "details": f"Stage {stage} inference error: {exc}",
                "disclaimer": "Error fallback: no forgery probability assigned.",
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }


stage4_forgery_service = Stage4ForgeryService()
