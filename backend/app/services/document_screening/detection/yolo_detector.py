from pathlib import Path
from typing import List, Optional
import numpy as np
from app.shared.schemas.pipeline_schemas import DocumentDetectionBox
from app.shared.logging.logger import get_logger
from app.core.paths import PROJECT_ROOT
from app.services.document_screening.checkpoints import (
    YOLO11N_CANDIDATES,
    resolve_checkpoint_path,
    resolve_yolo11n_checkpoint,
)

logger = get_logger("YOLODocumentDetector")

# Stage 3 deployed checkpoint: YOLO11n Final V4 (single-pass, 1024 px).
# Selected on the locked leak-free test split (123 images / 333 boxes):
# ALL mAP@50 0.7305 vs V3 0.5923; V5 (1280 px + seal crops) and 2x2 tiled
# inference did not beat it (see reports/pipeline_1/stage_03_element_localization/yolo11n_final_v5/).
STAGE3_YOLO11N_WEIGHTS = (
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_03_element_localization"
    / "yolo" / "yolo11n_final_v4" / "weights" / "best.pt"
)
STAGE3_YOLO11N_IMGSZ = 1024
_YOLO11N_ENV_VARS = ("YOLO11N_WEIGHTS_PATH", "YOLO_WEIGHTS_PATH")


def _resolve_stage3_checkpoint(explicit_path: Optional[Path]):
    """Explicit path > env override > deployed V4 weights > legacy candidates."""
    if explicit_path is not None:
        return resolve_yolo11n_checkpoint(explicit_path)
    return resolve_checkpoint_path(_YOLO11N_ENV_VARS, (STAGE3_YOLO11N_WEIGHTS, *YOLO11N_CANDIDATES))

class YOLODocumentDetector:
    """
    YOLO11n Document Element Detector.
    Responsible for localizing functional document regions:
    Headers, Fields, Tables, Signature Blocks, and Official Stamps.

    IMPORTANT: Localizes signature and stamp presence ONLY. Does NOT authenticate signatures.
    """

    def __init__(self, model_path: Optional[str] = None):
        self._explicit_model_path = Path(model_path) if model_path else None
        resolved, candidates = _resolve_stage3_checkpoint(self._explicit_model_path)
        self.model_path = str(resolved or candidates[0])
        self._model = None
        self.classes = [
            "header",
            "patient_info_field",
            "clinical_findings_field",
            "financial_quotation_table",
            "date_field",
            "signature_region",
            "official_stamp_seal",
        ]
        self._is_ready = resolved is not None

    def _ensure_loaded(self) -> bool:
        if self._model is not None:
            return True
        resolved, _ = _resolve_stage3_checkpoint(self._explicit_model_path)
        if resolved is None:
            self._is_ready = False
            return False
        self.model_path = str(resolved)
        try:
            from ultralytics import YOLO
            self._model = YOLO(self.model_path)
            self._is_ready = True
            return True
        except Exception as exc:
            logger.warning(f"YOLO11n load skipped ({exc})")
            self._is_ready = False
            return False

    def detect_if_loaded(
        self, image: np.ndarray, conf_threshold: float = 0.25
    ) -> tuple[bool, List[DocumentDetectionBox]]:
        """Run YOLO11n inference ONLY when real trained weights and ultralytics are loaded."""
        if not self._ensure_loaded() or self._model is None:
            return False, []
        return True, self._predict_boxes(image, conf_threshold=conf_threshold)

    def _predict_boxes(
        self, image: np.ndarray, conf_threshold: float = 0.25
    ) -> List[DocumentDetectionBox]:
        results = self._model.predict(image, conf=conf_threshold, imgsz=STAGE3_YOLO11N_IMGSZ, verbose=False)
        boxes_out: List[DocumentDetectionBox] = []
        if results:
            res = results[0]
            names = getattr(res, "names", {}) or {}
            for box in getattr(res, "boxes", []) or []:
                cls_id = int(box.cls[0])
                cls_name = str(names.get(cls_id, cls_id))
                conf = float(box.conf[0])
                xyxy = [float(v) for v in box.xyxy[0].tolist()]
                boxes_out.append(
                    DocumentDetectionBox(
                        class_name=cls_name,
                        confidence=round(conf, 4),
                        bbox=xyxy,
                    )
                )
        return boxes_out

    def detect_regions(self, image: np.ndarray, conf_threshold: float = 0.25) -> List[DocumentDetectionBox]:
        """
        Infers bounding boxes on document image.
        If weights or ultralytics are not available, returns structural heuristic placeholder.
        """
        if not self._ensure_loaded() or self._model is None:
            logger.info("YOLO11n weights not initialized. Running structural heuristic placeholder.")
            h, w = image.shape[:2]
            return [
                DocumentDetectionBox(
                    class_name="header",
                    confidence=0.95,
                    bbox=[0.05 * w, 0.02 * h, 0.95 * w, 0.15 * h],
                ),
                DocumentDetectionBox(
                    class_name="signature_region",
                    confidence=0.88,
                    bbox=[0.60 * w, 0.80 * h, 0.90 * w, 0.95 * h],
                ),
            ]

        return self._predict_boxes(image, conf_threshold=conf_threshold)
