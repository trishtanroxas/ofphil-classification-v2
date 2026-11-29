"""
OFPHIL Pipeline 1 — Phase 2: Document Validation, Detection Accuracy, Stage 6 Rules,
Forensic Artifact Validation, and Pipeline 3 Regression Test Suite.

Clearly separates:
1. REAL INSTITUTIONAL ANNOTATED SAMPLES (from data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv)
2. SYNTHETIC CONTROLLED TEST CASES (programmatically generated edge cases)
"""
import io
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.document_screening.signature_screening.signature_verification_service import (
    SignatureScreeningService,
    _bbox_iou,
)
from app.services.document_screening.stamp_seal_screening.stamp_verification_service import (
    StampSealScreeningService,
)
from app.services.document_screening.forgery_detection.forensic_analyzer import (
    DocumentForensicAnalyzer,
)
from app.services.document_screening.validation.evidence_aggregation import (
    EvidenceAggregationEngine,
)
from app.services.ml_prediction_service import ml_prediction_service, SCHEMA_PATH
from app.schemas.ml_schemas import MLPredictRequest


GT_CSV = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "text_detection_annotations.csv"
DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document" / "supporting_docu"


def _match_boxes(
    preds: List[List[int]], gts: List[List[int]], iou_thresh: float = 0.15
) -> Tuple[int, int, int, List[float]]:
    """Greedy IoU matching returning (tp, fp, fn, matched_ious)."""
    matched_gt = set()
    ious: List[float] = []
    tp = 0
    fp = 0
    for pb in preds:
        best_iou = 0.0
        best_idx = -1
        for gi, gb in enumerate(gts):
            if gi in matched_gt:
                continue
            iou = _bbox_iou(pb, gb)
            if iou > best_iou:
                best_iou = iou
                best_idx = gi
        if best_idx >= 0 and best_iou >= iou_thresh:
            tp += 1
            matched_gt.add(best_idx)
            ious.append(best_iou)
        else:
            fp += 1
    fn = len(gts) - len(matched_gt)
    return tp, fp, fn, ious


