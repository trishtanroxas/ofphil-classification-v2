"""FastAPI router for the OFPHIL Document Annotator V2."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services import annotator_service as svc

router = APIRouter(prefix="/annotator", tags=["Annotator"])
annotations_router = APIRouter(prefix="/annotations", tags=["Annotations V3"])


class LabelsPayload(BaseModel):
    labels: List[str]


class BoxTypesPayload(BaseModel):
    box_types: List[Dict[str, str]]


class SaveBoxesPayload(BaseModel):
    file_name: str
    relative_path: str = ""
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    export_csv: bool = True
    export_ocr: bool = True
    export_img: Optional[bool] = None
    render_jpg: Optional[bool] = None
    expected_revision: Optional[str] = None


class AiDetectPayload(BaseModel):
    relative_path: str
    active_label: str = "auto_detected"


class OcrExtractBoxPayload(BaseModel):
    relative_path: str
    x: float
    y: float
    w: float
    h: float


class CopyCounterpartPayload(BaseModel):
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    source_width: float = 1
    source_height: float = 1
    target_width: float = 1
    target_height: float = 1


class BatchCopyCounterpartPayload(BaseModel):
    category: str
    direction: str = "physical_to_scan"
    overwrite: bool = False
    export_img: bool = True


class SaveImageMetadataPayload(BaseModel):
    image_filename: str
    image_path: str
    document_type: str = ""
    image_quality_label: str = ""
    authenticity_label: str = ""
    verification_status: str = ""
    annotator: str = ""
    notes: str = ""


@router.get("/labels")
def get_labels():
    return {"labels": svc.load_json_list(svc.LABELS_CONFIG, svc.DEFAULT_LABELS)}


@router.post("/labels")
def save_labels(payload: LabelsPayload):
    svc.save_json_list(svc.LABELS_CONFIG, payload.labels)
    return {"status": "ok", "labels": payload.labels}


@router.get("/box_types")
def get_box_types():
    return {"box_types": svc.load_json_list(svc.BOX_TYPES_CONFIG, svc.DEFAULT_BOX_TYPES)}


@router.post("/box_types")
def save_box_types(payload: BoxTypesPayload):
    svc.save_json_list(svc.BOX_TYPES_CONFIG, payload.box_types)
    return {"status": "ok", "box_types": payload.box_types}


@router.get("/categories")
def get_categories():
    return {"categories": svc.list_categories()}


@router.post("/upload")
async def upload_image(
    file: UploadFile = File(...),
    category: str = Form("authentic/certificate_of_indigency"),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")
    contents = await file.read()
    return svc.upload_image(file_bytes=contents, filename=file.filename, category=category)


@router.get("/images")
def list_images(category: Optional[str] = Query(default=None)):
    return svc.list_images(category=category)


@router.get("/image_file")
def get_image_file(path: str = Query(...)):
    resolved = svc.safe_resolve_under(svc.DOC_DIR, path)
    if not resolved.exists() or not resolved.is_file() or resolved.suffix.lower() not in svc.ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=404, detail="Image file not found.")
    return FileResponse(str(resolved))


@router.get("/boxes")
def get_boxes(file_name: str = Query(...)):
    return svc.get_boxes(file_name=file_name)


@router.post("/boxes")
def save_boxes(payload: SaveBoxesPayload):
    file_name = payload.file_name.strip()
    if not file_name:
        raise HTTPException(status_code=400, detail="Missing 'file_name'.")
    export_img = payload.export_img if payload.export_img is not None else (
        payload.render_jpg if payload.render_jpg is not None else True
    )
    return svc.save_boxes(
        file_name=file_name,
        rel_path=payload.relative_path.strip(),
        boxes=payload.boxes,
        export_csv=payload.export_csv,
        export_ocr=payload.export_ocr,
        export_img=export_img,
        expected_revision=payload.expected_revision,
    )


@router.post("/ai_detect_boxes")
def ai_detect_boxes(payload: AiDetectPayload):
    rel_path = payload.relative_path.strip()
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing 'relative_path'.")
    return svc.ai_detect_boxes(rel_path=rel_path, active_label=payload.active_label)


@router.post("/ocr_extract_box")
def ocr_extract_box(payload: OcrExtractBoxPayload):
    rel_path = payload.relative_path.strip()
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing 'relative_path'.")
    return svc.ocr_extract_box(
        rel_path=rel_path,
        x=payload.x,
        y=payload.y,
        w=payload.w,
        h=payload.h,
    )


@router.get("/counterpart_info")
def get_counterpart_info(path: str = Query(...)):
    return svc.get_counterpart_info(rel_path=path)


@router.post("/copy_counterpart_boxes")
def copy_counterpart_boxes(payload: CopyCounterpartPayload):
    return svc.copy_counterpart_boxes(
        source_boxes=payload.boxes,
        source_width=payload.source_width,
        source_height=payload.source_height,
        target_width=payload.target_width,
        target_height=payload.target_height,
    )


@router.get("/batch_counterpart_summary")
def get_batch_counterpart_summary(
    category: str = Query(...),
    direction: str = Query(default="physical_to_scan"),
):
    return svc.get_batch_counterpart_summary(category=category, direction=direction)


@router.post("/batch_copy_counterparts")
def batch_copy_counterparts(payload: BatchCopyCounterpartPayload):
    return svc.batch_copy_counterparts(
        category=payload.category.strip(),
        direction=payload.direction.strip(),
        overwrite=payload.overwrite,
        export_img=payload.export_img,
    )


@router.get("/image_metadata")
def get_image_metadata(
    file_name: str = Query(...),
    path: str = Query(default=""),
):
    return svc.get_image_metadata(file_name=file_name, rel_path=path)


@router.post("/image_metadata")
def save_image_metadata(payload: SaveImageMetadataPayload):
    return svc.save_image_metadata(
        file_name=payload.image_filename,
        rel_path=payload.image_path,
        document_type=payload.document_type,
        image_quality_label=payload.image_quality_label,
        authenticity_label=payload.authenticity_label,
        verification_status=payload.verification_status,
        annotator=payload.annotator,
        notes=payload.notes,
    )


@router.get("/image_metadata/summary")
def get_image_metadata_summary():
    return svc.validate_image_metadata_csv(include_dataset_images=True)


@router.get("/image_metadata/export")
def export_image_metadata_csv():
    csv_path = svc.ensure_image_metadata_csv()
    return FileResponse(
        str(csv_path),
        media_type="text/csv",
        filename="image_quality_authenticity_annotations.csv",
    )


@router.post("/image_metadata/import")
async def import_image_metadata_csv(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No CSV file uploaded.")
    contents = await file.read()
    return svc.import_image_metadata_csv(csv_bytes=contents)


class CropPreviewPayload(BaseModel):
    relative_path: str
    polygon_points: Optional[List[List[float]]] = None
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None
    h: Optional[float] = None
    rotation_angle: float = 0.0


class OverlapAuditPayload(BaseModel):
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    iou_threshold: float = 0.20


def _resolve_polygon_pts(pcu: Any, payload: Any) -> Tuple[List[List[float]], float, float]:
    """Resolve 4/6-point polygon coordinates and bounding-box origin from payload."""
    if payload.polygon_points and len(payload.polygon_points) >= 4:
        pts = payload.polygon_points
        bx, by, _, _ = pcu.polygon_to_bbox(pts)
        return pts, bx, by
    if None not in (payload.x, payload.y, payload.w, payload.h):
        pts = pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
        return pts, float(payload.x), float(payload.y)
    raise HTTPException(status_code=400, detail="Provide either polygon_points (>=4) or x,y,w,h.")


@router.post("/crop_preview")
def get_polygon_crop_preview(payload: CropPreviewPayload):
    """Extract a deskewed rectangular crop preview using OpenCV warpPerspective."""
    import cv2
    from app.services import polygon_crop_utils as pcu

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts, _, _ = _resolve_polygon_pts(pcu, payload)
    warped = pcu.warp_polygon_crop(img_bgr, pts, pad_px=2)
    ordered_poly = pcu.order_quad_points(pts).tolist() if len(pts) == 4 else pts
    return {
        "status": "ok",
        "crop_base64": pcu.encode_crop_png_base64(warped),
        "crop_width": int(warped.shape[1]),
        "crop_height": int(warped.shape[0]),
        "ordered_polygon": ordered_poly,
        "backward_compat_bbox": pcu.polygon_to_bbox(pts),
    }


class BatchCropPreviewsPayload(BaseModel):
    relative_path: str
    boxes: List[Dict[str, Any]] = Field(default_factory=list)


@router.post("/batch_crop_previews")
def get_batch_crop_previews(payload: BatchCropPreviewsPayload):
    """Generate geometry-aware warpPerspective crop previews for all annotations of a document in one request."""
    import cv2
    from app.services import polygon_crop_utils as pcu

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    previews: List[Dict[str, Any]] = []
    for idx, b in enumerate(payload.boxes):
        poly = b.get("polygon_points")
        rot = float(b.get("rotation_angle", 0.0) or 0.0)
        if isinstance(poly, list) and len(poly) >= 4:
            pts = poly
            gtype = "polygon"
        else:
            pts = pcu.rect_to_polygon(
                float(b.get("x", 0)),
                float(b.get("y", 0)),
                max(1.0, float(b.get("w", 1))),
                max(1.0, float(b.get("h", 1))),
                rot,
            )
            gtype = "rotated" if abs(rot) > 1e-3 else "rect"
        try:
            warped = pcu.warp_polygon_crop(img_bgr, pts, pad_px=2)
            # Cap preview width to 480px for snappy UI rendering
            ch, cw = warped.shape[:2]
            if cw > 480:
                scale = 480.0 / cw
                warped = cv2.resize(warped, (480, max(12, int(round(ch * scale)))), interpolation=cv2.INTER_AREA)
            previews.append({
                "index": idx,
                "annotation_id": str(b.get("annotation_id", f"box_{idx + 1}")),
                "crop_base64": pcu.encode_crop_png_base64(warped),
                "crop_width": int(cw),
                "crop_height": int(ch),
                "geometry_type": gtype,
            })
        except Exception:
            previews.append({
                "index": idx,
                "annotation_id": str(b.get("annotation_id", f"box_{idx + 1}")),
                "crop_base64": "",
                "crop_width": 0,
                "crop_height": 0,
                "geometry_type": gtype,
            })
    return {"status": "ok", "count": len(previews), "previews": previews}


@router.post("/audit_overlaps")
def audit_box_overlaps(payload: OverlapAuditPayload):
    """Flag overlapping annotations without overwriting verified transcriptions."""
    from app.services import polygon_crop_utils as pcu

    flagged = pcu.flag_overlapping_boxes(payload.boxes, iou_threshold=payload.iou_threshold)
    n_flagged = sum(1 for b in flagged if b.get("overlap_flagged"))
    return {"status": "ok", "flagged_count": n_flagged, "boxes": flagged}


class DetectOrSplitLinesPayload(BaseModel):
    relative_path: str
    box: Dict[str, Any]
    use_paddle: bool = True
    include_previews: bool = True


class ValidateTranscriptionsPayload(BaseModel):
    boxes: List[Dict[str, Any]] = Field(default_factory=list)


@router.post("/detect_lines")
def detect_text_lines(payload: DetectOrSplitLinesPayload):
    """Detect multiple text lines inside a selected rectangular, rotated, or 4-point polygon annotation."""
    import cv2
    from app.services.multiline_line_split import detect_and_split_text_lines

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    return detect_and_split_text_lines(
        img_bgr,
        payload.box,
        use_paddle=payload.use_paddle,
        include_previews=payload.include_previews,
    )


@router.post("/auto_split_lines")
def auto_split_lines(payload: DetectOrSplitLinesPayload):
    """Auto-split a multiline annotation into independent single-line polygons with deskewed crop previews."""
    import cv2
    from app.services.multiline_line_split import detect_and_split_text_lines

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    return detect_and_split_text_lines(
        img_bgr,
        payload.box,
        use_paddle=payload.use_paddle,
        include_previews=True,
    )


@router.post("/validate_transcriptions")
def validate_transcriptions(payload: ValidateTranscriptionsPayload):
    """Validate all box transcriptions for literal \\n sequences or actual newline characters."""
    from app.services.multiline_line_split import validate_single_line_transcription

    results = []
    flagged_indices = []
    for idx, b in enumerate(payload.boxes):
        text = str(b.get("text", b.get("transcription_text", "")) or "")
        btype = str(b.get("box_type", "FORM_SECTION") or "FORM_SECTION")
        v = validate_single_line_transcription(text, btype)
        results.append({"index": idx, **v})
        if not v["is_valid"]:
            flagged_indices.append(idx)
    return {
        "status": "ok",
        "valid": len(flagged_indices) == 0,
        "flagged_count": len(flagged_indices),
        "flagged_indices": flagged_indices,
        "results": results,
    }


class ValidateDocumentPayload(BaseModel):
    file_name: str
    relative_path: str = ""
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    expected_revision: Optional[str] = None
    run_ocr: bool = False


@annotations_router.post("/validate-document")
def validate_document_endpoint(payload: ValidateDocumentPayload):
    """Unified Smart Annotation Validator for all annotations in the selected document."""
    from app.services.smart_document_validator import validate_document_annotations

    return validate_document_annotations(
        file_name=payload.file_name.strip(),
        relative_path=payload.relative_path.strip(),
        boxes=payload.boxes,
        expected_revision=payload.expected_revision,
        run_ocr=payload.run_ocr,
    )


class SegmentSignaturePayload(BaseModel):
    relative_path: str
    polygon_points: Optional[List[List[float]]] = None
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None
    h: Optional[float] = None
    rotation_angle: float = 0.0
    auto_clean: bool = True
    printed_boxes: Optional[List[Dict[str, float]]] = None


class RecomputeMaskPayload(BaseModel):
    relative_path: str
    mask_png_b64: str
    polygon_points: Optional[List[List[float]]] = None
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None
    h: Optional[float] = None
    rotation_angle: float = 0.0
    printed_boxes: Optional[List[Dict[str, float]]] = None


class SaveSignatureMaskPayload(BaseModel):
    file_name: str
    relative_path: str
    box_index: int = 0
    mask_png_b64: str
    x: float
    y: float
    w: float
    h: float
    rotation_angle: float = 0.0
    polygon_points: Optional[List[List[float]]] = None
    verification_status: str = "VERIFIED"
    capture_metadata: str = "original"


@router.post("/v3/segment_signature")
def v3_segment_signature(payload: SegmentSignaturePayload):
    """Run local OpenCV pixel-level signature segmentation, skeletonization, and stroke feature extraction."""
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts, bx, by = _resolve_polygon_pts(pcu, payload)

    printed_rel = []
    for pb in (payload.printed_boxes or []):
        px1 = int(round(pb.get("x", 0) - bx + 4))
        py1 = int(round(pb.get("y", 0) - by + 4))
        px2 = int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4))
        py2 = int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4))
        printed_rel.append((px1, py1, px2, py2))

    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = sig_svc.segment_signature_opencv(crop_bgr, auto_clean=payload.auto_clean, printed_boxes_rel=printed_rel)
    res.pop("mask_array", None)
    return {"status": "ok", **res}


@annotations_router.post("/signature/auto-segment")
def api_signature_auto_segment(payload: SegmentSignaturePayload):
    """POST /api/v1/annotations/signature/auto-segment — Local signature & printed-text separation."""
    return v3_segment_signature(payload)


@annotations_router.post("/signature/auto-clean")
def api_signature_auto_clean(payload: SegmentSignaturePayload):
    """POST /api/v1/annotations/signature/auto-clean — Remove confident printed-text contamination."""
    payload.auto_clean = True
    return v3_segment_signature(payload)


class ElementSegmentPayload(SegmentSignaturePayload):
    element_type: str = "signature"  # signature | stamp | seal | dry_seal | logo
    seal_type: Optional[str] = None
    capture_condition: Optional[Dict[str, Any]] = None


class ElementSaveMaskPayload(SaveSignatureMaskPayload):
    element_type: str = "signature"
    seal_type: Optional[str] = None
    capture_condition: Optional[Dict[str, Any]] = None
    document_category: str = ""
    patient_group_id: str = ""
    manipulation_label: str = ""


@annotations_router.post("/element/auto-segment")
def api_element_auto_segment(payload: ElementSegmentPayload):
    """POST /api/v1/annotations/element/auto-segment — Unified signature, stamp, seal (incl. dry/embossed), and logo segmentation."""
    from app.services import element_segmentation_service as elem_svc
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts, bx, by = _resolve_polygon_pts(pcu, payload)

    printed_rel = [
        (
            int(round(pb.get("x", 0) - bx + 4)),
            int(round(pb.get("y", 0) - by + 4)),
            int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4)),
            int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4)),
        )
        for pb in (payload.printed_boxes or [])
    ]
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = elem_svc.segment_element(
        payload.element_type,
        crop_bgr,
        auto_clean=payload.auto_clean,
        printed_boxes_rel=printed_rel,
        seal_type=payload.seal_type,
        capture_condition=payload.capture_condition,
    )
    return {"status": "ok", **res}


@annotations_router.post("/element/save-mask")
def api_element_save_mask(payload: ElementSaveMaskPayload):
    """POST /api/v1/annotations/element/save-mask — Save verified signature, stamp, seal/dry_seal, or logo mask."""
    from app.services import element_segmentation_service as elem_svc
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts = (
        payload.polygon_points
        if payload.polygon_points and len(payload.polygon_points) >= 4
        else pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
    )
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    geom = {
        "x": payload.x,
        "y": payload.y,
        "w": payload.w,
        "h": payload.h,
        "rotation_angle": payload.rotation_angle,
        "polygon_points": pts,
    }
    rec = elem_svc.save_element_mask(
        element_type=payload.element_type,
        file_name=payload.file_name,
        box_index=payload.box_index,
        mask_png_b64=payload.mask_png_b64,
        crop_bgr=crop_bgr,
        verification_status=payload.verification_status,
        seal_type=payload.seal_type,
        capture_condition=payload.capture_condition or payload.capture_metadata,
        geometry=geom,
        document_category=payload.document_category,
        patient_group_id=payload.patient_group_id,
        manipulation_label=payload.manipulation_label,
    )
    return {"status": "ok", "record": rec}


@annotations_router.get("/element/export-features")
def api_element_export_features(
    element_type: str = Query(default="logo"),
    fmt: str = Query(default="csv"),
):
    """Download extracted element features CSV or JSON (signature, stamp, seal, dry_seal, logo)."""
    from app.services import element_segmentation_service as elem_svc
    from app.services import signature_segmentation_service as sig_svc

    et = element_type.lower().strip()
    out_dir = elem_svc.ELEMENT_DIRS.get(et)
    if out_dir is None:
        raise HTTPException(status_code=400, detail=f"Unsupported element_type: {element_type}")
    is_json = fmt.lower().strip() == "json"
    if et == "signature":
        target = sig_svc.FEATURES_JSON if is_json else sig_svc.FEATURES_CSV
    else:
        target = out_dir / (f"{et}_features.json" if is_json else f"{et}_features.csv")
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"No {et} features exported yet.")
    media = "application/json" if is_json else "text/csv"
    return FileResponse(str(target), media_type=media, filename=target.name)


@annotations_router.delete("/element/delete-record")
def api_element_delete_record(
    element_type: str = Query(...),
    file_name: str = Query(...),
    box_index: int = Query(...),
):
    """Delete a saved element segmentation mask & feature record (preserves original document & box)."""
    from app.services import element_segmentation_service as elem_svc

    res = elem_svc.delete_element_mask(element_type=element_type, file_name=file_name, box_index=box_index)
    return {"status": "ok", **res}


@annotations_router.get("/correction-queue")
def api_get_correction_queue(element_type: Optional[str] = Query(default=None)):
    """Load FINAL_MANUAL_CORRECTION_QUEUE.csv enriched with 3 independent live statuses."""
    import csv
    import json
    from app.services import element_segmentation_service as elem_svc
    from app.services import signature_segmentation_service as sig_svc

    queue_csv = sig_svc.ROOT / "FINAL_MANUAL_CORRECTION_QUEUE.csv"
    if not queue_csv.exists():
        return {"items": [], "total": 0, "completed": 0, "remaining": 0, "inconclusive_remaining": 0}

    saved_lookup: Dict[tuple, Dict[str, Any]] = {}
    for et in ("signature", "stamp", "seal", "dry_seal", "logo"):
        p = sig_svc.FEATURES_JSON if et == "signature" else (elem_svc.ELEMENT_DIRS[et] / f"{et}_features.json")
        if p.exists():
            try:
                for r in json.loads(p.read_text(encoding="utf-8")):
                    key = (et, str(r.get("source_document", "")).lower(), int(r.get("box_index", -1)))
                    saved_lookup[key] = r
            except Exception:
                pass

    items: List[Dict[str, Any]] = []
    with queue_csv.open("r", encoding="utf-8", newline="") as f:
        for idx, row in enumerate(csv.DictReader(f)):
            et = str(row.get("element_type", "")).lower().strip()
            src = str(row.get("source_document", ""))
            bidx = int(row.get("box_index", 0) or 0)
            live = saved_lookup.get((et, src.lower(), bidx)) or {}
            # 1. Independent Segmentation Quality: CLEAN | NEEDS_REVIEW | INCONCLUSIVE
            raw_q = str(live.get("segmentation_quality") or row.get("quality_status") or "INCONCLUSIVE")
            seg_quality = elem_svc.normalize_segmentation_quality(raw_q)
            # 2. Independent Mask Verification: VERIFIED | UNVERIFIED
            raw_ver = str(live.get("mask_verification_status") or live.get("verification_status") or "UNVERIFIED").upper()
            mask_ver = "VERIFIED" if raw_ver == "VERIFIED" else "UNVERIFIED"
            is_completed = mask_ver == "VERIFIED"
            # 3. Independent Ground-Truth Authenticity: AUTHENTIC | MANIPULATED | UNVERIFIED
            auth_lbl = str(live.get("authenticity_label") or live.get("verified_manipulation_label") or "UNVERIFIED").upper()
            if auth_lbl not in ("AUTHENTIC", "MANIPULATED", "UNVERIFIED"):
                auth_lbl = "UNVERIFIED"
            item = {
                "queue_index": idx,
                "priority": row.get("priority", "P2_NEEDS_REVIEW"),
                "element_type": et,
                "seal_type": row.get("seal_type", ""),
                "source_document": src,
                "relative_path": row.get("relative_path", ""),
                "box_index": bidx,
                "label": row.get("label", ""),
                "quality_status": seg_quality,
                "segmentation_quality": seg_quality,
                "mask_verification_status": mask_ver,
                "authenticity_label": auth_lbl,
                "verified_manipulation_label": auth_lbl,
                "is_completed": is_completed,
                "reason": row.get("reason", ""),
            }
            items.append(item)

    if element_type and element_type.lower().strip() not in ("", "all"):
        flt = element_type.lower().strip()
        if flt == "printed_text":
            items = [i for i in items if "print" in i["label"].lower()]
        elif flt == "handwritten_text":
            items = [i for i in items if "hand" in i["label"].lower()]
        else:
            items = [i for i in items if i["element_type"] == flt]

    completed = sum(1 for i in items if i["is_completed"])
    remaining = len(items) - completed
    inconclusive_rem = sum(1 for i in items if not i["is_completed"] and i["segmentation_quality"] == "INCONCLUSIVE")
    return {
        "items": items,
        "total": len(items),
        "completed": completed,
        "remaining": remaining,
        "inconclusive_remaining": inconclusive_rem,
    }


@annotations_router.get("/element/saved-mask")
def api_element_get_saved_mask(
    element_type: str = Query(default="signature"),
    file_name: str = Query(...),
    box_index: int = Query(default=0),
):
    """Return previously saved mask PNG + CSV/JSON record if this element was already saved."""
    import json
    import cv2
    from app.services import element_segmentation_service as elem_svc
    from app.services import signature_segmentation_service as sig_svc

    et = element_type.lower().strip()
    search_types = ["seal", "dry_seal"] if et in ("seal", "dry_seal") else [et]
    stem = Path(file_name).stem

    for cand_et in search_types:
        out_dir = elem_svc.ELEMENT_DIRS.get(cand_et)
        if out_dir is None:
            continue
        if cand_et == "signature":
            mask_path = out_dir / f"{stem}_sig{box_index:02d}_mask.png"
        elif cand_et == "dry_seal":
            mask_path = out_dir / f"{stem}_dryseal{box_index:02d}_mask.png"
        else:
            mask_path = out_dir / f"{stem}_{cand_et}{box_index:02d}_mask.png"
        csv_path = sig_svc.FEATURES_CSV if cand_et == "signature" else (out_dir / f"{cand_et}_features.csv")
        json_path = sig_svc.FEATURES_JSON if cand_et == "signature" else (out_dir / f"{cand_et}_features.json")

        saved_record: Optional[Dict[str, Any]] = None
        if json_path.exists():
            try:
                records = json.loads(json_path.read_text(encoding="utf-8"))
                for r in records:
                    if (
                        str(r.get("source_document", "")).lower() == file_name.lower()
                        and int(r.get("box_index", -1)) == int(box_index)
                    ):
                        saved_record = r
                        break
            except Exception:
                saved_record = None

        resolved_mask = mask_path if mask_path.exists() else None
        if resolved_mask is None and saved_record and saved_record.get("mask_path"):
            cand = sig_svc.ROOT / str(saved_record["mask_path"])
            if cand.exists():
                resolved_mask = cand

        if resolved_mask is not None or saved_record is not None:
            mask_u8 = cv2.imread(str(resolved_mask), cv2.IMREAD_GRAYSCALE) if resolved_mask else None
            return {
                "exists": True,
                "mask_path": str(resolved_mask.relative_to(sig_svc.ROOT)) if resolved_mask else str((saved_record or {}).get("mask_path", "")),
                "csv_path": str(csv_path.relative_to(sig_svc.ROOT)),
                "mask_b64": sig_svc._encode_png_b64(mask_u8) if mask_u8 is not None else "",
                "record": saved_record,
            }

    return {"exists": False}


class ElementRecomputeMaskPayload(RecomputeMaskPayload):
    element_type: str = "signature"
    seal_type: Optional[str] = None
    capture_condition: Optional[Dict[str, Any]] = None


@annotations_router.post("/element/recompute-from-mask")
def api_element_recompute_from_mask(payload: ElementRecomputeMaskPayload):
    """Unified element-aware mask recomputation for signature, stamp, seal/dry_seal, and logo."""
    from app.services import element_segmentation_service as elem_svc
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts, bx, by = _resolve_polygon_pts(pcu, payload)

    printed_rel = [
        (
            int(round(pb.get("x", 0) - bx + 4)),
            int(round(pb.get("y", 0) - by + 4)),
            int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4)),
            int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4)),
        )
        for pb in (payload.printed_boxes or [])
    ]
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = elem_svc.recompute_element_from_mask(
        element_type=payload.element_type,
        crop_bgr=crop_bgr,
        mask_png_b64=payload.mask_png_b64,
        printed_boxes_rel=printed_rel,
        seal_type=payload.seal_type,
        capture_condition=payload.capture_condition,
    )
    return {"status": "ok", **res}


@annotations_router.post("/signature/recompute-from-mask")
def api_signature_recompute_from_mask(payload: RecomputeMaskPayload):
    """Recompute all previews (mask, overlay, isolated, skeleton), features, and quality from edited mask."""
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts, bx, by = _resolve_polygon_pts(pcu, payload)

    printed_rel = [
        (
            int(round(pb.get("x", 0) - bx + 4)),
            int(round(pb.get("y", 0) - by + 4)),
            int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4)),
            int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4)),
        )
        for pb in (payload.printed_boxes or [])
    ]
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = sig_svc.recompute_from_edited_mask(crop_bgr, payload.mask_png_b64, printed_boxes_rel=printed_rel)
    res.pop("mask_array", None)
    return {"status": "ok", **res}


@router.post("/v3/save_signature_mask")
def v3_save_signature_mask(payload: SaveSignatureMaskPayload):
    """Save a verified/edited signature mask PNG and export stroke features to CSV & JSON."""
    import cv2
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts = (
        payload.polygon_points
        if payload.polygon_points and len(payload.polygon_points) >= 4
        else pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
    )
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    rec = sig_svc.save_verified_signature_mask(
        file_name=payload.file_name,
        box_index=payload.box_index,
        mask_png_b64=payload.mask_png_b64,
        crop_bgr=crop_bgr,
        verification_status=payload.verification_status,
        capture_metadata=payload.capture_metadata,
    )
    return {"status": "ok", "record": rec}


@router.get("/v3/export_features")
def v3_export_signature_features():
    """Download extracted signature stroke features CSV."""
    from app.services import signature_segmentation_service as sig_svc

    if not sig_svc.FEATURES_CSV.exists():
        raise HTTPException(status_code=404, detail="No signature stroke features exported yet.")
    return FileResponse(str(sig_svc.FEATURES_CSV), media_type="text/csv", filename="signature_stroke_features.csv")


class AutoFitBoxPayload(BaseModel):
    relative_path: str
    box: Dict[str, Any]
    padding_px: int = Field(default=2, ge=0, le=10)
    snap_edges: bool = True


class AutoFitAllBoxesPayload(BaseModel):
    relative_path: str
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    padding_px: int = Field(default=2, ge=0, le=10)
    snap_edges: bool = True


@router.post("/autofit_box")
def autofit_bounding_box(payload: AutoFitBoxPayload):
    """Auto-fit a single YOLO bounding box using OpenCV in original-resolution coordinates."""
    import cv2
    from app.services import bbox_autofit_service as af_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    return af_svc.autofit_single_box(
        img_bgr=img_bgr,
        box=payload.box,
        padding_px=payload.padding_px,
        snap_edges=payload.snap_edges,
    )


@router.post("/autofit_all_boxes")
def autofit_all_bounding_boxes(payload: AutoFitAllBoxesPayload):
    """Auto-fit all provided YOLO bounding boxes using OpenCV in original-resolution coordinates."""
    import cv2
    from app.services import bbox_autofit_service as af_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    return af_svc.autofit_all_boxes(
        img_bgr=img_bgr,
        boxes=payload.boxes,
        padding_px=payload.padding_px,
        snap_edges=payload.snap_edges,
    )



