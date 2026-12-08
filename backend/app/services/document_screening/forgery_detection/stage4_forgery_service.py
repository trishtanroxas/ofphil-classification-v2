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
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

from PIL import Image, ImageOps

from app.core.paths import PROJECT_ROOT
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
STAGE4A_THRESHOLD = 0.28
# Unified Stage 4A: separate Stage 4B EfficientNetV2-S is retired; all supported documents use Stage 4A V6 (T=1.35, thr=0.28).
STAGE4B_THRESHOLD = STAGE4A_THRESHOLD

OCR_SUPPORTED_ID_MARKERS = (
    "land transportation office",
    "driver's license",
    "drivers license",
    "philippine identification",
    "philsys",
    "ephilid",
    "philid",
    "unified multi-purpose",
    "umid",
    "passport",
    "republika ng pilipinas",
)


def _safe_rel_path(path: Optional[Path]) -> str:
    """Return a workspace-relative path string without exposing absolute local directories."""
    if path is None:
        return ""
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT.resolve())).replace("\\", "/")
    except Exception:
        return path.name


def _load_sibling_threshold(ckpt_path: Path) -> Optional[float]:
    """Read validated operating threshold from sibling evaluation_metrics.json if present."""
    metrics_file = ckpt_path.parent / "evaluation_metrics.json"
    if not metrics_file.is_file():
        return None
    try:
        data = json.loads(metrics_file.read_text(encoding="utf-8"))
        thr = data.get("threshold")
        if isinstance(thr, (int, float)) and 0.05 <= float(thr) <= 0.99:
            return float(thr)
    except Exception:
        pass
    return None


