"""
ResNet-50 Document Classification Service for OFPHIL Pipeline 1 — Stage 1.
Classifies supporting documents into 5 approved categories:
1. government_id
2. certificate_of_indigency
3. electricity_bill
4. water_bill
5. medical_certificate

IMPORTANT CONSTRAINTS:
- ResNet-50 is strictly a document-type classifier (CNN), NOT an ID forgery detector.
- Silent heuristic fallback is REMOVED from production inference.
- If the trained 5-class checkpoint is missing or incompatible, report MODEL_NOT_CONFIGURED
  or MODEL_LOADING_FAILED honestly without fabricating predictions or confidence scores.
"""
from pathlib import Path
from typing import Any, Dict, List, Optional
import io
import os
import time
from PIL import Image

from app.core.paths import PROJECT_ROOT
from app.services.document_screening.checkpoints import resolve_resnet50_checkpoint
from app.shared.logging.logger import get_logger

logger = get_logger("ResNet50DocumentClassifier")

DOCUMENT_CATEGORIES: List[str] = [
    "government_id",
    "certificate_of_indigency",
    "electricity_bill",
    "water_bill",
    "medical_certificate",
]

CATEGORY_DISPLAY_NAMES: Dict[str, str] = {
    "government_id": "Government-Issued ID",
    "certificate_of_indigency": "Certificate of Indigency",
    "electricity_bill": "Electricity Utility Bill",
    "water_bill": "Water Utility Bill",
    "medical_certificate": "Medical Certificate",
}


