"""
EdgeDoc ID Forgery Detection & Localization Service (Pipeline 1 — Stage 3).

Strict Separation of Responsibilities:
- ResNet-50: Document type classification (Stage 1).
- EdgeDoc: ID forgery detection and manipulated-region localization (Stage 3).

Supported Research ID Categories:
- PhilID / ePhilID
- Philippine Driver's License
- Philippine Passport
- UMID

Explicitly Excluded:
- PhilHealth ID

Strict Integrity Rules:
- Never substitute ResNet-50 for EdgeDoc.
- Never fabricate EdgeDoc predictions, confidence scores, or localization masks.
- If the EdgeDoc checkpoint or runtime model is unavailable, report MODEL_NOT_CONFIGURED
  or MODEL_NOT_AVAILABLE honestly.
"""
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.paths import PROJECT_ROOT

SUPPORTED_ID_CATEGORIES: List[str] = [
    "PhilID / ePhilID",
    "Philippine Driver's License",
    "Philippine Passport",
    "UMID",
]

EXCLUDED_ID_CATEGORIES: List[str] = [
    "PhilHealth ID",
]

DEFAULT_EDGEDOC_WEIGHTS_PATH = PROJECT_ROOT / "models" / "phase_04" / "edgedoc" / "edgedoc_weights.pth"


def _normalize_category_text(text: str) -> str:
    return (text or "").strip().lower()


def is_supported_id_document(claimed_type: str = "", predicted_category: str = "") -> bool:
    """Returns True if the document is one of the 4 approved Philippine ID categories (excluding PhilHealth ID)."""
    combined = f"{_normalize_category_text(claimed_type)} {_normalize_category_text(predicted_category)}"
    if "philhealth" in combined:
        return False
    id_keywords = [
        "philid",
        "ephilid",
        "national id",
        "driver",
        "license",
        "passport",
        "umid",
        "valid id",
        "government id",
        "id_card",
        "government_id",
    ]
    return any(kw in combined for kw in id_keywords)