def _prf1(tp: int, fp: int, fn: int) -> Dict[str, float]:
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def _make_synthetic_doc(
    w: int = 1000,
    h: int = 1400,
    add_signature: bool = False,
    faint_signature: bool = False,
    multi_signature: bool = False,
    add_stamp: bool = False,
    multi_stamp: bool = False,
    add_circular_logo: bool = False,
    manipulate_patch: bool = False,
) -> np.ndarray:
    """Create a clearly labeled synthetic document image for controlled edge-case testing."""
    img = np.full((h, w, 3), 250, dtype=np.uint8)
    # Add printed header text lines
    cv2.putText(img, "REPUBLIC OF THE PHILIPPINES", (200, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 2)
    cv2.putText(img, "CERTIFICATE OF INDIGENCY", (220, 180), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (10, 10, 10), 2)
    for row in range(6):
        cv2.putText(
            img,
            f"This certifies that the applicant resides in Barangay Sample line {row + 1}.",
            (90, 300 + row * 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (30, 30, 30),
            1,
        )

    if add_signature:
        color = (160, 160, 160) if faint_signature else (25, 25, 110)
        pts = np.array([[580, 1060], [620, 1020], [660, 1075], [710, 1030], [760, 1065], [820, 1040]], np.int32)
        cv2.polylines(img, [pts], False, color, 3)

    if multi_signature:
        pts1 = np.array([[140, 1050], [180, 1015], [225, 1065], [270, 1025], [320, 1055]], np.int32)
        pts2 = np.array([[580, 1060], [620, 1020], [660, 1075], [710, 1030], [760, 1065]], np.int32)
        cv2.polylines(img, [pts1], False, (20, 20, 120), 3)
        cv2.polylines(img, [pts2], False, (20, 20, 120), 3)

    if add_stamp:
        cv2.circle(img, (260, 960), 75, (180, 40, 40), 4)
        cv2.circle(img, (260, 960), 60, (180, 40, 40), 2)
        cv2.putText(img, "OFFICIAL", (215, 965), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 40, 40), 2)

    if multi_stamp:
        cv2.circle(img, (240, 960), 70, (180, 40, 40), 4)
        cv2.circle(img, (760, 960), 70, (40, 40, 190), 4)

    if add_circular_logo:
        # Black/gray decorative circular logo at top-left header
        cv2.circle(img, (110, 130), 55, (40, 40, 40), 3)
        cv2.circle(img, (110, 130), 40, (40, 40, 40), 2)

    if manipulate_patch:
        # Controlled copy-move + high-contrast pasted patch
        patch = img[280:400, 100:350].copy()
        img[700:820, 450:700] = patch
        cv2.rectangle(img, (450, 700), (700, 820), (0, 0, 0), 1)

    return img


def test_real_ground_truth_signature_and_stamp_metrics():
    """Evaluate signature & stamp detectors on real annotated institutional documents."""
    assert GT_CSV.exists(), "Ground truth annotation CSV must exist"
    df = pd.read_csv(GT_CSV)

    sig_svc = SignatureScreeningService()
    stamp_svc = StampSealScreeningService()

    # Map file_name -> actual path on disk
    disk_files = {p.name: p for p in DOC_DIR.rglob("*") if p.is_file()}

    sig_tp = sig_fp = sig_fn = 0
    sig_ious: List[float] = []
    stamp_tp = stamp_fp = stamp_fn = 0
    stamp_ious: List[float] = []
    evaluated_files = 0

    for fname, grp in df.groupby("file_name"):
        if fname not in disk_files:
            continue
        img = cv2.imread(str(disk_files[fname]))
        if img is None:
            continue
        evaluated_files += 1

        gt_sigs = [
            [int(r["bbox_x"]), int(r["bbox_y"]), int(r["bbox_x"] + r["bbox_width"]), int(r["bbox_y"] + r["bbox_height"])]
            for _, r in grp[grp["box_type"] == "SIGNATURE"].iterrows()
        ]
        gt_stamps = [
            [int(r["bbox_x"]), int(r["bbox_y"]), int(r["bbox_x"] + r["bbox_width"]), int(r["bbox_y"] + r["bbox_height"])]
            for _, r in grp[grp["box_type"] == "STAMP_OR_SEAL"].iterrows()
        ]

        pred_sigs = [c["bounding_box"] for c in sig_svc.localize_signature_regions(img)]
        pred_stamps = [c["bounding_box"] for c in stamp_svc.localize_stamps_and_seals(img)]

        tp, fp, fn, ious = _match_boxes(pred_sigs, gt_sigs, iou_thresh=0.15)
        sig_tp += tp
        sig_fp += fp
        sig_fn += fn
        sig_ious.extend(ious)

        tp2, fp2, fn2, ious2 = _match_boxes(pred_stamps, gt_stamps, iou_thresh=0.15)
        stamp_tp += tp2
        stamp_fp += fp2
        stamp_fn += fn2
        stamp_ious.extend(ious2)

    sig_metrics = _prf1(sig_tp, sig_fp, sig_fn)
    sig_metrics["mean_iou"] = round(float(np.mean(sig_ious)), 4) if sig_ious else 0.0
    stamp_metrics = _prf1(stamp_tp, stamp_fp, stamp_fn)
    stamp_metrics["mean_iou"] = round(float(np.mean(stamp_ious)), 4) if stamp_ious else 0.0

    print(f"\n[REAL GT] Evaluated {evaluated_files} institutional documents")
    print(f"[REAL GT SIGNATURE] {sig_metrics}")
    print(f"[REAL GT STAMP]     {stamp_metrics}")
    assert evaluated_files > 0


def test_synthetic_edge_cases_signature_and_stamp():
    """Validate synthetic controlled cases (unsigned, signed, faint, multi, circular logo, low-res)."""
    sig_svc = SignatureScreeningService()
    stamp_svc = StampSealScreeningService()

    unsigned = _make_synthetic_doc()
    signed = _make_synthetic_doc(add_signature=True)
    faint = _make_synthetic_doc(add_signature=True, faint_signature=True)
    multi_sig = _make_synthetic_doc(multi_signature=True)
    stamped = _make_synthetic_doc(add_stamp=True)
    multi_stamp = _make_synthetic_doc(multi_stamp=True)
    logo_only = _make_synthetic_doc(add_circular_logo=True)
    low_res = cv2.resize(unsigned, (200, 280))

    results = {
        "unsigned_sig_count": len(sig_svc.localize_signature_regions(unsigned)),
        "signed_sig_count": len(sig_svc.localize_signature_regions(signed)),
        "faint_sig_count": len(sig_svc.localize_signature_regions(faint)),
        "multi_sig_count": len(sig_svc.localize_signature_regions(multi_sig)),
        "stamped_count": len(stamp_svc.localize_stamps_and_seals(stamped)),
        "multi_stamp_count": len(stamp_svc.localize_stamps_and_seals(multi_stamp)),
        "circular_logo_fp_count": len(stamp_svc.localize_stamps_and_seals(logo_only)),
        "low_res_sig_count": len(sig_svc.localize_signature_regions(low_res)),
    }
    print(f"\n[SYNTHETIC EDGE CASES] {results}")
    assert results["signed_sig_count"] >= 1
    assert results["stamped_count"] >= 1


def test_stage6_assessment_rules_cases_a_through_j():
    """Validate Stage 6 deterministic rules across all 10 required scenarios (A–J)."""
    eng = EvidenceAggregationEngine()

    def _base_forensics(status: str = "PASSED", overrides: Dict[str, str] = None) -> Dict[str, Any]:
        d = {
            "resolution_analysis": {"status": status, "details": "Resolution meets requirements"},
            "metadata_analysis": {"status": status, "details": "EXIF present, no editing software tags"},
            "ela_analysis": {"status": status, "details": "Uniform ELA distribution"},
            "noise_analysis": {"status": status, "details": "Uniform noise variance"},
            "chromatic_analysis": {"status": status, "details": "Consistent chromatic dispersion"},
            "edge_analysis": {"status": status, "details": "Consistent edge gradient"},
            "copy_move_analysis": {"status": status, "details": "No copy-move duplication"},
        }
        if overrides:
            for k, v in overrides.items():
                d[k] = {"status": v, "details": f"Forced {v}"}
        return d

    sig_present = {"status": "PASSED", "presence": True, "signature_status": "SIGNATURE_DETECTED", "reference_matching": {"status": "NOT_EVALUATED"}}
    sig_not_eval = {"status": "NOT_EVALUATED", "presence": False, "signature_status": "NOT_EVALUATED"}
    stamp_present = {"status": "PASSED", "presence": True, "stamp_status": "STAMP_DETECTED", "reference_matching": {"status": "NOT_EVALUATED"}}
    stamp_absent = {"status": "PASSED", "presence": False, "stamp_status": "STAMP_NOT_DETECTED"}
    ocr_ok = {"status": "COMPLETED", "extracted_text": "CERTIFICATE OF INDIGENCY JUAN DELA CRUZ", "confidence_score": 0.92}

    # Case A: Normal document with sufficient supporting evidence
    res_a = eng.aggregate(_base_forensics(), sig_present, stamp_present, ocr_ok, "Certificate of Indigency")
    # Case B: Controlled known manipulation (3+ suspicious indicators)
    res_b = eng.aggregate(
        _base_forensics(overrides={"ela_analysis": "SUSPICIOUS", "copy_move_analysis": "SUSPICIOUS", "metadata_analysis": "SUSPICIOUS"}),
        sig_present, stamp_present, ocr_ok, "Certificate of Indigency"
    )
    # Case C: One isolated suspicious forensic indicator
    res_c = eng.aggregate(
        _base_forensics(overrides={"ela_analysis": "SUSPICIOUS"}),
        sig_present, stamp_present, ocr_ok, "Certificate of Indigency"
    )
    # Case D: Multiple (2) independent suspicious indicators
    res_d = eng.aggregate(
        _base_forensics(overrides={"ela_analysis": "SUSPICIOUS", "noise_analysis": "SUSPICIOUS"}),
        sig_present, stamp_present, ocr_ok, "Certificate of Indigency"
    )
    # Case E: Missing reference specimens (NOT_EVALUATED)
    res_e = eng.aggregate(_base_forensics(), sig_not_eval, stamp_present, ocr_ok, "Certificate of Indigency")
    # Case F: Unavailable ResNet-50 and EdgeDoc models
    res_f = eng.aggregate(
        _base_forensics(), sig_present, stamp_present, ocr_ok, "Government Issued ID",
        classification_result={"model_loading_status": "MODEL_NOT_CONFIGURED"},
        edgedoc_result={"status": "MODEL_NOT_CONFIGURED"},
    )
    # Case G: Poor image quality
    res_g = eng.aggregate(
        _base_forensics(overrides={"resolution_analysis": "INSUFFICIENT_EVIDENCE"}),
        sig_present, stamp_present, ocr_ok, "Certificate of Indigency"
    )
    # Case H: Document that does not require a signature (Electricity Bill)
    res_h = eng.aggregate(_base_forensics(), sig_not_eval, stamp_absent, ocr_ok, "Electricity Bill")
    # Case I: Document with no detected stamp
    res_i = eng.aggregate(_base_forensics(), sig_present, stamp_absent, ocr_ok, "Certificate of Indigency")
    # Case J: Conflicting evidence (passed forensics + suspicious signature + missing metadata)
    res_j = eng.aggregate(
        _base_forensics(overrides={"metadata_analysis": "NOT_EVALUATED"}),
        {"status": "SUSPICIOUS", "presence": True, "signature_status": "SIGNATURE_DETECTED", "details": "Blurred stroke"},
        stamp_present, ocr_ok, "Certificate of Indigency"
    )

    summary = {
        "A_normal": res_a.assessment_result,
        "B_known_manipulation_3": res_b.assessment_result,
        "C_isolated_1_suspicious": res_c.assessment_result,
        "D_two_suspicious": res_d.assessment_result,
        "E_missing_ref": res_e.assessment_result,
        "F_unavail_models": res_f.assessment_result,
        "G_poor_quality": res_g.assessment_result,
        "H_no_sig_required": res_h.assessment_result,
        "I_no_stamp": res_i.assessment_result,
        "J_conflicting": res_j.assessment_result,
    }
    print(f"\n[STAGE 6 RULES A-J] {json.dumps(summary, indent=2)}")

    assert res_a.assessment_result == "AUTHENTIC"
    assert res_b.assessment_result == "COUNTERFEIT"
    assert res_c.assessment_result != "COUNTERFEIT"
    assert res_d.assessment_result in ("NEEDS_VERIFICATION", "COUNTERFEIT")
    assert res_e.assessment_result in ("NEEDS_VERIFICATION", "INCONCLUSIVE")
    assert res_f.assessment_result == "NEEDS_VERIFICATION"
    assert res_g.assessment_result == "INCONCLUSIVE"
    assert res_h.assessment_result == "AUTHENTIC"
    assert res_j.assessment_result in ("INCONCLUSIVE", "NEEDS_VERIFICATION")


def test_forensic_artifact_generation_and_png_validity(tmp_path: Path):
    """Validate generated forensic artifacts: existence, valid PNG, dimensions, spatial compatibility."""
    img = _make_synthetic_doc(add_signature=True, add_stamp=True, manipulate_patch=True)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    raw_bytes = buf.tobytes()

    analyzer = DocumentForensicAnalyzer()
    _ = analyzer.analyze(raw_bytes, "synthetic_test.jpg")
    res = analyzer.generate_forensic_artifacts(raw_bytes, str(tmp_path), max_dim=1200)

    print(f"\n[FORENSIC ARTIFACTS] {res}")
    assert res["available"] is True
    assert all("metadata" not in s.lower() for s in res["spatial_sources"])
    artifacts = res["artifacts"]
    expected_keys = {"ela", "laplacian", "edge_gradient", "orb_copy_move", "anomaly_heatmap", "anomaly_overlay"}
    assert expected_keys.issubset(set(artifacts.keys()))
    dims = set()
    for k in expected_keys:
        p = Path(artifacts[k])
        assert p.exists(), f"Artifact {k} missing at {p}"
        with Image.open(p) as im:
            assert im.format == "PNG", f"Artifact {k} must be PNG, got {im.format}"
            assert im.width > 0 and im.height > 0
            dims.add((im.width, im.height))
    assert len(dims) == 1, f"All spatial artifacts must share identical dimensions, got {dims}"


def test_pipeline3_ml_regression():
    """Regression test: Pipeline 3 (LR, CatBoost, EBM, Soft Voting Ensemble, SHAP) with exact 27 predictors."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert len(schema["num_cols"]) == 7
    assert len(schema["cat_cols"]) == 20

    feats = {c: 0 for c in schema["num_cols"]}
    feats.update({c: "Unknown" for c in schema["cat_cols"]})
    feats.update({"age": 48, "household_size": 4, "total_family_income": 8000, "per_capita_income": 2000})

    probs = {}
    for cand in ["logistic_regression", "catboost", "ebm", "ensemble"]:
        req = MLPredictRequest(features=feats, model_candidate=cand, allow_experimental_binary=True)
        res = ml_prediction_service.predict(req)
        assert res.prediction_enabled is True
        assert res.predicted_class in (0, 1)
        assert len(res.top_explanations) > 0
        probs[cand] = res.probabilities["class_1_indigent"]

    expected_ens = round((probs["logistic_regression"] + probs["catboost"] + probs["ebm"]) / 3.0, 4)
    assert abs(probs["ensemble"] - expected_ens) <= 0.001
    print(f"\n[PIPELINE 3 REGRESSION] {probs}")