class ResNet50DocumentClassifier:
    """
    ResNet-50 5-class CNN document classification inference service.
    Loads actual trained PyTorch weights when present; never substitutes silent heuristics.
    """

    def __init__(self, weights_path: Optional[Path] = None):
        self._explicit_weights_path = Path(weights_path) if weights_path else None
        resolved, candidates = resolve_resnet50_checkpoint(self._explicit_weights_path)
        self.weights_path = resolved or candidates[0]

        self._model = None
        self._transform = None
        self._device = "cpu"
        self._initialized = resolved is not None
        self._warned_missing = False
        self._loading_status: str = "MODEL_NOT_CONFIGURED"
        self._load_error: Optional[str] = None

    @property
    def loading_status(self) -> str:
        self._init_model()
        return self._loading_status

    def _init_model(self) -> None:
        if self._model is not None:
            return

        resolved, candidates = resolve_resnet50_checkpoint(self._explicit_weights_path)
        if resolved is None:
            self.weights_path = candidates[0]
            self._model = None
            self._initialized = False
            self._loading_status = "MODEL_NOT_CONFIGURED"
            self._load_error = (
                f"Trained 5-class ResNet-50 checkpoint not found (checked {len(candidates)} paths; "
                f"primary: '{candidates[0]}'). Place trained checkpoint at a configured path or set RESNET50_WEIGHTS_PATH."
            )
            if not self._warned_missing:
                logger.warning(self._load_error)
                self._warned_missing = True
            return

        self.weights_path = resolved
        self._initialized = True

        try:
            import torch
            import torchvision.models as models
            import torchvision.transforms as transforms

            self._device = "cuda" if torch.cuda.is_available() else "cpu"
            self._transform = transforms.Compose([
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ])

            ckpt = torch.load(str(self.weights_path), map_location=self._device, weights_only=False)
            state_dict = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
            model = models.resnet50(weights=None)
            if "fc.1.weight" in state_dict:
                model.fc = torch.nn.Sequential(
                    torch.nn.Dropout(p=0.3),
                    torch.nn.Linear(model.fc.in_features, len(DOCUMENT_CATEGORIES)),
                )
            else:
                model.fc = torch.nn.Linear(model.fc.in_features, len(DOCUMENT_CATEGORIES))
            model.load_state_dict(state_dict)
            self._temperature = float(ckpt.get("temperature", 1.0)) if isinstance(ckpt, dict) else 1.0
            model.to(self._device)
            model.eval()
            self._model = model
            self._loading_status = "LOADED"
            self._load_error = None
            logger.info(f"ResNet-50 5-class classifier weights loaded successfully on {self._device}.")
        except Exception as e:
            self._model = None
            self._loading_status = "MODEL_LOADING_FAILED"
            self._load_error = f"Failed to load ResNet-50 checkpoint ({type(e).__name__}): {e}"
            logger.error(self._load_error)

    def classify_image(
        self,
        image_bytes: bytes,
        extracted_text: Optional[str] = None,
        claimed_document_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Runs actual ResNet-50 CNN inference when trained weights are loaded.
        Never substitutes heuristic predictions when the checkpoint is missing.
        """
        t0 = time.perf_counter()
        self._init_model()

        if self._model is None or self._transform is None:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "ResNet-50",
                "model_loading_status": self._loading_status,
                "predicted_category": None,
                "category_name": None,
                "confidence": None,
                "class_probabilities": {},
                "matches_claimed_type": None,
                "classification_status": self._loading_status,
                "inference_time_ms": elapsed_ms,
                "checkpoint_path": str(self.weights_path),
                "reason": self._load_error or "ResNet-50 checkpoint is not configured.",
                "disclaimer": "ResNet-50 classifies document category only; does not assess document authenticity or validity.",
            }

        try:
            pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        except Exception as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "ResNet-50",
                "model_loading_status": self._loading_status,
                "predicted_category": None,
                "category_name": None,
                "confidence": None,
                "class_probabilities": {},
                "matches_claimed_type": None,
                "classification_status": "INFERENCE_FAILED",
                "inference_time_ms": elapsed_ms,
                "checkpoint_path": str(self.weights_path),
                "reason": f"Image decoding failed: {e}",
                "disclaimer": "ResNet-50 classifies document category only; does not assess document authenticity or validity.",
            }

        try:
            import torch

            tensor = self._transform(pil_img).unsqueeze(0).to(self._device)
            with torch.no_grad():
                logits = self._model(tensor)
                probs = torch.softmax(logits, dim=1).squeeze(0).cpu().tolist()

            class_probs = {cat: round(float(p), 4) for cat, p in zip(DOCUMENT_CATEGORIES, probs)}
            top_cat = max(class_probs, key=lambda k: class_probs[k])
            top_conf = class_probs[top_cat]

            claimed_clean = str(claimed_document_type or "").lower().replace(" ", "_")
            matches_claimed = None
            if claimed_document_type:
                matches_claimed = any(
                    (c in claimed_clean or claimed_clean in c)
                    for c in [top_cat, top_cat.replace("_", " ")]
                )

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "ResNet-50",
                "model_loading_status": "LOADED",
                "predicted_category": top_cat,
                "category_name": CATEGORY_DISPLAY_NAMES.get(top_cat, top_cat),
                "confidence": top_conf,
                "class_probabilities": class_probs,
                "matches_claimed_type": matches_claimed,
                "classification_status": "INFERENCE_SUCCESS",
                "inference_time_ms": elapsed_ms,
                "device": self._device,
                "checkpoint_path": str(self.weights_path),
                "disclaimer": "ResNet-50 classifies document category only; does not assess document authenticity or validity.",
            }
        except Exception as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "ResNet-50",
                "model_loading_status": self._loading_status,
                "predicted_category": None,
                "category_name": None,
                "confidence": None,
                "class_probabilities": {},
                "matches_claimed_type": None,
                "classification_status": "INFERENCE_FAILED",
                "inference_time_ms": elapsed_ms,
                "checkpoint_path": str(self.weights_path),
                "reason": f"ResNet-50 forward pass failed ({type(e).__name__}): {e}",
                "disclaimer": "ResNet-50 classifies document category only; does not assess document authenticity or validity.",
            }


resnet50_classifier = ResNet50DocumentClassifier()
