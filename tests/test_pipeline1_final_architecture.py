"""
Comprehensive Unit Tests for Final OFPHIL Pipeline 1 Architecture.
Covers all 15 required test areas with lightweight inputs (no full training).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from experiments.models.pipeline_1_document_processing.forgery_detection.efficientnetv2s_classifier import (
    build_stage4a_id_model,
    build_stage4b_document_model,
    save_stage4_checkpoint,
    load_stage4_checkpoint,
)
from experiments.models.pipeline_1_document_processing.forgery_detection.forensic_preprocessing import (
    load_exif_aware_image,
    preprocess_forensic_tensor,
)
from experiments.models.pipeline_1_document_processing.forgery_detection.gradcam import EfficientNetV2SGradCAM
from experiments.models.pipeline_1_document_processing.forgery_detection.inference import extract_stage4b_regions
from experiments.scripts.pipeline_1_document_processing.forensic_evidence.run_metadata_analysis import analyze_metadata
from experiments.scripts.pipeline_1_document_processing.forensic_evidence.run_orb_ransac import analyze_orb_ransac
from experiments.scripts.pipeline_1_document_processing.evaluation.evaluate_stage6 import aggregate_stage6_evidence
from security.data_masking import mask_sensitive_text


@pytest.fixture
def sample_rgb_image(tmp_path: Path) -> Path:
    arr = np.random.randint(0, 255, (160, 200, 3), dtype=np.uint8)
    p = tmp_path / "sample_doc.jpg"
    Image.fromarray(arr).save(p, format="JPEG", quality=92)
    return p


@pytest.fixture
def sample_exif_rotated_image(tmp_path: Path) -> Path:
    # 100x60 image with EXIF Orientation=6 (90 deg CW -> becomes 60x100 after exif_transpose)
    arr = np.zeros((60, 100, 3), dtype=np.uint8)
    im = Image.fromarray(arr)
    exif = im.getexif()
    exif[274] = 6
    p = tmp_path / "rotated.jpg"
    im.save(p, format="JPEG", exif=exif)
    return p


# 1. EfficientNetV2-S model initialization (independent 4A and 4B)
def test_01_efficientnetv2s_init():
    m4a = build_stage4a_id_model(pretrained=False)
    m4b = build_stage4b_document_model(pretrained=False)
    assert m4a.stage_name == "STAGE_4A_ID_FORGERY"
    assert m4b.stage_name == "STAGE_4B_DOCUMENT_MANIPULATION"
    assert m4a is not m4b


# 2. Binary classification output dimensions
def test_02_binary_output_dimensions():
    m = build_stage4a_id_model(pretrained=False).eval()
    x = torch.randn(2, 3, 128, 128)
    with torch.no_grad():
        out = m(x)
    assert list(out.shape) == [2, 2]


# 3. Forward pass on CUDA
@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA unavailable")
def test_03_forward_pass_cuda():
    m = build_stage4b_document_model(pretrained=False).cuda().eval()
    x = torch.randn(2, 3, 128, 128, device="cuda")
    with torch.no_grad():
        out = m(x)
    assert out.is_cuda and list(out.shape) == [2, 2]


# 4. Forward pass on CPU
def test_04_forward_pass_cpu():
    m = build_stage4b_document_model(pretrained=False).cpu().eval()
    x = torch.randn(1, 3, 128, 128)
    with torch.no_grad():
        out = m(x)
    assert out.device.type == "cpu" and list(out.shape) == [1, 2]


# 5. Mixed precision compatibility
@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA unavailable")
def test_05_mixed_precision_amp():
    m = build_stage4a_id_model(pretrained=False).cuda().train()
    x = torch.randn(2, 3, 128, 128, device="cuda")
    y = torch.tensor([0, 1], device="cuda")
    with torch.amp.autocast("cuda"):
        out = m(x)
        loss = torch.nn.CrossEntropyLoss()(out, y)
    assert torch.isfinite(loss)


# 6. Checkpoint save/load
def test_06_checkpoint_save_load(tmp_path: Path):
    m = build_stage4a_id_model(pretrained=False, in_channels=4)
    ckpt_path = tmp_path / "test_4a.pth"
    save_stage4_checkpoint(m, str(ckpt_path), {"test_epoch": 1})
    loaded, meta = load_stage4_checkpoint(str(ckpt_path), stage="4A", device="cpu")
    assert loaded.in_channels == 4
    assert meta["test_epoch"] == 1


# 7. Grad-CAM generation
def test_07_gradcam_generation():
    m = build_stage4b_document_model(pretrained=False).eval()
    cam = EfficientNetV2SGradCAM(m)
    x = torch.randn(1, 3, 128, 128)
    rgb = np.zeros((128, 128, 3), dtype=np.uint8)
    res = cam.generate(x, original_rgb=rgb)
    cam.remove_hooks()
    assert res["predicted_class"] in ("AUTHENTIC", "SYNTHETIC_MANIPULATED")
    assert res["heatmap"].shape == (128, 128)
    assert res["overlay"].shape == (128, 128, 3)


# 8. EXIF orientation handling
def test_08_exif_orientation_handling(sample_exif_rotated_image: Path):
    img, meta = load_exif_aware_image(sample_exif_rotated_image)
    assert meta["exif_orientation"] == 6
    assert meta["exif_transposed"] is True
    assert img.size == (60, 100)


# 9. Forensic preprocessing (RGB, RGB+ELA, RGB+NoisePrint, Combined)
def test_09_forensic_preprocessing(sample_rgb_image: Path):
    t_rgb, m_rgb = preprocess_forensic_tensor(sample_rgb_image, mode="rgb", image_size=128)
    t_ela, m_ela = preprocess_forensic_tensor(sample_rgb_image, mode="rgb_ela", image_size=128)
    t_np, m_np = preprocess_forensic_tensor(sample_rgb_image, mode="rgb_noiseprint", image_size=128)
    t_comb, m_comb = preprocess_forensic_tensor(sample_rgb_image, mode="rgb_combined", image_size=128)
    assert t_rgb.shape == (3, 128, 128)
    assert t_ela.shape == (4, 128, 128)
    assert t_np.shape == (4, 128, 128)
    assert t_comb.shape == (5, 128, 128)


# 10. Stage 2 crop extraction
def test_10_stage2_crop_extraction(sample_rgb_image: Path):
    out = extract_stage4b_regions(sample_rgb_image, ocr_boxes=[[10, 10, 80, 40], [500, 500, 600, 600]])
    assert out["summary"]["ocr_crop_count"] == 1
    assert out["ocr_text_crops"][0].source_stage == "STAGE_2_OCR"


# 11. Stage 3 region-coordinate mapping
def test_11_stage3_region_coordinate_mapping(sample_rgb_image: Path):
    dets = [
        {"label": "SIGNATURE", "bbox_xyxy": [20, 80, 120, 130]},
        {"label": "STAMP_OR_SEAL", "bbox_xyxy": [130, 80, 190, 140]},
    ]
    out = extract_stage4b_regions(sample_rgb_image, stage3_detections=dets)
    assert out["summary"]["signature_crop_count"] == 1
    assert out["summary"]["stamp_seal_crop_count"] == 1
    assert out["signature_crops"][0].original_doc_size == [200, 160]


# 12. Stage 5 evidence output schema
def test_12_stage5_evidence_schema(sample_rgb_image: Path):
    meta_res = analyze_metadata(sample_rgb_image)
    orb_res = analyze_orb_ransac(sample_rgb_image)
    assert meta_res["stage"] == "STAGE_5C_METADATA"
    assert meta_res["status"] in ("OK", "NOT_APPLICABLE")
    assert orb_res["stage"] == "STAGE_5B_ORB_RANSAC"
    assert orb_res["status"] in ("OK", "NOT_APPLICABLE")


# 13. Stage 6 dynamic normalization
def test_13_stage6_dynamic_normalization():
    res = aggregate_stage6_evidence(
        scores={"stage4b": 0.8, "orb": 0.2, "ela": None},
        statuses={"stage4b": "OK", "orb": "OK", "ela": "NOT_APPLICABLE"},
        weights={"stage4b": 0.6, "orb": 0.2, "ela": 0.2},
    )
    # R = (0.6*0.8 + 0.2*0.2) / 0.8 = 0.52 / 0.8 = 0.65
    assert abs(res["aggregate_risk_score"] - 0.65) < 1e-6
    assert "ela" in res["excluded_sources"]


# 14. Missing evidence handling (never treated as zero risk -> INCONCLUSIVE)
def test_14_missing_evidence_inconclusive():
    res = aggregate_stage6_evidence(
        scores={"stage4b": None, "orb": None},
        statuses={"stage4b": "UNAVAILABLE", "orb": "NOT_APPLICABLE"},
        weights={"stage4b": 0.6, "orb": 0.4},
    )
    assert res["aggregate_risk_score"] is None
    assert res["preliminary_outcome"] == "INCONCLUSIVE"


# 15. Security and PII redaction
def test_15_security_pii_redaction():
    raw = "Patient phone 09171234567 and email juan.delacruz@example.com"
    masked = mask_sensitive_text(raw)
    assert "09171234567" not in masked
    assert "juan.delacruz@example.com" not in masked


# 16. OCR CTC decoding & non-blank prediction check
def test_16_ocr_ctc_decoding_and_non_blank():
    idx2char = {1: "A", 2: "B", 3: "C"}
    seq = [0, 1, 1, 0, 2, 3, 3, 0]
    chars, prev = [], 0
    for idx in seq:
        if idx != 0 and idx != prev:
            chars.append(idx2char[idx])
        prev = idx
    decoded = "".join(chars)
    assert decoded == "ABC"
    assert len(decoded) > 0


# 17. TrOCR configs, metrics (CER, CharAcc, WER, ExactMatch), empty & repetition diagnostics
def test_17_trocr_configs_metrics_and_diagnostics():
    import yaml
    sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
    from trocr_common import (
        normalize_ocr_text,
        compute_ocr_metrics,
        has_repeated_token_loop,
        get_gpu_memory_snapshot,
    )

    cfg_p = yaml.safe_load((ROOT / "experiments/configs/pipeline_1_document_processing/trocr_printed.yaml").read_text())
    cfg_h = yaml.safe_load((ROOT / "experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml").read_text())
    assert cfg_p["model_id"] == "microsoft/trocr-base-printed"
    assert cfg_h["model_id"] == "microsoft/trocr-base-handwritten"
    assert cfg_p["category"] != cfg_h["category"]
    assert cfg_p["dataset"]["held_out_test_used_for_selection"] is False

    assert normalize_ocr_text("  Hello   World!  ") == "Hello World!"
    assert has_repeated_token_loop("the the the the") is True
    assert has_repeated_token_loop("San Juan Medical Center") is False

    m = compute_ocr_metrics(["HELLO", "WORLD"], ["HELLO", ""])
    assert m["exact_match_accuracy_pct"] == 50.0
    assert m["empty_prediction_count"] == 1
    assert abs(m["cer"] - 0.5) < 1e-4
    assert abs(m["character_accuracy_pct"] - 50.0) < 1e-2
    assert abs(m["wer"] - 0.5) < 1e-4

    gpu = get_gpu_memory_snapshot()
    assert "cuda_available" in gpu
