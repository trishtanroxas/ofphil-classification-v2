"""
Unified Checkpoint Path Resolver for OFPHIL Pipeline 1 Document Screening.

Resolves environment variable overrides and ordered candidate paths across the
reorganized `master` layout (`models/pipeline_1/...`, `experiments/checkpoints/pipeline_1/...`,
`reports/pipeline_1/...`, and `experiments/stage3_yolo11n/...`) without duplicating
path lookups across services.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from app.core.paths import PROJECT_ROOT


def _normalize_candidate(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        path = (PROJECT_ROOT / path).resolve()
    return path


def _build_candidates(
    env_vars: Iterable[str],
    default_candidates: Sequence[Path],
) -> List[Path]:
    candidates: List[Path] = []
    for var in env_vars:
        env_val = os.environ.get(var, "").strip()
        if env_val:
            candidates.append(_normalize_candidate(env_val))
    for cand in default_candidates:
        norm = _normalize_candidate(cand)
        if norm not in candidates:
            candidates.append(norm)
    return candidates


def resolve_checkpoint_path(
    env_vars: str | Iterable[str],
    default_candidates: Sequence[Path],
) -> Tuple[Optional[Path], List[Path]]:
    """
    Resolve the first existing checkpoint file among env overrides and candidates.

    Returns `(resolved_path_or_none, ordered_candidates_checked)`.
    """
    vars_list = [env_vars] if isinstance(env_vars, str) else list(env_vars)
    candidates = _build_candidates(vars_list, default_candidates)
    for cand in candidates:
        if cand.is_file():
            return cand, candidates
    return None, candidates


RESNET50_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_01_document_classification" / "resnet50" / "final_v6_jpeg95_10ep" / "best_model.pt",
)

YOLO11S_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_03_element_localization" / "yolo11s_v2_highres960" / "weights" / "best.pt",
)
# Backward-compatible alias for callers still importing YOLO11N_CANDIDATES
YOLO11N_CANDIDATES: Tuple[Path, ...] = YOLO11S_CANDIDATES

YOLOV8S_SEG_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_03_element_localization" / "yolo" / "yolov8s_seg_v1" / "weights" / "best.pt",
)

STAGE4A_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_04_authenticity" / "efficientnetv2_s_optionC2_v6_rrc_crop_20ep" / "best_model.pt",
)

# Unified Stage 4A: separate Stage 4B EfficientNetV2-S is retired; route any legacy 4B resolver to unified 4A V6.
STAGE4B_CANDIDATES: Tuple[Path, ...] = STAGE4A_CANDIDATES

EDGEDOC_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "models" / "phase_04" / "edgedoc" / "edgedoc_weights.pth",
)

TROCR_HANDWRITTEN_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "experiments" / "checkpoints" / "pipeline_1" / "stage2_trocr_handwritten" / "best_model" / "model.safetensors",
    PROJECT_ROOT / "experiments" / "checkpoints" / "pipeline_1" / "stage2_trocr_handwritten" / "best_model" / "pytorch_model.bin",
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_02_ocr" / "trocr_handwritten" / "model.safetensors",
)

STAGE4C_RF_CANDIDATES: Tuple[Path, ...] = (
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_04_authenticity_assessment" / "element_level" / "random_forest" / "stage4c_rf_signature_experimental.joblib",
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_04_authenticity_assessment" / "element_level" / "random_forest" / "stage4c_rf_logo_experimental.joblib",
    PROJECT_ROOT / "models" / "pipeline_1" / "stage_04_authenticity_assessment" / "element_level" / "random_forest" / "stage4c_rf_stamp_experimental.joblib",
    PROJECT_ROOT / "experiments" / "checkpoints" / "pipeline_1" / "stage4c_random_forest" / "best_model.joblib",
)


def _resolve_with_explicit(
    explicit_path: Optional[str | Path],
    env_vars: Iterable[str],
    default_candidates: Sequence[Path],
) -> Tuple[Optional[Path], List[Path]]:
    if explicit_path is not None:
        norm = _normalize_candidate(explicit_path)
        return (norm if norm.is_file() else None), [norm]
    return resolve_checkpoint_path(env_vars, default_candidates)


def resolve_resnet50_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("RESNET50_WEIGHTS_PATH",), RESNET50_CANDIDATES)


def resolve_yolo11n_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("YOLO11N_WEIGHTS_PATH", "YOLO_WEIGHTS_PATH"), YOLO11N_CANDIDATES)


def resolve_yolov8s_seg_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("YOLOV8S_SEG_WEIGHTS_PATH",), YOLOV8S_SEG_CANDIDATES)


def resolve_stage4a_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("STAGE4A_WEIGHTS_PATH",), STAGE4A_CANDIDATES)


def resolve_stage4b_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("STAGE4B_WEIGHTS_PATH",), STAGE4B_CANDIDATES)


def resolve_edgedoc_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("EDGEDOC_WEIGHTS_PATH",), EDGEDOC_CANDIDATES)


def resolve_trocr_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("TROCR_WEIGHTS_PATH",), TROCR_HANDWRITTEN_CANDIDATES)


def resolve_stage4c_checkpoint(explicit_path: Optional[str | Path] = None) -> Tuple[Optional[Path], List[Path]]:
    return _resolve_with_explicit(explicit_path, ("STAGE4C_WEIGHTS_PATH",), STAGE4C_RF_CANDIDATES)


def pipeline1_checkpoint_status() -> Dict[str, Dict[str, object]]:
    """Return live resolved status and search paths for all Pipeline 1 ML weights."""
    specs = {
        "resnet50_stage1": resolve_resnet50_checkpoint(),
        "trocr_stage2": resolve_trocr_checkpoint(),
        "yolo11n_stage3": resolve_yolo11n_checkpoint(),
        "yolov8s_seg_stage3": resolve_yolov8s_seg_checkpoint(),
        "efficientnetv2s_stage4a": resolve_stage4a_checkpoint(),
        "efficientnetv2s_stage4b": resolve_stage4b_checkpoint(),
        "random_forest_stage4c": resolve_stage4c_checkpoint(),
        "edgedoc_legacy": resolve_edgedoc_checkpoint(),
    }
    return {
        name: {
            "available": resolved is not None,
            "resolved_path": str(resolved) if resolved else None,
            "primary_expected_path": str(candidates[0]) if candidates else None,
            "candidate_paths": [str(p) for p in candidates],
        }
        for name, (resolved, candidates) in specs.items()
    }