class EdgeDocForgeryService:
    """
    Dedicated EdgeDoc ID Forgery Detection & Localization service.
    Loads actual EdgeDoc weights if configured; otherwise reports MODEL_NOT_CONFIGURED
    without fabricating predictions or localization overlays.
    """

    def __init__(self, weights_path: Optional[str] = None) -> None:
        env_path = os.environ.get("EDGEDOC_WEIGHTS_PATH", "").strip()
        if weights_path:
            self.weights_path = Path(weights_path)
        elif env_path:
            self.weights_path = Path(env_path)
        else:
            self.weights_path = DEFAULT_EDGEDOC_WEIGHTS_PATH

        self._model = None
        self._load_error: Optional[str] = None
        self._check_availability()

    def _check_availability(self) -> None:
        if not self.weights_path.exists():
            self._model = None
            self._load_error = (
                f"EdgeDoc checkpoint not found at '{self.weights_path}'. "
                "Place compatible EdgeDoc weights at models/phase_04/edgedoc/edgedoc_weights.pth "
                "or set EDGEDOC_WEIGHTS_PATH."
            )
            return

        try:
            import torch  # noqa: F401
            # Real EdgeDoc architecture loader would be invoked here once the
            # official EdgeDoc model definition and compatible checkpoint are installed.
            self._model = None
            self._load_error = (
                "EdgeDoc checkpoint file detected, but the EdgeDoc model architecture package "
                "is not installed in the active Python environment."
            )
        except ImportError:
            self._model = None
            self._load_error = "PyTorch runtime is not installed in the active Python environment for EdgeDoc inference."

    @property
    def model_loaded(self) -> bool:
        return self._model is not None

    def analyze_id_document(
        self,
        raw_bytes: bytes,
        claimed_document_type: str = "",
        predicted_category: str = "",
        is_pdf: bool = False,
    ) -> Dict[str, Any]:
        """
        Runs EdgeDoc ID forgery detection and manipulated-region localization on supported ID documents.
        Never fabricates predictions or confidence scores.
        """
        t0 = time.perf_counter()
        combined_lower = f"{_normalize_category_text(claimed_document_type)} {_normalize_category_text(predicted_category)}"

        # Explicitly exclude PhilHealth ID
        if "philhealth" in combined_lower:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "EdgeDoc",
                "status": "SKIPPED",
                "model_loading_status": "NOT_LOADED" if not self.model_loaded else "LOADED",
                "is_id_document": False,
                "supported_id_categories": SUPPORTED_ID_CATEGORIES,
                "excluded_categories": EXCLUDED_ID_CATEGORIES,
                "predicted_classification": None,
                "confidence": None,
                "localization_available": False,
                "localization_artifact": None,
                "execution_time_ms": elapsed_ms,
                "details": "PhilHealth ID is explicitly excluded from EdgeDoc ID forgery screening.",
                "checkpoint_path": str(self.weights_path),
            }

        # Check if document is a supported ID category
        is_id = is_supported_id_document(claimed_document_type, predicted_category)
        if not is_id:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "EdgeDoc",
                "status": "SKIPPED",
                "model_loading_status": "NOT_LOADED" if not self.model_loaded else "LOADED",
                "is_id_document": False,
                "supported_id_categories": SUPPORTED_ID_CATEGORIES,
                "excluded_categories": EXCLUDED_ID_CATEGORIES,
                "predicted_classification": None,
                "confidence": None,
                "localization_available": False,
                "localization_artifact": None,
                "execution_time_ms": elapsed_ms,
                "details": (
                    "Document is not classified as a supported Philippine ID category "
                    "(PhilID / ePhilID, Philippine Driver's License, Philippine Passport, UMID). "
                    "EdgeDoc applies only to supported ID documents."
                ),
                "checkpoint_path": str(self.weights_path),
            }

        if is_pdf:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "model_name": "EdgeDoc",
                "status": "NOT_EVALUATED",
                "model_loading_status": "NOT_LOADED" if not self.model_loaded else "LOADED",
                "is_id_document": True,
                "supported_id_categories": SUPPORTED_ID_CATEGORIES,
                "excluded_categories": EXCLUDED_ID_CATEGORIES,
                "predicted_classification": None,
                "confidence": None,
                "localization_available": False,
                "localization_artifact": None,
                "execution_time_ms": elapsed_ms,
                "details": "EdgeDoc requires rasterized RGB image input; PDF document was not evaluated.",
                "checkpoint_path": str(self.weights_path),
            }

        # Honest status when EdgeDoc checkpoint / runtime is not configured
        if not self.model_loaded:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            status_code = "MODEL_NOT_CONFIGURED" if not self.weights_path.exists() else "MODEL_NOT_AVAILABLE"
            return {
                "model_name": "EdgeDoc",
                "paper_reference": "EdgeDoc: Hybrid CNN-Transformer Model for Accurate Forgery Detection and Localization in ID Documents (George & Marcel, Idiap/UNIL, arXiv:2508.16284; EdgeNeXt-XXS + U-Net + Noiseprint)",
                "status": status_code,
                "model_loading_status": status_code,
                "validation_status": "VALIDATION_PENDING",
                "is_id_document": True,
                "supported_id_categories": SUPPORTED_ID_CATEGORIES,
                "excluded_categories": EXCLUDED_ID_CATEGORIES,
                "predicted_classification": None,
                "confidence": None,
                "localization_available": False,
                "localization_artifact": None,
                "execution_time_ms": elapsed_ms,
                "details": self._load_error or "EdgeDoc model checkpoint is not configured.",
                "checkpoint_path": str(self.weights_path),
            }

        # Placeholder for real EdgeDoc inference once weights & model class are installed
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "model_name": "EdgeDoc",
            "status": "MODEL_NOT_AVAILABLE",
            "model_loading_status": "MODEL_NOT_AVAILABLE",
            "is_id_document": True,
            "supported_id_categories": SUPPORTED_ID_CATEGORIES,
            "excluded_categories": EXCLUDED_ID_CATEGORIES,
            "predicted_classification": None,
            "confidence": None,
            "localization_available": False,
            "localization_artifact": None,
            "execution_time_ms": elapsed_ms,
            "details": "EdgeDoc inference runtime is not yet installed.",
            "checkpoint_path": str(self.weights_path),
        }


edgedoc_forgery_service = EdgeDocForgeryService()