def _load_sibling_temperature(ckpt_path: Path) -> float:
    """Read validation-derived temperature scaling factor from sibling evaluation_metrics.json (defaults to 1.0)."""
    metrics_file = ckpt_path.parent / "evaluation_metrics.json"
    if not metrics_file.is_file():
        return 1.0
    try:
        data = json.loads(metrics_file.read_text(encoding="utf-8"))
        temp = data.get("optimal_temperature_val")
        if isinstance(temp, (int, float)) and 0.01 <= float(temp) <= 10.0:
            return float(temp)
    except Exception:
        pass
    return 1.0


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
        self._num_outputs: Dict[str, int] = {"4A": 1, "4B": 1}
        self._loaded_paths: Dict[str, Optional[Path]] = {"4A": None, "4B": None}
        self._load_errors: Dict[str, Optional[str]] = {"4A": None, "4B": None}
        self._thresholds: Dict[str, float] = {
            "4A": STAGE4A_THRESHOLD,
            "4B": STAGE4B_THRESHOLD,
        }
        self._temperatures: Dict[str, float] = {"4A": 1.0, "4B": 1.0}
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
            sd = (
                ckpt["model_state_dict"]
                if isinstance(ckpt, dict) and "model_state_dict" in ckpt
                else (ckpt["state_dict"] if isinstance(ckpt, dict) and "state_dict" in ckpt else ckpt)
            )
            in_channels = int(ckpt.get("in_channels", 3)) if isinstance(ckpt, dict) else 3

            if isinstance(sd, dict) and any(k.startswith("features.") for k in sd.keys()):
                model = tv_models.efficientnet_v2_s(weights=None)
                if "classifier.1.weight" in sd:
                    num_out = int(sd["classifier.1.weight"].shape[0])
                    if num_out not in (1, 2):
                        raise ValueError(f"Unsupported Stage {stage} classifier output dimension: {num_out}")
                    model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_out)
                else:
                    raise KeyError(f"Stage {stage} checkpoint missing 'classifier.1.weight'.")
                model.load_state_dict(sd, strict=True)
                self._num_outputs[stage] = num_out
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
                clean_sd = {
                    (k[4:] if isinstance(sd, dict) and k.startswith("net.") else k): v
                    for k, v in sd.items()
                }
                num_out = int(clean_sd["classifier.1.weight"].shape[0]) if "classifier.1.weight" in clean_sd else 2
                model.classifier = nn.Sequential(
                    nn.Dropout(p=0.3, inplace=True),
                    nn.Linear(model.classifier[1].in_features, num_out),
                )
                model.load_state_dict(clean_sd, strict=True)
                self._num_outputs[stage] = num_out

            model.to(self._device).eval()
            self._models[stage] = model
            self._loaded_paths[stage] = resolved
            self._load_errors[stage] = None

            opt_thr = None
            if isinstance(ckpt, dict) and "model_state_dict" in ckpt:
                meta = ckpt.get("metadata") or {}
                opt_thr = ckpt.get("threshold") or ckpt.get("optimal_threshold") or meta.get("optimal_threshold")
            if opt_thr is None:
                opt_thr = _load_sibling_threshold(resolved)
            if isinstance(opt_thr, (int, float)) and 0.05 <= float(opt_thr) <= 0.99:
                self._thresholds[stage] = float(opt_thr)
            self._temperatures[stage] = _load_sibling_temperature(resolved)

            logger.info(
                f"Stage {stage} EfficientNetV2-S loaded (num_outputs={self._num_outputs[stage]}, "
                f"threshold={self._thresholds[stage]:.2f}, temperature={self._temperatures[stage]:.2f}, device={self._device})."
            )
            return "LOADED"
        except Exception as exc:
            self._models[stage] = None
            self._loaded_paths[stage] = resolved
            self._load_errors[stage] = f"Failed to load Stage {stage} checkpoint ({type(exc).__name__}): {exc}"
            logger.error(self._load_errors[stage])
            return "MODEL_LOADING_FAILED"

    @staticmethod
    def _is_philhealth_excluded(claimed_document_type: str, predicted_category: str, extracted_text: str = "") -> bool:
        combined = f"{claimed_document_type or ''} {predicted_category or ''} {extracted_text or ''}".strip().lower()
        if "philhealth" in combined:
            return True
        return any(cat.lower() in combined for cat in EXCLUDED_ID_CATEGORIES)

    @staticmethod
    def _ocr_indicates_supported_id(extracted_text: str) -> bool:
        txt = (extracted_text or "").strip().lower()
        if not txt or "philhealth" in txt:
            return False
        # Require at least one strong ID-specific phrase (avoid matching generic "republika ng pilipinas" alone)
        strong_markers = [m for m in OCR_SUPPORTED_ID_MARKERS if m != "republika ng pilipinas"]
        return any(m in txt for m in strong_markers)

    def analyze_document(
        self,
        raw_bytes: bytes,
        claimed_document_type: str,
        predicted_category: str,
        is_pdf: bool = False,
        fallback_bgr: Any = None,
        extracted_text: str = "",
    ) -> Dict[str, Any]:
        """Run Stage 4A (Government ID) or Stage 4B (Supporting Document) EfficientNetV2-S inference."""
        t0 = time.perf_counter()

        if self._is_philhealth_excluded(claimed_document_type, predicted_category, extracted_text):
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

        pred_norm = (predicted_category or "").strip().lower()
        claimed_norm = (claimed_document_type or "").strip().lower()
        cat_norm = (pred_norm or claimed_norm).strip().lower()
        cat_tokens = set(cat_norm.replace("-", "_").replace(" ", "_").split("_"))

        id_by_pred = pred_norm == "government_id" or is_supported_id_document("", predicted_category)
        id_by_claimed = claimed_norm == "government_id" or is_supported_id_document(claimed_document_type, "")
        id_by_ocr = self._ocr_indicates_supported_id(extracted_text)
        id_by_token = "id" in cat_tokens and "indigency" not in cat_tokens

        is_id = bool(id_by_pred or id_by_claimed or id_by_ocr or id_by_token)
        routing_basis = (
            "resnet50_predicted_category"
            if id_by_pred
            else ("submitted_document_type" if id_by_claimed else ("ocr_derived_id_type" if id_by_ocr else ("category_token" if id_by_token else "supporting_document_default")))
        )
        stage = "4A" if is_id else "4B"
        stage_code = "STAGE_4A_ID_FORGERY" if is_id else "STAGE_4A_DOCUMENT_MANIPULATION"
        model_label = (
            "EfficientNetV2-S (Stage 4A — ID Forgery)"
            if is_id
            else "EfficientNetV2-S (Stage 4B — Document Manipulation)"
        )

        load_status = self._ensure_model(stage)
        _, candidates = self._resolve_stage_checkpoint(stage)
        expected_path = _safe_rel_path(self._loaded_paths.get(stage) or (candidates[0] if candidates else None))

        if load_status != "LOADED":
            return {
                "status": "MODEL_NOT_CONFIGURED" if load_status == "MODEL_NOT_CONFIGURED" else "MODEL_LOADING_FAILED",
                "is_applicable": True,
                "model_stage": stage_code,
                "model_name": model_label,
                "model_loading_status": load_status,
                "routing_basis": routing_basis,
                "weights_path": expected_path,
                "checked_paths": [_safe_rel_path(c) for c in candidates],
                "threshold": self._thresholds[stage],
                "forgery_score": None,
                "manipulation_probability": None,
                "authentic_probability": None,
                "predicted_label": None,
                "localization_artifact": None,
                "details": (
                    f"{self._load_errors.get(stage)} "
                    f"Stage {stage} unavailable; no cross-stage fallback substitution performed."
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
            temperature = self._temperatures.get(stage, 1.0)
            raw_logit: Optional[float] = None
            uncalibrated_prob: Optional[float] = None
            with torch.no_grad():
                logits = self._models[stage](x)
                if self._num_outputs.get(stage, 1) == 1:
                    raw_logit = float(logits.squeeze().item())
                    uncalibrated_prob = float(torch.sigmoid(torch.tensor(raw_logit)).item())
                    calibrated_logit = raw_logit / temperature
                    p_manip = float(torch.sigmoid(torch.tensor(calibrated_logit)).item())
                    p_auth = 1.0 - p_manip
                else:
                    probs = torch.softmax(logits / temperature, dim=1)[0].detach().cpu().numpy()
                    p_auth = float(probs[0])
                    p_manip = float(probs[1])
                    uncalibrated_prob = float(torch.softmax(logits, dim=1)[0][1].item())

            threshold = self._thresholds[stage]
            is_suspicious = p_manip >= threshold
            predicted_label = "SYNTHETIC_MANIPULATED" if is_suspicious else "AUTHENTIC"

            return {
                "status": "SUSPICIOUS" if is_suspicious else "PASSED",
                "is_applicable": True,
                "model_stage": stage_code,
                "model_name": model_label,
                "model_loading_status": "LOADED",
                "routing_basis": routing_basis,
                "weights_path": expected_path,
                "threshold": round(threshold, 4),
                "temperature": round(temperature, 4),
                "raw_logit": round(raw_logit, 6) if raw_logit is not None else None,
                "uncalibrated_probability": round(uncalibrated_prob, 6) if uncalibrated_prob is not None else None,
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
